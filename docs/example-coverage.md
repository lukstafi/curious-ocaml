# Example coverage

`dune runtest` checks all thirteen chapters and every project with a Dune test
rule. Listings that follow an MDX file reference must match their compiled
module source, and chapter assertions exercise those modules.
`scripts/check_book.py` rejects unclassified fences, unexplained skips and an
incorrect combined-manuscript order.

The chapters contain 1045 OCaml blocks. 21 of them are skipped;
the rest are executed, or are listings kept identical to a compiled source.

## Explicitly skipped OCaml blocks

Blocks are numbered within each source, in order of appearance.

| Source | Block | Reason |
|---|---:|---|
| `chapter2/README.md` | 1 | recalled list declaration; executable list examples appear earlier |
| `chapter3/README.md` | 1 | #install_printer and #trace are interactive toplevel directives with version-dependent output |
| `chapter3/README.md` | 2 | intentional stack overflow; the limit depends on the OCaml version and runtime settings |
| `chapter4/README.md` | 1 | weak type variables are numbered differently across compiler versions and sessions |
| `chapter4/README.md` | 2 | ill-typed on purpose; this is the program the value restriction rejects |
| `chapter4/README.md` | 3 | weak type variables are numbered differently across compiler versions and sessions |
| `chapter4/README.md` | 4 | ill-typed on purpose; Add does not accept a bool exp |
| `chapter4/README.md` | 5 | ill-typed on purpose; without an annotation the clauses force one index |
| `chapter4/README.md` | 6 | ill-typed on purpose; 'a. permits polymorphic recursion but no refinement |
| `chapter4/README.md` | 7 | ill-typed on purpose; the existential type would escape its scope |
| `chapter5/README.md` | 1 | #rectypes changes the type checker for the rest of the session |
| `chapter6/README.md` | 1 | writes a file into the current directory |
| `chapter7/README.md` | 1 | needs the Dynlink library and separately compiled plugin files |
| `chapter8/README.md` | 1 | rejected by the compiler; the wording of the error depends on the OCaml version |
| `chapter9/README.md` | 1 | intentionally ill-typed, the right-hand side is a bool |
| `chapter9/README.md` | 2 | schematic, the worker functions are not defined |
| `chapter9/README.md` | 3 | timing output varies between machines and runs |
| `chapter9/README.md` | 4 | starter code with holes for the reader to fill in |
| `chapter10/README.md` | 1 | uses the thread monad of Chapter 9, which is not loaded here |
| `chapter10/README.md` | 2 | `yield` is defined together with the scheduler in Section 10.6 |
| `chapter13/README.md` | 1 | intentionally ill-typed; the error text depends on the compiler version |

## Code that needs Lwd, Incremental or Bogue

The library-specific listings of Chapters 11 and 12 and the Bogue drawing code
of Chapter 6 are includes of the compiled modules in `projects/gui/`. Those modules
and their tests are built only where the libraries are installed; elsewhere dune
substitutes empty stand-ins, so the core suite and CI need no graphical stack.
With the libraries present, `dune runtest` drives the Lwd and Incremental games
against the shared recorded trace and the seeded traces, checks the tick and
cutoff behaviour, and renders the Bogue boards off screen with pixel checks. The
windowed entry points (`run_bogue`, `draw_to_screen`, the two programs) and
pointer input are compiled but not executed by any test. CI does not install the
three libraries, so this second suite runs only on a machine that has them.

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
and old standalone `Lec*.ml` and `chapter7/*.ml` examples are preserved but are
not current book tests; several still contain defects that the chapters have
fixed. The historical graphical executable `chapter11/chapter10.ml` is an
explicit `gui` profile target with the second edition's continuous physics; it
is not part of either suite.
