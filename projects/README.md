# Projects

Run all maintained examples and laws with `dune runtest` from the repository root.
Compiled source excerpts in the chapters are synchronized by MDX with these files.
The projects separate reusable implementations from chapter-local experiments.

| Project | Chapters | Main purpose |
|---|---|---|
| [Expressions](expressions/expr.ml) | 3, 6, 11, 12 | Direct, CPS, machine and fold evaluators; capture-avoiding substitution |
| [Lambda calculus](expressions/lambda.ml) | 4 | De Bruijn terms, two reduction strategies and fuel; the chapter runs every encoding on it |
| [Parsing](expressions/parser.ml) | 11 | Full-input S-expression parsing and printer round trips |
| [Honey Islands](honey/README.md) | 6, 8 | Four solvers, exhaustive subset oracle and SVG drawing |
| [Choices](choices/search.ml) | 8 | Search syntax interpreted as all, first and count, within the monads chapter |
| [Streams](streams/scoped.ml) | 7 | Scoped readers and cleanup after early termination; the chapter builds its file streams on it |
| [Numerical approximation](numerical/README.md) | 7 | Finite polynomial operations and a stated Taylor error bound |
| [Effects](effects/README.md) | 9 | Owned scheduler and monadic scripts using the same behavior tests |
| [Probability](probability/README.md) | 8, 9 | Finite reference enumeration, weighting and replay |
| [Reactive game](reactive/README.md) | 10 | One transition and trace across three interpreters |
| [Figure data](figures/README.md) | 3, 8, 10 | Executable data for evaluator, search, and game diagrams |
| [Plugins](plugins/README.md) | 11 | Separately compiled dynamic extension and failure cases |
| [GUI and incremental libraries](gui/README.md) | 6, 10 | Bogue, Lwd and Incremental code of the chapters; built and tested when those packages are installed |

The second edition's larger examples that the third edition had moved here
(symbolic differentiation, type inference, pipes and pretty printing, zippers,
optics and codensity) are part of the chapters again: Chapters 3, 5, 7, 10 and
12 respectively.
The [GUI project](gui/README.md) is the only one with optional dependencies:
without `bogue`, `lwd` and `incremental` its core modules are still built and
tested, and the rest is skipped.
