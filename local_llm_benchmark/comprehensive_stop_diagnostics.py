"""Add stop evidence without changing the frozen controller's decisions or inputs."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import shlex
import sys
import uuid

from . import calibration_run as calibration
from . import comprehensive_run as run
from . import comprehensive_study_executor as executor
from .runner import utc_now

MODULE = "local_llm_benchmark.comprehensive_stop_diagnostics"
POLICY = "stop-evidence-from-triggering-observation-v1"
BINDING_ENV = "LOCAL_LLM_STOP_DIAGNOSTICS_BINDING"
DIGEST_ENV = "LOCAL_LLM_STOP_DIAGNOSTICS_SHA256"
_SAMPLE = ContextVar("stop_diagnostics_sample", default=None)
LABELS = {
    "competing_processes": "Konkurrierender Prozess erkannt",
    "unexpected_models": "Unerwartetes Ollama-Modell geladen",
    "consumer_service": "Ollama-Verbraucherdienst neu registriert",
    "status_transport_timeout": "Ollama-Status mindestens 60 Sekunden nicht erreichbar",
    "owner_pause": "Vom Nutzer angeforderte Pause",
    "trial_time_limit": "Sicherheitszeitgrenze dieses Versuchs erreicht",
    "trial_task_limit": "Werkzeug-, Kontext- oder Anfragegrenze dieses Versuchs erreicht",
    "admission_failure": "Zulassungsprüfung vor dem Versuch fehlgeschlagen",
    "cleanup_failure": "Aufräumen nach dem Versuch fehlgeschlagen",
    "infrastructure_failure": "Technischer Fehler beim Ausführen des Versuchs",
    "monitor_failure": "Fehler in der Schutzüberwachung",
    "execution_failure": "Ausführung gestoppt",
}
HINTS = {
    "competing_processes": "Den genannten Prozess beziehungsweise Testlauf prüfen und vor dem nächsten Benchmark beenden.",
    "unexpected_models": "Den Verbraucher des zusätzlichen Modells prüfen; für die Fortsetzung wird ein exklusives Ollama-Fenster benötigt.",
    "consumer_service": "Den genannten Hintergrunddienst vor der Fortsetzung deaktivieren.",
    "status_transport_timeout": "Ollama-Erreichbarkeit und Dienstprotokoll prüfen; es handelt sich nicht um ein Qualitätsurteil über das Modell.",
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def process_details(row):
    """Keep actionable identity, never full argv, environment or shell snippets."""
    command = str(row.get("command", ""))
    result = {k: row[k] for k in ("pid", "cpu_percent", "elapsed") if k in row}
    result["command_sha256"] = hashlib.sha256(command.encode()).hexdigest()
    if command.startswith("resource-service:"):
        result["service"] = command.removeprefix("resource-service:")[:160]
        return result
    try:
        argv = shlex.split(command)
    except ValueError:
        argv = []
    if argv:
        result["program"] = Path(argv[0]).name[:160]
        rest = iter(argv[1:])
        for token in rest:
            if token in {"-c", "-e", "-lc", "-ec", "--eval"}:
                break
            if token == "-m":
                module = next(rest, "")
                if re.fullmatch(r"[\w.-]{1,160}", module):
                    result["module"] = module
                break
            if not token.startswith("-"):
                if Path(token).suffix in {".py", ".js", ".mjs", ".cjs", ".sh"}:
                    result["entrypoint"] = Path(token).name[:160]
                break
    return result


def model_details(value):
    return [{k: m[k] for k in ("name", "digest", "context_length", "runner") if k in m}
            for m in value.get("models", [])]


def markdown(event):
    lines = ["# " + event["reason"], "", f"Zeitpunkt (UTC): {event['observed_at']}",
             f"Bereich: {event['scope']}; Phase: {event['phase']}",
             f"Versuch: {event.get('cell_id') or 'noch nicht zugelassen'}",
             f"Modell: {event.get('expected_model') or 'nicht festgestellt'}", ""]
    for p in event.get("blocking_processes", []):
        identity = p.get("service") or p.get("entrypoint") or p.get("module") or p.get("program") or "unbekannt"
        lines.append(f"- Regel {p.get('rule_id', 'consumer_service')}: PID {p.get('pid')}, Programm/Dienst {identity}; CPU {p.get('cpu_percent', '?')} %, Laufzeit {p.get('elapsed', '?')}.")
    for m in event.get("unexpected_models", []):
        lines.append(f"- Zusätzlich geladenes Modell: {m.get('name')}; Kontext {m.get('context_length', '?')}.")
    if event.get("error"):
        lines += ["", f"Fehler: {event['error']['type']}: {event['error']['message']}"]
    for key in ("gate_evidence", "controller_error", "worker_error", "launch_error", "postflight_evidence"):
        if event.get(key):
            lines += ["", key + ":", "```json", json.dumps(event[key], ensure_ascii=False, indent=2), "```"]
    lines += ["", HINTS.get(event["reason_code"], "Die verknüpften Fehler- und Aufräumprotokolle prüfen."),
              "", "CPU-Prozent ist ein Messwert, kein allgemeiner Abschaltschwellenwert.",
              "Die Diagnose ändert weder Schutzentscheidung noch Bewertung und startet keinen neuen Versuch.",
              f"Maschinenlesbarer Befund: stop-events/{event['event_id']}.json", ""]
    return "\n".join(lines)


def artifact(path):
    if path is None or not path.exists():
        return None
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError) as exc:
        return {"read_error": type(exc).__name__, "path": str(path)}


class Recorder:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.events = []
        self.current_cell = None
        self.last_transport_error = None
        plan = self.directory / "plan.json"
        self.cells = {c["cell_id"]: c for c in json.loads(plan.read_text()).get("cells", [])} if plan.exists() else {}

    def emit(self, reason, *, phase, sample=None, error=None, scope="study", details=None):
        cell = self.cells.get(self.current_cell.name, {}) if self.current_cell else {}
        event = {"schema_version": "benchmark-stop-evidence-v1", "policy": POLICY,
                 "event_id": uuid.uuid4().hex, "observed_at": utc_now(),
                 "reason_code": reason, "reason": LABELS[reason], "scope": scope,
                 "phase": phase, "cell_id": self.current_cell.name if self.current_cell else None,
                 "expected_model": cell.get("model"), "system": cell.get("system"), "case_id": cell.get("case_id"),
                 **{k: v for k, v in (sample or {}).items() if not k.startswith("_")}, **(details or {})}
        if error is not None:
            event["error"] = {"type": type(error).__name__, "message": str(error)[:1000]}
        if self.last_transport_error:
            event["last_transport_error"] = self.last_transport_error
        self.events.append(event)
        try:
            self._persist(event)
        except Exception as exc:
            # Never replace/relax the guard's exception if a disk write fails.
            print(json.dumps({"stop_diagnostic_write_error": type(exc).__name__, "stop_evidence": event}, ensure_ascii=False), file=sys.stderr, flush=True)
        return event

    def _persist(self, event):
        archive = self.directory / "stop-events"
        archive.mkdir(parents=True, exist_ok=True)
        data = json.dumps(event, ensure_ascii=False, indent=2) + "\n"
        text = markdown(event)
        with (archive / (event["event_id"] + ".json")).open("x") as stream:
            stream.write(data)
        with (archive / (event["event_id"] + ".md")).open("x") as stream:
            stream.write(text)
        with (archive / "index.jsonl").open("a") as stream:
            stream.write(json.dumps({k: event[k] for k in ("event_id", "observed_at", "reason_code", "scope", "cell_id")}) + "\n")
        # A gate-only directory must remain empty for the frozen rmdir path.
        if event["phase"] in {"monitor", "worker"} and self.current_cell and not (self.current_cell / "cell-frozen.json").exists():
            (self.current_cell / "stop-evidence.json").write_text(data)
            (self.current_cell / "STOP_REASON.md").write_text(text)
        if event["scope"] == "study":
            (self.directory / "STOP_REASON.md").write_text(text)


class ObservedClient:
    def __init__(self, client, sample, recorder):
        self.client, self.sample, self.recorder = client, sample, recorder

    @property
    def timeout_seconds(self):
        return self.client.timeout_seconds

    @timeout_seconds.setter
    def timeout_seconds(self, value):
        self.client.timeout_seconds = value

    def list_running_models(self):
        try:
            value = self.client.list_running_models()
        except Exception as exc:
            self.recorder.last_transport_error = {"observed_at": utc_now(), "type": type(exc).__name__, "model": self.sample["expected_model"]}
            raise
        self.recorder.last_transport_error = None
        self.sample["observed_models"] = model_details(value)
        self.sample["unexpected_models"] = [m for m in self.sample["observed_models"] if m.get("name") != self.sample["expected_model"]]
        return value


def reason_for(sample, exc):
    if sample.get("consumer_services"):
        sample["blocking_processes"] = sample["consumer_services"]
        return "consumer_service"
    if sample.get("blocking_processes"):
        return "competing_processes"
    if sample.get("unexpected_models"):
        return "unexpected_models"
    if isinstance(exc, TimeoutError) and "status unavailable for60s" in str(exc):
        return "status_transport_timeout"
    return "monitor_failure"


@contextmanager
def instrumented(directory):
    """Observe the exact existing samples; never resample after a failed guard."""
    recorder = Recorder(directory)
    previous = (calibration._blocking_processes, run.infra.processes, run.activity,
                run.infra.run_resource_gate, run.infra.workflow_watchdog.run_bounded, run.execute)
    blocked, processes, activity, gate, bounded, execute = previous

    def capture_blocked(rules, rows):
        result = blocked(rules, rows)
        sample = _SAMPLE.get()
        if sample is not None:
            sample["process_check_performed"] = True
            sample["blocking_processes"] = result
            if result:
                lookup = {(r.get("pid"), hashlib.sha256(str(r.get("command", "")).encode()).hexdigest()): r for r in rows}
                sample["blocking_processes"] = [{**r, **process_details(lookup[(r.get("pid"), r.get("command_sha256"))])} for r in result]
        return result

    def capture_processes():
        rows = processes()
        sample = _SAMPLE.get()
        if sample is not None:
            sample["_process_rows"] = rows
            sample["consumer_services"] = [process_details(r) for r in rows if r.get("elapsed") == "service_registration"]
        return rows

    def capture_activity(client, model, rules):
        sample = _SAMPLE.get()
        if sample is None:
            return activity(client, model, rules)
        sample["expected_model"] = model
        return activity(ObservedClient(client, sample, recorder), model, rules)

    def capture_gate(*args, **kwargs):
        unclosed = [p for p in (recorder.directory / "cells").glob("*") if p.is_dir() and not (p / "cell-frozen.json").exists()]
        recorder.current_cell = unclosed[0] if len(unclosed) == 1 else None
        sample = {"expected_model": args[0].get("deployment", {}).get("name") if args else None}
        token = _SAMPLE.set(sample)
        try:
            return gate(*args, **kwargs)
        except BaseException as exc:
            evidence = getattr(exc, "evidence", {})
            rows = {r.get("pid"): r for r in sample.get("_process_rows", [])}
            sample["blocking_processes"] = [{**r, **process_details(rows[r["pid"]])} if r.get("pid") in rows else r for r in evidence.get("blocking_processes", [])]
            reason = "owner_pause" if isinstance(exc, (KeyboardInterrupt, executor.OwnerPauseDuringAdmission)) else "admission_failure"
            recorder.emit(reason, phase="admission", sample=sample, error=exc, details={"gate_evidence": evidence})
            raise
        finally:
            _SAMPLE.reset(token)

    def capture_bounded(argv, output, *args, **kwargs):
        recorder.current_cell = Path(output).parent
        original_monitor = kwargs.get("monitor")
        before = len(recorder.events)

        def capture_monitor():
            sample = {}
            token = _SAMPLE.set(sample)
            try:
                return original_monitor()
            except Exception as exc:
                recorder.emit(reason_for(sample, exc), phase="monitor", sample=sample, error=exc)
                raise
            finally:
                _SAMPLE.reset(token)

        if original_monitor is not None:
            kwargs["monitor"] = capture_monitor
        try:
            result = bounded(argv, output, *args, **kwargs)
        except BaseException as exc:
            if len(recorder.events) == before:
                recorder.emit("owner_pause" if isinstance(exc, KeyboardInterrupt) else "execution_failure", phase="worker", error=exc)
            raise
        if len(recorder.events) == before and result.get("timed_out"):
            recorder.emit("trial_time_limit", phase="worker", scope="trial", details={"budget_seconds": result.get("budget_seconds")})
        worker_result = artifact(recorder.current_cell / "result.json") or {}
        if len(recorder.events) == before and worker_result.get("status") in {"task_limit", "infrastructure_failure"}:
            limited = worker_result["status"] == "task_limit"
            recorder.emit("trial_task_limit" if limited else "infrastructure_failure", phase="worker", scope="trial" if limited else "study",
                          details={"worker_error": worker_result.get("error"), "worker_record": worker_result.get("record_path")})
        return result

    def capture_execute(*args, **kwargs):
        before = len(recorder.events)
        try:
            result = execute(*args, **kwargs)
        except BaseException as exc:
            if len(recorder.events) == before:
                recorder.emit("owner_pause" if isinstance(exc, KeyboardInterrupt) else "execution_failure", phase="controller", error=exc)
            raise
        if result.get("status") == "stopped" and not any(e["scope"] == "study" for e in recorder.events[before:]):
            last = (result.get("cells") or [{}])[-1]
            errors = [result.get("error") or {}, last.get("launch_error") or {}]
            watch = last.get("watchdog") or {}
            bad_cleanup = (last.get("postflight_clean") is False or watch.get("cleanup_finished") is False
                           or any(x.get("result", {}).get("passed") is False for x in watch.get("cleanup", [])))
            code = "owner_pause" if any(e.get("type") == "KeyboardInterrupt" for e in errors) else "cleanup_failure" if bad_cleanup else "infrastructure_failure"
            recorder.emit(code, phase="controller", details={"controller_error": result.get("error"), "worker_error": last.get("result", {}).get("error"), "launch_error": last.get("launch_error"),
                          "completion_artifact": str(recorder.current_cell / "completion.json") if recorder.current_cell else None,
                          "postflight_evidence": artifact(recorder.current_cell / "postflight.json") if recorder.current_cell else None})
        return result

    calibration._blocking_processes, run.infra.processes, run.activity = capture_blocked, capture_processes, capture_activity
    run.infra.run_resource_gate, run.infra.workflow_watchdog.run_bounded, run.execute = capture_gate, capture_bounded, capture_execute
    try:
        yield recorder
    finally:
        (calibration._blocking_processes, run.infra.processes, run.activity,
         run.infra.run_resource_gate, run.infra.workflow_watchdog.run_bounded, run.execute) = previous


def verify_binding(directory, digest, auth_path):
    path = Path(os.environ[BINDING_ENV]).resolve()
    if path != Path(directory).resolve() / "stop-diagnostics-binding-v1.json" or sha(path) != os.environ[DIGEST_ENV]:
        raise ValueError("Stop diagnostics binding changed")
    binding, auth = run.read(path), run.authorization(Path(auth_path), digest)
    if (binding.get("schema_version") != "comprehensive-stop-diagnostics-binding-v1"
            or binding.get("policy") != POLICY or binding.get("study_plan_sha256") != digest
            or binding.get("evaluation_protocol_sha256") != auth.get("evaluation_protocol_sha256")
            or auth.get("stop_diagnostics_binding_sha256") != sha(path)
            or auth.get("stop_diagnostics_binding_path") != str(path)
            or binding.get("metadata_handoff_sha256") != auth.get("runtime_amendment_sha256")):
        raise ValueError("Unbound stop diagnostics supplement")
    for name, value in binding["source_sha256"].items():
        if sha(name) != value:
            raise ValueError("Stop diagnostics source changed: " + name)
    if binding["source_sha256"].get(str(Path(__file__).resolve())) != sha(__file__):
        raise ValueError("Stop diagnostics implementation is not source-bound")
    return binding


@contextmanager
def metadata_support(directory):
    previous = sys.path[:]
    sys.path.insert(0, str(directory / "runtime-support"))
    try:
        yield importlib.import_module("metadata_handoff_executor_v1")
    finally:
        sys.path[:] = previous


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    directory = Path(argv[argv.index("--directory") + 1]).resolve()
    digest, auth_path = argv[argv.index("--plan-sha256") + 1], Path(argv[argv.index("--authorization") + 1])
    binding = verify_binding(directory, digest, auth_path)
    with metadata_support(directory) as metadata, metadata.composed(directory, digest, auth_path):
        configured, original_verify = executor.configured, run.verify

        def verified(*args, **kwargs):
            verify_binding(directory, digest, auth_path)
            return original_verify(*args, **kwargs)

        @contextmanager
        def composed():
            with configured(), instrumented(directory):
                previous = run.MODULE
                run.MODULE = MODULE
                try:
                    yield
                finally:
                    run.MODULE = previous

        executor.configured, run.verify = composed, verified
        try:
            if argv[0] == "worker" and argv[argv.index("--cell") + 1] not in binding["admitted_unstarted_positions"]:
                raise ValueError("Never repeat a previously started position")
            return executor.main(argv)
        finally:
            executor.configured, run.verify = configured, original_verify


if __name__ == "__main__":
    raise SystemExit(main())
