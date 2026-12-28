"""Separate transport admission for the recorded Cascade 3 Vibe format failure.

The technical probes and synthetic harness tests are separate from performance
evidence. Every measured run is bound to an explicit profile decision.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
import sys
import threading
from types import SimpleNamespace

from . import mini_reasoning_history as history
from . import mistral_suite as controller
from . import cascade_qualification as technical
from .calibration_run import LocalClient, once
from .comprehensive_qualification_monitor import POLICY
from .comprehensive_study import evaluation_index
from .core_comparison_cells import native_test_runtime
from .core_comparison_report import verify_hashes
from .core_comparison_transport import DeadlineAwareGateway
from .comprehensive_runtime import practical_lifecycle
from .cascade_qualification import ProfileBinding
from .cascade_qualification import REFERENCE, condition, validate_deployment
from .cascade_qualification import CONTEXT, MODEL, ROOT, cli_identity, read, sha
from .qwen4_suite import REFERENCE_REPORT, lifecycle
from .runner import utc_now
from .comprehensive_runtime import SixProfileBackend

from .cascade_suite import (
    BASE, HISTORICAL, RUNTIME, ALIAS, SECOND_MODEL, SECOND_REPORT,
    check_archives, suite_cells, offline_admission, program_inputs,
    core as core, PROFILE as PROFILE,
)
from .cascade_probe_review import PROBE_DIGEST, audit_probes

MODULE = "local_llm_benchmark.cascade_reviewed_suite"
SCHEMA = "cascade-3-suite-reviewed-v1"
LOCK = threading.Lock()
DECISION = BASE / "vibe-decision.json"


def technical_admission(directory, digest):
    result, plan = audit_probes(directory, digest)
    decision = read(DECISION)
    if (decision.get("decision") != "Alle 86 starten und den Vibe-Fehler separat ausweisen"
            or decision.get("probe_sha256") != PROBE_DIGEST
            or decision.get("execution_sha256") != result["execution_sha256"]
            or decision.get("scope") != "vibe.exact_final_nonce"
            or decision.get("positions") != 86 or decision.get("response_repair") is not False
            or result["strict_passes"] != 4 or result["transport_passes"] != 5
            or result["contract_exceptions"] != ["vibe.exact_final_nonce"]):
        raise ValueError("Explicit decision for the observed Vibe format failure required")
    return dict(result,decision_sha256=sha(DECISION)),plan


def prepare(directory, probes, technical_digest, offline_report):
    directory, probes, offline_report = (p.resolve() for p in (directory, probes, offline_report))
    if directory.exists() or not directory.is_relative_to(BASE):
        raise ValueError('Fresh private Cascade 3 study required')
    admission, qualified = technical_admission(probes, technical_digest)
    client = LocalClient(15)
    metadata = {'runtime': client.version(), 'models': client.list_models(), 'running': client.list_running_models(),
                'show': client.show_model(MODEL)}
    if metadata['runtime'] != RUNTIME:
        raise ValueError('Cascade 3 requires the qualified Ollama runtime')
    registry = probes/'profiles.json'
    validate_deployment(condition(registry), registry=registry, runtime=metadata['runtime'],
                        tag=next(m for m in metadata['models']['models'] if m['name'] == MODEL), show=metadata['show'])
    identities = {h: cli_identity(h) for h in ('pi','mirror','vibe')}
    if qualified['identities'] != identities:
        raise ValueError('CLI drift since Cascade 3 qualification')
    catalog = read(HISTORICAL/'program-v1/catalog.json')['cases']
    offline = offline_admission(offline_report, catalog, registry)
    coverage = HISTORICAL/'study-v0.1/coverage-and-reuse.json'
    program = read(HISTORICAL/'program-v1/preparation-frozen.json')
    verify_hashes(HISTORICAL/'program-v1', program['artifacts_sha256'])
    inputs = program_inputs(program['inputs_sha256'])
    cells = suite_cells(read(coverage)['positions'], catalog, registry)
    check_archives(cells)
    entries, evaluation_sources = evaluation_index(ROOT, catalog)
    evaluation = {'schema_version': 'cascade-3-common-evaluation-v1', 'cases': entries,
                  'source_sha256': evaluation_sources, 'historical_scores_imported': False,
                  'known_development_material': True, 'method': 'docs/comprehensive-evaluation-v0.1.md',
                  'maximum_new_scalar_text_reviews':34, 'maximum_new_source_audits':22,
                  'maximum_new_coding_positions':30, 'maximum_pairs_against_qwen38':34, 'maximum_pairs_against_second_reference':34, 'reference_model':REFERENCE,
                  'missing_answer_policy':'Leave missing. No substitute seed or invented content score.',
                  'semantic_review':'Mask new texts and source reports. Freeze scalar judgments before pairing. No overall score.',
                  'scope_override':'Cascade 3 only, 0.40.25, native Mini reasoning history. Archived Qwen 3.8 on 0.40.17 and Qwen 4 on 0.40.22.'}
    directory.mkdir(parents=True)
    once(directory/'profiles.json', read(registry))
    once(directory/'metadata-before.json', metadata)
    once(directory/'technical-admission.json', admission)
    once(directory/'evaluation.json', evaluation)
    sources = {ROOT/Path(path) for path in [*inputs, *evaluation_sources, *qualified['source_sha256']]}
    sources.update((ROOT/'local_llm_benchmark').glob('*.py'))
    sources.update((ROOT/'tests').glob('test_cascade*.py'))
    sources.update(Path(p) for p in admission['runner_binaries'])
    sources.update([DECISION, ROOT/"docs/cascade-3-vibe-probe-v0.1.md", probes/'plan.json', probes/'execution-frozen.json', offline_report, coverage,
                    HISTORICAL/'program-v1/catalog.json', HISTORICAL/'program-v1/preparation-frozen.json',
                    ROOT/'docs/comprehensive-evaluation-v0.1.md', ROOT/'docs/cascade-3-suite-v0.1.md',
                    REFERENCE_REPORT, SECOND_REPORT])
    sources.update(directory.glob('*.json'))
    plan = {'schema_version':SCHEMA,'executor_module':MODULE,'prepared_at':utc_now(),
            'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
            'execution_authorized':False, 'mode':'suite','cells':cells,'planned_positions':len(cells),
            'reference_model':REFERENCE, 'reference_report_sha256':sha(REFERENCE_REPORT),
            'second_reference_model':SECOND_MODEL, 'second_reference_report_sha256':sha(SECOND_REPORT),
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
            'vibe_decision_sha256':sha(DECISION),'strict_probe_successes':4,'admitted_interfaces':5,
            'source_sha256':{str(p.resolve()):sha(p) for p in sorted(sources)}}
    once(directory/'plan.json', plan)
    digest = sha(directory/'plan.json')
    p = cells[0]['condition']['candidate']
    review = f"""# Cascade 3 mit Thinking im Vergleich mit Qwen 3.8 und Qwen 4

