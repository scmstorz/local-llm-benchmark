"""Run Ripple on the 86 established positions with the shared study controller.

The technical probes and synthetic harness tests are separate from performance
evidence. Every measured run is bound to an explicit profile decision.
"""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import contextmanager
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import threading
from types import SimpleNamespace

from . import core_comparison_run as core
from . import core_profile as overlay
from . import mini_reasoning_history as history
from . import mistral_suite as controller
from . import ripple_qualification as technical
from .calibration_run import LocalClient, once
from .comprehensive_qualification_monitor import POLICY
from .comprehensive_study import evaluation_index
from .core_comparison_cells import native_test_runtime
from .core_comparison_report import verify_hashes
from .core_comparison_transport import DeadlineAwareGateway
from .core_model_profiles import binding_sha256
from .mistral_suite_runtime import practical_lifecycle
from .ripple_profile import RippleBinding, RippleGateway, RippleSession, condition, validate_deployment
from .ripple_qualification import CONTEXT, MODEL, ROOT, cli_identity, read, sha
from .runner import utc_now
from .workflow_context import ArtifactTokenizer

BASE = ROOT / 'results/agentic-studies/ripple-comparison-v0.1'
PROBES = ROOT / 'results/agentic-studies/ripple-qualification-v0.1'
MODULE = 'local_llm_benchmark.ripple_suite'
SCHEMA = 'ripple-suite-v1'
HISTORICAL = controller.HISTORICAL
RUNTIME = {'version': '0.40.22'}
ALIAS = 'ripple'
LOCK = threading.Lock()
FAMILIES = {'summarization': 6, 'general_knowledge': 20, 'source_grounded_writing': 4,
            'practical_text': 4, 'coding': 30, 'log_investigation': 12, 'multi_format_documents': 10}


class SuiteGateway(RippleGateway, DeadlineAwareGateway):
    """Preserve the deployed Ripple checks and the Mirror native request deadline."""


@contextmanager
def lifecycle(binding, gateway):
    session = RippleSession(binding, origin=gateway.origin, deadline=gateway.deadline)
    original = overlay.protocol_overlay

    def protocol(value):
        # Keep legacy UI hints local. RippleBinding omits think on the native wire.
        result = copy.deepcopy(value)
        limits = binding.condition['limits']
        opts = result['inference_defaults']
        opts.update(temperature=binding.profile['sampling']['temperature'], seed=limits['seed'],
                    keep_alive=limits['keep_alive'], num_ctx=limits['num_ctx'])
        for key in ('num_predict', 'num_predict_per_turn'):
            if key in opts:
                opts[key] = limits['num_predict']
        for key in ('request_timeout_seconds', 'timeout_seconds'):
            if key in opts:
                opts[key] = 3600
        if 'normal_capability_limits' in result:
            result['normal_capability_limits'].update(maximum_active_wall_time_seconds=3600,
                                                       provider_request_timeout_seconds=3600)
        result['condition_overlay'] = session.stamp()
        return result

    try:
        overlay.protocol_overlay = protocol
        with overlay.activate(session), history.configured():
            yield
    finally:
        overlay.protocol_overlay = original


def suite_cells(rows, cases, registry):
    reference = sorted((r for r in rows if r['model'] == 'qwen3.8:27b-mlx'), key=lambda r: r['position_id'])
    catalog = {c['case_id']: c for c in cases}
    expected = {(c['case_id'], system, s) for c in cases for system in c['systems'] for s in (42, 314159)}
    actual = {(r['case_id'], r['system'], r['seed']) for r in reference}
    if (len(reference) != 86 or len(catalog) != 25 or len(actual) != 86 or actual != expected
            or Counter(r['family'] for r in reference) != FAMILIES):
        raise ValueError('Exactly 25 cases, 43 case/system combinations and both seeds required')
    cells = []
    for row in reference:
        c = condition(registry, context=CONTEXT, output=CONTEXT-1, seed=row['seed'])
        cell = {k: row[k] for k in ('repetition','seed','block','case_id','case_path','case_sha256',
                                    'family','system','comparison_block')}
        cell.update(cell_id=f'r{len(cells)+1:03d}', model=MODEL, alias=ALIAS, registry='profiles.json',
                    profile_id=c['candidate']['profile_id'], condition=c, condition_sha256=binding_sha256(c),
                    whole_trial_seconds=3600, maximum_model_requests=1 if row['system'].startswith('direct-') else 10000,
                    legacy_num_ctx=catalog[row['case_id']].get('num_ctx', 8192))
        cells.append(cell)
    return cells


