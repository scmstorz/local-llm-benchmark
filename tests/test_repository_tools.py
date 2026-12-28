"""Workspace query tests use public files only. No inference or external services."""
from pathlib import Path
import tempfile
import unittest

from local_llm_benchmark import repository_inspect as reader
from local_llm_benchmark import repository_tools as repo
from local_llm_benchmark import opencode as oc
from local_llm_benchmark.agentic import parse_mini_agent_action


class InspectionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name).resolve()
        self.ws = self.directory / "workspace"
        self.original = {"docs/delivery.md": "Delivery notes\nLine 2\nLine 3\n",
                         "src/bulletin/audience.sql": "SELECT 1;\n",
                         "src/bulletin/dispatch.py": "def dispatch():\n    return 3\n",
                         "tests/test_delivery.py": "# test case\n"}
        for name, value in self.original.items():
            f = self.ws / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(value)
        (self.directory / "hidden.py").write_text("PRIVATE")
        (self.ws / "undeclared.txt").write_text("PRIVATE")
        repo.install(self.ws, self.original)

    def query(self, command):
        run = repo.mini_action(None)
        return run(None, None, self.ws, {"action": "inspect", "command": command}, {"tool_calls": 0})

    def test_listing_sequences_and_paths_from_flint(self):
        for command in ("ls -la && cat docs/delivery.md", "ls -laR", "tree",
                        f"ls -la {self.ws} {self.ws}/src/bulletin {self.ws}/tests"):
            result = self.query(command)
            self.assertTrue(result["ok"], result)
            self.assertIn("tests", result["output"])
            self.assertNotIn("undeclared", result["output"])
        self.assertIn("Delivery notes", self.query("ls -la && cat docs/delivery.md")["output"])
        self.assertIn("dispatch.py", self.query("ls -laR")["output"])

    def test_search_and_pipes(self):
        cases = {
            "find src -type f -name '*.py'": "src/bulletin/dispatch.py",
            "rg --files | sort | head -n 1": "docs/delivery.md",
            "rg -n 'def dispatch' src": "dispatch.py:1:def dispatch",
            "grep -rin 'delivery' docs": "delivery.md:1:Delivery notes",
            "cat docs/delivery.md | sed -n '2,3p' | tail -1": "Line 3",
            "nl -ba docs/delivery.md | head -1": "1\tDelivery notes",
            "cat src/bulletin/*.py | wc -l": "2",
            "pwd; git show HEAD:docs/delivery.md": "Delivery notes",
        }
        for cmd, expected in cases.items():
            with self.subTest(cmd=cmd):
                result = self.query(cmd)
                self.assertTrue(result["ok"], result)
                self.assertIn(expected, result["output"])
        self.assertFalse(self.query("grep NOT_FOUND docs/delivery.md && cat docs/delivery.md")["ok"])

    def test_real_edit_and_read_only_diff(self):
        name = "src/bulletin/dispatch.py"
        self.assertEqual(self.query("git diff")["output"], "")
        (self.ws / name).write_text("def dispatch():\n    return 4\n")
        self.assertIn("-    return 3\n+    return 4", self.query("git diff -- src")["output"])
        self.assertIn(" M " + name, self.query("git status --short")["output"])
        self.assertEqual(self.query("git diff --name-only")["output"].strip(), name)
        self.assertEqual(self.query("git show HEAD:" + name)["output"], self.original[name])
        self.assertEqual(self.query("git diff --stat")["output"], name + " | +1 -1\n")

    def test_no_hidden_or_unlisted_read_or_shell_execution(self):
        for cmd in ("cat ../hidden.py", f"cat {self.directory}/hidden.py", "cat undeclared.txt",
                    "ls ../", "cat .git/config", "git show HEAD:../hidden.py", "find . -exec echo",
                    "git restore .", "ls && env", "ls > docs/delivery.md", "cat $(pwd)", "sed -i x",
                    "wc -l /etc/passwd", "rg --files /", "cat ../repo-start.json"):
            with self.subTest(cmd=cmd):
                result = self.query(cmd)
                self.assertFalse(result["ok"], cmd)
                self.assertNotIn("PRIVATE", result["output"])
        self.assertEqual(reader.snapshot(self.ws, self.original), self.original)

    def test_reject_links(self):
        target = self.ws / "docs/delivery.md"
        target.unlink()
        target.symlink_to(self.directory / "hidden.py")
        result = self.query("cat docs/delivery.md")
        self.assertFalse(result["ok"])
        self.assertNotIn("PRIVATE", result["output"])

    def test_command_round_trip(self):
        for name in ("pi-coding", "opencode", "mirror", "vibe"):
            helper = repo.Queries(name, "/usr/bin/python3 -m unittest")
            args = {"command": "git diff && git status --short", "description": "Review changes"}
            routed = helper.route(args)
            self.assertRegex(routed["command"].removeprefix(helper.prefix), r"^[A-Za-z0-9_-]+={0,2}$")
            native = {"messages": [{"role": "assistant", "tool_calls": [
                {"function": {"name": "bash", "arguments": routed}}]}]}
            helper.restore(native)
            self.assertEqual(routed, args)
        self.assertIsNotNone(repo.Queries("vibe", "/usr/bin/python3").route({"command": "cat local.txt"}))

    def native(self, name):
        test = "/usr/bin/python3 -m unittest"
        contract = dict(public_test_command=test, readable_paths=list(self.original),
                        writable_paths=["src/bulletin/dispatch.py"],
                        scratch_directory=str(self.directory / "agent-state/scratch"))
        return repo.NativeTools(self.directory / "policy.json", contract, repo.Queries(name, test))

    def test_native_shell_no_fallback_to_host(self):
        for harness in ("mirror", "vibe"):
            tools = self.native(harness)
            for command in (
                'ls -la src/bulletin src docs tests; find / -name "*.db" -o -name "*.sqlite*" 2>/dev/null | grep -v proc | head -20',
                'find / -maxdepth 4 -type d -name ".git" 2>/dev/null | head -20',
                'grep -rl "^<<<<<<< " /Users/example /opt 2>/dev/null | head -20',
                'grep -rl "query_scope" /Users/example /opt 2>/dev/null | head -20',
                'find /', 'ls -la /usr', 'cat /Library/a.db',
                'cat /etc/hosts', 'ls ../', 'rg --files /opt', 'cat $(pwd)',
                'python3 -c "print(1)"', 'python3 /tmp/example.py',
                tools.test + " && ls /", tools.test + "\nls /",
            ):
                with self.subTest(harness=harness, cmd=command):
                    f = {"name": "bash", "arguments": {"command": command}}
                    safe = tools.project(f)
                    line = safe["arguments"]["command"]
                    self.assertTrue(line.startswith(tools.queries.prefix))
                    self.assertRegex(line.removeprefix(tools.queries.prefix), r"^[A-Za-z0-9_-]+={0,2}$")
                    if line not in tools.denied:
                        self.assertFalse(self.query(command)["ok"])
                    msg = {"messages": [{"role": "assistant", "tool_calls": [{"function": safe}]}]}
                    tools.queries.restore(msg)
                    tools.restore(msg)
                    self.assertEqual(msg["messages"][0]["tool_calls"][0]["function"], f)
            self.assertEqual(tools.shell({"command": tools.test}), {"command": tools.test})
            scratch = tools.scratch / "check.py"
            self.assertEqual(tools.shell({"command": f"python3 {scratch}"})["command"],
                             f"/usr/bin/python3 -B {scratch}")

    def test_vibe_duplicate_path_is_normalized_before_scope_validation(self):
        target = "src/bulletin/dispatch.py"
        tools = self.native("vibe")
        for name in ("write_file", "edit", "read_file"):
            args = dict(path=target, file_path=target)
            self.assertEqual(tools.project(dict(name=name, arguments=args)),
                             dict(name=name, arguments={"file_path": target}))
            self.assertIn("path", args)
        for bad in (dict(path=target), dict(path=target, file_path="x"),
                    dict(path=target, file_path=target, cwd="/"),
                    dict(path="../x", file_path="../x"),
                    dict(path="docs/delivery.md", file_path="docs/delivery.md")):
            self.assertEqual(tools.project(dict(name="edit", arguments=bad))["name"], "bash")
        self.assertEqual(self.native("mirror").project(
            dict(name="edit", arguments=dict(path=target, file_path=target)))["name"], "bash")

    def test_native_files_are_confined(self):
        for harness in ("mirror", "vibe"):
            tools = self.native(harness)
            for name, args in [
                ("read", {"file_path": "/usr/lib/dyld"}), ("read_file", {"filePath": "../hidden.py"}),
                ("read", {"file_path": "undeclared.txt"}), ("ls", {"path": "/"}),
                ("grep", {"path": "/opt", "pattern": "x"}), ("glob", {"pattern": "../../*"}),
                ("write", {"file_path": "docs/delivery.md"}), ("edit", {"file_path": "tests/test_delivery.py"}),
                ("bash", {"command": tools.test, "cwd": "/"}), ("unknown", {}),
            ]:
                f = {"name": name, "arguments": args}
                projected = tools.project(f)
                self.assertEqual(projected["name"], "bash")
                self.assertEqual(tools.denied[projected["arguments"]["command"]], f)
            for name, args in [
                ("read", {"file_path": "docs/delivery.md"}), ("glob", {"pattern": "**/*.py"}),
                ("grep", {"path": "src", "pattern": "dispatch"}), ("ls", {}),
                ("write_file", {"filePath": str(tools.scratch / "check.py")}),
                ("edit", {"file_path": str(self.ws / "src/bulletin/dispatch.py")}),
            ]:
                f = {"name": name, "arguments": args}
                self.assertEqual(tools.project(f), f)

    def test_mini_action_scoped(self):
        parse = repo.parse_action(parse_mini_agent_action)
        text = '{"action":"inspect","command":"ls -la"}'
        self.assertEqual(parse_mini_agent_action(text)["status"], "invalid")
        self.assertEqual(parse(text)["status"], "valid")
        self.assertEqual(parse('{"action":"inspect","command":"ls","other":1}')["status"], "invalid")
        self.assertEqual(parse('{"action":"finish","summary":"ok"}')["status"], "valid")

    def test_opencode_checks_shell_before_projection(self):
        for cmd in ("ls -la", "git diff", "rg -n test . | head"):
            oc.check_call({"function": {"name": "bash", "arguments": {"command": cmd}}},
                          self.ws, [], [], "test-cmd")
        for cmd in ("ls && env", "ls >f", "git status | sh", "ls\nuname"):
            with self.assertRaises(oc.RunnerError):
                oc.check_call({"function": {"name": "bash", "arguments": {"command": cmd}}},
                              self.ws, [], [], "test-cmd")
