"""Requirement traceability check: the requirement tables of docs/requirements.md and docs/requirements.hu.md against
each other and against the test files. Design, rules and commands: docs/traceability.md (requirements TR-01 to TR-12).

  python tools/check_requirements.py                     # all rules; exit code 1 on an error
  python tools/check_requirements.py --base origin/main  # also: no identifier of that git ref is gone
  python tools/check_requirements.py --next WEB          # the next free identifier of a prefix
  python tools/check_requirements.py --matrix            # requirement, verification, state, tests
  python tools/check_requirements.py --version

Standard library only. It reads the documents and the tests and writes nothing.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

VERSION = "0.3"  # the design version of docs/traceability.md (TR-12)

ROOT = Path(__file__).resolve().parent.parent
DOCS = {"en": "docs/requirements.md", "hu": "docs/requirements.hu.md"}
TEST_FOLDERS = ("tests", "web/tests")  # every Python file
FRONTEND = "web/frontend"              # *.test.*, *.spec.* and e2e/ only

ID_CELL = re.compile(r"([A-Z]{2,4})-(\d+)$")
ID_HEADERS = ("ID", "Azonosító")
VERIFICATION_HEADERS = ("Verification", "Ellenőrzés")
STATE_HEADERS = ("State", "Állapot")
VERIFICATIONS = {"test": "test", "live": "live", "review": "review", "measurement": "measurement",
                 "teszt": "test", "átnézés": "review", "élő": "live", "mérés": "measurement"}
STATES = ("✅", "🧪", "🟡", "⚪", "—")
WITHDRAWN = ("Withdrawn", "Visszavonva")
MENTION = re.compile(r"\b([A-Z]{2,4})-(\d+)\b(?:\s*(?:to|–|\.\.)\s*(?:\1-)?(\d+)\b)?")
TEST_NAME = re.compile(r"\btest_([a-z]{2,4})_(\d+)_")  # test_web_64_... names WEB-64


def cells(line: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]


def key_of(identifier: str) -> tuple[str, int]:
    prefix, number = identifier.split("-")
    return prefix, int(number)


def parse(text: str) -> list[dict]:
    """The requirement rows of a document: the rows with an identifier in tables whose first column is the ID."""
    rows, header = [], None
    for number, line in enumerate(text.splitlines(), 1):
        if not line.startswith("|"):
            header = None
            continue
        values = cells(line)
        if header is None:
            header = values
            continue
        if not header or header[0] not in ID_HEADERS or not values or not ID_CELL.match(values[0]):
            continue
        named = dict(zip(header, values))
        verification = next((named.get(h, "") for h in VERIFICATION_HEADERS if h in header), None)
        state = next((named.get(h, "") for h in STATE_HEADERS if h in header), None)
        rows.append({"id": values[0], "line": number, "broken": len(values) != len(header),
                     "withdrawn": len(values) > 1 and values[1].startswith(WITHDRAWN),
                     "verification": verification, "state": state})
    return rows


def verifications(row: dict) -> tuple[set[str], list[str]]:
    """The verification values of a row in English, and those that are not defined."""
    words = [w.strip() for w in (row["verification"] or "").split(",")]
    return {VERIFICATIONS[w] for w in words if w in VERIFICATIONS}, [w for w in words if w not in VERIFICATIONS]


def state_of(row: dict) -> str | None:
    return next((s for s in STATES if (row["state"] or "").startswith(s)), None)


def test_files(root: Path) -> list[Path]:
    found = [p for folder in TEST_FOLDERS for p in (root / folder).rglob("*.py")]
    for p in (root / FRONTEND).rglob("*"):
        parts = p.relative_to(root / FRONTEND).parts
        if "node_modules" in parts or "dist" in parts or p.suffix not in (".ts", ".tsx", ".js", ".jsx"):
            continue
        if ".test." in p.name or ".spec." in p.name or parts[0] == "e2e":
            found.append(p)
    return sorted(found)


def mentions(root: Path) -> dict[tuple[str, int], dict[str, bool]]:
    """(prefix, number) -> {test file: named by itself}. The numbers inside a range are not "by itself": a range may
    span numbers that no requirement has, or a withdrawn one."""
    found: dict[tuple[str, int], dict[str, bool]] = {}
    for path in test_files(root):
        name = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        spans = [(m[1], int(m[2]), int(m[3] or m[2])) for m in MENTION.finditer(text)]
        spans += [(m[1].upper(), int(m[2]), int(m[2])) for m in TEST_NAME.finditer(text)]
        for prefix, first, last in spans:
            for number in range(first, last + 1):
                files = found.setdefault((prefix, number), {})
                files[name] = files.get(name, False) or number in (first, last)
    return found


def read(root: Path, lang: str) -> list[dict]:
    return parse((root / DOCS[lang]).read_text(encoding="utf-8"))


def check(root: Path = ROOT, base_text: str | None = None) -> tuple[list[str], list[str]]:
    """(errors, warnings). `base_text` is the English document of an earlier state (--base)."""
    errors, warnings = [], []
    documents = {lang: read(root, lang) for lang in DOCS}
    by_id = {}
    for lang, rows in documents.items():
        by_id[lang] = {}
        for row in rows:
            where = f"{row['id']} ({DOCS[lang]}:{row['line']})"
            if row["id"] in by_id[lang]:
                errors.append(f"{where}: duplicate identifier, first at line {by_id[lang][row['id']]['line']}")
                continue
            by_id[lang][row["id"]] = row
            if row["broken"]:
                errors.append(f"{where}: broken row, the number of cells differs from the header (unescaped `|`?)")
                continue
            if row["verification"] is None:
                if lang == "en":
                    warnings.append(f"{where}: no verification column")
            elif verifications(row)[1]:
                errors.append(f"{where}: unknown verification '{row['verification']}'")
            if state_of(row) is None:
                errors.append(f"{where}: unknown state '{(row['state'] or '')[:20]}'")

    en, hu = by_id["en"], by_id["hu"]
    for identifier in sorted(set(en) ^ set(hu), key=key_of):
        errors.append(f"{identifier}: only in {DOCS['en' if identifier in en else 'hu']}")
    for identifier in sorted(set(en) & set(hu), key=key_of):
        a, b = en[identifier], hu[identifier]
        if a["broken"] or b["broken"]:
            continue
        different = [name for name, left, right in (
            ("verification", verifications(a)[0], verifications(b)[0]), ("state", state_of(a), state_of(b)),
            ("withdrawal", a["withdrawn"], b["withdrawn"])) if left != right]
        if different:
            errors.append(f"{identifier}: {', '.join(different)} differs between the languages")

    named = mentions(root)
    known = {key_of(i): i for i in en}
    prefixes = {prefix for prefix, _ in known}
    for key, files in sorted(named.items()):
        direct = sorted(f for f, by_itself in files.items() if by_itself)
        if not direct or key[0] not in prefixes:  # "UTF-8" or "SHA-256" is not a requirement
            continue
        if key not in known:
            errors.append(f"{key[0]}-{key[1]:02d}: no requirement has this identifier, named by {', '.join(direct)}")
        elif en[known[key]]["withdrawn"]:
            errors.append(f"{known[key]}: withdrawn, but named by {', '.join(direct)}")

    for identifier, row in en.items():
        if row["broken"] or row["withdrawn"] or key_of(identifier) in named or "test" not in verifications(row)[0]:
            continue
        where = f"{identifier} ({DOCS['en']}:{row['line']})"
        if state_of(row) in ("✅", "🧪"):
            errors.append(f"{where}: verified by test, but no test names it")
        elif state_of(row) == "🟡":
            warnings.append(f"{where}: partly implemented, no test names it")

    if base_text is not None:
        gone = {row["id"] for row in parse(base_text)} - set(en)
        errors += [f"{i}: in the base document, but gone now (withdraw, do not delete)" for i in sorted(gone, key=key_of)]
    return errors, warnings


def next_identifier(prefix: str, root: Path = ROOT) -> str:
    numbers = [key_of(r["id"])[1] for lang in DOCS for r in read(root, lang) if key_of(r["id"])[0] == prefix]
    return f"{prefix}-{max(numbers, default=0) + 1:02d}"


def matrix(root: Path = ROOT) -> list[str]:
    named = mentions(root)
    lines = []
    for row in read(root, "en"):
        verification = "withdrawn" if row["withdrawn"] else ", ".join(sorted(verifications(row)[0])) or "-"
        files = ", ".join(sorted(named.get(key_of(row["id"]), {}))) or "-"
        lines.append(f"{row['id']}\t{verification}\t{state_of(row) or '?'}\t{files}")
    return lines


def text_at(ref: str, root: Path = ROOT) -> str:
    done = subprocess.run(["git", "show", f"{ref}:{DOCS['en']}"], cwd=root, capture_output=True, text=True,
                          encoding="utf-8")
    if done.returncode:
        raise ValueError(f"cannot read {DOCS['en']} at '{ref}': {done.stderr.strip()}")
    return done.stdout


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Checks the requirements and their links to the tests.")
    parser.add_argument("--base", metavar="REF", help="also report identifiers of this git ref that are gone")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--next", metavar="PREFIX", help="print the next free identifier of a prefix")
    action.add_argument("--matrix", action="store_true", help="print requirement, verification, state and tests")
    parser.add_argument("--version", action="version", version=VERSION)
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # state icons on a cp1250 console
    if args.next:
        print(next_identifier(args.next.upper()))
        return 0
    if args.matrix:
        print("\n".join(matrix()))
        return 0
    try:
        base_text = text_at(args.base) if args.base else None
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    errors, warnings = check(ROOT, base_text)
    for line in warnings:
        print("warning:", line)
    for line in errors:
        print("error:", line)
    print(f"{len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
