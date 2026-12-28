"""Small, read-only workspace queries. Runs as an isolated, stdlib-only child.

No shell evaluation, subprocess, dynamic module loading or filesystem globbing.
All path operations below the snapshot boundary work on manifest keys only.
"""
from __future__ import annotations

import base64
import difflib
import fnmatch
import json
from pathlib import Path, PurePosixPath
import re
import shlex
import signal
import stat
import sys

COMMANDS = frozenset("pwd ls tree find cat head tail nl wc grep rg sed sort uniq git".split())
MAX_INPUT = 4096
MAX_OUTPUT = 32000
HELP = ("Read-only workspace queries: pwd, ls -laR, tree, find [dir] [-type f|d] [-name glob], "
        "cat, nl -ba, head/tail -n N, sed -n 'N,Mp', wc, grep/rg -rin, rg --files, sort, uniq, "
        "git status --short, git diff [--stat] [-- paths], git show HEAD:path (initial files). "
        "Use paths relative to the workspace. Pipes, && and ; are supported. "
        "These commands operate on the task files only. No shell expansion, redirection or Git writes.")


def snapshot(workspace, baseline):
    result = {}
    if workspace.resolve() != workspace:
        raise ValueError("Invalid workspace")
    for name in baseline:
        p = workspace / name
        if not p.is_relative_to(workspace) or p.resolve() != p:
            raise ValueError("Invalid workspace path")
        meta = p.lstat()
        if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1 or meta.st_size > 1024 * 1024:
            raise ValueError("Expected a bounded regular workspace file")
        result[name] = p.read_text(encoding="utf-8")
    return result


def tokenize(command):
    if isinstance(command, str) and command.startswith("denied-by-workspace-policy-"):
        raise ValueError("Denied by workspace policy. Use only task paths, the exact public test "
                         "command, or python3 with one declared scratch script. No command ran.")
    if not isinstance(command, str) or not command.strip() or len(command) > MAX_INPUT:
        raise ValueError("Expected a non-empty, bounded command")
    if any(s in command for s in ("\0", "\n", "\r", "$(", "\x60", ">", "<")):
        raise ValueError("No substitutions or redirection")
    lex = shlex.shlex(command, posix=True, punctuation_chars=";&|")
    lex.whitespace_split = True
    lex.commenters = ""
    stages = []
    op, tokens = ";", []
    for token in lex:
        if re.fullmatch(r"[;&|]+", token):
            if token not in (";", "&&", "|") or not tokens:
                raise ValueError("Expected a command, pipe, && or ;")
            stages.append((op, tokens))
            op, tokens = token, []
        else:
            tokens.append(token)
    if not tokens and op != ";":
        raise ValueError("Missing command")
    if tokens:
        stages.append((op, tokens))
    if not stages or len(stages) > 12 or any(args[0] not in COMMANDS for _, args in stages):
        raise ValueError("Expected up to twelve read-only workspace queries")
    return stages


def clipped(text):
    return text if len(text) <= MAX_OUTPUT else text[:MAX_OUTPUT] + "\n[truncated]\n"


def options(args, allowed):
    flags, names = "", []
    for i, a in enumerate(args):
        if a == "--":
            names.extend(args[i+1:])
            break
        if a.startswith("-") and a != "-":
            if not set(a[1:]) <= set(allowed):
                raise ValueError(f"Unsupported option {a}")
            flags += a[1:]
        else:
            names.append(a)
    return flags, names