def technical_admission(directory, digest):
    directory = directory.resolve()
    if not directory.is_relative_to(PROBES):
        raise ValueError('Private Ripple qualification required')
    plan = technical.verify(directory, digest)
    freeze = read(directory/'execution-frozen.json')
    if plan['runtime'] != RUNTIME or freeze['plan_sha256'] != digest:
        raise ValueError('Ripple qualification runtime or digest drift')
    verify_hashes(directory, freeze['artifacts_sha256'])
    progress = read(directory/'progress.json')
    if progress['status'] != 'complete' or len(progress['trials']) != 5:
        raise ValueError('All five technical checks must pass')
    token = plan['tokenizer']
    if token['kind'] != 'artifact_json':
        raise ValueError('Expected the local Ripple tokenizer')
    sys.path.insert(0, token['runtime'])
    try:
        count = ArtifactTokenizer(Path(token['path']), token['sha256'])
    finally:
        sys.path.pop(0)
    rows = []
    for trial, receipt in zip(plan['trials'], progress['trials'], strict=True):
        t = directory/'trials'/trial['trial_id']
        result = read(t/'result.json')
        watch = read(t/'watchdog/watchdog.json')
        checks = result['checks']
        required = {'parity': {'one_intentionally_limited_output_token'},
                    'mini_json': {'exact_read_then_finish','one_real_file_read','workspace_unchanged',
                                  'no_writes_or_tests','exact_reasoning_replay_when_model_emits_reasoning'}
                    }.get(trial['kind'], {*controller.CLI_CHECKS, 'exact_final_nonce'})
        if (result['model'] != MODEL or result['trial_id'] != trial['trial_id'] or result['kind'] != trial['kind']
                or not result['qualified'] or not required.issubset(checks) or not all(checks.values())
                or any(result[k] != receipt[k] for k in result) or not receipt['watchdog_passed']
                or not receipt['backend_empty'] or not read(t/'postflight.json')['clean']
                or watch['monitor_error'] or watch['timed_out'] or not watch['cleanup_finished']):
            raise ValueError('Ripple trial, tool or cleanup check failed')
        journal = read(t/'wire/journal.json')
        if not 1 <= len(journal) == result['model_requests'] <= trial['maximum_model_requests']:
            raise ValueError('Unexpected number of Ripple requests')
        for n, item in enumerate(journal, 1):
            wire = read(t/f'wire/request-{n:04d}.upstream.json')
            resident, = read(t/f'resident-before-{n:04d}.json')['models']
            rendered = read(t/f'render-{n:04d}.response.json')['_debug_info']['rendered_template']
            usage = item['usage']
            admission = item['context_admission']
            c = trial['condition']
            if (item['status'] != 'complete' or resident['name'] != MODEL or resident['digest'] != c['candidate']['model_digest']
                    or resident['context_length'] != CONTEXT or wire['model'] != MODEL or 'think' in wire
                    or wire['options']['num_ctx'] != CONTEXT or wire['options']['seed'] != c['limits']['seed']
                    or any(wire['options'][k] != v for k,v in c['candidate']['sampling'].items())
                    or admission['rendered_prompt'] != rendered
                    or hashlib.sha256(rendered.encode()).hexdigest() != admission['rendered_prompt_sha256']
                    or count(rendered) != usage['prompt_tokens'] or admission['input_tokens'] != usage['prompt_tokens']
                    or wire['options']['num_predict'] != min(c['limits']['num_predict'], CONTEXT-usage['prompt_tokens'])
                    or wire['truncate'] is not False or wire['shift'] is not False):
                raise ValueError('Ripple residency, native controls or token parity drift')
        rows.append(dict(kind=trial['kind'], trial_id=trial['trial_id'], checks=checks, requests=len(journal),
                         elapsed_seconds=watch['elapsed_seconds'], token_parity=True))
    return dict(directory=str(directory), plan_sha256=digest, execution_sha256=sha(directory/'execution-frozen.json'),
                strict_passes=5, trials=rows, contract_exceptions=[]), plan


