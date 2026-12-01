from __future__ import annotations

import argparse
import html
import json
import math
import os
import platform
import subprocess
import sys
import time
import tracemalloc
from pathlib import Path

from .input import InputError, exact_fields, read_json
from .orchestration import digest, hex_digest, lab_manifest, run

WORKLOADS = {'standard': 36, 'large': 1026}
DEFAULT_BUDGET = {'deadline_ms': 60000, 'p95_ms': 2000, 'peak_bytes': 32 * 1024 * 1024}
METRICS = ('wall_ns', 'cpu_ns', 'peak_bytes')


def bounded(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise InputError('invalid_benchmark_limit')
    return value


def workload(profile):
    if not isinstance(profile, str) or profile not in WORKLOADS:
        raise InputError('unknown_workload')
    manifest = lab_manifest()
    if profile == 'standard':
        return manifest
    manifest['jobs'] = [job for job in manifest['jobs'] if job['engine'] != 'semantic']
    for group in range(2):
        cases, observations = [], []
        for i in range(500):
            cid = f'synthetic-case-{group}-{i}'
            allowed = i % 2 == 0
            ids = [f'synthetic-resource-{group}-{i}'] if allowed else []
            status = 200 if allowed else 403
            cases.append({'id': cid, 'kind': ('BOLA', 'BFLA', 'TENANT')[i % 3], 'allowed': allowed,
                          'status': status, 'allowed_resources': ids, 'required_resources': ids, 'effect_count': 0})
            observations.append({'case_id': cid, 'status': status, 'resource_ids': ids, 'effect_count': 0})
        manifest['jobs'].append({'id': f'synthetic-semantic-{group}', 'engine': 'semantic', 'profile': 'custom',
                                 'fixture': {'version': '1', 'mode': 'synthetic', 'cases': cases, 'observations': observations}})
    return manifest


def source_identity():
    directory = Path(__file__).resolve().parent
    import hashlib
    return digest({name: hashlib.sha256((directory / name).read_bytes()).hexdigest() for name in
                   ('input.py', 'authn.py', 'semantic.py', 'mutation.py', 'orchestration.py', 'performance.py')})


def environment():
    return {'python': platform.python_version(), 'implementation': platform.python_implementation(),
            'system': platform.system(), 'machine': platform.machine(), 'logical_cpus': os.cpu_count() or 1}


def sample(profile):
    manifest = workload(profile)
    warm = run(manifest)
    if not warm['passed']:
        raise InputError('benchmark_assertion_failed')
    tracemalloc.start()
    try:
        start, cpu = time.perf_counter_ns(), time.process_time_ns()
        report = run(manifest)
        cpu_elapsed, elapsed = time.process_time_ns() - cpu, time.perf_counter_ns() - start
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    if not report['passed'] or report['evidence_sha256'] != warm['evidence_sha256'] or report['summary']['total'] != WORKLOADS[profile]:
        raise InputError('benchmark_assertion_failed')
    return {'wall_ns': elapsed, 'cpu_ns': cpu_elapsed, 'peak_bytes': peak,
            'cases': report['summary']['total'], 'evidence_sha256': report['evidence_sha256']}


def stats(values):
    ordered = sorted(values)
    return {f'p{p}': ordered[math.ceil(p * len(ordered) / 100) - 1] for p in (50, 95, 99)} | {'max': ordered[-1]}


def assemble(profile, iterations, budget, env, source, samples):
    if not isinstance(profile, str) or profile not in WORKLOADS:
        raise InputError('unknown_workload')
    bounded(iterations, 3, 30)
    exact_fields(budget, set(DEFAULT_BUDGET), 'benchmark budget')
    bounded(budget['deadline_ms'], 1, 120000)
    bounded(budget['p95_ms'], 1, 120000)
    bounded(budget['peak_bytes'], 1, 256 * 1024 * 1024)
    exact_fields(env, {'python', 'implementation', 'system', 'machine', 'logical_cpus'}, 'benchmark environment')
    for key in ('python', 'implementation', 'system', 'machine'):
        if not isinstance(env[key], str) or not 1 <= len(env[key]) <= 80 or not env[key].isascii() or not env[key].isprintable():
            raise InputError('invalid_benchmark_environment')
    bounded(env['logical_cpus'], 1, 65536)
    hex_digest(source)
    if not isinstance(samples, list) or len(samples) != iterations:
        raise InputError('incomplete_benchmark')
    hashes = set()
    for row in samples:
        exact_fields(row, {*METRICS, 'cases', 'evidence_sha256'}, 'benchmark sample')
        for key in METRICS:
            bounded(row[key], 0 if key == 'cpu_ns' else 1, 10**15)
        if type(row['cases']) is not int or row['cases'] != WORKLOADS[profile]:
            raise InputError('benchmark_case_count')
        hashes.add(hex_digest(row['evidence_sha256']))
    if len(hashes) != 1:
        raise InputError('benchmark_evidence_drift')
    metrics = {key: stats([row[key] for row in samples]) for key in METRICS}
    violations = []
    if metrics['wall_ns']['p95'] > budget['p95_ms'] * 1000000:
        violations.append('p95_latency_budget')
    if metrics['peak_bytes']['max'] > budget['peak_bytes']:
        violations.append('python_heap_budget')
    body = {'version': '1', 'mode': 'synthetic_performance', 'profile': profile, 'iterations': iterations,
            'workload_sha256': digest(workload(profile)), 'source_sha256': source, 'environment': env, 'budget': budget,
            'samples': samples, 'metrics': metrics, 'violations': violations, 'passed': not violations,
            'network_requests': False, 'execution_authorized': False}
    return {**body, 'report_sha256': digest(body)}


def verify(report):
    if not isinstance(report, dict):
        raise InputError('invalid_benchmark_report')
    try:
        expected = assemble(*(report[key] for key in ('profile', 'iterations', 'budget', 'environment', 'source_sha256', 'samples')))
    except KeyError as exc:
        raise InputError('invalid_benchmark_report') from exc
    if digest(expected) != digest(report):
        raise InputError('benchmark_integrity_mismatch')
    return expected


def benchmark(profile='standard', iterations=5, budget=None, log_events=False):
    budget = dict(DEFAULT_BUDGET if budget is None else budget)
    bounded(iterations, 3, 30)
    exact_fields(budget, set(DEFAULT_BUDGET), 'benchmark budget')
    bounded(budget['deadline_ms'], 1, 120000)
    bounded(budget['p95_ms'], 1, 120000)
    bounded(budget['peak_bytes'], 1, 256 * 1024 * 1024)
    workload(profile)
    source, env, rows = source_identity(), environment(), []
    deadline = time.monotonic() + budget['deadline_ms'] / 1000
    for index in range(iterations):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise InputError('benchmark_deadline_exceeded')
        try:
            result = subprocess.run([sys.executable, '-m', 'authzproof.performance', '--worker', profile],
                                    capture_output=True, timeout=remaining, check=False)
        except subprocess.TimeoutExpired as exc:
            raise InputError('benchmark_deadline_exceeded') from exc
        if result.returncode or len(result.stdout) > 4096:
            raise InputError('benchmark_worker_failed')
        try:
            rows.append(json.loads(result.stdout))
            if log_events:
                print(json.dumps({'event': 'sample_complete', 'index': index + 1, 'profile': profile}), file=sys.stderr)
        except ValueError as exc:
            raise InputError('benchmark_worker_failed') from exc
    if time.monotonic() > deadline or source != source_identity():
        raise InputError('benchmark_deadline_or_source_changed')
    return assemble(profile, iterations, budget, env, source, rows)


def compare(baseline, current, threshold_bps=2000):
    bounded(threshold_bps, 0, 10000)
    old, new = verify(baseline), verify(current)
    same = all(old[key] == new[key] for key in ('workload_sha256', 'environment', 'iterations', 'budget'))
    rows = []
    if same:
        for metric, statistic in (('wall_ns', 'p95'), ('cpu_ns', 'p95'), ('peak_bytes', 'max')):
            before, after = old['metrics'][metric][statistic], new['metrics'][metric][statistic]
            rows.append({'metric': metric, 'statistic': statistic, 'baseline': before, 'current': after,
                         'regression': after * 10000 > before * (10000 + threshold_bps)})
    return {'version': '1', 'comparable': same, 'threshold_bps': threshold_bps, 'metrics': rows,
            'baseline_sha256': old['report_sha256'], 'current_sha256': new['report_sha256'],
            'passed': same and old['passed'] and new['passed'] and not any(row['regression'] for row in rows),
            'limitation': 'Environment metadata is not proof of identical hardware or load; results are regression candidates.'}


def html_report(report):
    model = verify(report)
    esc = lambda value: html.escape(str(value), quote=True)
    rows = ''.join('<tr><th>' + esc(key) + '</th>' + ''.join('<td>' + esc(stats[name]) + '</td>' for name in ('p50', 'p95', 'p99', 'max')) + '</tr>' for key, stats in model['metrics'].items())
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'">'
            '<title>AuthZProof performance</title><style>body{font:16px system-ui;max-width:960px;margin:2rem auto;padding:1rem}table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:.5rem;border-bottom:1px solid #888}code{overflow-wrap:anywhere}</style></head><body>'
            '<h1>Local performance metrics</h1><p>' + esc(model['profile']) + ' · ' + str(model['iterations']) + ' samples · ' + ('PASS' if model['passed'] else 'BLOCKED') + '</p>'
            '<p>Measured with tracemalloc enabled; Python allocations, not process RSS. Synthetic local workload only.</p><table><thead><tr><th>Metric</th><th>P50</th><th>P95</th><th>P99</th><th>Max</th></tr></thead><tbody>' + rows + '</tbody></table><p>Budget violations: ' + esc(', '.join(model['violations']) or 'none') + '</p><p>Report SHA-256: <code>' + esc(model['report_sha256']) + '</code></p></body></html>')


