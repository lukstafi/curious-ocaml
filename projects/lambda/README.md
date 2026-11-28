# The lambda-term workbench

The tools and encodings of Chapter 5 (the untyped lambda calculus), built on
the interpreter `Expressions.Lambda` of `projects/expressions`. The chapter
shows these files through MDX includes and runs its examples on them.

- `lambda_terms.ml`: writing terms with OCaml binders (`lam`, `lam2` to
  `lam4`, `$`), printing and parsing them (`show`, `read`), running them
  (`normal`, `by_value`, `trace`) and counting steps (`count`).
- `lambda_encodings.ml`: booleans, pairs, pair-encoded and Church numerals,
  fixpoint combinators, Scott and Church lists, trees, Scott numerals, and the
  guarded definitions for call-by-value, with OCaml encoders and decoders.
- `laws.ml` (under `dune runtest`): `read` inverts `show` and `show` respects
  binding on all small terms; the two strategies agree where both finish; the
  encodings compute their arithmetic; every step count the chapter quotes.
