# Project: type inference by solving equations

The code behind Sections 4.1 and 4.3 of Chapter 4. Run
`dune runtest projects/inference`. Everything is in `inference.ml`:

- types with unknowns (`typ`), substitutions (`apply`), and a printer
  that names unknowns `'a`, `'b`, ... in order of first appearance;
- `unify` and `mgu` with the occurs check, failing with `Clash` or
  `Occurs`;
- constraints `True | Eq | And | Exists` and constrained type schemes
  `forall betas [exists alphas. D]. tau_x`, as Section 4.3 writes them;
- `generate`, one clause per rule of Section 4.3, and `solve`, which
  unifies the equations of a constraint;
- `infer`, the principal type of an expression as a string, together
  with `show_constraint` and `show_solution` for worked examples;
- `infer_direct`, the method of Section 4.1: solve the definition of a
  `let` first, then `generalize` and `instantiate` type schemes;
- `parse`, a parser for a small language: `fun`, application,
  `let`, `let rec`, `if`, pairs, `[]`, `::`, `+`, `=`, `not`, `fst`, `snd`.

`laws.ml` replays the chapter's derivations, compares the two methods,
checks that principal types do not depend on bound names, and tests the
unifier laws on generated types.
