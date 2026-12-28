"""Audit the immutable 25 December probes independently of any admission decision."""
import hashlib
from pathlib import Path
from . import cascade_qualification as technical
from . import mistral_suite as controller
from .core_comparison_report import verify_hashes
from .cascade_qualification import CONTEXT, MODEL, PROBES, PROFILE, read, sha

RUNTIME = {"version":technical.VERSION}
PROBE_DIGEST = "c054a3b320b127f06755f8e75a6275d0ec6a5a2f40749abd975fbfdea689bc26"


def audit_probes(directory, digest):
    directory = directory.resolve()
    if not directory.is_relative_to(PROBES):
        raise ValueError('Private Cascade 3 qualification required')
    plan = technical.verify(directory, digest)
    freeze = read(directory/'execution-frozen.json')
    if plan['runtime'] != RUNTIME or freeze['plan_sha256'] != digest:
        raise ValueError('Cascade 3 qualification runtime or digest drift')
    verify_hashes(directory, freeze['artifacts_sha256'])
    progress = read(directory/'progress.json')
    if (progress['status'] != 'stopped' or len(progress['trials']) != 5
            or progress['active_trial']['kind'] != 'vibe' or progress['benchmark_task_generations'] != 0
            or progress['plan_sha256'] != digest or digest != PROBE_DIGEST):
        raise ValueError('Expected the five frozen Cascade 3 probes')
    token = plan['tokenizer']
    if token != technical.tokenizer_files()[1]:
        raise ValueError("Unexpected GGUF tokenizer binding")
    binaries = {}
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
        vibe = trial['kind'] == "vibe"
        failures = {name for name, flag in checks.items() if flag is not True}
        if vibe:
            nonce = trial["nonce"]
            actual_file = (t / "cli/workspace/probe.txt").read_text()
            messages = read(t / "wire/request-0003.upstream.json")["messages"]
            tools = [m for m in messages if m["role"] == "tool"]
            if (actual_file != nonce+"\n" or len(tools) != 2 or
                    any(m["tool_name"] != "read_file" or "1→" + nonce not in m["content"] for m in tools)
                    or result.get("final_answer") != "```\n1→"+nonce+"\n```"
                    or checks.get('exact_final_nonce') is not False):
                raise ValueError("Not the observed Vibe line prefix and Markdown failure")
        if (result.get('reasoning_control') != PROFILE['reasoning_control'] or result['model'] != MODEL or result['trial_id'] != trial['trial_id'] or result['kind'] != trial['kind']
                or result['qualified'] is not (not vibe) or not required.issubset(checks)
                or failures != ({'exact_final_nonce'} if vibe else set())
                or result['status'] != ('technical_failure' if vibe else 'complete')
                or any(result[k] != receipt[k] for k in result) or not receipt['watchdog_passed']
                or not receipt['backend_empty'] or not read(t/'postflight.json')['clean']
                or watch['monitor_error'] or watch['timed_out'] or not watch['cleanup_finished']):
            raise ValueError('Cascade 3 trial, tool or cleanup check failed')
        runner = read(t/'tokenizer-runner.json')
        binary = Path(runner["executable"]).resolve()
        if binary not in binaries:
            binaries[binary] = sha(binary)
        if (binaries[binary] != runner["executable_sha256"] or runner["model_blob"] != token["model_blob"]
                or runner["gguf_metadata_prefix"] != token["metadata_prefix"]):
            raise ValueError("Unexpected Ollama tokenizer process or executable")
        journal = read(t/'wire/journal.json')
        if not 1 <= len(journal) == result['model_requests'] <= trial['maximum_model_requests']:
            raise ValueError('Unexpected number of Cascade 3 requests')
        for n, item in enumerate(journal, 1):
            wire = read(t/f'wire/request-{n:04d}.upstream.json')
            resident, = read(t/f'resident-before-{n:04d}.json')['models']
            rendered = read(t/f'render-{n:04d}.response.json')['_debug_info']['rendered_template']
            usage = item['usage']
            admission = item['context_admission']
            c = trial['condition']
            counted = read(t/f'token-count-{n:04d}.json')
            if (counted['runner'] != {k:runner[k] for k in counted['runner']}
                    or not {'pid','start','executable','model_blob','port','parent'} <= counted['runner'].keys()
                    or counted['add_special'] is not True
                    or counted['prompt_sha256'] != admission['rendered_prompt_sha256']
                    or counted['token_count'] != len(counted['tokens'])):
                raise ValueError('Missing GGUF token evidence')
            if (item['status'] != 'complete' or resident['name'] != MODEL or resident['digest'] != c['candidate']['model_digest']
                    or resident['context_length'] != CONTEXT or wire['model'] != MODEL or wire.get('think') is not True
                    or read(t/'wire/binding.json') != c or wire['options']['num_ctx'] != CONTEXT or wire['options']['seed'] != c['limits']['seed']
                    or any(wire['options'][k] != v for k,v in c['candidate']['sampling'].items())
                    or admission['rendered_prompt'] != rendered
                    or hashlib.sha256(rendered.encode()).hexdigest() != admission['rendered_prompt_sha256']
                    or counted['token_count'] != usage['prompt_tokens'] or admission['input_tokens'] != usage['prompt_tokens']
                    or wire['options']['num_predict'] != min(c['limits']['num_predict'], CONTEXT-usage['prompt_tokens'])
                    or wire['truncate'] is not False or wire['shift'] is not False):
                raise ValueError('Cascade 3 residency, native controls or token parity drift')
        rows.append(dict(kind=trial['kind'], trial_id=trial['trial_id'], checks=checks, requests=len(journal),
                         elapsed_seconds=watch['elapsed_seconds'], token_parity=True, strict_pass=result["qualified"],
                         failed_checks=sorted(failures), transport_pass=True))
    return dict(directory=str(directory), plan_sha256=digest, execution_sha256=sha(directory/'execution-frozen.json'),
                strict_passes=sum(r["strict_pass"] for r in rows), trials=rows,
                transport_passes=len(rows), contract_exceptions=["vibe.exact_final_nonce"], runner_binaries={str(k):v for k,v in binaries.items()}), plan
