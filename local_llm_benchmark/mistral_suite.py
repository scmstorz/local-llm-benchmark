"""Frozen two-model Mistral suite; preparation never authorizes inference.

Existing task contracts and failed qualification answers remain unchanged.
Only an explicit, hash-bound measured-profile/admission decision enables a run.
"""
from __future__ import annotations

import argparse
from contextlib import nullcontext
import copy
import fcntl
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time

from . import core_comparison_run as old
from . import core_live_qualification as infra
from . import mistral_qualification as qualification
from . import mistral_suite_runtime as runtime
from .calibration_run import LocalClient, once, save
from .comprehensive_comparison import ROOT, read
from .comprehensive_qualification_monitor import StatusMonitor, POLICY
from .comprehensive_study import evaluation_index
from .comprehensive_study_executor import owner_pause_signals, preserve_unstarted_admissions
from .core_comparison_cells import (CellLimit, dispatch, outcome, coding_containment,
                                    test_runtime_selection, sandbox_metadata_probe, native_test_runtime)
from .core_comparison_report import verify_hashes
from .core_comparison_transport import _SYSTEM
from .core_model_profiles import binding_sha256
from .flint_suite import stop_reason
from .mini_reasoning_history import stamp
from .mistral_profile import MistralBinding, condition, validate_condition, validate_deployment
from .ollama import OllamaClient
from .qwen_core_calibration_recovery import registered_services
from .runner import utc_now
from .workflow_context import ContextAdmission, ContextExhausted

MODULE = 'local_llm_benchmark.mistral_suite'
BASE = ROOT/'results/agentic-studies/mistral-comparison-v0.1'
HISTORICAL = ROOT/'results/agentic-studies/comprehensive-comparison-v0.1/preparation-20261130'
SCHEMA = 'mistral-full-suite-v1'
ALIASES = ('small32', 'ministral_reasoning')
KINDS = ('parity', 'mini_json', 'pi', 'mirror', 'vibe')
CLI_CHECKS = ('cli_returncode_zero', 'tool_result_nonce_observed', 'workspace_unchanged',
              'last_generation_stop', 'owned_cli_cleanup_passed')
CONTEXT = 131072


def suite_cells(rows, cases, registries):
    reference = sorted((r for r in rows if r['model'] == 'qwen3.8:27b-mlx'), key=lambda r: r['position_id'])
    keys = {(r['case_id'], r['system'], r['seed']) for r in reference}
    catalog = {c['case_id']: c for c in cases}
    expected = {(c['case_id'], s, seed) for c in cases for s in c['systems'] for seed in (42, 314159)}
    if len(catalog) != 25 or len(reference) != 86 or len(keys) != 86 or keys != expected:
        raise ValueError('Exactly the existing25 cases/43 systems/two seeds required')
    if set(registries) != set(ALIASES): raise ValueError('Both Mistral profiles required')
    cells = []
    for row in reference:
        order = ALIASES if row['seed'] == 42 else tuple(reversed(ALIASES))
        for alias in order:
            registry = registries[alias]
            c = condition(registry, context=CONTEXT, output=CONTEXT-1, seed=row['seed'])
            cell = {k: row[k] for k in ('repetition', 'seed', 'block', 'case_id', 'case_path',
                                        'case_sha256', 'family', 'system', 'comparison_block')}
            cell.update(cell_id=f'm{len(cells)+1:03d}', model=c['candidate']['model'], alias=alias,
                        registry=f'profiles/{alias}.json', profile_id=c['candidate']['profile_id'],
                        condition=c, condition_sha256=binding_sha256(c), whole_trial_seconds=3600,
                        maximum_model_requests=1 if row['system'].startswith('direct-') else 10000,
                        legacy_num_ctx=catalog[row['case_id']].get('num_ctx', 8192))
            cells.append(cell)
    return cells