Der Plan umfasst 86 neue Versuche für {MODEL} mit Ollama {RUNTIME['version']}.
Alle 15 Ablauftests mit simulierten Antworten sind bestanden. Vier von fünf echten Proben bestanden die strenge Abnahme.

## Vibe vor Beginn der Messung

Vibe hat den Prüfwert über read_file zweimal abgerufen. Cascade übernahm die
Zeilennummer 1→ und umschloss den Wert mit einem Markdown-Codeblock.
Der exakte Formattest bleibt fehlgeschlagen. Der Nutzer hat ausdrücklich
alle 86 Versuche einschließlich sechs mit Vibe gewählt. Die Zulassung
betrifft allein diesen dokumentierten Fehler der Vorprobe. Die Aufgaben
und Kriterien sind identisch mit der übrigen Suite. Es werden keine
Antworten korrigiert und keine misslungenen Versuche wiederholt.

## Abdeckung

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
Alle 86 Aufgaben-, Ablauf- und Seed-Zuordnungen wurden gegen die ausgewerteten Qwen-3.8-Positionen geprüft.
Die Seeds sind 42 und 314159. Die früheren Ergebnisse bleiben unverändert.
Qwen 3.8 lief mit Ollama 0.40.17 und dem damaligen Mini-Verlauf. Qwen 4 lief mit 0.40.22. Die Bedingungen sind im Methodenblatt dokumentiert.
Cascade 3 nutzt die ursprünglichen Mini-Systemprompts ohne Zusatz.
Temperatur 1,0 und top_p 0,95 laut installiertem Modellpaket.
Weitere Sampling-Parameter werden nicht überschrieben.
Thinking ist eingeschaltet. Übermittelte Denktexte bleiben im Mini-Verlauf erhalten.
131.072 Kontexttokens je Anfrage, Ausgabe bis zum verbleibenden Kontext, kein Token-Gesamtlimit.
60 Minuten Sicherheitsgrenze je vollständigem Versuch, bei Mirror zusätzlich 600 Sekunden je Anfrage.
86 Stunden sind die Summe der Sicherheitsgrenzen und keine Laufzeitprognose.

Jeder Versuch beginnt mit 30 Sekunden Exklusivitätsprüfung. Bei erhöhtem Speicherdruck
stoppt die Studie. Nur Cascade 3 wird nach jedem Versuch entladen. Pausen werden protokolliert.
Nur noch ungestartete Positionen dürfen später beginnen. Fehlende Endantworten bleiben offen.
Für die Auswertung sind bis zu 34 Texturteile, 22 Quellenprüfungen und je 34 Paarurteile gegen Qwen 3.8 und Qwen 4 vorgesehen.
Die beiden praktischen Schreibaufgaben bleiben Kalibrierungsfälle.

Die technische Vorbereitung allein gibt den Vergleich nicht frei.
Die Entscheidung zum Leistungsprofil wird separat an diesen Plan gebunden.

Modell-SHA256 `{p['model_digest']}`

