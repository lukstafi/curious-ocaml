# Maps: red-black trees with deletion

A red-black tree implementing the whole `MAP` signature of Chapter 4
(Sections 4.8-4.14), including `remove`, with tests.

## Files

- `map_sig.ml`: the `MAP` signature, as in Section 4.9 (part `signature`).
- `red_black.ml`: the tree with its representation visible.
  - `type color = R | B | BB | NB` and
    `type ('a, 'b) t = E | EE | T of color * ('a, 'b) t * ('a * 'b) * ('a, 'b) t`.
    A node holds a key-value pair, so the chapter's `balance` is
    unchanged, with `x`, `y`, `z` now standing for bindings. `BB`
    (double black), `NB` (negative black) and `EE` (double black empty
    tree) occur only inside `remove`.
  - `empty`, `member`, `find`, `balance`, `add`: the chapter's code,
    for maps. `add` is the chapter's `insert`; an existing key gets the
    new value. `find` raises `Not_found` for an absent key; `remove` of
    an absent key returns an equal tree.
  - Deletion: `blacker`, `redder`, `redder_tree`, `is_double`,
    `rebalance`, `bubble`, `remove_root`, `split_rightmost`, `remove`.
  - `check_red_black`: the chapter's checker for key-value trees; it
    also rejects the colors `BB`, `NB` and the tree `EE`.
- `red_black_map.ml`: the same structure sealed by `MAP` (part `sealed`).
- `laws.ml`: the test, run by `dune runtest projects/maps`.

Parts for `$MDX file=` includes: `signature` (in `map_sig.ml`);
`type`, `member`, `find`, `balance`, `add`, `colors`, `rebalance`,
`bubble`, `remove_root`, `split_rightmost`, `remove`, `check` (in
`red_black.ml`); `sealed` (in `red_black_map.ml`).

## Deletion

This is Matt Might's method ("The missing method: Deleting from
Okasaki's red-black trees"), from the lecture's
`chapter4/red_black_trees_deletion.tm`. Black height below counts black
nodes, with `E` counting 0, `EE` one, `BB` two and `NB` minus one.

`remove` searches for the key like the binary search tree's `remove`.
It rebuilds the path with `bubble` instead of `T`, and at the end colors
the root black.

`remove_root`, the node holding the key:

- *Red leaf*: `T (R, E, _, E)` becomes `E`. No path loses a black node.
- *Black leaf*: `T (B, E, _, E)` becomes `EE`. The path keeps its count,
  but the tree now has a double black.
- *Black node with one red child*: the red child, colored black, takes its
  place. The black node lost is replaced by the child's new black.
- *Two children*: `split_rightmost` removes the largest binding of the
  left subtree (by `remove_root`, one of the first three cases), and that
  binding replaces the removed one. As in Section 4.11, the order is kept.

`bubble`, the case *double black child*: if a child is `BB` or `EE`,
one black is taken from both children and given to the parent (`R`
becomes `B`, `B` becomes `BB`). Every path through the node keeps its
count. The double black has moved up one level, or vanished if the parent
was red. The sibling may now be red with a red child, or negative black
if it was red; `rebalance` repairs that.

`rebalance`, at a node just colored by `bubble`:

- *Double black above red-red* (left, top, bottom, right): the four
  red-red shapes of `balance` below a `BB` node become the center tree
  colored black, with black children. The `BB` root counted two, and now
  the root and a child count one each, so every path keeps its count, and
  the double black is gone.
- *Negative right*: `BB, a, x, T (NB, T (B, b, y, c), z, d)`, where `d`
  is black, becomes `T (B, T (B, a, x, b), y, balance (B, c, z, d'))`,
  with `d'` the red `d`. The `NB` arises only from a red sibling, whose
  children are therefore black and not empty. With `a` at black height
  `h`, every path counts `h + 2` before and after. Both colors `BB` and
  `NB` are gone. Coloring `d` red can make a red-red pair under `z`,
  which the inner `balance` repairs (its bottom or right case).
- *Negative left*: the mirror image.
- Otherwise `balance`, as for insertion. A `BB` without a red-red
  child stays and is moved up by the next `bubble`. At the root it is
  colored black, which takes one black from every path.

## The lecture's code was not correct as given

The lecture transcribes Might's Racket code into OCaml. Its `delete`
(`remove_root` here), its `balance` (`rebalance` here) and its color
arithmetic (`blacken` and `whiten`, here `blacker` and `redder`) are
correct. Its `bubble` has two defects:

```ocaml
let bubble = function
  | c1, T (c2,a,x,b), y, T (c3,c,z,d) when c1 = BB || c2 = BB ->
      balance (blacken c1, T (whiten c2,a,x,b), y, T (whiten c3,c,z,d))
  | c, a, x, b -> T (c, a, x, b)
```

1. The pattern requires both children to be nodes, so a double black
   empty tree `BBL` (here `EE`) is never moved up. Every double black
   starts as such a leaf, so the lecture's `remove` leaves a double
   black in the tree whenever it removes a black leaf. Insert 1, 2, 3
   (all three nodes black), remove 1: the result is
   `T (B, EE, 2, T (B, E, 3, E))`.
2. The guard tests the parent `c1` and the left child `c2`. Might's
   code tests the two children, `c2` and `c3`; the parent is never
   double black. With defect 1 repaired, removing 3 from the same tree
   leaves `T (B, T (B, E, 1, E), 2, EE)`.

Also, the lecture names the "one black more" function `blacken`, while
Might's last step, "color the new root black", must map `BB` to `B`.
That step is not transcribed; the lecture's `blacken` fails on `BB`.
The `remove-max` and `sorted-map-max` helpers are not transcribed either.

The fix is to apply the color arithmetic to both children when either
of them is double black, empty or not, as Might's Racket code does.
`laws.ml` keeps the lecture's code with three versions of `bubble`, as
given, with `EE` admitted, and fixed. It checks the two counterexamples
above and that the fixed version passes the exhaustive test of shapes.

## Tests

`laws.ml` checks `check_red_black`, `member` and `find` against a
reference after every operation:

- every insertion order of the keys 1..6 (720), each followed by every
  deletion order of every subset (1957 sequences per tree: 1,409,040
  deletion sequences), plus removals of absent keys;
- every valid red-black tree with at most 14 keys (5843 trees), with
  every `add` and every `remove` of a key 0..n+1 (16 of each at most).
  Every tree that `empty`, `add` and `remove` can build is a valid tree,
  so this covers every history that stays within 14 keys;
- five seeded random runs of 3000 mixed `add`, `remove` and `find`
  against `Stdlib.Map`, comparing all bindings;
- the `Map_laws` functor of Section 4.12, verbatim, applied to
  `Red_black_map`;
- the height bound `height <= 2 * log2 (n + 1)` after every random step
  and after workloads of 4095 keys (ascending, descending, removal of
  every other key, then of the lower half).

The whole test runs in about one second.