def technical_admission(specs):
    """Preserve strict failures; prove transport separately without waiving it."""
    if len(specs) != 2: raise ValueError('Two exact technical plans required')
    rows, sources, plans, binaries = [], set(), {}, {}
    for spec in specs:
        directory = Path(spec['directory']).resolve()
        if not directory.is_relative_to(BASE): raise ValueError('Technical evidence outside private study')
        plan = qualification.verify(directory, spec['plan_sha256'])
        alias = plan['alias']
        if alias not in ALIASES or alias in plans or plan['runtime'] != {'version': '0.40.22'}:
            raise ValueError('Unexpected model/runtime qualification')
        frozen = read(directory/'execution-frozen.json')
        if frozen['plan_sha256'] != spec['plan_sha256']: raise ValueError('Technical plan drift')
        verify_hashes(directory, frozen['artifacts_sha256'])
        if [t['kind'] for t in plan['trials']] != list(KINDS): raise ValueError('Missing technical interface')
        progress = read(directory/'progress.json')
        if len(progress['trials']) != 5: raise ValueError('Incomplete technical evidence')
        for trial, receipt in zip(plan['trials'], progress['trials']):
            t = directory/'trials'/trial['trial_id']; result = read(t/'result.json')
            checks = result.get('checks', {})
            if (result.get('model') != plan['model'] or result.get('trial_id') != trial['trial_id']
                    or result.get('kind') != trial['kind'] or result.get('qualified') is not receipt.get('qualified')
                    or checks != receipt.get('checks')):
                raise ValueError('Technical review/result correlation failed')
            if (not receipt['backend_empty'] or not receipt['watchdog_passed']
                    or not read(t/'postflight.json')['clean']):
                raise ValueError('Resource or cleanup failure cannot be admitted')
            watch = read(t/'watchdog/watchdog.json')
            if watch['timed_out'] or watch['monitor_error'] or not watch['cleanup_finished']:
                raise ValueError('Technical watchdog failed')
            tokenizer = read(t/'tokenizer-runner.json')
            binary = Path(tokenizer['executable']).resolve()
            expected_binary = tokenizer['executable_sha256']
            if binary not in binaries: binaries[binary] = infra.sha(binary)
            if binaries[binary] != expected_binary: raise ValueError('Qualified inference executable changed')
            sources.add(binary)
            if trial['kind'] in {'pi', 'mirror', 'vibe'}:
                if not all(checks.get(k) is True for k in CLI_CHECKS): raise ValueError('CLI transport failed')
            elif trial['kind'] == 'mini_json':
                required = ['exact_read_then_finish', 'one_real_file_read', 'workspace_unchanged', 'no_writes_or_tests']
                if alias == 'ministral_reasoning':
                    required += ['nonempty_first_response_thinking', 'exact_thinking_replay_in_second_client_request']
                if not all(checks.get(k) is True for k in required): raise ValueError('Mini contract or reasoning replay failed')
            elif checks.get('one_intentionally_limited_output_token') is not True:
                raise ValueError('Parity probe failed')
            if result['qualified']:
                if not checks or not all(v is True for v in checks.values()): raise ValueError('Contradictory acceptance')
            elif (trial['kind'] != 'vibe' or checks.get('exact_final_nonce') is not False
                  or result.get('final_answer') != '1→' + trial['nonce']):
                raise ValueError('Only the documented Vibe line-marker failure can be proposed')
            count = 0
            for token in sorted(t.glob('token-count-*.json')):
                n = token.name.split('-')[-1].split('.')[0]
                events = [json.loads(line) for line in (t/f'raw-native-{n}.ndjson').read_text().splitlines()]
                if not events[-1].get('done') or read(token)['token_count'] != events[-1]['prompt_eval_count']:
                    raise ValueError('Exact technical token parity failed')
                count += 1
            if count != result['model_requests']: raise ValueError('Missing native generation evidence')
            rows.append({'model': plan['model'], 'alias': alias, 'interface': trial['kind'],
                         'strict_probe_success': result['qualified'], 'transport_and_tools': True,
                         'checks': checks, 'origin': str(directory), 'trial_id': trial['trial_id'],
                         'model_requests': count, 'strict_failure_preserved': not result['qualified']})
        sources.update(directory/name for name in frozen['artifacts_sha256'])
        sources.add(directory/'execution-frozen.json')
        plans[alias] = plan
    if sum(r['strict_probe_success'] for r in rows) != 8: raise ValueError('Expected eight strict passes/two preserved failures')
    return {'schema_version': 'mistral-technical-admission-request-v1', 'rows': rows,
            'strict_passes': 8, 'strict_total': 10, 'transport_interfaces_proven': 10,
            'strict_results_changed': False, 'task_contract_exceptions': [],
            'admission_pending_owner_decision': True}, sources, plans


def offline_admission(report, cases):
    value = read(report)
    if (value.get('real_model_generations') != 0 or value.get('installed_cli_execution') is not True
            or value.get('real_ollama_generation_guard') != 'forbidden'):
        raise ValueError('Zero-inference installed lifecycle qualification required')
    rows = value.get('observations', [])
    practical = {c['case_id'] for c in cases if c['family'] == 'practical_text'}
    if len(rows) != 30 or len(practical) != 2: raise ValueError('All thirty lifecycle observations required')
    for alias in ALIASES:
        selected = [r for r in rows if r['alias'] == alias]
        if (len(selected) != 15 or {r['system'] for r in selected} != old.SYSTEMS | {'direct-practical'}
                or {r['case_id'] for r in selected if r['system'] == 'direct-practical'} != practical
                or any(r['fixture_requests'] < 1 for r in selected)):
            raise ValueError('Incomplete model/system offline qualification')
    return value