Plan-SHA256 `{digest}`
"""
    with (directory/'PLAN.md').open('x') as out:
        out.write(review)
    once(directory/'authorization.request.json', {
        'model':MODEL, 'think':True, 'reference_model':REFERENCE,
        'vibe_decision_sha256':sha(DECISION), 'strict_probe_successes':4,
        'schema_version':'cascade-3-reviewed-suite-owner-authorization-v1','execution_authorized':False,
        'study_plan_sha256':digest,'profiles_sha256':plan['profiles_sha256'],'evaluation_sha256':plan['evaluation_sha256'],
        'technical_admission_sha256':plan['technical_admission_sha256'],'review_sha256':sha(directory/'PLAN.md'),
        'performance_profiles_accepted':False, 'benchmark_task_contracts_unchanged':True,'owner_instruction':None})
    once(directory/'preparation-frozen.json', {'at':utc_now(),'plan_sha256':digest,
         'artifacts_sha256':{str(p.relative_to(directory)):sha(p) for p in sorted(directory.rglob('*')) if p.is_file()}})
    verify(directory,digest)
    return {'directory':str(directory),'plan_sha256':digest,'positions':len(cells),'execution_authorized':False}


def verify(directory, digest):
    if sha(directory/'plan.json') != digest:
        raise ValueError('Cascade 3 plan changed')
    p = read(directory/'plan.json')
    if (p['vibe_decision_sha256'] != sha(DECISION) or p['strict_probe_successes'] != 4
            or p['admitted_interfaces'] != 5 or p['second_reference_model'] != SECOND_MODEL or p['second_reference_report_sha256'] != sha(SECOND_REPORT)
            or p['reference_model'] != REFERENCE or p['reference_report_sha256'] != sha(REFERENCE_REPORT)
            or p['schema_version'] != SCHEMA or p['executor_module'] != MODULE or p['mode'] != 'suite'
            or p['planned_positions'] != 86 or p['python_version'] != sys.version or p['runtime'] != RUNTIME
            or p['context_tokens_per_request'] != CONTEXT or p['trial_seconds'] != 3600
            or p['normal_request_cap'] is not None or p['aggregate_token_cap'] is not None or p['automatic_retries'] is not False
            or p['mini_history_policy'] != history.stamp() or p['metadata_monitor_policy'] != POLICY):
        raise ValueError('Cascade 3 policy changed')
    verify_hashes(Path('/'), p['source_sha256'])
    technical.verify_tokenizer(p['tokenizers'][ALIAS])
    frozen = read(directory/'preparation-frozen.json')
    if frozen['plan_sha256'] != digest:
        raise ValueError('Cascade 3 preparation changed')
    verify_hashes(directory, frozen['artifacts_sha256'])
    registry = directory/'profiles.json'
    if (sha(registry) != p['profiles_sha256'][ALIAS] or sha(directory/'evaluation.json') != p['evaluation_sha256']
            or sha(directory/'technical-admission.json') != p['technical_admission_sha256']):
        raise ValueError('Cascade 3 evidence or profile changed')
    cases = read(HISTORICAL/'program-v1/catalog.json')['cases']
    expected = suite_cells(read(HISTORICAL/'study-v0.1/coverage-and-reuse.json')['positions'], cases, registry)
    check_archives(expected)
    if p['cells'] != expected:
        raise ValueError('Cascade 3 position or order changed')
    for name,value in p['candidate_test_runtimes'].items():
        if str(native_test_runtime(name)) != value:
            raise ValueError('Candidate test runtime changed')
    return p


def authorization(directory, digest):
    if sha(directory/'plan.json') != digest:
        raise ValueError('Authorization plan mismatch')
    p = read(directory/'plan.json')
    a = read(directory/'authorization.json')
    if (a.get('vibe_decision_sha256') != sha(DECISION) or a.get('strict_probe_successes') != 4
            or a.get('vibe_decision') != read(DECISION)['decision']
            or a.get('model') != MODEL or a.get('think') is not True or a.get('reference_model') != REFERENCE
            or a.get('schema_version') != 'cascade-3-reviewed-suite-owner-authorization-v1'
            or a.get('execution_authorized') is not True or a.get('study_plan_sha256') != digest
            or any(a.get(k) != p[k] for k in ('profiles_sha256','evaluation_sha256','technical_admission_sha256'))
            or a.get('review_sha256') != sha(directory/'PLAN.md') or a.get('performance_profiles_accepted') is not True
            or a.get('benchmark_task_contracts_unchanged') is not True or not a.get('owner_instruction')):
        raise ValueError('Cascade 3 performance profile decision required for this plan')
    return a


@contextmanager
def configured():
    """Adapt the existing isolated-process worker and epoch controller.

    The controller owns admission, process limits, pause handling, evidence
    and cleanup. Use the core native binding for Cascade 3.
    """
    if not LOCK.acquire(blocking=False):
        raise RuntimeError('One Cascade 3 controller per process')
    bindings = dict(MODULE=MODULE, verify=verify, authorization=authorization, MistralBinding=ProfileBinding,
                    qualification=SimpleNamespace(host_memory=technical.host_memory, MistralBackend=SixProfileBackend),
                    runtime=SimpleNamespace(SuiteGateway=DeadlineAwareGateway, lifecycle=lifecycle,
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
        cli.error('Private Cascade 3 directory required')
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
