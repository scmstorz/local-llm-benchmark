"""Additive text/tool binding for the two owner-selected Mistral GGUF profiles.

Neither installed artifact advertises a native thinking control. It is omitted.
Ministral's model-emitted [THINK] frame is separated losslessly from final text;
raw native events remain available. Historical profiles and gateways stay intact.
"""
from __future__ import annotations
import copy
import hashlib
import json
import math
from pathlib import Path
import re
from .core_model_profiles import SAMPLING_KEYS, binding_sha256
from .core_profile_gateway import CoreProfileGateway
from .external_cli_native import _keys
from .ripple_profile import _messages
ROOT=Path(__file__).resolve().parents[1]
CONDITION='mistral-explicit-profile-v0.5'
OLLAMA_VERSIONS={'0.40.17','0.40.22'}
MODELS={'small32':'mistral-small3.2:24b-instruct-2506-q8_0',
        'ministral_reasoning':'hf.co/mistralai/Ministral-3-14B-Reasoning-2512-GGUF:Q8_0'}


def profile(registry:Path)->dict:
    value=json.loads(Path(registry).read_text())
    if value.get('schema_version')!='mistral-technical-profiles-v1' or len(value.get('profiles',[]))!=1:
        raise ValueError('Exactly one explicit Mistral probe profile required')
    p=value['profiles'][0];alias=p.get('alias')
    expected='tagged_mistral_thinking' if alias=='ministral_reasoning' else 'instruct_no_reasoning_switch'
    if (alias not in MODELS or p.get('model')!=MODELS[alias]
        or not re.fullmatch(r'[a-f0-9]{64}',p.get('model_digest',''))
        or p.get('ollama_version') not in OLLAMA_VERSIONS or 'think' in p
        or p.get('reasoning_control')!=expected or p.get('history_policy')!='preserve_supplied'
        or p.get('upstream_think_parameter')!='omitted'
        or p.get('qualification_context_tokens')!=131072):
        raise ValueError('Mistral identity/reasoning policy changed')
    maximum=262144 if alias=='ministral_reasoning' else 131072
    if p.get('maximum_context_tokens')!=maximum:raise ValueError('Mistral architecture capacity changed')
    prefix=p.get('system_prompt_prefix')
    if not isinstance(prefix,str) or (alias=='small32' and prefix) or (alias=='ministral_reasoning' and not all(s in prefix for s in ['[THINK]','[/THINK]'])):
        raise ValueError('Missing or unexpected publisher reasoning prompt')
    grammar='native'
    if p.get('backend_json_grammar')!=grammar:raise ValueError('Unqualified JSON/reasoning mode')
    expected_sampler={'temperature':0.15 if alias=='small32' else 1.0,'top_p':0.9,'top_k':40,'min_p':0.0,'repeat_penalty':1.0,'presence_penalty':0.0}
    if json.dumps(p.get('sampling'),sort_keys=True)!=json.dumps(expected_sampler,sort_keys=True):raise ValueError('Owner-selected starting sampler changed')
    for key in ['template_sha256','parameters_sha256']:
        if not re.fullmatch(r'[a-f0-9]{64}',p.get(key,'')):raise ValueError('Missing template/parameter identity')
    return copy.deepcopy(p)


def condition(registry:Path,*,context:int=131072,output:int=131071,seed:int=42)->dict:
    value={'profile_id':CONDITION,'candidate':profile(registry),'limits':{'num_ctx':context,'num_predict':output,'seed':seed,'keep_alive':'5m'}}
    validate_condition(value,registry);return value


def validate_condition(value:dict,registry:Path)->dict:
    if not isinstance(value,dict) or set(value)!={'profile_id','candidate','limits'} or value['profile_id']!=CONDITION:
        raise ValueError('Unknown Mistral condition')
    p=profile(registry)
    if json.dumps(value['candidate'],sort_keys=True)!=json.dumps(p,sort_keys=True):raise ValueError('Mistral profile changed')
    limits=value['limits']
    if (not isinstance(limits,dict) or set(limits)!={'num_ctx','num_predict','seed','keep_alive'}
        or type(limits['num_ctx']) is not int or limits['num_ctx']!=131072
        or type(limits['num_predict']) is not int or not 1<=limits['num_predict']<limits['num_ctx']
        or type(limits['seed']) is not int or not 0<=limits['seed']<2**32 or limits['keep_alive']!='5m'):
        raise ValueError('Invalid Mistral probe capacity/seed')
    return p


