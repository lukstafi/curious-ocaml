![Curious OCaml](Curious_OCaml-cover.jpg){.cover-image}

::: {.illustrator-credit}
*Original illustrations: Gemini 3 Nano Banana. Chapter art for Chapters 6
and 12 and the scenes in Chapters 4, 12 and 13: OpenAI image generation.
Chapter art for Chapter 8 and the other scenes: Gemini image generation.
Technical diagrams: GPT-6 Astra and Claude Fable 5.2.*
:::

## About this book

*Curious OCaml* invites you to explore programming through the lens of types, logic, and algebra. OCaml rewards curiosity: its type system catches errors before your code runs, its functional style encourages clear thinking about how data is transformed, and its mathematical foundations connect programming with logic. A pair can be a proof of a conjunction. A tree with a hole can describe an editing position. An evaluator can become a machine by turning its continuations into data. This book follows such constructions in OCaml, asking each time what a representation preserves and how we can check that claim.

The book is intended for three audiences:

- **New to programming:** ambitious students in areas with formal rigor, such as mathematics, computer science, philosophy or linguistics.
- **Intermediate:** OCaml programmers who want to see the ideas behind the language they use.
- **Advanced:** experienced programmers who are new to functional programming.

It grew out of a university course, and it keeps the shape of one: each chapter builds its subject from the ground up, works through examples, and ends with exercises. The programs in the text are run every time the book is built, so what you read is what OCaml does.

### This edition

The second edition was a full textbook of twelve chapters. The third edition reorganized it around **representations, interpreters, and laws**: one small expression language carried through evaluation, folds, binding, parsing and extension; search and probability programs compared against reference models; ownership and cleanup made part of what an effects program means; tested, separately compiled modules behind the listings. It was also far shorter, and much of the second edition's teaching and several of its topics were left out.

This fourth edition merges the two. Every topic and exercise of the second edition is back, explained at textbook length, and it stands on the third edition's foundations: the corrected programs, the shared examples, the stated hypotheses and the executable checks. The book also has many more pictures. More than a hundred diagrams now show the structures the text talks about, drawn from the same values the programs compute.

This edition also adds material that neither earlier edition had. Part I now covers exceptions and mutable state, generalized algebraic data types, a small type-inference program, and deletion from a red-black tree. Chapter 6 differentiates expressions automatically with a fold, Chapter 10 has a model where particle filtering pays for itself, and Chapter 11 ends with the semi-naive evaluation of Datalog. The old chapter on zippers and reactive programming is now two chapters: one on zippers and incremental computing, one on functional reactive programming.

### Edition credits

Each edition builds on the preceding work:

- **First edition:** Lukasz Stafiniak, Claude Opus 4.5, and GPT-5.2.
- **Second edition:** Claude Opus 4.6 and GPT-5.3-Codex.
- **Third-edition rewrite:** GPT-6 Astra.
- **Fourth-edition merge:** Claude Fable 5.2.
- **Original illustrations:** Gemini 3 Nano Banana.
- **Chapter art for Chapters 6 and 12, and the scenes in Chapters 4, 12 and 13:** OpenAI image generation.
- **Chapter art for Chapter 8, and the scenes in the other ten chapters:** Gemini image generation.
- **Technical diagrams:** GPT-6 Astra (five, from the third edition) and Claude Fable 5.2.

### Choose a route

The book is read front to back, in four parts:

| Part | Chapters | Question |
|---|---|---|
| I. Reasoning about programs | 1, 2, 3, 4; optional 5 | What does a program mean, and which laws does it satisfy? |
| II. Representations and interpreters | 6, 7 | What changes when the same language gets a new representation? |
| III. Computation over time and choices | 8, 9, 10, 11, 12 | Who chooses, when does work happen, and who owns suspended work? |
| IV. Mathematical synthesis | 13 | Which constructions have universal properties, under which hypotheses? |

- **Mathematically mature novice:** start with the first session in Chapter 1 and follow Part I in order. Do the practice exercises before the proofs. Loading a file, reading a type error and inspecting a value are part of the course.
- **Experienced programmer new to OCaml:** read Chapter 1's first session and scoping rules, Chapter 2's variants and patterns, then Chapters 3 and 4. Return to the logical rules and to the derivatives of types after writing a few small programs.
- **OCaml programmer:** skim Chapters 2 and 3 for the examples that later chapters reuse, then follow Parts II to IV. Chapter 5 is an optional deeper study of the lambda calculus; come back to it when encodings and evaluation strategies become useful.

Chapter 13 is a synthesis for readers already comfortable with the earlier constructions, not a prerequisite for using them.

Earlier editions kept the numbering of the lectures the book grew from, and were read out of numerical order. This edition numbers the chapters in reading order. If you are following a reference to an earlier edition:

| Earlier editions | This edition |
|---|---|
| 4 Functions (lambda calculus) | 5 |
| 5 Polymorphism and abstract data types | 4 |
| 7 Laziness | 8 |
| 8 Monads | 9 |
| 9 Algebraic effects | 10 |
| 10 Zippers, incremental computing and reactive programming | 11 and 12 |
| 11 The expression problem | 7 |
| 12 Categories | 13 |

Each chapter states its prerequisites. Exercises are labeled **practice** (write or trace a small program), **proof** (state hypotheses and justify a claim), **experiment** (measure something or find a counterexample), or **project** (combine several ideas, with acceptance criteria). Selected answers accompany some of them. A passing test is evidence about its inputs, not a proof for all inputs; the proof exercises are there for the difference.

### Reading and running

Use OCaml 5.3 or later: the chapters on effects use the effect-pattern syntax introduced in 5.3. Install the dependencies of the examples with `opam install . --deps-only --with-test`. From a checkout, `dune runtest` runs every example in the book, and `dune runtest chapter3 projects/expressions`, for instance, runs one chapter with the module it uses.

A code block beginning with `#` is a toplevel transcript: type the text after the prompt, finish it with `;;`, and compare the answer. Other OCaml blocks are definitions as they would appear in a source file. Within a chapter, later blocks can use earlier definitions. A few blocks are shown but not run, because they are wrong on purpose, write a file, or print something that differs between machines; the text says which.

Larger programs live under `projects/` as ordinary compiled modules with their own tests of laws, failures and resource behavior. Listings taken from those modules are kept identical to the source by the build, so editing one without the other fails the checks. The Lwd, Incremental and Bogue code of Chapters 6, 11 and 12 lives in `projects/gui/`. It is compiled and tested whenever those three libraries are installed (`opam install bogue lwd incremental`), and skipped otherwise, so the rest of the book needs no graphical stack; `projects/gui/README.md` says how to run the windowed programs.

To work on the book itself, edit `intro.md` and `chapterN/README.md`, never the generated root `README.md`. Diagrams are defined in `chapterN/figures.py` and rendered by `scripts/render_figures.py`. Build the combined manuscript and the web edition with `dune build README.md @site/new_book`, and the PDF with `dune build @pdfs/new_book` (Pandoc and LuaLaTeX required). The files `functional-lecture*.md` and `Lec*.ml` are the original course material, kept for reference.