def offline_admission(report, cases, registry):
    data = read(report)
    expected = {(c['case_id'], system) for c in cases for system in c['systems']}
    practical = {c['case_id'] for c in cases if c['family'] == 'practical_text'}
    rows = data.get('observations', [])
    if (data.get('real_model_generations') != 0 or data.get('installed_cli_execution') is not True
            or data.get('real_ollama_generation_guard') != 'forbidden' or data.get('profile_sha256') != sha(registry)
            or len(rows) != 15 or len(practical) != 2 or {r['system'] for r in rows} != core.SYSTEMS | {'direct-practical'}
            or {r['case_id'] for r in rows if r['system'] == 'direct-practical'} != practical
            or any(r['alias'] != ALIAS or (r['case_id'],r['system']) not in expected or r['fixture_requests'] < 1 for r in rows)):
        raise ValueError('All Ripple lifecycles must pass the offline check with the same profile')
    return data


def prepare(directory, probes, technical_digest, offline_report):
    directory, probes, offline_report = (p.resolve() for p in (directory, probes, offline_report))
    if directory.exists() or not directory.is_relative_to(BASE):
        raise ValueError('Fresh private Ripple study required')
    admission, qualified = technical_admission(probes, technical_digest)
    client = LocalClient(15)
    metadata = {'runtime': client.version(), 'models': client.list_models(), 'running': client.list_running_models(),
                'show': client.show_model(MODEL)}
    if metadata['runtime'] != RUNTIME:
        raise ValueError('Ripple requires the qualified Ollama runtime')
    registry = probes/'profiles.json'
    validate_deployment(condition(registry), registry=registry, runtime=metadata['runtime'],
                        tag=next(m for m in metadata['models']['models'] if m['name'] == MODEL), show=metadata['show'])
    identities = {h: cli_identity(h) for h in ('pi','mirror','vibe')}
    if qualified['identities'] != identities:
        raise ValueError('CLI drift since Ripple qualification')
    catalog = read(HISTORICAL/'program-v1/catalog.json')['cases']
    offline = offline_admission(offline_report, catalog, registry)
    coverage = HISTORICAL/'study-v0.1/coverage-and-reuse.json'
    program = read(HISTORICAL/'program-v1/preparation-frozen.json')
    verify_hashes(HISTORICAL/'program-v1', program['artifacts_sha256'])
    verify_hashes(ROOT, program['inputs_sha256'])
    cells = suite_cells(read(coverage)['positions'], catalog, registry)
    entries, evaluation_sources = evaluation_index(ROOT, catalog)
    evaluation = {'schema_version': 'ripple-common-evaluation-v1', 'cases': entries,
                  'source_sha256': evaluation_sources, 'historical_scores_imported': False,
                  'known_development_material': True, 'method': 'docs/comprehensive-evaluation-v0.1.md',
                  'maximum_new_scalar_text_reviews':34, 'maximum_new_source_audits':22,
                  'maximum_new_coding_positions':30, 'maximum_pairs_against_existing_nine':306,
                  'missing_answer_policy':'Leave missing. No substitute seed or invented content score.',
                  'semantic_review':'Mask new texts and source reports. Freeze scalar judgments before pairing. No overall score.',
                  'scope_override':'Ripple only, 0.40.22, native Mini reasoning history. Historical cohorts differ.'}
    directory.mkdir(parents=True)
    once(directory/'profiles.json', read(registry))
    once(directory/'metadata-before.json', metadata)
    once(directory/'technical-admission.json', admission)
    once(directory/'evaluation.json', evaluation)
    sources = {ROOT/Path(path) for path in [*program['inputs_sha256'], *evaluation_sources, *qualified['source_sha256']]}
    sources.update((ROOT/'local_llm_benchmark').glob('*.py'))
    sources.update((ROOT/'tests').glob('test_ripple*.py'))
    sources.update([probes/'plan.json', probes/'execution-frozen.json', offline_report, coverage,
                    HISTORICAL/'program-v1/catalog.json', HISTORICAL/'program-v1/preparation-frozen.json',
                    ROOT/'docs/comprehensive-evaluation-v0.1.md', ROOT/'docs/ripple-suite-v0.1.md',
                    ROOT/'reports/comprehensive-comparison-with-mistral-v0.1.json'])
    sources.update(directory.glob('*.json'))
    plan = {'schema_version':SCHEMA,'executor_module':MODULE,'prepared_at':utc_now(),
            'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
            'execution_authorized':False, 'mode':'suite','cells':cells,'planned_positions':len(cells),
            'models':{ALIAS:MODEL},'profiles':{ALIAS:'profiles.json'},'profiles_sha256':{ALIAS:sha(registry)},
            'runtime':metadata['runtime'],'context_tokens_per_request':CONTEXT,'trial_seconds':3600,
            'aggregate_token_cap':None,'normal_request_cap':None,'automatic_retries':False,
            'emergency_controller_steps':20000,'maximum_active_safety_seconds':len(cells)*3600,
            'maximum_generation_requests':sum(c['maximum_model_requests'] for c in cells),
            'mini_history_policy':history.stamp(),'metadata_monitor_policy':POLICY,
            'python':sys.executable,'python_version':sys.version,'identities':identities,
            'tokenizers':{ALIAS:qualified['tokenizer']},'resource_gate':qualified['resource_gate'],
            'candidate_test_runtimes':read(HISTORICAL/'study-v0.1/plan.json')['candidate_test_runtimes'],
            'evaluation_sha256':sha(directory/'evaluation.json'),
            'offline_qualification':{'report':str(offline_report),'report_sha256':sha(offline_report),
                                     'installed_lifecycles':len(offline['observations']),'real_model_generations':0},
            'technical_admission_sha256':sha(directory/'technical-admission.json'),
            'source_sha256':{str(p.resolve()):sha(p) for p in sorted(sources)}}
    once(directory/'plan.json', plan)
    digest = sha(directory/'plan.json')
    p = cells[0]['condition']['candidate']
    review = f"""# Ripple als zehntes Profil

Der Plan umfasst 86 neue Versuche für {MODEL} mit Ollama {RUNTIME['version']}.
Die fünf technischen Proben waren erfolgreich. Alle 15 Ablauftests mit simulierten Antworten sind bestanden.

| Aufgabenfamilie | Versuche |
|---|---:|
| Wissen | 20 |
| Zusammenfassungen | 6 |
| Quellengebundene Beiträge | 4 |
| Praktische Texte | 4 |
| Coding direkt und mit Mini, Pi, Mirror, Vibe | 30 |
| Loganalyse | 12 |
| Dokumententscheidungen | 10 |

Für die 25 bisherigen Aufgaben gibt es 43 Kombinationen mit den jeweils passenden Abläufen.
Die Seeds sind 42 und 314159. Bei der Auswertung bleiben die neun früheren Profile unverändert.
Kontext, Ollama-Version und Mini-Historie unterscheiden sich zwischen den Messrunden.

Temperatur {str(p['sampling']['temperature']).replace('.',',')}, top_p {str(p['sampling']['top_p']).replace('.',',')},
top_k {p['sampling']['top_k']}, min_p 0, Wiederholungsstrafe 1 und Präsenzstrafe 0.
Ripple steuert sein Reasoning selbst. Übermittelte Denktexte bleiben im Mini-Verlauf erhalten.
131.072 Kontexttokens je Anfrage, Ausgabe bis zum verbleibenden Kontext, kein Token-Gesamtlimit.
60 Minuten Sicherheitsgrenze je vollständigem Versuch, bei Mirror zusätzlich 600 Sekunden je Anfrage.
86 Stunden sind die Summe der Sicherheitsgrenzen und keine Laufzeitprognose.

Jeder Versuch beginnt mit 30 Sekunden Exklusivitätsprüfung. Bei erhöhtem Speicherdruck
stoppt die Studie. Nur Ripple wird nach jedem Versuch entladen. Pausen werden protokolliert.
Nur noch ungestartete Positionen dürfen später beginnen. Fehlende Endantworten bleiben offen.
Für die Auswertung sind bis zu 34 Texturteile, 22 Quellenprüfungen und 306 Paarurteile vorgesehen.
Die beiden praktischen Schreibaufgaben bleiben Kalibrierungsfälle.

Die technische Vorbereitung allein gibt den Vergleich nicht frei.
Die Entscheidung zum Leistungsprofil wird separat an diesen Plan gebunden.

Modell-SHA256 `{p['model_digest']}`

Plan-SHA256 `{digest}`
"""
    with (directory/'PLAN.md').open('x') as out:
        out.write(review)
    once(directory/'authorization.request.json', {
        'schema_version':'ripple-suite-owner-authorization-v1','execution_authorized':False,
        'study_plan_sha256':digest,'profiles_sha256':plan['profiles_sha256'],'evaluation_sha256':plan['evaluation_sha256'],
        'technical_admission_sha256':plan['technical_admission_sha256'],'review_sha256':sha(directory/'PLAN.md'),
        'performance_profiles_accepted':False, 'benchmark_task_contracts_unchanged':True,'owner_instruction':None})
    once(directory/'preparation-frozen.json', {'at':utc_now(),'plan_sha256':digest,
         'artifacts_sha256':{str(p.relative_to(directory)):sha(p) for p in sorted(directory.rglob('*')) if p.is_file()}})
    verify(directory,digest)
    return {'directory':str(directory),'plan_sha256':digest,'positions':len(cells),'execution_authorized':False}