def validate_deployment(value:dict,*,registry:Path,runtime:dict,tag:dict,show:dict)->dict:
    p=validate_condition(value,registry)
    if (runtime.get('version')!=p['ollama_version'] or tag.get('name')!=p['model'] or tag.get('digest')!=p['model_digest']
        or not {'completion','tools'}.issubset(show.get('capabilities',[])) or 'thinking' in show.get('capabilities',[])
        or show.get('thinking') is not None or show.get('details',{}).get('quantization_level')!='Q8_0'
        or show.get('model_info',{}).get('mistral3.context_length')!=p['maximum_context_tokens']
        or hashlib.sha256(show.get('template','').encode()).hexdigest()!=p['template_sha256']
        or hashlib.sha256((show.get('parameters') or '').encode()).hexdigest()!=p['parameters_sha256']
        or any(show.get(k)!=p.get(k) for k in ['renderer','parser'])):
        raise ValueError('Mistral deployment/template/control identity drift')
    return {'profile_binding_sha256':binding_sha256(value),'reasoning_control':p['reasoning_control'],
        'upstream_think_parameter':'omitted','requested_context':value['limits']['num_ctx'],
        'architecture_context_maximum':p['maximum_context_tokens'],'observed_runtime_context':None,
        'no_full_window_stress_claim':True,'raw_native_events_retained':True}


def normalize_events(events:list,reasoning_control:str)->tuple[list,dict]:
    """Split only an actual outer model-emitted frame; never invent reasoning.

    Buffer one bounded native response before mapping exact character ranges back
    to its original chunks. Counts/done reason/tool objects are unchanged. This
    condition deliberately provides no progressive client output before framing
    is known. The original upstream stream is separately recorded in real time.
    """
    if not events or any(e.get('error') for e in events) or sum(e.get('done') is True for e in events)!=1 or events[-1].get('done') is not True:
        raise ValueError('Incomplete, failed or trailing native response')
    for e in events:
        m=e.get('message',{})
        if not isinstance(m,dict) or any(not isinstance(m.get(k,''),str) for k in ['content','thinking']):raise ValueError('Invalid native text fields')
    raw=''.join(e.get('message',{}).get('content','') for e in events)
    native=''.join(e.get('message',{}).get('thinking','') for e in events)
    audit={'source_content_sha256':hashlib.sha256(raw.encode()).hexdigest(),'source_thinking_characters':len(native),'tool_objects_unchanged':True,'usage_unchanged':True}
    if reasoning_control=='instruct_no_reasoning_switch':return copy.deepcopy(events),{**audit,'representation':'unchanged_instruct'}
    if native:
        if raw.lstrip().startswith('[THINK]'):raise ValueError('Ambiguous native and tagged reasoning')
        return copy.deepcopy(events),{**audit,'representation':'actual_native_thinking'}
    start=len(raw)-len(raw.lstrip())
    if not raw[start:].startswith('[THINK]'):return copy.deepcopy(events),{**audit,'representation':'unframed_final_no_thinking'}
    begin=start+len('[THINK]');end=raw.find('[/THINK]',begin)
    incomplete=end<0
    if incomplete and events[-1].get('done_reason')!='length':raise ValueError('Unterminated model thinking frame at regular stop')
    stop=len(raw) if incomplete else end;final=len(raw) if incomplete else end+len('[/THINK]')
    result=copy.deepcopy(events);offset=0
    for e in result:
        m=e.setdefault('message',{'role':'assistant'});piece=m.get('content','');right=offset+len(piece)
        def segment(lo,hi):return raw[max(offset,lo):min(right,hi)] if max(offset,lo)<min(right,hi) else ''
        m['thinking']=segment(begin,stop);m['content']=segment(final,len(raw));offset=right
    assert ''.join(e['message'].get('thinking','') for e in result)==raw[begin:stop]
    assert ''.join(e['message'].get('content','') for e in result)==raw[final:]
    return result,{**audit,'representation':'model_emitted_mistral_think_frame','thinking_characters':stop-begin,
                   'frame_incomplete_due_to_output_length':incomplete,'opening_offset':start,'thinking_range':[begin,stop],
                   'final_offset':final,'client_streaming':'buffered_until_native_completion_for_exact_framing'}

