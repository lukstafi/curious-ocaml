# Agent Learnings (Staging)

This file collects agent-discovered learnings for later curation into CLAUDE.md / AGENTS.md.

<!-- Entry: task_chapter12-coder | 2026-02-20 -->
### Chapter 12 build and MDX gotchas

- **Float.round API**: OCaml's `Float.round` takes only one argument (the float). It does not accept a rounding direction parameter. Use `Float.floor`, `Float.ceil`, or `Float.round` (rounds to nearest, with halfway cases away from zero) directly.
- **MDX env isolation**: Each `env=` tag creates a fully isolated toplevel. The prelude is loaded into every environment, but definitions from one `env=` block are invisible to blocks with a different tag. Plan environment grouping carefully before writing code.
- **Root dune concatenation**: When adding a new chapter, update both the `deps` list and the `action` body in the root `dune` file's README.md rule. Missing either causes a build failure.
- **Pipeline assertion values**: When writing test assertions for multi-stage pipelines, trace through each stage manually. A common error is asserting the wrong intermediate count (e.g., counting words after split without accounting for all tokens).
- **Unicode in code comments**: Characters like `∘`, `≅`, `≠` in OCaml code comments or markdown prose trigger PDF font warnings (`Missing character` from lualatex). These are non-fatal but noisy. Prefer ASCII equivalents in code comments; Unicode is fine in markdown prose where KaTeX/pandoc handles rendering.

<!-- End entry -->

<!-- Entry: task_chapter12-followup-coder | 2026-02-20 -->
### Polymorphic variants in mdx and task artifact hygiene

- **Polymorphic variant naturality examples compile cleanly**: Patterns like `(`Num _ | `Neg _) as e -> eval_base e` in an extended eval function work without type annotation issues in mdx. OCaml infers the correct closed variant type from the pattern match.
- **`env=expr` is available**: No chapter currently claims it, so it can be used for standalone expression-problem examples without conflicting with other env blocks.
- **Task artifact files get committed by automated workflows**: Even if `git status` shows a file as untracked at one point, the agent-pair commit step may stage all new files. Always check `git diff main...HEAD --name-only` to verify no workflow artifacts (e.g., `task_*.md`) made it into the branch before signaling for review.
- **VL lens functor-parameterized encoding**: When demonstrating Van Laarhoven lenses in OCaml, the `ConstF` module functor must be instantiated with a concrete focused type (e.g., `struct type t = int end`). The set direction via `IdF` remains fully polymorphic. This is the cleanest OCaml workaround for the lack of rank-2 polymorphism.

<!-- End entry -->

<!-- Entry: fourth-edition merge | 2026-11-28 -->
### Fourth-edition merge: build, layout and figure gotchas

- **Code width in the PDF**: the template wraps a top-level code line after 67 columns (about 62 inside a list item), not 80. Check with a script over fenced lines; toplevel transcript *output* cannot be reflowed, so turn an over-wide transcript into an assertion.
- **Parallel work on chapters**: concurrent `dune` runs need their own build directory (`dune runtest chapterN --build-dir _build_chN`; `_build_*/` is ignored). `dune promote --build-dir` is rejected by dune 3.24: copy `_build_chN/default/chapterN/.mdx/README.md.corrected` over the README after reading the diff.
- **MDX file includes**: rewrapping a `projects/` source changes every chapter block that includes it; rerun the chapter tests and copy the corrected text in. Sources without `$MDX part-begin` markers can only be included whole.
- **Diagrams**: defined per chapter in `chapterN/figures.py` (run by `scripts/render_figures.py`, which supplies `Figure`, colors and `math`). File names start with `chN-` because `site/` is flat. Text width is not measured: estimate 0.6 x size per monospace character, then render with `--pdf --chapter N`, convert with `pdftoppm -png` and look at the result. PDF generation needs ReportLab plus Arial and Courier New; `--check` alone needs only Python.
- **Diagram truthfulness**: every value shown in a figure should be established by an executed assertion or transcript in the chapter; add the assertion when drawing the figure.
- **Figure numbers in the PDF**: `pdfs/vector-figures.lua` sets LaTeX's chapter counter from the "Chapter N:" heading, because the front matter counts as a chapter to LaTeX.
- **Chapter numbers follow the reading order** (renumbered in the fourth edition; the old numbers were 1, 2, 3, 5, 4, 6, 11, 7, 8, 9, 10 split in two, 12). Entries above this one use the old numbers. A chapter may rely only on earlier chapters and recalls what they introduced instead of introducing it again. Chapter 5 (lambda calculus) is optional: other chapters say "optional Chapter 5" and must read without it. Lecture files keep their lecture numbers (`chapter5/functional-lecture04.md`).
- **Headings** use title case; exercises are `#### Exercise K: Title` with the kind (`**Practice.**`, `**Proof.**`, `**Experiment.**`, `**Project.**`) opening the text.

<!-- End entry -->

<!-- Entry: gui code compiled again | 2026-11-28 -->
### Library-dependent code (Lwd, Incremental, Bogue)

- The active switch may lack `bogue`, `lwd` and `incremental`; the `default` opam switch has them. Verify GUI-related changes with `opam exec --switch=default -- dune runtest --build-dir _build_gui` as well as the plain `dune runtest`.
- That code lives in `projects/gui/` and chapters include it with `$MDX file=`; never put it back into `ocaml skip` blocks. `(optional)` works on libraries only: optional tests and programs use `(select NAME.ml from (lib -> NAME.lib.ml) (-> NAME.none.ml))`.
- Bogue cannot run under SDL's dummy video driver through `Main.run` (it wants an OpenGL window); tests embed a software-rendered SDL window and step it with `Main.one_step`. `Sdl_area.draw_*` only queues commands, and drawing is in physical pixels (`Sdl_area.drawing_size`).

<!-- End entry -->

<!-- Entry: fourth-edition renumbering and additions | 2026-11-28 -->
### Renumbering, cross-references and where new code goes

- **Chapters were renumbered to the reading order** (old 5->4, 4->5, 11->7, 7->8, 8->9, 9->10, 10 split into 11 and 12, 12->13). The directory `chapterN/`, `### N.k` headings, figure prefixes `chN-` and `Figure(N, ...)`, opening images and `env=chN` labels moved with the number; lecture files keep their lecture numbers (`chapter4/functional-lecture05.md`).
- **Cross-chapter references name the chapter and the topic** ("Chapter 3's section on exceptions and mutable state"), never another chapter's section number, which moves. Section numbers are only for references within a chapter.
- **New teaching code goes in `projects/<name>/`** as a dune library with a law test, shown in the chapter through `<!-- $MDX file=...,part=... -->` includes; `projects/README.md` lists every project with the chapters that use it.

<!-- End entry -->