def verify(directory, digest):
    if sha(directory/'plan.json') != digest:
        raise ValueError('Ripple plan changed')
    p = read(directory/'plan.json')
    if (p['schema_version'] != SCHEMA or p['executor_module'] != MODULE or p['mode'] != 'suite'
            or p['planned_positions'] != 86 or p['python_version'] != sys.version or p['runtime'] != RUNTIME
            or p['context_tokens_per_request'] != CONTEXT or p['trial_seconds'] != 3600
            or p['aggregate_token_cap'] is not None or p['automatic_retries'] is not False
            or p['mini_history_policy'] != history.stamp() or p['metadata_monitor_policy'] != POLICY):
        raise ValueError('Ripple policy changed')
    verify_hashes(Path('/'), p['source_sha256'])
    frozen = read(directory/'preparation-frozen.json')
    if frozen['plan_sha256'] != digest:
        raise ValueError('Ripple preparation changed')
    verify_hashes(directory, frozen['artifacts_sha256'])
    registry = directory/'profiles.json'
    if (sha(registry) != p['profiles_sha256'][ALIAS] or sha(directory/'evaluation.json') != p['evaluation_sha256']
            or sha(directory/'technical-admission.json') != p['technical_admission_sha256']):
        raise ValueError('Ripple evidence or profile changed')
    cases = read(HISTORICAL/'program-v1/catalog.json')['cases']
    expected = suite_cells(read(HISTORICAL/'study-v0.1/coverage-and-reuse.json')['positions'], cases, registry)
    if p['cells'] != expected:
        raise ValueError('Ripple position or order changed')
    for name,value in p['candidate_test_runtimes'].items():
        if str(native_test_runtime(name)) != value:
            raise ValueError('Candidate test runtime changed')
    return p


