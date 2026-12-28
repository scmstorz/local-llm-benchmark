"""Shared macOS read boundary for coding workers and candidate subprocesses."""
from __future__ import annotations

from pathlib import Path

from .macos_sandbox import _literal_rule, _sbpl_string


def runtime_reads(executables):
    """Provide binaries and their runtime libraries without granting host trees."""
    tools = {Path(p).resolve() for p in executables}
    # macOS requires file-read-data on the root vnode at process startup.
    # A literal does not grant access to any child. Keep the executable paths
    # separate from the directories needed to resolve them.
    files = tools | {Path(name) for name in (
        "/", "/dev/null", "/dev/urandom", "/dev/random", "/usr/lib/dyld",
        "/System/Library/OpenSSL/openssl.cnf",
        "/System/Library/CoreServices/SystemVersion.plist",
        "/usr/share/locale/UTF-8/LC_CTYPE", "/usr/share/locale/C.UTF-8/LC_CTYPE",
    )}
    files.update(Path("/usr/share/icu").glob("icudt*.dat"))
    libraries = set()
    for path in tools:
        # Both Homebrew's Python launcher and the framework executable are used.
        if path.name.startswith("python3") and path.parent.name == "bin":
            prefix = path.parents[1]
        elif path.parts[-5:] == ("Resources", "Python.app", "Contents", "MacOS", "Python"):
            prefix = path.parents[4]
        else:
            continue
        libraries.update(p for p in (prefix / "lib").glob("python3.*") if p.is_dir())
        files.update(p for p in prefix.glob("Python") if p.is_file())
    parents = {p for item in files | libraries for p in item.parents}
    return [
        _literal_rule("file-read*", list(files)),
        # /bin/sh reads the selector symlink itself. Do not resolve it.
        '(allow file-read* (literal "/private/var/select/sh"))',
        _literal_rule("file-read-metadata", list(parents)),
        '(allow file-read-metadata (literal "/var") (literal "/etc")'
        ' (literal "/System/Cryptexes/App") (literal "/System/Cryptexes/OS")'
        ' (literal "/opt/homebrew/opt") (regex #"^/opt/homebrew/opt/[^/]+$"))',
        *[f"(allow file-read* (subpath {_sbpl_string(path)}))" for path in sorted(libraries)],
        # Linked libraries, not whole package-manager installations.
        '(allow file-read* (regex #"^/opt/homebrew/Cellar/[^/]+/[^/]+/lib/[^/]+[.]dylib$"))',
    ]


# No test ever asks for the contents of a real database or personal file.
# Opening the directory must fail even when its metadata is needed for traversal.
DENIED_DIRS = ("/Library", "/usr", "/opt", "/Users", "/Volumes", "/private/tmp")


def denied_probes():
    return {f"deny_listing_{p[1:].replace('/', '_')}": f"import os; os.listdir({p!r})"
            for p in DENIED_DIRS}
