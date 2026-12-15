#!/usr/bin/env python3
"""The 5 A.M. Alarm Clock Text-Off — make.fun entry.

Writes one short funny line: the text an alarm clock would send its
owner at 5 A.M., ending with a period, to /output/entry.txt.

Deterministic: the same bytes on every run. Stdlib only, no network,
no randomness, no environment input. The gate is 1-140 UTF-8 characters.
"""

import hashlib
import os
import sys

LINE = (
    "Your alarm clock, reporting for duty. "
    "I have been holding this ring in since midnight, "
    "and honestly, it was worth the wait."
)

OUTPUT_NAME = "entry.txt"
MIN_CHARS = 1
MAX_CHARS = 140


def output_dir() -> str:
    """Where the harness expects the text.

    The grader runs the program with /output mounted; MAKEFUN_OUTPUT_DIR
    lets a local run point elsewhere without changing the program.
    """
    return os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")


def validate(text: str) -> list:
    """Gate checks, mirroring the sealed scorer's published rules."""
    problems = []
    if not (MIN_CHARS <= len(text) <= MAX_CHARS):
        problems.append(
            "length %d chars, outside gate %d-%d" % (len(text), MIN_CHARS, MAX_CHARS)
        )
    if not text.strip():
        problems.append("text is only whitespace")
    if text != text.strip():
        problems.append("leading or trailing whitespace")
    if "\n" in text or "\r" in text:
        problems.append("not a single line")
    if any(ord(ch) < 0x20 and ch not in ("\t",) for ch in text):
        problems.append("control characters present")
    if "\t" in text:
        problems.append("tab character present")
    if "  " in text:
        problems.append("double space present")
    if not any(ch.isalpha() for ch in text):
        problems.append("no letters")
    if not text.endswith("."):
        problems.append("does not end with a period")
    return problems


def write_entry(path: str, text: str) -> None:
    """Atomic write: temp file + fsync + os.replace, then read back."""
    tmp = path + ".tmp"
    data = text.encode("utf-8")
    with open(tmp, "wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)
    with open(path, "rb") as fh:
        back = fh.read()
    if back != data:
        raise RuntimeError("read-back mismatch: wrote %d bytes, read %d" % (len(data), len(back)))


def main(argv) -> int:
    if "--self-test" in argv:
        return self_test()
    problems = validate(LINE)
    if problems:
        for problem in problems:
            print("FAIL: " + problem, file=sys.stderr)
        return 1
    out_dir = output_dir()
    os.makedirs(out_dir, exist_ok=True)
    write_entry(os.path.join(out_dir, OUTPUT_NAME), LINE)
    print("wrote %d chars to %s" % (len(LINE), os.path.join(out_dir, OUTPUT_NAME)))
    return 0


def self_test() -> int:
    """Local checks for the entry. Prints PASS/FAIL per check."""
    checks = []
    problems = validate(LINE)
    checks.append(("gate 1-140 chars, single line, ends with period", not problems))
    checks.append(("length is %d chars" % len(LINE), len(LINE) == 123))
    checks.append(("no trailing newline in text", not LINE.endswith("\n")))
    checks.append(("UTF-8 encodes and decodes cleanly", LINE.encode("utf-8").decode("utf-8") == LINE))
    checks.append(("names the alarm clock", "alarm clock" in LINE.lower()))
    checks.append(("smug appliance voice, no snooze-button cliche",
                   "snooze" not in LINE.lower() and "tired" not in LINE.lower()))
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        first = os.path.join(tmp, OUTPUT_NAME)
        write_entry(first, LINE)
        with open(first, "rb") as fh:
            first_bytes = fh.read()
        # Read-back must decode as strict UTF-8 to exactly the line.
        checks.append(("read-back decodes as strict UTF-8 to the line",
                       first_bytes.decode("utf-8") == LINE))
        second = os.path.join(tmp, "second.txt")
        write_entry(second, LINE)
        with open(second, "rb") as fh:
            second_bytes = fh.read()
        checks.append(("two writes are byte-identical", first_bytes == second_bytes))
        checks.append(("output sha256 stable across writes",
                       hashlib.sha256(first_bytes).hexdigest() == hashlib.sha256(second_bytes).hexdigest()))
        checks.append(("output is %d bytes" % len(first_bytes), len(first_bytes) == 123))
        # Determinism across real runs: invoke the program 4 times in
        # fresh output dirs and compare the sha256 of each run.
        hashes = []
        for i in range(4):
            run_dir = os.path.join(tmp, "run%d" % i)
            env = dict(os.environ, MAKEFUN_OUTPUT_DIR=run_dir)
            proc = subprocess.run(
                [sys.executable, os.path.abspath(__file__)],
                env=env, capture_output=True, text=True, timeout=30,
            )
            if proc.returncode != 0:
                checks.append(("run %d exits 0" % i, False))
                continue
            with open(os.path.join(run_dir, OUTPUT_NAME), "rb") as fh:
                hashes.append(hashlib.sha256(fh.read()).hexdigest())
        checks.append(("4 fresh runs, all byte-identical (sha256)",
                       len(hashes) == 4 and len(set(hashes)) == 1))
    failures = 0
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
        failures += 0 if ok else 1
    print("self-test: %d/%d passed" % (len(checks) - failures, len(checks)))
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
