# Requirement traceability check

[Magyar](traceability.hu.md)

Design of the script that checks the [requirements](requirements.md) and their links to the tests (roadmap task 25).
Its requirements are TR-01 to TR-12 in section 14 of the requirements.

**Design version:** 0.1 (2026-12-12). **State:** designed, not built.

## 1. What is checked

The requirements document stays the only source. There is no database and no second list: the script reads the tables of
`docs/requirements.md` and `docs/requirements.hu.md` and the test files, and writes nothing into them.

| Data | Where it is | Values |
|---|---|---|
| Identifier | column ID | prefix and number, for example WEB-12; never reused |
| Lifecycle | start of the requirement text | active (no mark) or withdrawn ("Withdrawn on <date>: <reason>", in Hungarian "Visszavonva <date>") |
| Verification | column Verification | `test`, `live`, `review`, `measurement`; several separated by commas. The Hungarian document also uses `teszt`, `élő` and `mérés` |
| Implementation | column State | ✅ 🧪 🟡 ⚪ —, defined in the requirements |
| Test link | a test file names the identifier | one identifier, or a range such as "WEB-54 to WEB-56" |

A row is never deleted. A requirement that is no longer needed is withdrawn and keeps its identifier.

Test files are the Python files under `tests/` and `web/tests/`, and the `*.test.*`, `*.spec.*` and `e2e/` files under
`web/frontend/`. A mention in a source file does not count.

## 2. When a test is required

Every requirement says how it is verified, and only the verification `test` asks for an automated test.

| Verification | State | Test link |
|---|---|---|
| contains `test` | ✅ or 🧪 | required: at least one test names the identifier |
| contains `test` | 🟡 | missing link is a warning |
| contains `test` | ⚪ | not required yet |
| only `live`, `review` or `measurement` | any | not required; the note in the State column is the evidence |
| withdrawn | — | forbidden: a test must not name it |

A link shows that a test claims to cover the requirement, not that the test is good enough. That stays a review task.

## 3. Rules

An error makes the exit code 1; a warning is listed and does not.

| Rule | Level | Finds |
|---|---|---|
| Duplicate identifier | error | the same identifier in two rows of one document |
| Language pair | error | an identifier, verification or state that differs between English and Hungarian |
| Broken row | error | a row whose number of cells differs from its header |
| Unknown value | error | a verification or state outside the values of section 1 |
| Unknown reference | error | a test names an identifier that no row has |
| Withdrawn reference | error | a test names a withdrawn requirement |
| Missing test | error | a row that needs a test link (section 2) has none |
| Removed identifier | error | with `--base <git ref>`: an identifier of the base document is gone |
| Partial without test | warning | a 🟡 row with verification `test` and no link |
| No verification | warning | a row in a table without the Verification column (until roadmap task 26) |

## 4. Commands

The script will be `tools/check_requirements.py`, standard library only.

| Command | Result |
|---|---|
| `python tools\check_requirements.py` | all rules, one line per finding with identifier and file |
| `... --base origin/main` | also compares the identifiers with that git ref |
| `... --next WEB` | the next free identifier of a prefix (highest number plus one) |
| `... --matrix` | requirement, verification, state and the test files that name it |
| `... --version` | the version of the script, equal to the design version above |

`tests/test_requirements.py` runs the rules with the other unit tests, so the existing CI job runs them too.

Two branches can take the same next identifier. The duplicate rule finds it when the branches meet.

## 5. State of the documents on 2026-12-12

Counted by a one-off script with the reading rules of section 1; the real script may find slightly different numbers.

- 365 requirement rows; no duplicate identifier.
- 285 rows with verification `test`, 242 of them ✅ or 🧪. Without a test link: CR-04, WEB-33, WEB-64, WEB-71, WEB-152,
  WEB-153, WEB-158 and WEB-172.
- 47 rows without a Verification column.
- One broken row: WEB-170 has an unescaped `|` in its text, which shifts its cells.

Before the unit test can be switched on, the broken row and the eight missing links have to be settled: add the test or
the identifier, or change the verification with a reason.

## 6. Changes of this design

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-12 | First design |

A change of a rule, a value or a command raises the version here and in the script, in the same commit.
