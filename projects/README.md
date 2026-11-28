# Projects

Run all maintained examples and laws with `dune runtest` from the repository root.
Compiled source excerpts in the chapters are synchronized by MDX with these files.
The projects separate reusable implementations from chapter-local experiments.

| Project | Chapters | Main purpose |
|---|---|---|
| [Expressions](expressions/expr.ml) | 3, 6, 7, 13 | Direct, CPS, machine and fold evaluators; capture-avoiding substitution |
| [Expression notation and reduction](expressions/notation.ml) | 3 | `Notation`, `Reduction`, `Tracing` and `Symbolic`: printer, small-step reducer, tracing evaluator and symbolic derivative, each with law tests |
| [Lambda calculus](expressions/lambda.ml) | 5 | De Bruijn terms, two reduction strategies and fuel; the chapter runs every encoding on it |
| [Lambda workbench](lambda/README.md) | 5 | `Lambda_terms` and `Lambda_encodings`: writing, printing and running terms, and the encodings with OCaml encoders and decoders |
| [Type inference](inference/README.md) | 4 | Unifier with occurs check, constraint generation and solving, and type inference for a small language |
| [Maps](maps/README.md) | 4 | Red-black tree map with insertion and deletion, checked against its invariants |
| [Parsing](expressions/parser.ml) | 7 | Full-input S-expression parsing and printer round trips |
| [Honey Islands](honey/README.md) | 6, 9 | Four solvers, exhaustive subset oracle and SVG drawing |
| [Automatic differentiation](autodiff/autodiff.ml) | 6 | Dual numbers and forward mode as a fold, tested against the symbolic derivative |
| [Streams](streams/scoped.ml) | 8 | Scoped readers and cleanup after early termination; the chapter builds its file streams on it |
| [Numerical approximation](numerical/README.md) | 8 | Finite polynomial operations and a stated Taylor error bound |
| [Choices](choices/search.ml) | 9 | Search syntax interpreted as all, first and count, within the monads chapter |
| [Probability](probability/README.md) | 9, 10 | Finite reference enumeration, weighting and replay; the `filtering` library (hidden Markov model, tracked particles, log weights) where particle filtering pays |
| [Effects](effects/README.md) | 10 | Owned scheduler and monadic scripts using the same behavior tests |
| [Datalog](datalog/README.md) | 11 | Naive and semi-naive evaluation of Datalog, tested against each other |
| [Signal engine](reactive/signal.ml) | 11, 12 | The pull-based incremental engine `Signal` and tests of its four promises |
| [Reactive game](reactive/README.md) | 12 | One transition and trace across three interpreters |
| [Figure data](figures/README.md) | 3, 9, 12 | Executable data for evaluator, search, and game diagrams |
| [Plugins](plugins/README.md) | 7 | Separately compiled dynamic extension and failure cases |
| [GUI and incremental libraries](gui/README.md) | 6, 11, 12 | Bogue, Lwd and Incremental code of the chapters; built and tested when those packages are installed |

The second edition's larger examples that the third edition had moved here
(symbolic differentiation, type inference, pipes and pretty printing, zippers,
optics and codensity) are part of the chapters again: Chapters 3, 4, 8, 11 and 13 respectively.
The [GUI project](gui/README.md) is the only one with optional dependencies:
without `bogue`, `lwd` and `incremental` its core modules are still built and
tested, and the rest is skipped.
