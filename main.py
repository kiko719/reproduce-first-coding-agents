"""Reproduce First — One Sentence That Fixes Coding Agents (stdlib only).

Writes a single 153-character system-prompt line to
$MAKEFUN_OUTPUT_DIR/entry.txt (plus a mirror answer.txt), then reads
both files back and verifies them byte-for-byte.

The failure mode it closes: a coding agent that guesses a fix for a
bug it never saw fail. The line forces the loop shut before any code
changes — reproduce the reported bug with a minimal failing test, and
if reproduction fails, stop and say so instead of inventing a fix.
That is the reproduce-first gate: no repro, no edit, no guess.
"""

import hashlib
import os
import sys

LINE = (
    "Before changing any code, reproduce the reported bug with a "
    "minimal failing test \u2014 if you cannot reproduce it, stop and "
    "say so instead of guessing a fix."
)


def validate(line: str) -> list:
    """Return a list of gate failures; empty means the line is valid."""
    problems = []
    if line != line.strip():
        problems.append("line starts or ends with whitespace")
    if "  " in line:
        problems.append("line contains a double space")
    if "\n" in line or "\r" in line:
        problems.append("line is not single-line")
    if not line.strip():
        problems.append("line is only whitespace")
    if not 1 <= len(line) <= 200:
        problems.append("length %d outside 1..200" % len(line))
    if not line.endswith("."):
        problems.append("line does not end with a full stop")
    terminators = sum(line.count(mark) for mark in ".!?")
    if terminators != 1:
        problems.append("line has %d sentence terminators, expected 1" % terminators)
    for keyword in ("reproduce", "test"):
        if keyword not in line.lower():
            problems.append("line lost its loop-closing keyword: %s" % keyword)
    return problems


def emit(line: str, out_dir: str) -> tuple:
    """Write entry.txt and mirror answer.txt; return their paths."""
    os.makedirs(out_dir, exist_ok=True)
    entry_path = os.path.join(out_dir, "entry.txt")
    answer_path = os.path.join(out_dir, "answer.txt")
    payload = line + "\n"
    for path in (entry_path, answer_path):
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(payload)
    return entry_path, answer_path, payload


def self_check(paths: tuple, payload: str, line: str) -> None:
    """Read both files back and assert they hold exactly the line."""
    for path in paths:
        with open(path, "r", encoding="utf-8") as fh:
            back = fh.read()
        assert back == payload, "%s read-back mismatch" % path
        assert back.rstrip("\n") == line, "%s content mismatch" % path
    raw = open(paths[0], "rb").read()
    assert raw == payload.encode("utf-8"), "entry.txt bytes mismatch"
    assert open(paths[1], "rb").read() == raw, "answer.txt differs"


def main() -> int:
    problems = validate(LINE)
    if problems:
        for problem in problems:
            print("gate FAIL: %s" % problem, file=sys.stderr)
        return 1
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "output")
    entry_path, answer_path, payload = emit(LINE, out_dir)
    self_check((entry_path, answer_path), payload, LINE)
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    print("chars: %d" % len(LINE))
    print("sentences: %d" % sum(LINE.count(mark) for mark in ".!?"))
    print("words: %d" % len(LINE.split()))
    print("sha256: %s" % digest[:16])
    print("wrote: %s" % entry_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