def authorization(directory, digest):
    if sha(directory/'plan.json') != digest:
        raise ValueError('Authorization plan mismatch')
    p = read(directory/'plan.json')
    a = read(directory/'authorization.json')
    if (a.get('schema_version') != 'ripple-suite-owner-authorization-v1'
            or a.get('execution_authorized') is not True or a.get('study_plan_sha256') != digest
            or any(a.get(k) != p[k] for k in ('profiles_sha256','evaluation_sha256','technical_admission_sha256'))
            or a.get('review_sha256') != sha(directory/'PLAN.md') or a.get('performance_profiles_accepted') is not True
            or a.get('benchmark_task_contracts_unchanged') is not True or not a.get('owner_instruction')):
        raise ValueError('Ripple performance profile decision required for this plan')
    return a


@contextmanager
def configured():
    """Adapt the existing isolated-process worker and epoch controller.

    The controller owns admission, process limits, pause handling, evidence
    and cleanup. Select only Ripple input bindings and its native backend.
    """
    if not LOCK.acquire(blocking=False):
        raise RuntimeError('One Ripple controller per process')
    bindings = dict(MODULE=MODULE, verify=verify, authorization=authorization, MistralBinding=RippleBinding,
                    qualification=SimpleNamespace(host_memory=technical.host_memory, MistralBackend=core.StudyBackend),
                    runtime=SimpleNamespace(SuiteGateway=SuiteGateway, lifecycle=lifecycle,
                                            practical_lifecycle=practical_lifecycle))
    original = {key:getattr(controller,key) for key in bindings}
    try:
        for key, value in bindings.items():
            setattr(controller, key, value)
        yield
    finally:
        for key, value in original.items():
            setattr(controller, key, value)
        LOCK.release()