def prepare(directory, prepared, offline_report):
    directory = directory.resolve()
    if directory.exists() or not directory.is_relative_to(BASE): raise ValueError('Fresh private suite directory required')
    admission, technical_sources, qualified = technical_admission(read(prepared)['plans'])
    client = LocalClient(15)
    metadata = {'runtime': client.version(), 'models': client.list_models(), 'running': client.list_running_models(),
                'show': {alias: client.show_model(qualified[alias]['model']) for alias in ALIASES}}
    if metadata['runtime'] != {'version': '0.40.22'}: raise ValueError('Measured plan requires explicit Ollama0.40.22')
    directory.mkdir(parents=True); (directory/'profiles').mkdir()
    registries = {}
    for alias in ALIASES:
        origin = Path(next(r['origin'] for r in admission['rows'] if r['alias'] == alias))
        registry = directory/f'profiles/{alias}.json'; once(registry, read(origin/'profiles.json'))
        registries[alias] = registry
        c = condition(registry)
        validate_deployment(c, registry=registry, runtime=metadata['runtime'],
                            tag=next(m for m in metadata['models']['models'] if m['name'] == qualified[alias]['model']),
                            show=metadata['show'][alias])
    catalog = read(HISTORICAL/'program-v1/catalog.json')['cases']
    offline = offline_admission(offline_report, catalog)
    coverage = read(HISTORICAL/'study-v0.1/coverage-and-reuse.json')['positions']
    program = read(HISTORICAL/'program-v1/preparation-frozen.json')
    verify_hashes(HISTORICAL/'program-v1', program['artifacts_sha256'])
    sources = set(technical_sources)
    for name, digest in program['inputs_sha256'].items():
        path = Path(name)
        if infra.sha(path) != digest: raise ValueError('Historical input changed: ' + name)
        sources.add(path)
    cells = suite_cells(coverage, catalog, registries)
    entries, evaluation_sources = evaluation_index(ROOT, catalog)
    evaluation = {'schema_version': 'mistral-common-evaluation-v1', 'cases': entries,
                  'source_sha256': evaluation_sources, 'historical_scores_imported': False,
                  'method': 'docs/comprehensive-evaluation-v0.1.md',
                  'scope_override': 'Two added Mistral profiles on0.40.22/131072; inherited six-model counts/runtime are historical, not this run.',
                  'semantic_review': 'Masked scalar reviews and source audits before new same-repeat pair comparisons. No universal pooled score or invented scores for unavailable answers.',
                  'historical_comparison': 'Descriptive only; runtime, Mini history and earlier cohort conditions differ. No isolated model-causal claim.',
                  'known_development_material': True,
                  'maximum_new_scalar_text_reviews': 68, 'maximum_new_source_audits': 44,
                  'maximum_new_coding_positions': 60, 'maximum_pairs_against_existing_seven_and_each_other': 510,
                  'missing_answer_policy': 'Unavailable pairs remain missing; never substitute another repetition or invent content scores.'}
    once(directory/'metadata-before.json', metadata)
    once(directory/'technical-admission.json', admission)
    once(directory/'evaluation.json', evaluation)
    sources.update((ROOT/'local_llm_benchmark').glob('*.py'))
    sources.update((ROOT/'tests').glob('test_mistral*.py'))
    sources.update([Path(prepared).resolve(), Path(offline_report).resolve(), HISTORICAL/'program-v1/catalog.json',
                    HISTORICAL/'study-v0.1/coverage-and-reuse.json', HISTORICAL/'program-v1/preparation-frozen.json',
                    ROOT/'docs/mistral-suite-v0.1.md', ROOT/'docs/comprehensive-evaluation-v0.1.md'])
    sources.update(Path(name) for name in evaluation_sources)
    sources.update(p for p in directory.rglob('*') if p.is_file())
    from .flint_qualification import cli_identity
    current_identities = {h: cli_identity(h) for h in ('pi', 'mirror', 'vibe')}
    if any(current_identities != p['identities'] for p in qualified.values()): raise ValueError('Harness identity changed')
    plan = {'schema_version': SCHEMA, 'executor_module': MODULE, 'prepared_at': utc_now(),
            'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'mode': 'suite', 'execution_authorized': False, 'cells': cells, 'planned_positions': 172,
            'models': {a: qualified[a]['model'] for a in ALIASES}, 'profiles': {a: f'profiles/{a}.json' for a in ALIASES},
            'profiles_sha256': {a: infra.sha(registries[a]) for a in ALIASES},
            'runtime': metadata['runtime'], 'context_tokens_per_request': CONTEXT, 'trial_seconds': 3600,
            'aggregate_token_cap': None, 'normal_request_cap': None, 'automatic_retries': False,
            'emergency_controller_steps': 20000, 'maximum_active_safety_seconds': 172*3600,
            'maximum_generation_requests': sum(c['maximum_model_requests'] for c in cells),
            'mini_history_policy': stamp(), 'metadata_monitor_policy': POLICY,
            'python': sys.executable, 'python_version': sys.version, 'identities': current_identities,
            'tokenizers': {a: qualified[a]['tokenizer'] for a in ALIASES},
            'resource_gate': qualified['small32']['resource_gate'],
            'candidate_test_runtimes': read(HISTORICAL/'study-v0.1/plan.json')['candidate_test_runtimes'],
            'evaluation_sha256': infra.sha(directory/'evaluation.json'),
            'offline_qualification': {'report': str(Path(offline_report).resolve()), 'report_sha256': infra.sha(offline_report),
                                      'installed_lifecycles': len(offline['observations']), 'real_model_generations': 0},
            'technical_admission_sha256': infra.sha(directory/'technical-admission.json'),
            'model_order': 'Adjacent identical task/system/seed; Small first for42, Ministral first for314159. Each attempt starts with empty backend.',
            'framing_condition': 'Same v0.5 Mistral binding; raw native stream retained, response buffered for exact reasoning framing. Mirror native600s request limit retained.',
            'authorization_policy': 'Explicit final profile selection and acceptance of preserved strict Vibe probe failure required; no task-contract waiver.',
            'source_sha256': {str(p.resolve()): infra.sha(p) for p in sorted(sources)}}
    if qualified['small32']['resource_gate'] != qualified['ministral_reasoning']['resource_gate']:
        raise ValueError('Different resource policies')
    once(directory/'plan.json', plan)
    digest = infra.sha(directory/'plan.json')
    write_review(directory, plan, digest)
    once(directory/'authorization.request.json', {'schema_version': 'mistral-suite-owner-authorization-v1',
         'execution_authorized': False, 'study_plan_sha256': digest, 'profiles_sha256': plan['profiles_sha256'],
         'evaluation_sha256': plan['evaluation_sha256'], 'technical_admission_sha256': plan['technical_admission_sha256'],
         'review_sha256': infra.sha(directory/'PLAN.md'),
         'performance_profiles_accepted': False, 'working_vibe_interface_with_preserved_strict_failure_accepted': False,
         'strict_probe_success_waived': False, 'benchmark_task_contracts_unchanged': True,
         'owner_instruction': None})
    once(directory/'preparation-frozen.json', {'at': utc_now(), 'plan_sha256': digest,
         'artifacts_sha256': {str(p.relative_to(directory)): infra.sha(p) for p in sorted(directory.rglob('*')) if p.is_file()}})
    return {'directory': str(directory), 'plan_sha256': digest, 'positions': 172, 'execution_authorized': False}


