#!/usr/bin/env python3
"""Conservative static checks for common shell heredocs.

This is deliberately not a full shell parser. It recognizes heredoc operators
outside simple single/double quotes and comments, then consumes bodies in shell
source order. For complex shell grammar, pair it with the target shell's -n.
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass
class HereDoc:
    delimiter: str
    strip_tabs: bool
    line: int


# A delimiter word after shell quote removal. This accepts the common forms:
# EOF, 'EOF', "EOF", E'OF' (the latter is not fully ANSI-C decoded).
WORD_RE = re.compile(r"(?:'[^']*'|\"(?:\\.|[^\"])*\"|\\.|[^\s;&|()<>{}])+" )


def parse_delimiter(src: str, pos: int) -> tuple[str, int] | None:
    """Read a simple shell word and remove ordinary quote syntax."""
    i = pos
    out: list[str] = []
    while i < len(src):
        c = src[i]
        if c.isspace() or c in ";&|()<>{}":
            break
        if c == "'":
            end = src.find("'", i + 1)
            if end < 0:
                return None
            out.append(src[i + 1:end])
            i = end + 1
        elif c == '"':
            i += 1
            while i < len(src) and src[i] != '"':
                if src[i] == "\\" and i + 1 < len(src):
                    # In double quotes, backslash is special only before $, `, ", \\, newline.
                    nxt = src[i + 1]
                    if nxt in '$`"\\':
                        out.append(nxt)
                    else:
                        out.extend(("\\", nxt))
                    i += 2
                else:
                    out.append(src[i])
                    i += 1
            if i >= len(src):
                return None
            i += 1
        elif c == "\\":
            if i + 1 >= len(src):
                return None
            out.append(src[i + 1])
            i += 2
        else:
            out.append(c)
            i += 1
    if i == pos or not out:
        return None
    return "".join(out), i


def scan_declarations(line: str, line_no: int) -> list[HereDoc]:
    """Find << and <<- declarations outside basic quoting/comment contexts."""
    found: list[HereDoc] = []
    i = 0
    quote: str | None = None
    while i < len(line):
        c = line[i]
        if quote == "'":
            if c == "'": quote = None
            i += 1
            continue
        if quote == '"':
            if c == "\\": i += 2; continue
            if c == '"': quote = None
            i += 1
            continue
        if c == "#" and (i == 0 or line[i - 1].isspace()):
            break
        if c in "'\"":
            quote = c
            i += 1
            continue
        if line.startswith("<<<", i):
            i += 3
            continue
        if line.startswith("<<", i):
            j = i + 2
            strip_tabs = False
            if j < len(line) and line[j] == "-":
                strip_tabs = True
                j += 1
            # Bash's <<\ is not a delimiter; reject here rather than guess.
            while j < len(line) and line[j] in " \t":
                j += 1
            parsed = parse_delimiter(line, j)
            if parsed is None:
                # Process substitution / unusual syntax can be ambiguous.
                i += 2
                continue
            delimiter, end = parsed
            found.append(HereDoc(delimiter, strip_tabs, line_no))
            i = end
            continue
        i += 1
    return found


def check(path: Path) -> tuple[list[str], list[str]]:
    raw = path.read_bytes()
    errors: list[str] = []
    warnings: list[str] = []
    if raw.startswith(b"\xef\xbb\xbf"):
        warnings.append("file begins with UTF-8 BOM; remove it for portable shell scripts")
    if b"\x00" in raw:
        errors.append("NUL byte found in script")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        return [f"script is not valid UTF-8 ({exc}); inspect encoding explicitly"], warnings

    lines = text.splitlines(keepends=True)
    pending: list[HereDoc] = []
    body_mode = False
    for idx, rawline in enumerate(lines, 1):
        # splitlines retains CR in CRLF lines only after stripping newline below
        line = rawline.rstrip("\n")
        if line.endswith("\r"):
            line = line[:-1]
            if pending or body_mode:
                warnings.append(f"line {idx}: CRLF line ending inside/around heredoc; verify bytes delivered to target shell")
        if body_mode:
            hd = pending[0]
            candidate = line
            if hd.strip_tabs:
                candidate = candidate.lstrip("\t")
            if candidate == hd.delimiter:
                pending.pop(0)
                if not pending:
                    body_mode = False
            else:
                # A line that differs only by leading spaces is a common broken terminator.
                if candidate.strip(" \t") == hd.delimiter and not hd.strip_tabs:
                    errors.append(f"line {idx}: terminator {hd.delimiter!r} has leading whitespace; closing delimiter must start at column 1")
            continue

        declarations = scan_declarations(line, idx)
        if declarations:
            pending.extend(declarations)
            # Shell begins the first body after the command's physical newline.
            body_mode = True

    for hd in pending:
        errors.append(f"line {hd.line}: heredoc delimiter {hd.delimiter!r} has no matching terminator before end of file")

    # Flag non-ASCII whitespace anywhere in a delimiter-looking line; body content
    # itself may legitimately contain Unicode, so this remains a warning.
    for idx, line in enumerate(text.splitlines(), 1):
        if any(ch in line for ch in ("\u00a0", "\u3000", "\u200b", "\ufeff")):
            warnings.append(f"line {idx}: non-ASCII whitespace/format character present; inspect whether it affects a delimiter")

    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", type=Path, help="shell script to inspect")
    args = parser.parse_args()
    if not args.script.is_file():
        print(f"ERROR: file not found: {args.script}", file=sys.stderr)
        return 2
    errors, warnings = check(args.script)
    for item in errors:
        print(f"ERROR: {item}")
    for item in warnings:
        print(f"WARNING: {item}")
    if errors:
        print(f"FAIL: {len(errors)} error(s), {len(warnings)} warning(s)")
        return 1
    print(f"PASS: no supported heredoc errors detected ({len(warnings)} warning(s))")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