def worker(directory, digest, cell_id):
    with configured():
        return controller.worker(directory, digest, cell_id)


def execute(directory, digest, *, resume=False):
    with configured():
        return controller.execute(directory,digest,resume=resume)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('command', choices=['prepare','execute','worker','status','verify'])
    cli.add_argument('--directory', type=Path, required=True)
    cli.add_argument('--probes', type=Path)
    cli.add_argument('--technical-sha256')
    cli.add_argument('--offline-report', type=Path)
    cli.add_argument('--plan-sha256')
    cli.add_argument('--cell')
    cli.add_argument('--resume-unstarted', action='store_true')
    a = cli.parse_args(argv)
    d = a.directory.resolve()
    if not d.is_relative_to(BASE):
        cli.error('Private Ripple directory required')
    if a.command == 'prepare':
        if not (a.probes and a.technical_sha256 and a.offline_report):
            cli.error('Missing technical plan or offline qualification')
        result = prepare(d, a.probes, a.technical_sha256, a.offline_report)
    elif a.command == 'status':
        result = read(d/'current-status.json')
    elif a.command == 'verify':
        result = {'planned_positions':verify(d,a.plan_sha256)['planned_positions']}
    elif a.command == 'worker':
        return worker(d, a.plan_sha256, a.cell)
    else:
        status = execute(d,a.plan_sha256,resume=a.resume_unstarted)
        result = {k:v for k,v in status.items() if k != 'cells'}
    print(json.dumps(result, indent=2))
    return int(result.get('status') == 'stopped')


if __name__ == '__main__':
    raise SystemExit(main())