def write_review(directory, plan, digest):
    from collections import Counter
    counts = Counter((c['family'], c['alias']) for c in plan['cells'])
    lines = ['# Messplan: beide Mistral-Modelle', '',
        '**Status: fertig vorbereitet, noch nicht zur Generierung freigegeben.**', '',
        '172 neue Versuche: dieselben 25 Aufgaben und 43 passenden Aufgaben-/Ablauf-Kombinationen je Modell, jeweils zwei Seeds (42 und 314159).', '',
        '| Profil | Temperatur | Kontext je Anfrage | Zeitgrenze je vollständigem Versuch |',
        '|---|---:|---:|---:|',
        '| Mistral Small 3.2 24B Q8 | 0,15 | 131.072 | 60 Minuten |',
        '| Ministral 3 14B Reasoning Q8, Hersteller-Reasoning | 1,0 | 131.072 | 60 Minuten |', '',
        'Für beide: top_p 0,9, top_k 40, min_p 0, repeat_penalty 1, presence_penalty 0. Ollama exakt **0.40.22**. Kein Token-Gesamtlimit; Ausgabe bis zum tatsächlich verbleibenden Kontext. Kein erfundener nativer Thinking-Schalter. Native JSON-Schemas bleiben erhalten.', '',
        '| Aufgabenfamilie | Small: Versuche | Ministral: Versuche |', '|---|---:|---:|']
    for family in sorted({c['family'] for c in plan['cells']}):
        lines.append(f'| {family} | {counts[family,"small32"]} | {counts[family,"ministral_reasoning"]} |')
    lines += ['', '## Vibe-Zulassung vorab festlegen', '',
        'Beide Modelle bestanden acht von zehn strikten technischen Prüfpunkten. Vibe hat jeweils die echte Datei gelesen und sauber beendet, aber `1→` in die Endantwort kopiert. **Beide strikten Fehlversuche bleiben fehlgeschlagen und unverändert.**', '',
        'Vorschlag für diesen Messlauf: die nachgewiesene Vibe-Werkzeuganbindung mit diesem dokumentierten Defizit zulassen. Keine Antwortkorrektur, keine gelockerten Aufgabenverträge. Jede eigentliche Benchmarkaufgabe erhält weiterhin ihre vorhandenen Prüfungen und Kriterien. Die Zulassung gilt nicht für unbekannte Transport-, Speicher- oder Bereinigungsfehler.', '',
        '## Ablauf und Grenzen', '',
        'Gleiche Aufgabe/Ablauf/Seed jeweils direkt nacheinander; im ersten Seed Small zuerst, im zweiten Ministral zuerst. Vor jedem Versuch leeres Ollama und 30 Sekunden Exklusivitätsprüfung. Speicherdruck muss normal bleiben. Nur eigene Prozesse und das exakt gebundene Modell werden bereinigt.', '',
        'Eine Pause nach dem aktuellen Versuch verbraucht keinen zusätzlichen Versuch. Ein dringender Abbruch macht die begonnene Position terminal; später werden nur noch ungestartete Positionen ausgeführt. Stoppursache und Rohdaten werden festgehalten. Kein stiller Retry und keine Auswahl der besten Wiederholung.', '',
        'Die native Mistral-Antwort wird wie in den technischen Proben für die exakte Framing-Prüfung gepuffert. Mirror behält seine eigenen 600 Sekunden je Anfrage. Unbekannte Transportfehler stoppen den Controller zur Untersuchung.', '',
        '**172 Stunden addierte aktive Sicherheitszeit sind keine Laufzeitprognose.** Gates, Pausen und Bereinigung kommen separat hinzu. Die Modellprofile zielen auf Qualität; dieser Plan erzeugt noch keine Qualitätswertung.', '',
        '## Auswertung', '',
        'Unveränderte Rubriken und Coding-Verifier; getrennte Quellen-, Lesbarkeits-, Betriebs- und Qualitätsurteile. Höchstens 68 neue skalare Texturteile, 44 Quellenprüfungen, 60 Coding-Positionen und später 510 zusätzliche Paarvergleiche mit den bisherigen sieben Modellen und untereinander. Nicht auswertbare Antworten bleiben unbekannt. Keine universelle Gesamtnote.', '',
        'Die früheren Ergebnisse bleiben unverändert. Andere Ollama-Versionen und Profil-/Verlaufsbedingungen der älteren Kohorten werden als Unterschied ausgewiesen; daraus folgt kein isolierter Modell-Kausaleffekt.', '',
        '## Geprüfte Vorbereitung', '',
        '30 vollständige Offline-Abläufe über beide Profile, echte installierte CLIs/Sandbox/Verifier und beide praktischen Textaufgaben; ausschließlich künstliche Antworten. Echte Ollama-Generierungen waren gesperrt. Die Quelle dieses Nachweises ist im Plan gebunden.', '',
        'Die endgültigen Leistungsprofile und die Vibe-Zulassung benötigen jetzt die gemeinsame Entscheidung des Eigentümers. Nur eine gesonderte, hashgebundene `authorization.json` schaltet die Ausführung frei. `authorization.request.json` ist ausdrücklich keine Freigabe.', '',
        'Plan-SHA256: `' + digest + '`', '', '[Maschinenlesbarer Plan](plan.json) · [Bewertung](evaluation.json) · [Technische Belege](technical-admission.json) · [Freigabeentwurf](authorization.request.json)', '']
    with (directory/'PLAN.md').open('x') as out: out.write('\n'.join(lines))


