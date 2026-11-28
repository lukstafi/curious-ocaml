# Project: bottom-up Datalog

A small Datalog engine with naive and semi-naive evaluation, for
Section 11.4, which presents semi-naive evaluation as incremental
computation of a fixpoint. Run
`dune runtest projects/datalog`. The library `datalog` has four
modules:

- `syntax.ml`: terms, atoms, rules and programs as data; a printer and
  a hand-written tokenizer and recursive descent parser for the usual
  concrete syntax (`path(X, Z) :- edge(X, Y), path(Y, Z).`, capitalized
  variables, `%` comments); `check`, the range-restriction check.
- `db.ml`: databases, finite sets of ground facts kept as a map from
  predicate name to a set of tuples, with membership, union,
  difference, cardinality and a sorted listing.
- `engine.ml`: substitutions and `apply`; matching (unification with
  one side ground); `join`, a fold over the body atoms that takes, per
  atom, the database it is matched against; `step`, the immediate
  consequences; the rounds `naive_round`, `simple_round` (atom i
  against the delta, all others against the full database) and
  `delta_round` (atoms before i against the database without the
  delta: each instance is found once); the driver `run` with
  statistics (rounds, firings, new facts per round); `naive`,
  `semi_naive_simple`, `semi_naive`; and `extend`, which continues a
  saturated database after new facts arrive.
- `examples.ml`: reachability in a linear and a doubly recursive form,
  a small graph, `chain n` and `cycle n`; same generation on a family
  tree; Andersen's points-to analysis on a ten-statement program.

`laws.ml` checks on seeded random programs that the three evaluations
agree round by round, that the result is a fixpoint of `step`
containing the given facts, idempotent and monotone, that every
derived fact has a derivation from facts of earlier rounds, that
`semi_naive` fires each rule instance at most once, and that `extend`
equals saturating from scratch. It also checks the parser round trip,
the range-restriction error, and the examples' answers. The firing
and round counts it prints for the chain examples are pinned in
`laws.expected`.

Negation and deletion of facts are not supported.