class MistralBinding:
    def __init__(self, value: dict, *, registry_path: Path):
        self.registry_path = Path(registry_path)
        self.condition = copy.deepcopy(value)
        self.profile = validate_condition(value, self.registry_path)
        self.sha256 = binding_sha256(value)
        self.profile_sha256 = binding_sha256(self.profile)
        paths = [*sorted((ROOT / "local_llm_benchmark").glob("*.py")), self.registry_path]
        self.sources = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}

    def validate_sources(self):
        if any(hashlib.sha256(Path(p).read_bytes()).hexdigest() != h for p, h in self.sources.items()):
            raise ValueError("Mistral binding source drift")

    def prepare(self, payload: dict, *, api: str) -> tuple[dict, dict]:
        if (binding_sha256(self.condition) != self.sha256 or binding_sha256(self.profile) != self.profile_sha256
                or validate_condition(self.condition, self.registry_path) != self.profile):
            raise ValueError("Mistral binding drift")
        native = api == "native"
        if api not in {"native", "openai"} or not isinstance(payload, dict) or payload.get("model") != self.profile["model"]:
            raise ValueError("Unbound model/API")
        _keys(payload, {"model", "messages", "tools", "stream", "format", "options", "think", "keep_alive", "truncate", "shift"} if native
              else {"model", "messages", "tools", "stream", "stream_options", "seed", "max_tokens", "max_completion_tokens", "reasoning_effort", "tool_choice", "store", *SAMPLING_KEYS})
        if type(payload.get("stream", False)) is not bool or not isinstance(payload.get("messages"), list):
            raise ValueError("Invalid stream/messages")
        if not native and (payload.get("stream_options", {}) not in ({}, {"include_usage": True})
                           or payload.get("tool_choice", "auto") != "auto" or payload.get("store", False) is not False):
            raise ValueError("Unsupported OpenAI request promise")
        if native:
            options = payload.get("options", {})
            if not isinstance(options, dict) or set(options) - {*SAMPLING_KEYS, "seed", "num_ctx", "num_predict"}:
                raise ValueError("Unknown native generation controls")
        messages, history = _messages(payload["messages"], native=native)
        p=self.profile
        if p['reasoning_control']=='tagged_mistral_thinking':
            for m in messages:
                reasoning=m.pop('thinking','')
                if reasoning:
                    if any(t in reasoning or t in m['content'] for t in ['[THINK]','[/THINK]']):
                        raise ValueError('Ambiguous repeated thinking delimiters in history')
                    m['content']='[THINK]'+reasoning+'[/THINK]'+m['content']
            prefix=p['system_prompt_prefix']
            if messages and messages[0]['role']=='system':messages[0]['content']=prefix+'\n\n'+messages[0]['content']
            else:messages.insert(0,{'role':'system','content':prefix})
        else:
            empty_reasoning=0
            for m in messages:
                reasoning=m.get('thinking','')
                if reasoning.strip():raise ValueError('Unqualified thinking history for instruct profile')
                empty_reasoning+=len(m.pop('thinking',''))
            if empty_reasoning:
                history['empty_reasoning_characters_omitted']=empty_reasoning
                history['reasoning_characters_preserved']-=empty_reasoning
                history['reasoning_characters_dropped']+=empty_reasoning
        limits = self.condition["limits"]
        request = {"model": self.profile["model"], "messages": messages, "stream": True,
                   "keep_alive": limits["keep_alive"], "truncate": False, "shift": False,
                   "options": {**self.profile["sampling"], "seed": limits["seed"],
                               "num_ctx": limits["num_ctx"], "num_predict": limits["num_predict"]}}
        if native and "format" in payload and self.profile["backend_json_grammar"]=="native":
            value=payload['format']
            if value!='json' and not (isinstance(value,dict) and value):raise ValueError('Unsupported final-response JSON format')
            request["format"] = copy.deepcopy(payload["format"])
        if "tools" in payload:
            if not isinstance(payload["tools"], list):
                raise ValueError("Tools must be an array")
            tools = copy.deepcopy(payload["tools"])
            for tool in tools:
                _keys(tool, {"type", "function"})
                if tool.get("type") != "function":
                    raise ValueError("Only function tools are qualified")
                f = tool.get("function")
                _keys(f, {"name", "description", "parameters", "strict"})
                if not isinstance(f.get("name"), str) or not f["name"] or not isinstance(f.get("parameters"), dict):
                    raise ValueError("Function name/schema required")
                if "strict" in f:
                    if f["strict"] is not False:
                        raise ValueError("Strict tool promises are unqualified")
                    del f["strict"]
            request["tools"] = tools
        return request, {"overlay_id": CONDITION, "profile_binding_sha256": self.sha256,
                         "control_policy": "controller_owned_sampling_exact_context_model_managed_reasoning",
                         "reasoning_control": self.profile["reasoning_control"], "upstream_think_parameter": "omitted",
                         "backend_json_grammar": self.profile["backend_json_grammar"],
                         "client_format_recorded_but_not_forwarded": native and "format" in payload and self.profile["backend_json_grammar"]!="native",
                         "original_controls": {k: copy.deepcopy(v) for k, v in payload.items() if k not in {"messages", "tools", "format"}},
                         "history": history}


class MistralGateway(CoreProfileGateway):
    def __enter__(self):
        # Reuse the qualified handler, wire audit and usage checks. Only the
        # new condition's deployment validator replaces the legacy one.
        try:
            self.binding.validate_sources()
            self.directory.mkdir(parents=True, exist_ok=False)
            runtime = self.backend.version()
            tag = next((t for t in self.backend.list_models()["models"] if t.get("name") == self.binding.profile["model"]), {})
            show = self.backend.show_model(self.binding.profile["model"])
            self.metadata = {"runtime": runtime, "tag": tag, "show": show}
            proof = validate_deployment(self.binding.condition, registry=self.binding.registry_path, **self.metadata)
            for name, value in [("deployment", self.metadata), ("binding", self.binding.condition), ("admission", proof)]:
                (self.directory / (name + ".json")).write_text(json.dumps(value, indent=2) + "\n")
            self.thread.start()
            return self
        except Exception:
            self.server.server_close()
            raise


from .core_profile import ProfileSession


class MistralSession(ProfileSession):
    def stamp(self):
        value=super().stamp()
        value.update(overlay_id=CONDITION,reasoning_control=self.binding.profile['reasoning_control'],
            native_thinking_control='No upstream thinking flag; publisher reasoning prompt and actual model-emitted framing only.')
        return value