def verify(directory, digest):
    if infra.sha(directory/'plan.json') != digest: raise ValueError('Study plan changed')
    p = read(directory/'plan.json')
    if (p['schema_version'] != SCHEMA or p['executor_module'] != MODULE or p['mode'] != 'suite'
            or p['python_version'] != sys.version or p['runtime'] != {'version': '0.40.22'}
            or p['context_tokens_per_request'] != CONTEXT or p['trial_seconds'] != 3600
            or p['aggregate_token_cap'] is not None or p['automatic_retries'] is not False
            or p['mini_history_policy'] != stamp() or p['metadata_monitor_policy'] != POLICY):
        raise ValueError('Frozen study policy changed')
    verify_hashes(Path('/'), p['source_sha256'])
    frozen = read(directory/'preparation-frozen.json')
    if frozen['plan_sha256'] != digest: raise ValueError('Preparation binding changed')
    verify_hashes(directory, frozen['artifacts_sha256'])
    for name, key in [('evaluation.json', 'evaluation_sha256'), ('technical-admission.json', 'technical_admission_sha256')]:
        if infra.sha(directory/name) != p[key]: raise ValueError('Study evidence changed')
    registries = {a: directory/name for a, name in p['profiles'].items()}
    cases = read(HISTORICAL/'program-v1/catalog.json')['cases']
    expected = suite_cells(read(HISTORICAL/'study-v0.1/coverage-and-reuse.json')['positions'], cases, registries)
    if p['cells'] != expected: raise ValueError('Coverage or model order changed')
    for alias, tokenizer in p['tokenizers'].items():
        if infra.sha(registries[alias]) != p['profiles_sha256'][alias]: raise ValueError('Measured profile changed')
        prefix = tokenizer['metadata_prefix']
        if Path(tokenizer['model_blob']).stat().st_size != tokenizer['model_bytes']: raise ValueError('GGUF size changed')
        with Path(tokenizer['model_blob']).open('rb') as f:
            import hashlib
            if hashlib.sha256(f.read(prefix['metadata_prefix_bytes'])).hexdigest() != prefix['metadata_prefix_sha256']:
                raise ValueError('GGUF metadata changed')
    for name, value in p['candidate_test_runtimes'].items():
        if str(native_test_runtime(name)) != value: raise ValueError('Candidate test runtime changed')
    return p