def configure_parser(parser):
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--run', choices=tuple(WORKLOADS))
    source.add_argument('--verify', type=Path)
    source.add_argument('--compare', nargs=2, type=Path)
    source.add_argument('--html', type=Path)
    parser.add_argument('--iterations', type=int, default=5)
    parser.add_argument('--deadline-ms', type=int, default=DEFAULT_BUDGET['deadline_ms'])
    parser.add_argument('--p95-ms', type=int, default=DEFAULT_BUDGET['p95_ms'])
    parser.add_argument('--peak-bytes', type=int, default=DEFAULT_BUDGET['peak_bytes'])
    parser.add_argument('--threshold-bps', type=int, default=2000)
    parser.add_argument('--log-events', action='store_true')


def execute(args):
    if args.run:
        try:
            report = benchmark(args.run, args.iterations, {key: getattr(args, key) for key in DEFAULT_BUDGET}, args.log_events)
        except KeyboardInterrupt:
            return 130
    elif args.compare:
        report = compare(*(read_json(path) for path in args.compare), args.threshold_bps)
    else:
        report = verify(read_json(args.verify or args.html))
    print(html_report(report) if args.html else json.dumps(report, sort_keys=True))
    return 0 if report['passed'] else 1


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    try:
        if len(args) == 2 and args[0] == '--worker':
            print(json.dumps(sample(args[1])))
            return 0
        parser = argparse.ArgumentParser(description='Offline synthetic performance benchmark')
        configure_parser(parser)
        return execute(parser.parse_args(args))
    except InputError as exc:
        print('AuthZProof benchmark: ' + str(exc), file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == '__main__':
    raise SystemExit(main())
