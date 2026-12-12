"""Mistral composition of existing task kernels; no historical source edits.

Legacy protocol thinking fields are client hints only. The real, unchanged
Mistral binding owns the native request and omits the unsupported think switch.
"""
from __future__ import annotations

from contextlib import contextmanager
import copy
import importlib
import json
from pathlib import Path
import sys

from . import core_profile as overlay
from . import core_profile_adapters as adapters
from . import mini_reasoning_history as history
from . import runner
from .calibration_run import once
from .core_comparison_transport import DeadlineAwareGateway
from .mistral_profile import MistralGateway, MistralSession
from .practical_calibration import materials


class SuiteGateway(MistralGateway, DeadlineAwareGateway):
    """Use Mistral admission and the existing conservative Mirror deadline rule."""


@contextmanager
def lifecycle(binding, gateway):
    session = MistralSession(binding, origin=gateway.origin, deadline=gateway.deadline)
    # Load the frozen aliases before replacing writers. Config files are
    # adjusted before their hashes/sandbox manifests are prepared, not after.
    for name in set(adapters.MODULES) | set(history.MODULES):
        importlib.import_module('local_llm_benchmark.' + name)
    original_protocol, original_write = overlay.protocol_overlay, runner.write_json
    changed = []
    reasoning = binding.profile['reasoning_control'] == 'tagged_mistral_thinking'

    def protocol(value):
        result = copy.deepcopy(value)
        p, limits = binding.profile, binding.condition['limits']
        inference = result['inference_defaults']
        inference.update(temperature=p['sampling']['temperature'], seed=limits['seed'],
                         keep_alive=limits['keep_alive'], num_ctx=limits['num_ctx'])
        # Preserve the old client hint; never add a think field to the real
        # model profile. The outer binding drops this hint before Ollama.
        for key in ('num_predict', 'num_predict_per_turn'):
            if key in inference: inference[key] = limits['num_predict']
        for key in ('request_timeout_seconds', 'timeout_seconds'):
            if key in inference: inference[key] = 3600
        if 'normal_capability_limits' in result:
            result['normal_capability_limits'].update(maximum_active_wall_time_seconds=3600,
                                                      provider_request_timeout_seconds=3600)
        result['condition_overlay'] = session.stamp()
        return result

    def write(path, value):
        name = Path(path).name
        if reasoning and isinstance(value, dict):
            if name == 'models.json' and 'providers' in value:
                value = copy.deepcopy(value)
                for model in value.get('providers', {}).get('ollama', {}).get('models', []):
                    if model.get('id') == binding.profile['model']: model['reasoning'] = True
            elif name == 'pi-invocation.json' and '--thinking' in value.get('argv', []):
                value = copy.deepcopy(value)
                argv = value['argv']
                if argv[argv.index('--model') + 1] != binding.profile['model']:
                    raise ValueError('Unbound Pi model in Mistral lifecycle')
                argv[argv.index('--thinking') + 1] = 'high'
        return original_write(path, value)

    try:
        overlay.protocol_overlay = protocol
        for module in list(sys.modules.values()):
            if not getattr(module, '__name__', '').startswith('local_llm_benchmark.'):
                continue
            for name, value in list(vars(module).items()):
                if value is original_write:
                    changed.append((module, name, value))
                    setattr(module, name, write)
        with overlay.activate(session), history.configured():
            yield
    finally:
        for module, name, value in reversed(changed): setattr(module, name, value)
        overlay.protocol_overlay = original_protocol


def practical_lifecycle(root, cell, output, client):
    """Existing candidate-visible material and result contract, no think flag."""
    data = materials(root, cell['case_path'])
    profile, limits = cell['condition']['candidate'], cell['condition']['limits']
    request = {'model': profile['model'], 'messages': data['messages'], 'stream': True,
               'keep_alive': limits['keep_alive'], 'options': {**profile['sampling'],
               'seed': limits['seed'], 'num_ctx': limits['num_ctx'], 'num_predict': limits['num_predict']}}
    output.mkdir(parents=True, exist_ok=False)
    once(output/'materials.json', {'case_id': data['case']['case_id'], 'artifact_hashes': data['artifact_hashes'],
                                  'calibration_only': True, 'judge_only_delivered': False})
    once(output/'request.json', request)
    events = []
    with (output/'response.ndjson').open('x') as sink:
        for event in client.stream_chat(request):
            sink.write(json.dumps(event, ensure_ascii=False) + '\n'); sink.flush(); events.append(event)
    terminal = [e for e in events if e.get('done') is True]
    if len(terminal) != 1 or events[-1] is not terminal[0]: raise ValueError('No unique final native event')
    answer = ''.join(e.get('message', {}).get('content', '') for e in events)
    (output/'answer.md').write_text(answer)
    (output/'thinking.txt').write_text(''.join(e.get('message', {}).get('thinking', '') for e in events))
    result = {'record_path': str(output/'record.json'), 'status': 'complete', 'case_id': data['case']['case_id'],
              'task_status': 'pending_semantic_review', 'semantic_review_required': True,
              'deterministic_verified_success': None, 'generation_complete': terminal[0].get('done_reason') == 'stop',
              'word_count': len(answer.split()), 'nonempty': bool(answer.strip()), 'existing_scores_imported': False}
    once(output/'record.json', result)
    return result