def authorization(directory, digest):
    p = read(directory/'plan.json'); a = read(directory/'authorization.json')
    if (a.get('schema_version') != 'mistral-suite-owner-authorization-v1'
            or a.get('execution_authorized') is not True or a.get('study_plan_sha256') != digest
            or a.get('profiles_sha256') != p['profiles_sha256']
            or a.get('evaluation_sha256') != p['evaluation_sha256']
            or a.get('technical_admission_sha256') != p['technical_admission_sha256']
            or a.get('review_sha256') != infra.sha(directory/'PLAN.md')
            or a.get('performance_profiles_accepted') is not True
            or a.get('working_vibe_interface_with_preserved_strict_failure_accepted') is not True
            or a.get('strict_probe_success_waived') is not False
            or a.get('benchmark_task_contracts_unchanged') is not True or not a.get('owner_instruction')):
        raise ValueError('Final measured profiles and preserved Vibe-failure admission require owner decision')
    return a


def worker(directory, digest, cell_id):
    plan = verify(directory, digest); auth = authorization(directory, digest)
    cell = next(c for c in plan['cells'] if c['cell_id'] == cell_id)
    output = directory/'cells'/cell_id
    if (output/'cell-frozen.json').exists() or (output/'result.json').exists():
        raise ValueError('Never repeat a terminal position')
    if not (output/'resource-gate.json').exists(): raise ValueError('Controller admission required')
    once(output/'worker-started.json', {'at': utc_now(), 'cell_id': cell_id, 'plan_sha256': digest})
    deadline = float(os.environ['LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC'])
    binding = MistralBinding(cell['condition'], registry_path=directory/cell['registry'])
    backend = qualification.MistralBackend(output, deadline, binding.profile, plan['tokenizers'][cell['alias']], cell['maximum_model_requests'])
    gateway = runtime.SuiteGateway(binding, directory=output/'wire', backend=backend,
              admission=ContextAdmission(backend.render, backend.count, context_tokens=CONTEXT), deadline=deadline)
    result = {k: cell[k] for k in ('cell_id', 'case_id', 'model', 'system')}
    result.update(status='started', reasoning_control=binding.profile['reasoning_control'])
    token = _SYSTEM.set(cell['system'])
    try:
        old.check_cli_identity(plan, cell)
        with gateway, runtime.lifecycle(binding, gateway), test_runtime_selection(), sandbox_metadata_probe():
            if cell['system'] == 'direct-practical':
                result.update(runtime.practical_lifecycle(ROOT, cell, output/'practical', OllamaClient(gateway.origin, 3600)), status='complete')
            else:
                with coding_containment(output/'candidate-tests', cell['case_path']) if cell['family'] == 'coding' else nullcontext():
                    kernel = dispatch(cell, output, deadline=deadline, authorization=auth,
                                      gate=read(output/'resource-gate.json'), resource_gate=plan['resource_gate'],
                                      maximum_steps=plan['emergency_controller_steps'])
                    result.update(outcome(cell, kernel, output), status='complete')
        failed = [r for r in gateway.requests if r['status'] != 'complete']
        if failed:
            if all(r.get('error') in {'ContextExhausted', 'CellLimit'} for r in failed): raise CellLimit('context_or_emergency_limit')
            raise RuntimeError('Gateway request failed')
        if any(not r.get('generation_complete', False) for r in gateway.requests):
            result.update(status='task_limit', task_status='failed', deterministic_verified_success=False)
        if not gateway.requests: raise RuntimeError('No admitted model request')
    except (CellLimit, ContextExhausted) as exc:
        result.update(status='task_limit', task_status='failed', deterministic_verified_success=False,
                      error={'type': type(exc).__name__, 'message': str(exc)})
    except Exception as exc:
        result.update(status='infrastructure_failure', error={'type': type(exc).__name__, 'message': str(exc)})
    finally:
        _SYSTEM.reset(token)
        result.update(model_requests=backend.generations, usage=[r.get('usage') for r in gateway.requests],
                      observed_thinking_characters=sum(r.get('observed_thinking_characters', 0) for r in gateway.requests))
        once(output/'result.json', result)
    return 2 if result['status'] == 'infrastructure_failure' else 0


