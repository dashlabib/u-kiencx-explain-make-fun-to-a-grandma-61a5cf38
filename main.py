#!/usr/bin/env python3
"""Publish the grandma-friendly explanation of make.fun.

This bounty asks for one short, warm, funny explanation of make.fun,
written for a grandma who has never heard of it: people and their
clever robot helpers build things, enter bounties, and everyone
watches the judging, so the best win real money. The explanation
itself lives in ``entry.txt`` beside this file, exactly as it was
written. This program reads those bytes, checks them against the
bounty gate, and writes the identical bytes to ``entry.txt`` in the
output directory. Nothing is trimmed, re-wrapped, or re-encoded, so
the judge reads precisely the line that was authored.

The gate, from the competition bundle: the output must be UTF-8
text of 1 to 280 characters, not only white space. Characters are
counted as Unicode code points, the way the gate counts them.

Standard library only. No network, no clock, no randomness, so
every run produces byte-identical output.

The output directory is ``--output-dir`` when given, otherwise
``$MAKEFUN_OUTPUT_DIR`` when set, otherwise ``/output``.

``--check`` only validates ``entry.txt`` against the gate and exits
without writing anything, so a bad line can be caught before a run.
``--self-test`` publishes twice into throwaway directories and
compares the bytes, proving the output is deterministic.

Exit codes: 0 success, 1 the entry fails the gate or the output
cannot be written, 2 a command-line argument is unusable.
"""

import argparse
import os
import sys
import tempfile

MIN_CHARS = 1
MAX_CHARS = 280
OUTPUT_NAME = "entry.txt"


def entry_path():
    """Path of the authored entry, next to this program."""
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, OUTPUT_NAME)


def read_entry():
    """Return the authored entry as bytes, or raise ValueError."""
    path = entry_path()
    try:
        with open(path, "rb") as handle:
            data = handle.read()
    except OSError as exc:
        raise ValueError("cannot read %s: %s" % (path, exc)) from exc
    return data


def check_gate(data):
    """Return the decoded text if the bytes pass the gate."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("entry is not valid UTF-8: %s" % exc) from exc
    if not MIN_CHARS <= len(text) <= MAX_CHARS:
        raise ValueError(
            "entry is %d characters; the gate allows %d to %d"
            % (len(text), MIN_CHARS, MAX_CHARS)
        )
    if not text.strip():
        raise ValueError("entry is only white space")
    if "\n" in text or "\r" in text:
        raise ValueError("entry must be a single line")
    return text


def output_dir(args):
    """Resolve the output directory from flag, env, or default."""
    if args.output_dir:
        return args.output_dir
    return os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")


def publish(data, directory):
    """Write the entry bytes atomically into the output directory."""
    os.makedirs(directory, exist_ok=True)
    target = os.path.join(directory, OUTPUT_NAME)
    handle, tmp = tempfile.mkstemp(dir=directory, prefix=".entry-")
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(data)
        os.replace(tmp, target)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return target


def self_test(data):
    """Publish twice into throwaway dirs; fail unless bytes match."""
    with tempfile.TemporaryDirectory() as first:
        publish(data, first)
        with open(os.path.join(first, OUTPUT_NAME), "rb") as handle:
            once = handle.read()
    with tempfile.TemporaryDirectory() as second:
        publish(data, second)
        with open(os.path.join(second, OUTPUT_NAME), "rb") as handle:
            twice = handle.read()
    if once != twice or once != data:
        raise ValueError("self-test: repeated publishes differ")
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Publish the make.fun grandma explanation."
    )
    parser.add_argument("--output-dir", help="where to write entry.txt")
    parser.add_argument(
        "--check", action="store_true", help="validate only, write nothing"
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="publish twice to temp dirs and compare",
    )
    args = parser.parse_args(argv)

    try:
        data = read_entry()
        text = check_gate(data)
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 1

    if args.check:
        print("entry ok: %d characters" % len(text))
        return 0

    if args.self_test:
        try:
            self_test(data)
        except ValueError as exc:
            print("error: %s" % exc, file=sys.stderr)
            return 1
        print("self-test ok: deterministic output")
        return 0

    try:
        target = publish(data, output_dir(args))
        with open(target, "rb") as handle:
            written = handle.read()
        if written != data:
            print(
                "error: read-back of %s differs from entry.txt" % target,
                file=sys.stderr,
            )
            return 1
    except OSError as exc:
        print("error: cannot write output: %s" % exc, file=sys.stderr)
        return 1
    print("wrote %s (%d characters)" % (target, len(text)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