class View:
    def __init__(self, workspace, baseline, current):
        self.root, self.before, self.files = workspace, baseline, current
        self.dirs = {str(d) for f in current for d in PurePosixPath(f).parents}
        self.names = self.dirs | current.keys()

    def path(self, name):
        p = PurePosixPath(name)
        if p.is_absolute() and p.is_relative_to(self.root):
            p = p.relative_to(self.root)
        if p.is_absolute() or ".." in p.parts:
            raise ValueError("Path outside workspace")
        return str(p)

    def select(self, names, recursive=False):
        result = set()
        for name in names:
            name = self.path(name)
            matches = [p for p in self.names if PurePosixPath(p).match(name)] if (
                any(x in name for x in "*?[") and name != ".") else [name]
            if not matches:
                raise ValueError(f"No visible file or directory: {name}")
            for p in matches:
                if p in self.dirs:
                    if not recursive:
                        raise ValueError(f"Directory requires recursive search: {p}")
                    result.update(f for f in self.files if PurePosixPath(f).is_relative_to(p))
                elif p in self.files:
                    result.add(p)
                else:
                    raise ValueError(f"No visible file: {p}")
        return sorted(result)

    def listing(self, tool, args):
        pattern, kind, matchpath, depth = "*", None, "*", 100
        if tool == "find":
            root = args.pop(0) if args and not args[0].startswith("-") else "."
            while args:
                key = args.pop(0)
                if key == "-print":
                    continue
                if key not in ("-type", "-name", "-path", "-maxdepth") or not args:
                    raise ValueError("Only -name, -path, -type, -maxdepth and -print are supported")
                val = args.pop(0)
                if key == "-type":
                    kind = val
                elif key == "-maxdepth":
                    depth = int(val)
                elif key == "-path":
                    matchpath = val.removeprefix("./")
                else:
                    pattern = val
            roots, flags = [root], "R"
        else:
            flags, roots = options(args, "laAR1Fh")
        out = []
        for raw in roots or ["."]:
            root = self.path(raw)
            if root not in self.names:
                raise ValueError(f"Unknown directory or file: {root}")
            for name in sorted(self.names):
                p = PurePosixPath(name)
                if not p.is_relative_to(root):
                    continue
                rel = p.relative_to(root)
                is_dir = name in self.dirs
                if tool == "find":
                    if (kind and kind != ("d" if is_dir else "f") or
                            not fnmatch.fnmatchcase(p.name, pattern) or
                            not fnmatch.fnmatchcase(name, matchpath) or len(rel.parts) > depth):
                        continue
                elif name == root and is_dir or tool == "ls" and "R" not in flags and len(rel.parts) > 1:
                    continue
                size = "-" if is_dir else len(self.files[name].encode())
                label = name if tool != "ls" or "R" in flags or len(roots) > 1 else p.name
                out.append((f"{size:>7}  " if "l" in flags else "") + label +
                           ("/" if is_dir and tool != "find" else "") + "\n")
        return "".join(out), 0

    def git(self, args):
        if not args:
            raise ValueError("Specify git diff, status or show")
        cmd = args.pop(0)
        if cmd == "show" and len(args) == 1 and args[0].startswith("HEAD:"):
            path = self.path(args[0][5:])
            if path not in self.before:
                raise ValueError("Unknown initial file")
            return self.before[path], 0
        if cmd not in ("status", "diff"):
            raise ValueError("Only git status, git diff and git show HEAD:path are available")
        allowed = {"--short", "-s", "--porcelain"} if cmd == "status" else {
            "--stat", "--name-only", "--name-status", "--no-color", "HEAD"}
        files = self.select([a for a in args if a not in allowed and a != "--"] or ["."], True)
        out = []
        for name in files:
            a, b = self.before[name], self.files[name]
            if a == b:
                continue
            if cmd == "status":
                out.append(f" M {name}\n")
            elif "--name-only" in args:
                out.append(name + "\n")
            elif "--name-status" in args:
                out.append("M\t" + name + "\n")
            else:
                diff = list(difflib.unified_diff(a.splitlines(True), b.splitlines(True),
                                                 "a/" + name, "b/" + name))
                if "--stat" in args:
                    add = sum(l.startswith("+") for l in diff[2:])
                    sub = sum(l.startswith("-") for l in diff[2:])
                    out.append(f"{name} | +{add} -{sub}\n")
                else:
                    out.extend(l if l.endswith("\n") else l + "\n\\ No newline at end of file\n" for l in diff)
        return "".join(out), 0

    def query(self, tokens, stdin):
        tool, *args = tokens
        if tool in ("ls", "tree", "find"):
            return self.listing(tool, args)
        if tool == "pwd":
            return str(self.root) + "\n", 0
        if tool == "git":
            return self.git(args)
        if tool == "rg" and "--files" in args:
            args.remove("--files")
            return "".join(p + "\n" for p in self.select(args or ["."], True)), 0
        flags = ""
        if tool in ("grep", "rg"):
            flags, args = options(args, "riRnHEFhlIvws")
            if not args:
                raise ValueError("Search pattern required")
            pattern = args.pop(0)
            if "F" in flags:
                pattern = re.escape(pattern)
            if "w" in flags:
                pattern = r"\b(?:" + pattern + r")\b"
            regex = re.compile(pattern, re.I if "i" in flags else 0)
            if not args and stdin is None:
                args = ["."]
        elif tool in ("head", "tail"):
            count = 10
            if args and args[0] == "-n":
                args.pop(0)
                count = int(args.pop(0))
            elif args and re.fullmatch(r"-\d+", args[0]):
                count = int(args.pop(0)[1:])
            if count < 0:
                raise ValueError("Expected a positive line count")
        elif tool == "sed":
            if not args or args.pop(0) != "-n":
                raise ValueError("Only sed -n 'N,Mp' is supported")
            match = re.fullmatch(r"(\d+)(?:,(\d+|\$))?p", args.pop(0))
            if not match:
                raise ValueError("Expected a line range")
            start, end = match.groups()
        else:
            flags, args = options(args, {"wc": "lwc", "nl": "ba", "cat": "n",
                                        "sort": "ru", "uniq": "c"}[tool])
        sources = [(n, self.files[n]) for n in self.select(args, tool == "rg" or "r" in flags or "R" in flags)]
        if not sources and stdin is not None:
            sources = [("", stdin)]
        if not sources:
            raise ValueError("File or pipe input required")
        out = []
        for name, text in sources:
            lines = text.splitlines(keepends=True)
            if tool in ("rg", "grep"):
                prefix = name + ":" if name and "h" not in flags and (
                    len(sources) > 1 or tool == "rg" or any(f in flags for f in "HrR")) else ""
                for i, line in enumerate(lines, 1):
                    if bool(regex.search(line.rstrip("\n"))) == ("v" in flags):
                        continue
                    if "l" in flags:
                        out.append(name + "\n")
                        break
                    out.append(prefix + (str(i) + ":" if "n" in flags else "") + line)
            elif tool in ("nl", "cat"):
                out.extend((f"{i:6}\t" if tool == "nl" or "n" in flags else "") + line
                           for i, line in enumerate(lines, 1))
            elif tool == "head":
                out.extend(lines[:count])
            elif tool == "tail":
                out.extend(lines[-count:] if count else [])
            elif tool == "sed":
                out.extend(lines[int(start)-1:None if end == "$" else int(end or start)])
            elif tool == "wc":
                counts = {"l": text.count("\n"), "w": len(text.split()), "c": len(text.encode())}
                out.append(" ".join(str(counts[k]) for k in "lwc" if k in (flags or "lwc")) +
                           ((" " + name) if name else "") + "\n")
            elif tool == "sort":
                out.extend(sorted(set(lines) if "u" in flags else lines, reverse="r" in flags))
            elif tool == "uniq":
                from itertools import groupby
                for line, group in groupby(lines):
                    out.append((f"{len(list(group)):7} " if "c" in flags else "") + line)
        return "".join(out), int(tool in ("grep", "rg") and not out)

    def run(self, command):
        output, prev, status, skipped = "", "", 0, False
        for op, args in tokenize(command):
            if op != "|":
                skipped = op == "&&" and bool(status)
            if skipped:
                continue
            if op != "|":
                output = clipped(output + prev)
            text, status = self.query(args, prev if op == "|" else None)
            prev = clipped(text)
        return clipped(output + prev), status


def main():
    signal.alarm(5)
    try:
        root = Path(__file__).resolve().parent
        baseline = json.loads((root / "repo-start.json").read_text())
        ws = root / "workspace"
        command = base64.urlsafe_b64decode(sys.argv[1]).decode()
        output, rc = View(ws, baseline, snapshot(ws, baseline)).run(command)
        print(output, end="")
        return rc
    except (ValueError, KeyError, IndexError, OSError, re.error, OverflowError, RecursionError) as exc:
        print(f"Workspace query failed: {exc}\n{HELP}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
