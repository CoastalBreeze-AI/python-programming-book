# Python Programming: Foundations, Algorithms, and Practice — Code

The code for *Python Programming: Foundations, Algorithms, and Practice*, by Kevin A. Lee, PhD, Book 1 of the Computer Science Series. The book teaches Python, data structures, and algorithms by building a small library, `tinykit`, from scratch with only the standard library, and using it to run the back office of a simulated video-streaming service: its billing, records, support desk, payments, viewing events, and delivery network.

This repository matches the **first printing, 2026**. Corrections are listed in [ERRATA.md](ERRATA.md).

## What's here

| Item | Contents |
|---|---|
| `tinykit/` | The complete library: 18 modules and an empty `__init__.py`. The book prints each module in its listings (Appendix A, Section A.3, has the table of listings), sometimes with a `# ... omitted:` line where code is left out; this folder has every line. The company simulator, `data.py`, isn't printed at all (Appendix C) |
| `tests/` | The library's tests, one file per chapter from 2 to 16, plus `test_appc.py` for the simulator of Appendix C (Appendix A, Section A.4) |
| `labs/` | Each chapter's lab listings that aren't module code, as one runnable script per chapter (Chapters 2 to 16), generated from the chapter |
| `demos/` | Each chapter's script listings outside the lab section, as one runnable script per chapter, generated from the chapter. Interactive `>>>` sessions aren't included; type those yourself. Chapter 2 has only sessions, so it has no script. `demos/separate/` holds nine listings that are files of their own, including those that stop with an error on purpose |
| `advanced/ch07_nfa.py` | The backtracking-free regular expression matcher of Chapter 7's Advanced section, as a standalone script |
| `pyproject.toml` | The package metadata built in Section 15.9, with the `tinykit` command |
| `diagrams/` | The book's 63 diagrams as SVG files, one per figure (`chNN/figNN_MM.svg` is Figure N.M). They're part of the book, not the code: see License below |
| `CHECKSUMS.txt` | The SHA-256 hash of every file in `tinykit/` |
| `ERRATA.md` | Corrections to the book and the code |

**Download it and use it.** `tinykit/` here is the finished library, so you don't need to type any module. The labs teach by having you read each module beside its listings, run the tests, break things on purpose to see what fails, and extend the code (Appendix A, Section A.3). Typing is optional: the first task of each lab suggests one short piece to type or write yourself, and the tests check it. Keep an untouched copy, so that you can go back to it after you change a module.

## Quick start

You need **Python 3.12 or newer** (the book was tested on CPython 3.14.6). Nothing else: every listing uses only the standard library.

No Git? On this page, choose **Code**, then **Download ZIP**, and unzip it. Otherwise, clone the repository:

```text
git clone https://github.com/coastalbreeze-ai/python-programming-book.git
cd python-programming-book
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
```

On Windows, run Python as `python -X utf8`, or set `$env:PYTHONUTF8 = "1"`, so that accented customer names print correctly (Appendix A, Section A.2).

**Run the tests** from this folder:

```text
python -m unittest discover -s tests      # all 298 tests
python -m unittest tests.test_ch05        # one chapter's tests
```

**Run a lab script** from this folder. Each script puts this folder on Python's path itself, so `tinykit` imports from anywhere:

```text
python -X utf8 labs/ch02_starting_tinykit_lab.py
```

Most take a few seconds. Chapter 11's generates 200,000 viewing events, about a minute, and caches them in `out/`; Chapter 16's starts worker processes and a local web server on 127.0.0.1, about half a minute. Chapter 15's ends with a `unittest` run whose failing test is the point of Listing 15.23, so it exits with status 1 by design. Only Chapter 11's writes a file (`out/events.jsonl`, about 25 MB, ignored by Git); run it from a scratch folder if you'd rather keep this one clean.

**Run a chapter's demonstrations** from this folder:

```text
python -X utf8 demos/ch12_demo.py
```

They print the output shown in the book, and most take a few seconds. Chapter 11's takes about a minute and writes `out/events.jsonl`, as its lab script does. The files in `demos/separate/` say at the top how to run each one, and which of them fail on purpose.

**Try the command-line tool** of Chapter 15:

```text
python -X utf8 -m tinykit.cli summary
```

It prints:

```text
customers     2,000   (1,058 active)
invoices     30,060   (407 unpaid)
tickets       8,073
invoiced      $1,628,597.85
```

Run your own scripts from this folder, next to `tinykit`, or set `PYTHONPATH` to it (Appendix A, Section A.5). 

Printed numbers should match the book exactly, except timings, memory sizes, and anything that depends on string hashing, which Python randomizes on each run (Appendix A, Section A.6).

## Checking `data.py`

The simulator generates every record the book uses, so a changed copy changes every number. Its SHA-256 hash must be the one printed in Appendix C, Section C.10:

```text
a6a74ecbcaa6fcb0944840e95d83a2d4a2d94347248f85fe85f55ee6a0ec5784
```

Check it with `sha256sum tinykit/data.py` (Linux), `shasum -a 256 tinykit/data.py` (macOS), or `(Get-FileHash tinykit\data.py).Hash` (Windows PowerShell). Chapter 8 shows how to compute the hash in Python. To check every file in the library, run `sha256sum -c CHECKSUMS.txt`. The repository's `.gitattributes` stops Git from converting line endings, which would change the hashes.

## The series

| # | Book | Code |
|---|---|---|
| 1 | *Python Programming: Foundations, Algorithms, and Practice* | this repository |
| 2 | *Data Science: Foundations, Algorithms, and Practice* | [data-science-book](https://github.com/coastalbreeze-ai/data-science-book) |
| 3 | *Machine Learning: Foundations, Algorithms, and Practice* | [machine-learning-book](https://github.com/coastalbreeze-ai/machine-learning-book) |
| 4 | *Agentic AI: Foundations, Architectures, and Systems* | [agentic-ai-book](https://github.com/coastalbreeze-ai/agentic-ai-book) |

Every Python feature the later books' labs use is taught in this one first.

## What's not here

The solutions manual, graded labs, exam materials, slides, and other instructor materials are not in this repository. Instructors can ask about them by email at [instructors@coastalbreeze.ai](mailto:instructors@coastalbreeze.ai).

## License

The code in this repository is released under the [MIT License](LICENSE), copyright 2026 Kevin A. Lee. The book's text is not covered by that license; it remains under the book's copyright, all rights reserved. The diagrams in `diagrams/` are part of the book too: they are copyright 2026 Kevin A. Lee, all rights reserved, and not covered by the MIT License.
