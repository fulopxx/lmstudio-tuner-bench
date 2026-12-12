# Requirement traceability check

[Magyar](traceability.hu.md)

Design of the script that checks the [requirements](requirements.md) and their links to the tests (roadmap task 25).
Its requirements are TR-01 to TR-12 in section 14 of the requirements.

**Design version:** 0.5 (2026-12-12). **State:** built: `tools/check_requirements.py`.

## 1. What is checked

The requirements document stays the only source. There is no database and no second list: the script reads the tables of
`docs/requirements.md` and `docs/requirements.hu.md` and the test files, and writes nothing into them.

| Data | Where it is | Values |
|---|---|---|
| Identifier | column ID | prefix and number, for example WEB-12; never reused |
| Lifecycle | start of the requirement text | active (no mark) or withdrawn ("Withdrawn on <date>: <reason>", in Hungarian "Visszavonva <date>") |
| Verification | column Verification | `test`, `live`, `review`, `measurement`; several separated by commas, the same words in the Hungarian document |
| Implementation | column State | ✅ 🧪 🟡 ⚪ —, defined in the requirements |
| Test link | a test file names the identifier | one identifier, a range such as "WEB-54 to WEB-56", or a test name such as `test_web_64_...` |

A row is never deleted. A requirement that is no longer needed is withdrawn and keeps its identifier.

Test files are the Python files under `tests/` and `web/tests/`, and the `*.test.*`, `*.spec.*` and `e2e/` files under
`web/frontend/` and `harness/`. A mention in a source file does not count. Only the prefixes that the requirements use are read, so
"SHA-256" is not a reference, and a mistyped prefix is not noticed. A range covers the numbers inside it; only its two
ends are checked as references.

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

The script is `tools/check_requirements.py`, standard library only.

| Command | Result |
|---|---|
| `python tools\check_requirements.py` | all rules, one line per finding with identifier and file |
| `... --base origin/main` | also compares the identifiers with that git ref |
| `... --next WEB` | the next free identifier of a prefix (highest number plus one) |
| `... --matrix` | requirement, verification, state and the test files that name it |
| `... --version` | the version of the script, equal to the design version above |

`tests/test_requirements.py` runs the rules with the other unit tests, so the existing CI job runs them too.

Two branches can take the same next identifier. The duplicate rule finds it when the branches meet.

## 5. When to run it

| When | What |
|---|---|
| Before adding a requirement | `--next <PREFIX>`; an identifier is not picked by hand |
| After changing a requirement or an identifier in a test, before the commit | the plain run, with no error |
| After moving rows or reorganizing requirement tables, before the merge | `--base origin/main` |
| When closing a task | `--matrix`: the requirements of the task that need a test name one |
| When a requirement is dropped | mark it "Withdrawn on <date>: <reason>"; do not delete the row |

The unit tests run the plain check, so CI does too. Neither runs `--base`: a removed identifier is found only when the
command is run by hand.

## 6. First run, 2026-12-12

The first run of the script found, and the same change fixed:

- WEB-170: an unescaped `|` shifted the cells of its row (escaped);
- a test comment named the withdrawn WEB-95 (reworded);
- WEB-33, WEB-152 and WEB-153: covered by a test that did not name them (identifier added);
- CR-04: verification `test` without an automated test (changed to `review`).

No error is left. The rows without a Verification column stay as warnings until roadmap task 26.

## 7. Changes of this design

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-12 | First design |
| 0.2 | 2026-12-12 | A test name is a link; the Hungarian `átnézés` is `review`; how prefixes and ranges are read |
| 0.3 | 2026-12-12 | When to run the check |
| 0.4 | 2026-12-12 | The harness tests are read too |
| 0.5 | 2026-12-12 | The verification words are English in both languages |

A change of a rule, a value or a command raises the version here and in the script, in the same commit.
