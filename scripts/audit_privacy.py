"""Check publishable files locally. Never print detected values or scanner output."""

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

SOURCE = Path(__file__).resolve().parents[1]
RULES = {
    "absolute home path": re.compile(r"(?:/Users/|/home/|[A-Z]:\\Users\\)[\w.-]+", re.I),
    "private host": re.compile(r"\b[\w.-]+\.(?:ts\.net|internal|lan|localdomain)\b", re.I),
    "email address": re.compile(r"\b[\w.+-]+@(?!(?:example\.(?:org|com|net|invalid))\b)[\w.-]+\.[a-z]{2,}\b", re.I),
    "T3 device data": re.compile(r'"(?:voiceMicrophones?|deviceId)"\s*:'),
}


def findings(text, private_terms):
    for number, line in enumerate(text.splitlines(), 1):
        for reason, pattern in RULES.items():
            if pattern.search(line):
                yield number, reason
        if any(term in line.casefold() for term in private_terms):
            yield number, "local private term"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=SOURCE)


def files(staged):
    args = [] if staged else ["--others", "--exclude-standard"]
    for name in git("ls-files", "-z", "--cached", *args).decode().split("\0"):
        if not name:
            continue
        path = SOURCE / name
        if staged:
            yield name, git("show", ":" + name)
        elif path.is_symlink():
            yield name, os.readlink(path).encode()
        elif path.is_file():
            yield name, path.read_bytes()


def audit(items, private_terms):
    failed = False
    # Isolate chezmoi from the real config, hooks and state. Numbered copies also
    # let it check ignored templates, scripts, and the exact Git index contents.
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        for subdir in ("config", "source", "files"):
            (root / subdir).mkdir()
        config = root / "config/config.toml"
        config.touch()
        names = []
        for name, data in items:
            label = name
            if any(findings(name, private_terms)):
                label = f"file #{len(names) + 1}"
                print(f"{label}: private filename", file=sys.stderr)
                failed = True
            for line, reason in findings(data.decode(errors="replace"), private_terms):
                print(f"{label}:{line}: {reason}", file=sys.stderr)
                failed = True
            (root / "files" / f"item{len(names)}").write_bytes(data)
            names.append(label)

        result = subprocess.run([
            "chezmoi", "--config", config, "--source", root / "source",
            "--destination", root / "files", "--persistent-state", root / "config/state",
            "--cache", root / "cache", "add", "--dry-run", "--secrets", "error",
            *sorted((root / "files").iterdir()),
        ], capture_output=True)
        if result.returncode:
            match = re.search(rb"/item(\d+):", result.stderr)
            label = names[int(match[1])] if match else "repository"
            print(f"{label}: chezmoi detected a secret or could not finish scanning", file=sys.stderr)
            failed = True
    return not failed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staged", action="store_true", help="scan the entire Git index")
    opts = parser.parse_args()
    terms = Path.home() / ".config/chezmoi/private-terms"
    lines = terms.read_text().splitlines() if terms.exists() else []
    private_terms = [s.strip().casefold() for s in lines if s.strip()]
    if not audit(files(opts.staged), private_terms):
        sys.exit(1)
    print("Privacy check passed. Review the diff for anything else that should stay local.")