# Same epoch/cell freeze and pause rules as the existing suite controller;
# model cleanup/admission are selected from each immutable Mistral cell.
def execute(directory,digest,*,resume=False):
    plan=verify(directory,digest);auth=authorization(directory,digest)
    if subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True):raise ValueError('Commit integration before live execution')
    with (directory/'controller.lock').open('a') as lock,owner_pause_signals() as pause:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        prior=old.existing_cells(directory)
        if set(prior)-{c['cell_id'] for c in plan['cells']}:raise ValueError('Unplanned existing position')
        if prior and not resume:raise ValueError('Explicit unstarted-only continuation required')
        epochs=directory/'executions';epochs.mkdir(exist_ok=True)
        for epoch in epochs.iterdir():verify_hashes(directory,read(epoch/'execution-frozen.json')['artifacts_sha256'])
        selected=[c for c in plan['cells'] if c['cell_id'] not in prior]
        if not selected:raise ValueError('No unstarted positions')
        if resume and (directory/'pause-after-cell.json').exists():
            archive=directory/'pause-requests';archive.mkdir(exist_ok=True)
            (directory/'pause-after-cell.json').rename(archive/('consumed-'+secrets.token_hex(4)+'.json'))
        epoch=epochs/f'epoch-{len(list(epochs.iterdir()))+1:03d}';epoch.mkdir()
        progress={'status':'running','plan_sha256':digest,'cells':[]}
        once(epoch/'execution-started.json',{'at':utc_now(),'plan_sha256':digest,'authorization':auth,
             'unstarted_cells':[c['cell_id'] for c in selected],'controller_pid':os.getpid()})
        client=LocalClient(15);awake=None
        def snapshot(active=None):
            save(directory/'current-status.json',{'at':utc_now(),'status':progress['status'],'epoch':epoch.name,
                 'finished_attempts':len(prior)+len(progress['cells']),'remaining_attempts':len(selected)-len(progress['cells']),
                 'active':active,'stop_reason':progress.get('stop_reason')})
        try:
            awake=subprocess.Popen(['/usr/bin/caffeinate','-i','-w',str(os.getpid())])
            for cell in selected:
                if (directory/'pause-after-cell.json').exists():
                    progress.update(status='paused',stop_reason=stop_reason(owner=True));break
                verify(directory,digest);authorization(directory,digest)
                snapshot({'cell_id':cell['cell_id'],'case_id':cell.get('case_id'),'system':cell['system'],'stage':'resource_gate'})
                profile=cell['condition']['candidate']
                # Gate before creating an attempt folder: an admission stop cannot consume a position.
                gate=infra.run_resource_gate({'resource_gate':plan['resource_gate'],'runtime':{'version':profile['ollama_version']},
                       'deployment':{'name':profile['model'],'digest':profile['model_digest']}},client=client,process_reader=infra.processes)
                memory=qualification.host_memory()
                if memory['pressure_level']!=1:raise ValueError('memory_pressure_before_trial:'+json.dumps(memory))
                output=directory/'cells'/cell['cell_id'];output.mkdir(parents=True,exist_ok=False)
                once(output/'resource-gate.json',gate)
                wall_start,clock_start=time.time(),time.monotonic();monitor_status=StatusMonitor()
                def monitor():
                    elapsed=max(time.monotonic()-clock_start,time.time()-wall_start)
                    if elapsed>=3600:raise TimeoutError('sleep_inclusive_whole_trial_deadline')
                    if registered_services():raise ValueError('registered_foreign_consumer_service')
                    mem=qualification.host_memory()
                    if mem['pressure_level']!=1:raise ValueError('memory_pressure_during_trial:'+json.dumps(mem))
                    value=monitor_status(client,profile['model'],plan['resource_gate']['blocking_process_rules'])
                    with (output/'resource-monitor.jsonl').open('a') as stream:
                        stream.write(json.dumps({'at':utc_now(),'elapsed_seconds':elapsed,'memory':mem,'activity':value})+'\n')
                watch=None;launch_error=None
                snapshot({'cell_id':cell['cell_id'],'case_id':cell.get('case_id'),'system':cell['system'],'stage':'bounded_worker'})
                try:
                    with infra.tree_watchdog():
                        watch=infra.workflow_watchdog.run_bounded([plan['python'],'-B','-m',MODULE,'worker','--directory',str(directory),
                             '--plan-sha256',digest,'--cell',cell['cell_id']],output/'watchdog',seconds=3600,monitor=monitor)
                except (Exception,KeyboardInterrupt) as exc:launch_error={'type':type(exc).__name__,'message':str(exc)}
                finally:
                    post={'clean':False}
                    try:
                        cleanup=LocalClient(120);before=cleanup.list_running_models()
                        for model in before.get('models',[]):
                            if model['name']==profile['model'] and model['digest']==profile['model_digest']:cleanup.unload_model(profile['model'])
                        after=cleanup.list_running_models()
                        post={'before':before,'after':after,'clean':after.get('models')==[]}
                    except Exception as exc:post['error']={'type':type(exc).__name__,'message':str(exc)}
                    once(output/'postflight.json',post)
                result=read(output/'result.json') if (output/'result.json').exists() else {'status':'interrupted','partial_usage_unknown':True}
                decision='stop_shared_failure' if launch_error else old.decide(result,watch or {},post)
                if plan['mode']=='qualification' and not result.get('qualified'):decision='stop_shared_failure'
                completion={'cell_id':cell['cell_id'],'decision':decision,'result':result,'watchdog':watch,
                            'postflight_clean':post['clean'],'launch_error':launch_error,'completed_at':utc_now()}
                if decision=='stop_shared_failure':
                    completion['stop_reason']=stop_reason(error=launch_error,watch=watch,result=result,post=post,owner=pause['requested'])
                once(output/'completion.json',completion)
                once(output/'cell-frozen.json',{'at':utc_now(),'plan_sha256':digest,
                     'artifacts_sha256':{str(p.relative_to(output)):infra.sha(p) for p in sorted(output.rglob('*')) if p.is_file()}})
                progress['cells'].append(completion);save(epoch/'progress.json',progress);snapshot()
                if decision=='stop_shared_failure':
                    progress.update(status='paused' if pause['requested'] else 'stopped',stop_reason=completion['stop_reason']);break
            else:progress['status']='complete' if plan['mode']=='qualification' else 'generation_complete_pending_semantic_review'
        except (Exception,KeyboardInterrupt) as exc:
            progress.update(status='paused' if pause['requested'] else 'stopped',
                            stop_reason=stop_reason(error={'type':type(exc).__name__,'message':str(exc),'evidence':getattr(exc,'evidence',None)},owner=pause['requested']))
        finally:
            if awake is not None:awake.terminate();awake.wait(timeout=5)
            preserve_unstarted_admissions(directory,set(prior))
            save(epoch/'progress.json',progress);snapshot()
            if progress.get('stop_reason'):once(epoch/'stop-reason.json',{'at':utc_now(),**progress['stop_reason']})
            paths=[p for folder in [epoch,*[directory/'cells'/c['cell_id'] for c in progress['cells']]] for p in folder.rglob('*') if p.is_file()]
            once(epoch/'execution-frozen.json',{'at':utc_now(),'plan_sha256':digest,
                 'artifacts_sha256':{str(p.relative_to(directory)):infra.sha(p) for p in sorted(paths)}})
        return progress



def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['prepare', 'execute', 'worker', 'status'])
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--technical-prepared', type=Path)
    parser.add_argument('--offline-report', type=Path)
    parser.add_argument('--plan-sha256')
    parser.add_argument('--cell')
    parser.add_argument('--resume-unstarted', action='store_true')
    a = parser.parse_args(argv); directory = a.directory.resolve()
    if a.command == 'prepare': result = prepare(directory, a.technical_prepared, a.offline_report)
    elif a.command == 'worker': return worker(directory, a.plan_sha256, a.cell)
    elif a.command == 'status': result = read(directory/'current-status.json')
    else: result = execute(directory, a.plan_sha256, resume=a.resume_unstarted)
    print(json.dumps(result, indent=2))
    return 1 if result.get('status') == 'stopped' else 0


if __name__ == '__main__': raise SystemExit(main())
