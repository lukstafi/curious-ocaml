# Example coverage

`dune runtest` checks all twelve chapters and every project with a Dune test
rule. Listings that follow an MDX file reference must match their compiled
module source, and chapter assertions exercise those modules.
`scripts/check_book.py` rejects unclassified fences, unexplained skips and an
incorrect combined-manuscript order.

The chapters contain 829 OCaml blocks. 29 of them are skipped;
the rest are executed.

## Explicitly skipped OCaml blocks

Blocks are numbered within each source, in order of appearance.

| Source | Block | Reason |
|---|---:|---|
| `chapter2/README.md` | 1 | recalled list declaration; executable list examples appear earlier |
| `chapter3/README.md` | 1 | #install_printer and #trace are interactive toplevel directives with version-dependent output |
| `chapter3/README.md` | 2 | intentional stack overflow; the limit depends on the OCaml version and runtime settings |
| `chapter5/README.md` | 1 | weak type variables are numbered differently across compiler versions and sessions |
| `chapter5/README.md` | 2 | ill-typed on purpose; this is the program the value restriction rejects |
| `chapter5/README.md` | 3 | weak type variables are numbered differently across compiler versions and sessions |
| `chapter4/README.md` | 1 | #rectypes changes the type checker for the rest of the session |
| `chapter6/README.md` | 1 | writes a file into the current directory |
| `chapter6/README.md` | 2 | needs the Bogue GUI library and opens a window |
| `chapter11/README.md` | 1 | needs the Dynlink library and separately compiled plugin files |
| `chapter7/README.md` | 1 | rejected by the compiler; the wording of the error depends on the OCaml version |
| `chapter8/README.md` | 1 | intentionally ill-typed, the right-hand side is a bool |
| `chapter8/README.md` | 2 | schematic, the worker functions are not defined |
| `chapter8/README.md` | 3 | timing output varies between machines and runs |
| `chapter8/README.md` | 4 | starter code with holes for the reader to fill in |
| `chapter9/README.md` | 1 | uses the thread monad of Chapter 8, which is not loaded here |
| `chapter9/README.md` | 2 | `yield` is defined together with the scheduler in Section 9.6 |
| `chapter10/README.md` | 1 | requires the lwd library, which is not installed in the book's test environment |
| `chapter10/README.md` | 2 | requires the incremental library, which is not installed in the book's test environment |
| `chapter10/README.md` | 3 | requires the lwd library, which is not installed in the book's test environment |
| `chapter10/README.md` | 4 | requires the lwd library, which is not installed in the book's test environment |
| `chapter10/README.md` | 5 | requires the lwd library, which is not installed in the book's test environment |
| `chapter10/README.md` | 6 | requires the lwd library, which is not installed in the book's test environment |
| `chapter10/README.md` | 7 | requires the lwd library, which is not installed in the book's test environment |
| `chapter10/README.md` | 8 | requires the Bogue GUI library and a display |
| `chapter10/README.md` | 9 | requires the Bogue GUI library and a display |
| `chapter10/README.md` | 10 | opens a window; requires the Bogue GUI library and a display |
| `chapter10/README.md` | 11 | requires the lwd library, which is not installed in the book's test environment |
| `chapter12/README.md` | 1 | intentionally ill-typed; the error text depends on the compiler version |

The eleven skipped blocks of Chapter 10 are library-specific versions (Lwd,
Incremental, Bogue) of code whose headless equivalents in the same chapter are
executed. They type-check against hand-written stand-ins for those libraries;
they have not been run against the real libraries. The same holds for the Bogue
drawing block of Chapter 6.

## Other non-executed blocks

Blocks tagged `text` are grammars, equations in program notation, hand
derivations, commands to run manually, historical transcripts, signatures
displayed for reading, or incomplete exercise inputs. In particular Chapter 2's
direct isomorphism attempt is an intentional missing-case counterexample, its
connection record is an exercise input with external placeholder types, and its
`work/get_plan` pattern example illustrates scope without those application
definitions. Chapter 3's hand derivations are `text`; its reducer's traces of
the same rules are executed.

Historical lecture files, alternate `README.claude.md`/`README.codex.md` drafts,
and old standalone `Lec*.ml` and `chapter11/*.ml` examples are preserved but are
not current book tests; several still contain defects that the chapters have
fixed. The historical graphical executable is an explicit `gui` profile target
with Bogue/Lwd/Incremental dependencies. It is not counted as passing the
headless game equivalence suite; its porting requirements are in
`projects/gui/README.md`.
