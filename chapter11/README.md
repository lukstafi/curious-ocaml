## Chapter 11: Zippers and Incremental Computing

![A dependency graph of glowing cubes, where a change at one node spreads to the nodes that depend on it, while a magnifying lens shows a zipper opening a tree around its focus](Curious_OCaml-chapter_11.jpg){.chapter-image}

**Prerequisites:** Chapter 2's derivatives of datatypes and its contexts with
one hole. Section 11.4 also recalls the inference rules of Chapter 1, the
unifier of Chapter 4, and `concat_map` and the dual numbers of Chapter 6.
**Route:** Part III. The chapter has three acts: zippers (Sections 11.1 and
11.2), dependency graphs (11.3) and recursive definitions (11.4). Chapter 12
builds reactive programs on the `Signal` engine of Section 11.3 and does not
need Section 11.4.

How do we deal with change in a functional program? A value never changes, yet
documents get edited, a spreadsheet cell gets a new number, and a formula is
rewritten one subexpression at a time. This chapter gives three answers, each
working at a larger scale than the one before. Their common thread is that a
small change should cost little work.

- A **zipper** is a cursor into a data structure. It makes one *edit* local: we
  change the focused part and reuse everything else.
- **Incremental computing** makes *recomputation* local. The runtime records which
  results depend on which inputs, and after a change it recomputes only those.
- **Semi-naive evaluation** makes the *rounds of a recursive definition* local.
  A set that is defined by rules in terms of itself is computed in rounds, and
  each round works only with the facts that the round before it added.

The incremental engine of Section 11.3, `Signal`, is short enough to read in
full, and it is a compiled module with tests for what it promises. Chapter 12
adds time: it uses `Signal` to run a small game, one update step after another.
The Datalog engine of Section 11.4 is a compiled library with tests as well,
`projects/datalog`.

**Recommended reading.**

- Gérard Huet, *The Zipper*: the paper that introduced zippers.
- [Zippers (Haskell Wikibook)](https://en.wikibooks.org/wiki/Haskell/Zippers):
  pictures and further examples.
- Jacob Donham, *How `froc` works*: the dependency-graph pictures in Section 11.3
  come from this note.
- The [`lwd`](https://github.com/let-def/lwd) and
  [`incremental`](https://github.com/janestreet/incremental) documentation: two
  OCaml incremental engines.
- Stefano Ceri, Georg Gottlob and Letizia Tanca, *What You Always Wanted to
  Know About Datalog (And Never Dared to Ask)*: a survey of the language and of
  its evaluation, semi-naive evaluation included.
- Serge Abiteboul, Richard Hull and Victor Vianu, *Foundations of Databases*:
  the chapters on Datalog, on its evaluation and on negation.

### 11.1 Zippers

Suppose we are editing a document, a syntax tree or a directory tree. We need to
know where we are, to read and replace what is at that place, and to move to a
neighbouring place, all without copying the whole structure at every step. A
zipper is a data structure built for exactly this.

Chapter 2 defined the *context* of a datatype: a value with one piece missing.
We found it by differentiating the type. Recall binary trees with integer labels:

```ocaml env=recall
type btree = Tip | Node of int * btree * btree
```

Writing $T$ for the tree type and $x$ for the type of labels:

$$
\begin{matrix}
T & = & 1 + xT^2 \\
\frac{\partial T}{\partial x} & = & 0 + T^2 + 2xT\frac{\partial T}{\partial x} = TT + 2xT\frac{\partial T}{\partial x}
\end{matrix}
$$

Read as a type, the derivative is the context of one label:

```ocaml env=recall
type btree_dir = LeftBranch | RightBranch
type btree_deriv =
  | Here of btree * btree
  | Below of btree_dir * int * btree * btree_deriv
```

`Here (l, r)` says the missing label sat at this node, whose children are `l`
and `r`. `Below` says the hole is further down: it records which way to go, the
label we pass, and the subtree we do not enter.

Two things about this type get in the way of navigation.

First, it describes a missing *element*, and when editing we want to remove and
replace a whole *subtree*. Chapter 2 distinguished the two holes: an element
context keeps the two children of the removed element, a subtree context does
not. A **location** will be a pair of a subtree and a subtree context.

Second, `Here` is at the bottom of the context. To move the hole up by one node
we would have to walk from the root down to the innermost `Below`. The part of
the context nearest to the hole should be on top.

#### Revisiting the Equations

The equations suggest the repair. Chapter 2 solved the list equation
$L = 1 + xL$ as $L = \frac{1}{1-x}$ and stated the corresponding quotient for
trees. We derive that quotient here, manipulating the equations formally and
then checking the result by reading it back as a type:

$$
\begin{matrix}
\frac{\partial T}{\partial x} & = & T^2 + 2xT\frac{\partial T}{\partial x} \\
\frac{\partial T}{\partial x} & = & \frac{T^2}{1 - 2xT} \\
L(y) & = & 1 + yL(y) \quad = \quad \frac{1}{1 - y} \\
\frac{\partial T}{\partial x} & = & T^2 L(2xT)
\end{matrix}
$$

The factor $L(2xT)$ is a *list* whose items have the shape $2xT$: a direction
(the 2), the label of the node we pass ($x$), and the sibling subtree we leave
behind ($T$). The factor $T^2$ is the pair of children of the removed element.
For a subtree hole there are no such children, so the subtree context is just
the list $L(2xT)$: the path from the hole to the root.

A list can be stored in either order. We store the step nearest to the hole
first, which is the order in which moving up consumes it. Making the trees
polymorphic in the label:

```ocaml env=zip
type 'a tree = Tip | Node of 'a tree * 'a * 'a tree
type tree_dir = Left_br | Right_br
type 'a context = (tree_dir * 'a * 'a tree) list
type 'a location = {sub: 'a tree; ctx: 'a context}

let access {sub; _} = sub              (* get the subtree *)
let change {ctx; _} sub = {sub; ctx}   (* replace the subtree *)
let modify f {sub; ctx} = {sub = f sub; ctx}  (* transform it *)
```

Each context step stores a sibling together with a tag saying on which side
that sibling hangs: `(Left_br, n, l)` means "my parent has label `n`, and its
left branch is `l`", so the focus is the right branch.

A picture helps. Take the tree and pin it to the wall at the focused node, then
let everything else hang down under gravity. The focused subtree hangs as
before. The former parent now hangs *below* the pin, carrying the sibling, then
the grandparent, and so on down to the old root. That hanging chain is the
context list.

#### Moving Around

Every move turns a piece of context into a piece of subtree or the other way
round. Ascending rebuilds the parent node from the top context step. Descending
takes a node apart and pushes the sibling we leave onto the context.

```ocaml env=zip
let ascend loc =
  match loc.ctx with
  | [] -> loc                         (* already at the root *)
  | (Left_br, n, l) :: up_ctx ->
    (* we were in the right subtree; rebuild the parent node *)
    {sub = Node (l, n, loc.sub); ctx = up_ctx}
  | (Right_br, n, r) :: up_ctx ->
    (* we were in the left subtree; rebuild the parent node *)
    {sub = Node (loc.sub, n, r); ctx = up_ctx}

let desc_left loc =
  match loc.sub with
  | Tip -> loc                        (* nothing below a tip *)
  | Node (l, n, r) ->
    (* focus on the left child; the right sibling goes into ctx *)
    {sub = l; ctx = (Right_br, n, r) :: loc.ctx}

let desc_right loc =
  match loc.sub with
  | Tip -> loc                        (* nothing below a tip *)
  | Node (l, n, r) ->
    (* focus on the right child; the left sibling goes into ctx *)
    {sub = r; ctx = (Left_br, n, l) :: loc.ctx}
```

These three moves are total: at the root or at a tip they return the location
unchanged. (Raising an exception there would be an equally reasonable design.)
Descending and then ascending brings us back, and an edit made below shows up
in the rebuilt tree:

```ocaml env=zip
let () =
  let t = Node (Node (Tip, 1, Tip), 2, Node (Tip, 3, Tip)) in
  let top = {sub = t; ctx = []} in
  let left = desc_left top in
  assert (access left = Node (Tip, 1, Tip));
  assert (ascend left = top && ascend (desc_right top) = top);
  let edited = ascend (change left Tip) in
  assert (access edited = Node (Tip, 2, Node (Tip, 3, Tip)))
```

A location two steps down shows the shape of the context. In the tree below
we go left and then right, which focuses the subtree labelled 3. The context
lists the way back, nearest step first:

```ocaml env=zip
let () =
  let leaf n = Node (Tip, n, Tip) in
  let t = Node (Node (leaf 1, 2, leaf 3), 4, leaf 5) in
  let loc = desc_right (desc_left {sub = t; ctx = []}) in
  assert (loc.sub = leaf 3);
  assert (loc.ctx = [(Left_br, 2, leaf 1); (Right_br, 4, leaf 5)]);
  assert (ascend (ascend loc) = {sub = t; ctx = []})
```

Pinned at 3, the tree hangs just as the context lists it: first the parent 2
with its left sibling 1, then the parent 4 with its right sibling 5.

![The tree of the example, drawn rooted at 4 and then pinned at the focused subtree 3. What hangs below the pin, parent 2 with sibling 1 and then parent 4 with sibling 5, is the context list, nearest step first.](ch11-zipper-location.svg){.technical-figure}

Each move takes constant time and allocates one node or one list cell. The
sibling `Node (Tip, 3, Tip)` in the edited tree is the very same value as in the
original: nothing off the path between the focus and the root is copied. An edit
at the focus followed by a walk back to the root costs time proportional to the
depth of the focus, not to the size of the tree.

#### Trees with Arbitrary Branching

Following Huet's paper, we now build a zipper for trees whose nodes have any
number of children. Documents have this shape: a group contains a sequence of
items, some of which are groups.

```ocaml env=doc
type doc = Text of string | Line | Group of doc list
(* a step: left siblings (nearest first) and right siblings *)
type context = (doc list * doc list) list
type location = {sub: doc; ctx: context}
```

A context step now stores two lists: the siblings to the left of the focus and
the siblings to its right. The left siblings are kept in *reverse* order, nearest
first, so that stepping left takes the head of a list. We can move up and down
as before, and also sideways.

```ocaml env=doc
let go_up loc =
  match loc.ctx with
  | [] -> invalid_arg "go_up: at top"
  | (left, right) :: up_ctx ->
    (* rebuild the group: left siblings reversed, focus, right *)
    {sub = Group (List.rev left @ loc.sub :: right); ctx = up_ctx}

let go_left loc =
  match loc.ctx with
  | [] -> invalid_arg "go_left: at top"
  | (l :: left, right) :: up_ctx ->
    (* the left neighbour is the new focus; the old moves right *)
    {sub = l; ctx = (left, loc.sub :: right) :: up_ctx}
  | ([], _) :: _ -> invalid_arg "go_left: at first"

let go_right loc =
  match loc.ctx with
  | [] -> invalid_arg "go_right: at top"
  | (left, r :: right) :: up_ctx ->
    (* the right neighbour is the new focus; the old moves left *)
    {sub = r; ctx = (loc.sub :: left, right) :: up_ctx}
  | (_, []) :: _ -> invalid_arg "go_right: at last"

let go_down loc =
  (* go to the first, i.e. leftmost, subdocument *)
  match loc.sub with
  | Text _ -> invalid_arg "go_down: at text"
  | Line -> invalid_arg "go_down: at line"
  | Group [] -> invalid_arg "go_down: at empty"
  | Group (doc :: docs) ->
    (* the first child is the new focus; the rest go right *)
    {sub = doc; ctx = ([], docs) :: loc.ctx}
```

This time the moves are partial, and each failure names the reason. A short
walk exercises the reversed left list and the edges:

```ocaml env=doc
let () =
  let d = Group [Text "a"; Line; Group [Text "b"]] in
  let top = {sub = d; ctx = []} in
  let third = go_right (go_right (go_down top)) in
  assert (third.sub = Group [Text "b"]);
  assert (go_up third = top);               (* order is restored *)
  assert (go_up (go_left third) = top);
  let fails move loc =
    try ignore (move loc); false with Invalid_argument _ -> true in
  assert (fails go_left (go_down top) && fails go_right third);
  assert (fails go_up top);
  assert (fails go_down (go_right (go_down top)))
```

### 11.2 Example: Context Rewriting

Here is a problem where the zipper does real work. A friend who manipulates long
formulas asks for help: pull a particular subexpression as far to the left and
as far outward as possible, while changing the rest of the expression as little
as possible.

Let $x$ be the subexpression we pull out, let $C[e]$ and $D[e]$ stand for big
expressions with a subexpression $e$ somewhere inside, and let $\circ$ be either
of the operators $+$ and $*$. We rewrite with these rules:

$$
\begin{matrix}
D[(C[x] \circ e_1) \circ e_2] & \Rightarrow & D[C[x] \circ (e_1 \circ e_2)] \\
D[e_2 \circ (C[x] \circ e_1)] & \Rightarrow & D[C[x] \circ (e_1 \circ e_2)] \\
D[(C[x] + e_1) e_2] & \Rightarrow & D[C[x] e_2 + e_1 e_2] \\
D[e_2 (C[x] + e_1)] & \Rightarrow & D[C[x] e_2 + e_1 e_2] \\
D[e \circ C[x]] & \Rightarrow & D[C[x] \circ e]
\end{matrix}
$$

The first two rules use associativity (and commutativity), the next two use
distributivity of multiplication over addition, and the last uses commutativity
to move the interesting side to the left. Every rule inspects only a small
neighbourhood of the place where $C[x]$ sits: its parent and its grandparent.
With a zipper focused on $C[x]$, that neighbourhood is the first two steps of the
context, so each rule becomes a pattern on the head of a list.

The expression type and its zipper:

```ocaml env=rewrite
type op = Add | Mul
type expr = Val of int | Var of string | App of expr * op * expr
type expr_dir = Left_arg | Right_arg
type context = (expr_dir * op * expr) list
type location = {sub: expr; ctx: context}
```

As for binary trees, the tag in a context step says on which side the stored
sibling is: `(Right_arg, op, r)` means the focus is the left argument of `op`
and `r` is the right one.

To locate the subexpression satisfying a predicate `p`, we search the tree and
collect the context on the way back from the recursive calls. That builds the
path from the root downward, so `find` reverses it once at the end to put the
innermost step first.

```ocaml env=rewrite
let rec find_aux p e =
  if p e then Some (e, [])
  else match e with
  | Val _ | Var _ -> None
  | App (l, op, r) ->
    match find_aux p l with
    | Some (sub, up_ctx) ->
      Some (sub, (Right_arg, op, r) :: up_ctx)
    | None ->
      match find_aux p r with
      | Some (sub, up_ctx) ->
        Some (sub, (Left_arg, op, l) :: up_ctx)
      | None -> None

let find p e =
  match find_aux p e with
  | None -> None
  | Some (sub, ctx) -> Some {sub; ctx = List.rev ctx}
```

Now the rewriting. `pull_out` matches on the context to choose a rule, rewrites
the context, and repeats until the focus has reached the root:

```ocaml env=rewrite
let rec pull_out loc =
  match loc.ctx with
  | [] -> loc                           (* done: at the root *)
  | (Left_arg, op, l) :: up_ctx ->
    (* D[e . C[x]] => D[C[x] . e] -- commutativity: swap sides *)
    pull_out {loc with ctx = (Right_arg, op, l) :: up_ctx}
  | (Right_arg, op1, e1) :: (_, op2, e2) :: up_ctx
      when op1 = op2 ->
    (* D[(C[x] . e1) . e2] => D[C[x] . (e1 . e2)] -- associates *)
    pull_out
      {loc with ctx = (Right_arg, op1, App(e1, op1, e2)) :: up_ctx}
  | (Right_arg, Add, e1) :: (_, Mul, e2) :: up_ctx ->
    (* D[(C[x] + e1) * e2] => D[C[x] * e2 + e1 * e2] *)
    pull_out {loc with ctx =
        (Right_arg, Mul, e2) ::
          (Right_arg, Add, App(e1, Mul, e2)) :: up_ctx}
  | (Right_arg, op, r) :: up_ctx ->
    (* no rule applies: move up, the parent joins the focus *)
    pull_out {sub = App(loc.sub, op, r); ctx = up_ctx}
```

The second and third cases ignore the direction of the grandparent step. Because
both operators are commutative, `(C[x] . e1) . e2` and `e2 . (C[x] . e1)` are
handled alike. Notice also that only the last case grows the focus. The others
rewrite the context while `C[x]` stays put: the zipper lets us rearrange the
surroundings of a subtree without touching the subtree.

We try it on $5 + y \cdot (7 + x) \cdot (3 + y)$, pulling out $x$:

```ocaml env=rewrite
let rec expr_to_string = function
  | Val n -> string_of_int n
  | Var v -> v
  | App (l, Add, r) ->
    "(" ^ expr_to_string l ^ "+" ^ expr_to_string r ^ ")"
  | App (l, Mul, r) ->
    "(" ^ expr_to_string l ^ "*" ^ expr_to_string r ^ ")"

module ExprOps = struct
  let (+) a b = App (a, Add, b)
  let ( * ) a b = App (a, Mul, b)
  let (!) a = Val a
end
let x = Var "x"
let y = Var "y"

let ex = ExprOps.(!5 + y * (!7 + x) * (!3 + y))
let sol =
  match find (fun e -> e = x) ex with
  | None -> raise Not_found
  | Some loc -> pull_out loc
```

```ocaml env=rewrite
# expr_to_string ex;;
- : string = "(5+((y*(7+x))*(3+y)))"
# expr_to_string sol.sub;;
- : string = "(((x*y)*(3+y))+(((7*y)*(3+y))+5))"
```

The variable has moved from depth four to the leftmost, outermost position. The
rules claim to preserve the meaning of the expression, and we can test that
claim. Machine integers form a commutative ring even when they overflow, so the
two expressions must agree for every assignment to the variables:

```ocaml env=rewrite
let rec eval env = function
  | Val n -> n
  | Var v -> List.assoc v env
  | App (l, Add, r) -> eval env l + eval env r
  | App (l, Mul, r) -> eval env l * eval env r

let () =
  List.iter (fun (vx, vy) ->
      let env = ["x", vx; "y", vy] in
      assert (eval env ex = eval env sol.sub))
    [0, 0; 1, 2; -3, 5; 7, -11; max_int, 3]
```

The last rule to fire in this run is associativity. At that point the focus has
grown to `(x*y)*(3+y)`, its sibling is `(7*y)*(3+y)`, and the remaining context
is the addition of 5. We can rebuild that moment and watch `pull_out` finish:

```ocaml env=rewrite
let () =
  let focus = ExprOps.(x * y * (!3 + y)) in
  let e1 = ExprOps.(!7 * y * (!3 + y)) in
  match find (fun e -> e = focus) ExprOps.(!5 + (focus + e1)) with
  | None -> assert false
  | Some loc ->
    assert (loc.ctx
            = [(Right_arg, Add, e1); (Left_arg, Add, Val 5)]);
    assert (pull_out loc = sol);
    assert (sol.sub = ExprOps.(focus + (e1 + !5)))
```

Before the step the focus has two context steps, with siblings `e1` and 5.
Associativity merges them into one step whose sibling is `e1 + 5`. The focused
subtree is the same value before and after.

![The last rule applied in the example. Associativity merges the two context steps of the focus, with siblings e1 and 5, into one step with sibling e1 + 5. The focused subtree is not rebuilt.](ch11-pull-out-step.svg){.technical-figure}

`find` stops at the first match. If the target occurs several times, we can
find and pull out the occurrences one at a time.

### 11.3 Incremental Computing

![A camel sets one new tile into a mosaic path; only the lanterns from that tile to the gate relight](Curious_OCaml-chapter_11-scene.jpg){.chapter-image width=100%}<!-- inline illustration -->

A zipper keeps an edit local: we replace the focus, and the walk back to the
root reuses every sibling it passes. It does nothing, though, for results
*derived* from the structure. After changing one leaf of the expression above,
`eval` would walk the whole tree again, although only the values on the path
from that leaf to the root can have changed. The context is precisely the list
of stale ancestors, and every sibling stored in it still has the value it had
before.

We could exploit this by hand: cache a value at each node and, after an edit,
recompute along the context only. But then every function over the structure
needs its own cache and its own walk, and the idea stops working when results
are shared between several consumers, because a shared node has several parents
and "the path to the root" is no longer a path.

**Incremental computing**, also called *self-adjusting* or *adaptive*
computation, does this bookkeeping for us. We write the computation in a direct
style. The runtime records which intermediate results depend on which others,
and when an input changes it recomputes only what depends on that input.

#### A Mental Model: Traces and Change Propagation

An incremental program builds a directed acyclic graph, a DAG.

- **Leaves** are *changeable inputs*, usually mutable cells.
- **Internal nodes** are *pure computations* over other nodes, each caching its
  latest result.
- **Roots** are *observers*: the results we want kept up to date.

When a leaf changes, the system has two jobs:

1. **Invalidate** the cached results that depend on the changed leaf, directly
   or through other nodes.
2. **Recompute** enough of the graph to make the observed roots consistent
   again.

Libraries differ in *when* they recompute (eagerly in a propagation pass, or
lazily when a root is sampled), in *how* they detect stale nodes (dirty flags,
time stamps, revision counters), and in what they promise on top (stopping
propagation when a value did not change, releasing resources, never showing an
inconsistent state).

#### The Core Idea: Write Normal Code, Get a DAG

Consider the expression

```text
u = v / w + x * y + z
```

As ordinary code it computes a number once. Read as an incremental computation,
it defines a graph with one node per operation:

```text
n0 = v / w
n1 = x * y
n2 = n0 + n1
u  = n2 + z
```

If `v` changes we must update `n0`, then `n2`, then `u`, in that order. If `z`
changes we must update only `u`. The point of an incremental engine is that we
never write this schedule down. It follows from the dependencies.

To see how little machinery that takes, here is a complete engine in thirty
lines. A signal is a function that, when sampled, returns its current value
together with a *revision* number that increases whenever the value may have
changed.

<!-- $MDX file=../projects/reactive/signal.ml,part=engine -->
```ocaml
type 'a t = unit -> int * 'a   (* gives (revision, value) *)

let var value =                (* an input and its setter *)
  let value = ref value and revision = ref 0 in
  let set next =
    if next <> !value then (value := next; incr revision) in
  set, (fun () -> !revision, !value)

let return value : 'a t = fun () -> 0, value    (* a constant *)
let sample (signal : 'a t) = snd (signal ())

let map2 f (a : 'a t) (b : 'b t) : 'c t =
  let cached = ref None and revision = ref 0 in
  fun () ->
    let ra, va = a () in
    let rb, vb = b () in
    match !cached with
    | Some (old_a, old_b, value) when old_a = ra && old_b = rb ->
      !revision, value         (* nothing changed: reuse *)
    | _ ->
      let value = f va vb in
      incr revision; cached := Some (ra, rb, value);
      !revision, value

let map f a = map2 (fun x () -> f x) a (return ())
```

This code is the beginning of the module `Signal` of `projects/reactive`, and
the examples below use that compiled module, so we write `Signal.var`,
`Signal.map2` and so on. The project also tests the promises this section
makes about the engine; we list them at the end of the section.

A `map2` node remembers the revisions of its two dependencies at the time it
last ran `f`. When sampled, it samples the dependencies first. If both revisions
are the ones it remembers, it returns the cached value without calling `f`.
Otherwise it recomputes and advances its own revision, which is how its
dependents learn that they are stale. Setting a variable to the value it already
holds changes nothing.

We build the graph for `u` with a helper that logs each recomputation:

```ocaml env=ch11
let log = ref []
let node name f a b =
  Signal.map2 (fun x y -> log := name :: !log; f x y) a b
let recomputed () = let names = List.rev !log in log := []; names

let set_v, v = Signal.var 4
let set_w, w = Signal.var 2
let set_x, x = Signal.var 2
let set_y, y = Signal.var 3
let set_z, z = Signal.var 1

let n0 = node "n0" ( / ) v w
let n1 = node "n1" ( * ) x y
let n2 = node "n2" ( + ) n0 n1
let u = node "u" ( + ) n2 z
```

The definitions look like the four equations above. Nothing has been computed
yet. The first sample computes everything, dependencies before dependents, and
a second sample computes nothing:

```ocaml env=ch11
# Signal.sample u;;
- : int = 9
# recomputed ();;
- : string list = ["n0"; "n1"; "n2"; "u"]
# Signal.sample u;;
- : int = 9
# recomputed ();;
- : string list = []
```

Now change `v` to 6 and `z` to 2. Before reading on, decide which nodes must
run again, and in which order.

```ocaml env=ch11
# set_v 6; set_z 2; Signal.sample u;;
- : int = 11
# recomputed ();;
- : string list = ["n0"; "n2"; "u"]
```

The product `n1` kept its cached 6. We changed two inputs and sampled once, so
`u` was recomputed once, from a consistent pair of new values.

#### A Worked Picture: *How `froc` Works*

Jacob Donham's note *How `froc` works* explains the same example with pictures.
The `froc` library was an early OCaml engine of this kind, and its pictures
apply to the libraries used today.

The expression as a dependency graph:

![](how-froc-works-a.png){width=75%}

The same graph after the first evaluation, each node holding its cached result:

![](how-froc-works-b.png){width=75%}

After `v` and `z` change, three cached results are stale. The engine must update
them in an order in which every node runs after the nodes it reads. `froc`
stamps each node with the time of its last computation, shown in grey, and
replays stale nodes in time-stamp order, which is such an order because a node
is always computed after its dependencies:

![](how-froc-works-c.png){width=75%}

Our `Signal` engine reaches the same order from the other end. It starts at the
root and asks each dependency before computing a node. `froc` *pushes* changes
up from the leaves in a propagation pass, and `Signal` *pulls* them from the
root at sampling time. Both visit stale nodes in dependency order, and both
avoid a **glitch**: a result computed from a mixture of old and new inputs, a
value that no state of the inputs justifies.

#### Cutoffs: Stopping a Change That Changes Nothing

A node runs again whenever a dependency was *recomputed*, whether or not the
dependency's value is new. Integer division makes this visible. With `w` at 2,
changing `v` from 6 to 7 leaves `n0` at 3. What is recomputed?

```ocaml env=ch11
# set_v 7; Signal.sample u;;
- : int = 11
# recomputed ();;
- : string list = ["n0"; "n2"; "u"]
```

`n2` and `u` ran again only to produce 9 and 11 once more. A **cutoff** node
prevents that. It compares its dependency's value with the previous one and
advances its own revision only if they differ:

<!-- $MDX file=../projects/reactive/signal.ml,part=cutoff -->
```ocaml
let cutoff ?(equal = ( = )) (a : 'a t) : 'a t =
  let cached = ref None and revision = ref 0 in
  fun () ->
    let _, value = a () in
    match !cached with
    | Some old when equal old value ->
      !revision, old           (* unchanged: keep the revision *)
    | _ ->
      incr revision; cached := Some value;
      !revision, value
```

The optional argument `equal` says what "unchanged" means. By default it is
structural equality. When equal values are not identical, the node keeps
returning the old one, so that what its dependents saw stays what they get.

We put a cutoff after `n0`, build the rest of the graph again on top of it,
and make the same kind of change, `v` back to 6:

```ocaml env=ch11
let n0' = Signal.cutoff n0
let n2' = node "n2'" ( + ) n0' n1
let u' = node "u'" ( + ) n2' z
```

```ocaml env=ch11
# Signal.sample u';;
- : int = 11
# recomputed ();;
- : string list = ["n2'"; "u'"]
# set_v 6; Signal.sample u';;
- : int = 11
# recomputed ();;
- : string list = ["n0"]
```

![The same dependency graph without and with a cutoff above n0. In both, v changes while n0 stays 3. Without the cutoff the recomputation runs on up to u. With it, only n0 runs.](ch11-signal-cutoff.svg){.technical-figure}

The division ran, its result was 3 as before, and the wave of recomputation
stopped at the cutoff. A cutoff costs one comparison per sample, so it pays
where a value often repeats although its inputs change: a rounded number, a
Boolean test, one field projected out of a larger state.

#### Conditional Dependencies (Dynamic Graphs)

So far the shape of the graph was fixed when we wrote the program. The
interesting case is a graph whose shape depends on data:

```text
out = if use_fast then fast_path input else slow_path input
```

While `use_fast` is true, `out` depends on `fast_path input` and not on the slow
path. When the flag flips, `out` must stop depending on the old branch and start
depending on the new one. Incremental systems provide an operator for such
*dynamic dependencies*, called `bind`, `join` or `switch` depending on the
library: it reads a value and from it chooses which subgraph is active.

Dynamic dependencies make a naive propagation pass wrong, and the classic
example fits in three lines. Let `x` be an input, and define

```text
b  = (x = 0)
n0 = 100 / x
y  = if b then 0 else n0
```

![](how-froc-works-d.png){width=75%}

The value `y` is well defined for every `x`. But suppose `x` becomes 0 and we
"recompute everything that ever depended on `x`" in time-stamp order: `b`, then
`n0`, then `y`. The second step divides by zero, on behalf of a branch that `y`
is about to abandon.

`froc` repairs this by stamping a node not with one time but with the *interval*
during which it was computed. Whatever a dynamic node computes while choosing
and running its branch falls inside that node's interval:

![](how-froc-works-e.png){width=75%}

Here `n0` (interval 6–7) lies inside the interval 4–9 of the conditional `y`.
When `b` changes, `y` is rerun, and before it runs, everything stamped within
its old interval is detached from the update queue. The division `100 / x` is
never attempted. The new run then attaches whatever the new branch needs.

A pull-based engine gets the same effect from reachability: a node that no
sampled root asks for is never run. Here is `bind` for our signals, the last
part of the module `Signal`.

<!-- $MDX file=../projects/reactive/signal.ml,part=bind -->
```ocaml
let bind (a : 'a t) (f : 'a -> 'b t) : 'b t =
  let cached = ref None and revision = ref 0 in
  fun () ->
    let ra, va = a () in
    let inner, seen =
      match !cached with
      | Some (old_a, inner, seen) when old_a = ra -> inner, seen
      | _ -> f va, -1          (* choose a subgraph *)
    in
    let ri, value = inner () in
    if ri <> seen then incr revision;
    cached := Some (ra, inner, ri);
    !revision, value
```

The node keeps the subgraph `inner` chosen by `f` for as long as `a` is
unchanged, and forwards its value. When `a` changes it calls `f` again and
forgets the old subgraph. The division example, with a counter on the dangerous
node:

```ocaml env=ch11
let set_x, x = Signal.var 5
let divisions = ref 0
let b = Signal.map (fun x -> x = 0) x
let n0 = Signal.map (fun x -> incr divisions; 100 / x) x
let y = Signal.bind b (fun b -> if b then Signal.return 0 else n0)

let () =
  assert (Signal.sample y = 20);
  set_x 0;
  assert (Signal.sample y = 0);      (* n0 is not asked for *)
  assert (!divisions = 1);
  assert (try ignore (Signal.sample n0); false
          with Division_by_zero -> true);
  set_x 4;
  assert (Signal.sample y = 25)      (* n0 is attached again *)
```

Sampling `n0` directly does fail, as it should. It is `y` that no longer needs
it. Reachability from an observed root is part of the *meaning* of a dynamic
graph, not just an optimization.

Two practical lessons follow.

- Prefer the static combinators (`map`, `map2`, …) whenever the dependency
  structure does not depend on values. They are cheaper and easier to reason
  about.
- Use `bind` only where the structure truly depends on a value: conditionals,
  switching between modes, collections whose size changes.

#### What the Engine Promises

We have now seen the whole module `Signal`, and each experiment above showed
one of its promises on one graph. The test `signal_laws` of `projects/reactive`
checks four of them on seeded random sequences of updates:

1. **No glitches.** When a node's function runs, its arguments are the values
   its dependencies have for the current inputs, however many inputs were set
   since the last sample.
2. **At most once.** One sample runs each function at most once, and only if
   one of its dependencies was recomputed. A node shared by two dependents runs
   once, and a second sample with no change in between runs nothing.
3. **Reachability.** A `bind` node asks only the subgraph chosen by the current
   value. The other subgraph is not run, and a change to its inputs does not
   reach the `bind` node or what depends on it.
4. **Cutoff.** What depends on a `cutoff` node runs exactly when the new value
   differs from the previous one under the given equality.

These are the properties Chapter 12 relies on when it builds a game on
`Signal`.

#### Two OCaml Libraries: `lwd` and `incremental`

The ideas so far fit behind a small conceptual interface:

```ocaml env=ch11
module type INCREMENTAL = sig
  type 'a t
  type 'a var
  type 'a obs

  val var : 'a -> 'a var
  val get : 'a var -> 'a t
  val set : 'a var -> 'a -> unit

  val map : 'a t -> f:('a -> 'b) -> 'b t
  val map2 : 'a t -> 'b t -> f:('a -> 'b -> 'c) -> 'c t
  val bind : 'a t -> f:('a -> 'b t) -> 'b t

  val observe : 'a t -> 'a obs
  val sample : 'a obs -> 'a
end
```

OCaml has two widely used implementations of this interface, with different
priorities. The book's core test suite must run without them, so the code that
uses them, here and in Chapter 12, lives in compiled modules under
`projects/gui`, and each listing is kept identical to its source. When `lwd` and
`incremental` are installed, `dune build` compiles those modules and
`dune runtest` runs their tests, `lwd_laws` and `incr_laws`, against the real
libraries. Without the libraries both commands skip them.
`projects/gui/README.md` has the details.

**`Lwd` (Lightweight Reactive Documents)** was designed for *reactive trees*,
above all user-interface trees. Its policy is *invalidate eagerly, recompute
lazily*.

- `Lwd.set` on a variable immediately marks the nodes that depend on it as
  invalid, whether or not the new value differs from the old one.
- Values are recomputed on demand, when we sample a **root** created by
  `Lwd.observe`.
- It tracks *liveness*. Nodes not reachable from any root are released, and a
  primitive node can carry `acquire` and `release` functions for resources such
  as subscriptions or widgets.

<!-- $MDX file=../projects/gui/lwd_intro.ml,part=sum -->
```ocaml
(* Using Lwd as an incremental engine *)
let a = Lwd.var 10
let b = Lwd.var 32

let sum : int Lwd.t =
  Lwd.map2 (Lwd.get a) (Lwd.get b) ~f:( + )

let root = Lwd.observe sum
let now () = Lwd.quick_sample root

let () =
  let s0 = now () in
  Lwd.set a 11;
  let s1 = now () in
  assert (s0 = 42 && s1 = 43)
```

**`Incremental`** (Jane Street) is a general-purpose engine built for large
graphs. Its policy is *batch the updates, then stabilize*.

- `Incr.Var.set` records a change to a leaf.
- `Incr.stabilize` recomputes all stale *necessary* nodes, those that some
  observer depends on, in order of their height in the graph.
- Every node has a **cutoff**: if a recomputed value is the same as the old
  one (by default, physically equal), propagation stops there. Observers have
  hooks, and scopes manage the nodes created under a `bind`.

<!-- $MDX file=../projects/gui/incr_intro.ml,part=sum -->
```ocaml
module Incr = Incremental.Make ()

let a = Incr.Var.create 10
let b = Incr.Var.create 32
let sum = Incr.map2 (Incr.Var.watch a) (Incr.Var.watch b) ~f:( + )

let obs = Incr.observe sum
let now () =
  Incr.stabilize ();
  Incr.Observer.value_exn obs

let () =
  let s0 = now () in
  Incr.Var.set a 11;
  let s1 = now () in
  assert (s0 = 42 && s1 = 43)
```

Both implement self-adjusting computation. They differ because they were tuned
for differently shaped problems.

| | `Lwd` | `Incremental` |
|---|---|---|
| When recomputation happens | On `sample` (pull), after eager invalidation (push) | During `stabilize` (push); reading an observer is just a read |
| Expected graph shape | Tree-like with occasional sharing; small per-node cost | Large DAGs with heavy sharing; precise scheduling |
| Change propagation | Invalidation flags, minimal bookkeeping | Heights, a recompute heap, cutoffs: more bookkeeping, more control |
| Lifetimes | `acquire`/`release` on primitives; roots control liveness | Observers and scopes; necessary and unnecessary nodes |

As a rule of thumb, choose `Lwd` when the reactive graph is mostly a *view
tree* of documents or widgets, and resource lifetimes and a light runtime
matter. Choose `Incremental` when a large shared DAG needs cutoffs, scheduling
control and inspection tools, or when you are building a framework on top, as
the Bonsai user-interface library does.

Our small `Signal` is a third point in the same design space. It needs no
invalidation pass at all, and pays for that at sampling time: every sample walks
the whole graph below the root to compare revisions, even when nothing changed.
`Lwd`'s flags and `Incremental`'s heap exist to avoid that walk.

#### When Incremental Computing Wins

An incremental engine has overhead. It allocates a graph, stores a result at
every node, and checks or propagates on every update. That pays off when

- the computation is large and is updated *many times*,
- each update changes a *small part* of the inputs, and
- we need the outputs after each update.

A computation that runs once and is thrown away is faster and simpler as plain
code. So is one where every update changes most of the inputs: the engine would
recompute everything anyway and add its bookkeeping on top.


### 11.4 Incremental Fixpoints: Semi-Naive Evaluation

The engine of Section 11.3 needs a dependency graph without cycles. `Signal`
samples the dependencies of a node before it runs the node, so a node that
depended on itself would have to be sampled before it is sampled. A recursive
definition is such a node. Take a map of one-way roads and ask from which
places one can drive to which. There is a way from $x$ to $z$ if a road leads
from $x$ to $z$, or if a road leads from $x$ to some $y$ and there is a way
from $y$ to $z$. The set of connected pairs depends on the set of roads and on
itself.

This section computes such a set, and then computes it incrementally. The idea
of the chapter survives the cycle: after a change, work with the change and not
with the whole. The algorithm is called **semi-naive evaluation**. It comes
from databases, where it answers recursive queries, and program analyzers
that are written as sets of rules run on it.

#### Datalog in a Page

The usual notation for definitions of this kind is **Datalog**. Here is the
example of the roads, as two values from the library `datalog` of
`projects/datalog`. The function `parse` turns the text between `{|` and `|}`
into data.

<!-- $MDX file=../projects/datalog/examples.ml,part=reach -->
```ocaml
let reach_linear = parse {|
  path(X, Y) :- edge(X, Y).
  path(X, Z) :- edge(X, Y), path(Y, Z).     % one step, then a path
|}

let graph = parse {|
  edge(a, b). edge(b, c). edge(c, a).        % a triangle
  edge(c, d).                                % and an exit to d
|}
```

`graph` consists of four **facts**. An **atom** is a predicate name applied to
arguments, and a fact is an atom whose arguments are constants: `edge(a, b)`
says that an edge leads from `a` to `b`. The four edges form a triangle `a`,
`b`, `c` with an exit from `c` to `d`.

`reach_linear` consists of two **rules**. Names that begin with a capital
letter are variables, `:-` reads "if", and the comma reads "and". The first
rule says that there is a path from `X` to `Y` if there is an edge from `X` to
`Y`. The second says that there is a path from `X` to `Z` if there is an edge
from `X` to some `Y` and a path from `Y` to `Z`. The atom to the left of `:-`
is the **head** of the rule, and the atoms to the right are its **body**. A
`%` starts a comment.

These are inference rules in the sense of Chapter 1. The body atoms are the
premises and the head is the conclusion:

$$
\frac{\mathit{edge}(X, Y)}{\mathit{path}(X, Y)}
\qquad
\frac{\mathit{edge}(X, Y) \quad \mathit{path}(Y, Z)}{\mathit{path}(X, Z)}
$$

In Chapter 1 the letters of a rule stood for any proposition. Here the
variables stand for any constant. What is missing is the logic: there are no
connectives and no hypothetical assumptions, only atoms above and below the
line. A fact is a rule with no premises. A **rule instance** is a rule with
constants in place of its variables, and derivation trees are built from rule
instances. This tree derives `path(a, d)`:

$$
\frac{\dfrac{\,}{\mathit{edge}(a, b)} \quad
  \dfrac{\dfrac{\,}{\mathit{edge}(b, c)} \quad
    \dfrac{\dfrac{\,}{\mathit{edge}(c, d)}}{\mathit{path}(c, d)}}
  {\mathit{path}(b, d)}}
{\mathit{path}(a, d)}
$$

The meaning of a Datalog program is the set of all facts that have a derivation
tree. The definition mentions no order of evaluation. For our program the set
holds the four edges and twelve paths. From each of `a`, `b` and `c` a path
leads to all four nodes, the starting node included: once around the triangle.
No path starts at `d`.

How can the set be computed? We could search for the tree of one fact, from
its root upward. On the triangle that search needs care: a path from `a` can be
sought through `b`, then `c`, then `a` again, forever. **Bottom-up
evaluation** instead grows all trees at once, from the leaves. It collects the
facts that have a tree of height 1, which are the given facts, then those with
a tree of height at most 2, and so on. It stops when a level adds nothing.
Going around the triangle once more only derives facts we already have.

In OCaml a program is a list of rules:

<!-- $MDX file=../projects/datalog/syntax.ml,part=syntax -->
```ocaml
type term = Var of string | Const of string

type atom = { pred : string; args : term list }

type rule = { head : atom; body : atom list }
(* A fact is a rule with an empty body and a ground head. *)

type program = rule list
```

`Syntax.parse` is a tokenizer and a recursive-descent parser, about eighty
lines that we do not show, and `Syntax.show_rule` prints a rule back. We put
the rules and the facts together and look at the result:

```ocaml env=datalog
open Datalog
let program = Examples.reach_linear @ Examples.graph
```

```ocaml env=datalog
# List.length program;;
- : int = 6
# Syntax.show_rule (List.nth program 1);;
- : string = "path(X, Z) :- edge(X, Y), path(Y, Z)."
# Syntax.show_rule (List.nth program 2);;
- : string = "edge(a, b)."
# Syntax.check program;;
- : (unit, string) result = Ok ()
# Syntax.parse "path(X, Z) :- edge(X, Y)."
  |> Syntax.check |> Result.is_ok;;
- : bool = false
```

`Syntax.check` enforces the one restriction we need. Every variable in the
head of a rule must occur in its body. Then an instance whose premises are
facts has a fact as its conclusion. The rule in the last line is rejected
because its body says nothing about `Z`.

#### Matching and the Join

To use a rule we must find the instances whose premises are facts we have.
Start with one premise and one fact. The atom `edge(X, Y)` *matches* the fact
`edge(a, b)` under the substitution $[X := a;\ Y := b]$. The atom `edge(X, X)`
does not match it at all.

The engine keeps facts in a database. A value of type `Db.t` is a finite set
of facts, and a fact is a predicate name with a tuple of constants, such as
`("edge", ["a"; "b"])`. The module `Db` has the set operations `mem`, `add`,
`union`, `diff` and `cardinal`, and `Db.tuples pred db` lists the tuples of
one predicate. Matching takes an atom and such a tuple:

<!-- $MDX file=../projects/datalog/engine.ml,part=matching -->
```ocaml
type subst = (string * string) list    (* [X := a; Y := b; ...] *)

let apply (s : subst) t =
  match t with
  | Var v ->
      (match List.assoc_opt v s with Some c -> Const c | None -> t)
  | Const _ -> t

(* Extend s so that the arguments equal the tuple, or fail. This is
   unification with one side ground: only variables of the atom
   get values, and a bound variable must agree with the fact. *)
let rec match_args s args tuple =
  match args, tuple with
  | [], [] -> Some s
  | arg :: args, c :: tuple ->
      (match apply s arg with
       | Const d -> if c = d then match_args s args tuple else None
       | Var v -> match_args ((v, c) :: s) args tuple)
  | _ -> None                        (* the arities differ *)

let match_atom s atom tuple = match_args s atom.args tuple
```

Put this next to `unify` of Chapter 4. Both extend a substitution or fail, and
both begin by applying the substitution found so far. `unify` had unknowns on
both sides of an equation. Here the tuple has none, and that removes the hard
parts. A variable can only receive a constant, so there is no occurs check.
The right-hand sides of the substitution contain no variables, so a new binding
never has to be substituted into the older ones. Matching is unification with
one side ground.

```ocaml env=datalog
let atom text = (List.hd (Syntax.parse (text ^ "."))).Syntax.head
```

```ocaml env=datalog
# Engine.match_atom [] (atom "edge(X, Y)") ["a"; "b"];;
- : Engine.subst option = Some [("Y", "b"); ("X", "a")]
# Engine.match_atom ["Y", "c"] (atom "path(Y, Z)") ["c"; "d"];;
- : Engine.subst option = Some [("Z", "d"); ("Y", "c")]
# Engine.match_atom ["Y", "b"] (atom "path(Y, Z)") ["c"; "d"];;
- : Engine.subst option = None
# Engine.match_atom [] (atom "edge(X, X)") ["a"; "b"];;
- : Engine.subst option = None
```

In the third line `Y` is already `b`, and the fact begins with `c`. A body has
several atoms, and a database has many facts for each of them:

<!-- $MDX file=../projects/datalog/engine.ml,part=join -->
```ocaml
(* Every way to extend s so that the atom holds in db. *)
let matches db atom s =
  List.filter_map (match_atom s atom) (Db.tuples atom.pred db)

(* A body whose every atom comes with the database it is matched
   against. Each atom extends each substitution found so far in
   every way its database allows: this is the join. *)
let join (body : (Db.t * atom) list) : subst list =
  List.fold_left
    (fun substs (db, atom) ->
      List.concat_map (matches db atom) substs)
    [ [] ] body

let ground s atom : Db.fact =
  let constant t =
    match apply s t with
    | Const c -> c
    | Var v -> invalid_arg ("unsafe rule: unbound " ^ v) in
  atom.pred, List.map constant atom.args
```

This is the search by lists of alternatives of Chapter 6. `matches` returns
every way to go on from the substitution `s`, and the empty list when there is
none. `join` carries the substitutions through the body, atom by atom, and
`List.concat_map` continues from each alternative. Chapter 6's `concat_fold`
did the same with the partial solutions of a puzzle. A substitution that no
fact extends drops out of the list, and nothing more is computed from it.
Databases call this operation a **join**: it combines the facts of several
predicates that agree on the shared variables.

One detail of `join` looks odd. Each atom comes with its own database. For now
we give every atom the same one:

```ocaml env=datalog
let db = Db.add ("path", ["c"; "d"]) (Engine.facts Examples.graph)
let body = [db, atom "edge(X, Y)"; db, atom "path(Y, Z)"]
```

```ocaml env=datalog
# List.length (Engine.matches db (atom "edge(X, Y)") []);;
- : int = 4
# Engine.join body;;
- : Engine.subst list = [[("Z", "d"); ("Y", "c"); ("X", "b")]]
```

`Engine.facts` collects the given facts of a program into a database. The
first atom matches in four ways, one for each edge. Only `edge(b, c)` leads to
a `Y` from which the database has a path, so one substitution survives. It is
the instance at the middle of the derivation tree above, the one that concludes
`path(b, d)`.

#### Naive Saturation

A rule **fires** once for each instance that the join finds. `step` fires all
rules on a database and collects the heads:

<!-- $MDX file=../projects/datalog/engine.ml,part=step -->
```ocaml
(* A rule instance: the rule with values for its body variables.
   Each instance found is one firing of the rule. *)
type instance = rule * subst

let head_of ((r, s) : instance) = ground s r.head

(* The instances of a rule whose body atom j is matched against
   the database (choose j). *)
let fire choose r : instance list =
  join (List.mapi (fun j atom -> choose j, atom) r.body)
  |> List.map (fun s -> r, s)

(* The immediate consequences: the heads of all instances of all
   rules whose bodies hold in db. *)
let step (p : program) db =
  let instances = List.concat_map (fire (fun _ -> db)) p in
  Db.of_list (List.map head_of instances)
```

`step p db` is the set of **immediate consequences** of `db`: the conclusions
of all instances whose premises are in `db`. In terms of trees, it adds one
level. A fact is a rule with an empty body. The join of an empty body is the
list `[ [] ]`, one empty substitution, so a fact fires once whatever `db` is,
and `step p Db.empty` returns the given facts. From there we apply `step`
again and again until the database stops changing:

```ocaml env=datalog
(* db, step p db, step p (step p db), ... until nothing changes *)
let rec levels p db =
  let next = Engine.step p db in
  if Db.equal next db then [db] else db :: levels p next

let least_model p = List.hd (List.rev (levels p Db.empty))
```

```ocaml env=datalog
# List.map Db.cardinal (levels program Db.empty);;
- : int list = [0; 4; 8; 12; 16]
```

The database at position $k$ holds the facts with a derivation tree of height
at most $k$. The tree of `path(a, d)` above has height 4, and that is where
the fact first appears:

```ocaml env=datalog
let () =
  let level k = List.nth (levels program Db.empty) k in
  let goal = "path", ["a"; "d"] in
  assert (not (Db.mem goal (level 3)) && Db.mem goal (level 4));
  let model = least_model program in
  assert (Db.equal (Engine.step program model) model);
  assert (List.length (Db.tuples "path" model) = 12);
  assert (List.for_all (fun t -> List.hd t <> "d")
            (Db.tuples "path" model))
```

**Why the loop ends.** `step p` is *monotone*: a larger database has at least
the consequences of a smaller one, because a body that held still holds. The
empty database is contained in every database, in particular in
`step p Db.empty`. Applying the monotone `step p` to both sides, level 1 is
contained in level 2, and so on: the levels only grow. They cannot grow
forever. A derived fact consists of a predicate of the program and constants
of the program, and there are finitely many such facts: with four nodes, at
most sixteen paths.

**Why the result is the least one.** The last level `m` satisfies
`step p m = m`. Such a database is a **fixpoint** of `step p`: it is closed
under the rules, and everything in it is the conclusion of some instance. Now
take any database `m'` that is closed under the rules, meaning that
`step p m'` is contained in `m'`. The empty database is contained in `m'`. If
a level is contained in `m'`, then so is the next one, by monotonicity and
closure. So every level is contained in `m'`, and `m` is the *least*
fixpoint. It is also called the **least model** of the program. A program can
have other fixpoints. They contain facts that support each
other in a circle and have no derivation tree:

```ocaml env=datalog
let () =
  let circular = Syntax.parse "q(a) :- q(a)." in
  assert (Db.is_empty (least_model circular));
  let belief = Db.of_list ["q", ["a"]] in
  assert (Db.equal (Engine.step circular belief) belief)
```

The engine of the project runs the same loop with two additions. It counts
what it does, and it takes the kind of round as a parameter, because we are
about to write a better one. The naive round is `step` without the final
collecting of heads:

<!-- $MDX file=../projects/datalog/engine.ml,part=naive_round -->
```ocaml
(* A round takes the rules, the full database and the facts that
   are new since the last round, the delta, and returns the
   instances it fires. Naive evaluation ignores the delta. *)
let naive_round rules db _delta =
  List.concat_map (fire (fun _ -> db)) rules
```

<!-- $MDX file=../projects/datalog/engine.ml,part=driver -->
```ocaml
type stats = {
  rounds : int;         (* the last round finds nothing new *)
  firings : int;        (* instances fired, old heads included *)
  derived : int list;   (* the number of new facts of each round *)
}

(* Run rounds until one derives nothing new. The first delta is
   given; observe sees each firing with its round number. *)
let run ?(observe = fun _ _ -> ()) round rules db delta =
  let rec loop n db delta firings derived =
    let fired = round rules db delta in
    List.iter (observe n) fired;
    let heads = Db.of_list (List.map head_of fired) in
    let fresh = Db.diff heads db in
    let firings = firings + List.length fired in
    let derived = Db.cardinal fresh :: derived in
    if Db.is_empty fresh then
      db, { rounds = n; firings; derived = List.rev derived }
    else loop (n + 1) (Db.union db fresh) fresh firings derived
  in
  loop 1 db delta 0 []
```

<!-- $MDX file=../projects/datalog/engine.ml,part=saturate -->
```ocaml
(* From the given facts, which are all new in the first round:
   rules whose bodies use only given predicates fire then, and
   never again under semi-naive evaluation. *)
let saturate_with ?observe round (p : program) =
  let base = facts p in
  run ?observe round (rules p) base base

let naive ?observe p = saturate_with ?observe naive_round p
let semi_naive_simple ?observe p =
  saturate_with ?observe simple_round p
let semi_naive ?observe p = saturate_with ?observe delta_round p
```

`rules p` are the rules of `p` that have a body. The driver starts one level
up, from the given facts, so its round $n$ builds the trees of height $n + 1$.
A database that no round can extend is called **saturated**. `Engine.naive`
is our reference: it returns the least model, and on the triangle it derives
four paths in each of three rounds and none in the fourth.

```ocaml env=datalog
let () =
  let db, stats = Engine.naive program in
  assert (Db.equal db (least_model program));
  assert (stats.rounds = 4 && stats.derived = [4; 4; 4; 0])
```

The other two evaluations in the listing have to wait for their rounds. First
we count what the naive one does. The driver's `observe` hook sees every
firing, and we use it to record the heads fired in each round:

```ocaml env=datalog
let trace round p =
  let log = ref [] in
  let observe n inst = log := (n, Engine.head_of inst) :: !log in
  let _, stats = Engine.saturate_with ~observe round p in
  List.init stats.rounds (fun i ->
    List.filter_map
      (fun (n, h) -> if n = i + 1 then Some h else None) !log)

let fired round p = List.map List.length (trace round p)
let firings round p = List.fold_left ( + ) 0 (fired round p)
```

A graph without a cycle is easier to count on. `Examples.chain n` is the chain
of $n$ edges from `n0` to `n1`, from `n1` to `n2`, and so on up to the node
numbered $n$.

```ocaml env=datalog
let chain4 = Examples.reach_linear @ Examples.chain 4
let chain10 = Examples.reach_linear @ Examples.chain 10
```

On the chain of four edges there are $4 + 3 + 2 + 1 = 10$ paths: four that
span one edge, three that span two, and so on. Each has exactly one derivation
tree, so the two rules have ten instances whose premises are ever true. Before
reading on, work out how many instances the naive evaluation fires in each of
its rounds, and how many in total.

```ocaml env=datalog
# (snd (Engine.naive chain4)).derived;;
- : int list = [4; 3; 2; 1; 0]
# fired Engine.naive_round chain4;;
- : int list = [4; 7; 9; 10; 10]
# firings Engine.naive_round chain4;;
- : int = 40
# firings Engine.naive_round chain10;;
- : int = 440
```

Round 3 fires nine instances to find the two paths that span three edges. The
other seven conclusions are the paths of rounds 1 and 2, found again in the
same way as before. The last round fires all ten instances to learn that
nothing is new. Forty firings produce ten facts, and on the chain of ten edges
440 firings produce 55. Every round derives again everything that the rounds
before it derived.

#### The Delta of a Join

Which firings could a round skip? Take an instance whose premises were all in
the database before the previous round began. That round fired it, or an
earlier one did, and its conclusion is in the database now. So a round only
needs the instances that use at least one fact that is *new since the previous
round*. These new facts are called the **delta**. The driver has them at
hand: they are `fresh`, which it computes to learn when to stop, and it passes
them to the next round. The naive round ignored that argument.

How do we find the instances that use a new fact without finding all the
others first? Take a body of two atoms. Write $A$ for the facts that the first
atom could match before the previous round, and $B$ for those that the second
atom could match. Write $A \bowtie B$ for the set of instances that the join
finds among them. The previous round added the facts $\Delta A$ and
$\Delta B$, none of which was there before. An instance now takes its first
fact from $A$ or from $\Delta A$, and its second from $B$ or from
$\Delta B$. That makes four kinds of instances, and each instance
is of exactly one kind:

$$
(A \cup \Delta A) \bowtie (B \cup \Delta B) \;=\;
(A \bowtie B) \;\cup\; (\Delta A \bowtie B) \;\cup\; (A \bowtie \Delta B)
\;\cup\; (\Delta A \bowtie \Delta B)
$$

The first kind was fired in an earlier round. The other three are the change
of the join:

$$
\Delta (A \bowtie B) \;=\;
(\Delta A \bowtie B) \;\cup\; (A \bowtie \Delta B) \;\cup\;
(\Delta A \bowtie \Delta B)
$$

Read the same line with numbers in place of sets:
$(a + \Delta a)(b + \Delta b) - ab = \Delta a \cdot b + a \cdot \Delta b +
\Delta a \cdot \Delta b$. This is the product rule for differences. The
product rule of calculus, $(f \cdot g)' = f' \cdot g + f \cdot g'$, is what
remains of it when the changes become arbitrarily small, because the product
of two small changes vanishes next to the other two terms. In a Datalog round
nothing is small. A round may add as many facts as there were before, and the
third term has to be kept.

We have met this rule twice. Chapter 2 differentiated a product type by it:
the derivative of $x \cdot x \cdot x$ was a sum of three terms, one for each
position of the hole. No third kind of term arose there, because a context has
exactly one hole. A rule instance can have new facts at several positions at
once. In Chapter 6 a dual number was a value together with its derivative,
and the tangent of a product was computed by the product rule. The driver's
`db` and `delta` travel together in the same way: a value with its change.

There are two ways to keep the third term without a third join. Both use a
join for each position of the delta, as Chapter 2 had a term for each position
of the hole. The simple way gives the other atom everything, old and new:

$$
\Delta A \bowtie (B \cup \Delta B) \quad \text{and} \quad
(A \cup \Delta A) \bowtie \Delta B .
$$

This covers all three kinds, and it covers $\Delta A \bowtie \Delta B$ twice.
The second way gives the atoms *before* the delta the old facts only:

$$
\Delta A \bowtie (B \cup \Delta B) \quad \text{and} \quad
A \bowtie \Delta B .
$$

Now the two joins have no instance in common. The same works for a body of
$k$ atoms, with $k$ **variants** of the rule. Variant $i$ matches atom $i$
against the delta, the atoms before it against the old facts, and the atoms
after it against everything. It finds the instances whose *first* new fact is
at atom $i$. An instance that uses a new fact has a first one, so exactly one
variant finds it. Here is why `join` takes a database for each atom:

<!-- $MDX file=../projects/datalog/engine.ml,part=variants -->
```ocaml
(* For a rule with k body atoms, k variants: variant i matches
   atom i against the delta, so it finds only instances that use
   a new fact. (choose i j) is the database of atom j in variant
   i. *)
let variants choose r =
  List.concat (List.mapi (fun i _ -> fire (choose i) r) r.body)
```

<!-- $MDX file=../projects/datalog/engine.ml,part=simple_round -->
```ocaml
(* Simple: every other atom against the full database. An
   instance using two new facts is found by two variants. *)
let simple_round rules db delta =
  List.concat_map
    (variants (fun i j -> if j = i then delta else db))
    rules
```

<!-- $MDX file=../projects/datalog/engine.ml,part=delta_round -->
```ocaml
(* Non-overlapping: atoms before i against the database without
   the delta, so variant i finds the instances whose first new
   fact is at atom i. Each instance is found once. *)
let delta_round rules db delta =
  let old = Db.diff db delta in
  let choose i j =
    if j < i then old else if j = i then delta else db in
  List.concat_map (variants choose) rules
```

The driver's `db` already contains the delta, so the old facts are
`Db.diff db delta`. `Engine.semi_naive` runs the driver with `delta_round`.
The given facts are the first delta. A rule such as the first rule of
`reach_linear`, whose body mentions only given predicates, therefore fires in
round 1 and never again. What do you expect on the chain of four edges?

```ocaml env=datalog
# fired Engine.delta_round chain4;;
- : int list = [4; 3; 2; 1; 0]
# firings Engine.delta_round chain10;;
- : int = 55
```

Each of the ten instances fires once, in the round after its last premise
arrived. On a chain of $n$ edges the naive evaluation fires
$n(n+1)(n+2)/3$ instances and the semi-naive one $n(n+1)/2$, one for each
path. The assertions check these counts for small $n$. They also check which
paths each kind of round fires on the chain of four edges, where `span` is the
number of edges between the two ends of a path fact:

```ocaml env=datalog
let span ((_, tuple) : Db.fact) =      (* path(n1, n3) spans 2 *)
  match List.map (fun c -> Scanf.sscanf c "n%d" Fun.id) tuple with
  | [i; j] -> j - i
  | _ -> invalid_arg "span"

let spans heads = List.sort_uniq compare (List.map span heads)

let () =
  (* naive round k: all paths that span at most k edges *)
  List.iteri
    (fun i heads ->
      assert (spans heads = List.init (min (i + 1) 4) succ))
    (trace Engine.naive_round chain4);
  (* semi-naive round k: the paths that span exactly k edges *)
  List.iteri
    (fun i heads ->
      assert (spans heads = if i < 4 then [i + 1] else []))
    (trace Engine.delta_round chain4);
  for n = 1 to 12 do
    let p = Examples.reach_linear @ Examples.chain n in
    assert (firings Engine.naive_round p
            = n * (n + 1) * (n + 2) / 3);
    assert (firings Engine.delta_round p = n * (n + 1) / 2)
  done
```

Lay the rounds out with a row for each round and a column for each path. The
naive rounds fill a staircase, and the semi-naive rounds keep only its front
edge.

![The rounds of both evaluations of `reach_linear` on the chain of four edges. A naive round fires every instance whose premises are known, so the paths of earlier rounds are derived again in every later round. A semi-naive round fires only the instances that use a fact of the previous round. Both find the same new facts in every round: 40 firings against 10.](ch11-datalog-rounds.svg){.technical-figure}

On this program the two semi-naive rounds do the same work. An instance of
the second rule can have only one new fact, its path, because the edges are
old after round 1. To tell the two apart we need a rule with two atoms that
can both be new:

<!-- $MDX file=../projects/datalog/examples.ml,part=reach_double -->
```ocaml
let reach_double = parse {|
  path(X, Y) :- edge(X, Y).
  path(X, Z) :- path(X, Y), path(Y, Z).     % a path, then a path
|}
```

`reach_double` builds a path from two paths. It derives the same facts as
`reach_linear`, in fewer rounds and by more instances: a path that spans three
edges can be cut after the first edge or after the second.

```ocaml env=datalog
let double4 = Examples.reach_double @ Examples.chain 4
let double10 = Examples.reach_double @ Examples.chain 10
```

```ocaml env=datalog
# (snd (Engine.semi_naive double4)).derived;;
- : int list = [4; 3; 3; 0]
# fired Engine.naive_round double4;;
- : int list = [4; 7; 12; 14]
# fired Engine.simple_round double4;;
- : int list = [4; 6; 6; 2]
# fired Engine.delta_round double4;;
- : int list = [4; 3; 5; 2]
```

Look at round 3. Before it, the paths that span one edge are old and the
paths that span two edges are the delta. We can ask `join` for each of the
four kinds of instances of the recursive rule:

```ocaml env=datalog
let paths k =         (* the paths of chain 4 that span k edges *)
  Db.of_list (List.init (5 - k) (fun i ->
    "path", [Examples.node i; Examples.node (i + k)]))

let old = paths 1 and delta = paths 2
let all = Db.union old delta

let recursive = List.nth Examples.reach_double 1
let found first second =       (* the conclusions, as text *)
  Engine.join (List.combine [first; second] recursive.body)
  |> List.map (fun s -> Engine.ground s recursive.head)
  |> List.map Db.show_fact
```

```ocaml env=datalog
# found old old;;
- : string list = ["path(n0, n2)"; "path(n1, n3)"; "path(n2, n4)"]
# found delta old;;
- : string list = ["path(n0, n3)"; "path(n1, n4)"]
# found old delta;;
- : string list = ["path(n0, n3)"; "path(n1, n4)"]
# found delta delta;;
- : string list = ["path(n0, n4)"]
```

Each list has one conclusion for each instance. The three instances with two
old facts conclude the paths that span two edges, which round 2 found. The
single instance with two new facts concludes `path(n0, n4)` from
`path(n0, n2)` and `path(n2, n4)`. Now count the three kinds of rounds on
these sets:

```ocaml env=datalog
let () =
  let count a b = List.length (found a b) in
  (* naive: all four kinds *)
  assert (count all all = 3 + 2 + 2 + 1);
  (* simple: the instance with two new facts is found twice *)
  assert (count delta all + count all delta = 3 + 3);
  (* non-overlapping: every instance with a new fact, once *)
  assert (count delta all + count old delta = 3 + 2)
```

The naive round fires all eight, and the four instances of the first rule
again, which gives the 12 of the transcript. The simple round fires six,
because both of its variants find the instance with two new facts. The
non-overlapping round fires five.

Drawn as a rectangle, with the facts for the first atom along one side and
those for the second atom along the other, the four kinds of instances are
four regions. The old facts span the region that earlier rounds dealt with.
The new facts add a strip on each side, and the two strips meet in a corner.

![The join of round 3 for the rule `path(X, Z) :- path(X, Y), path(Y, Z)` on the chain of four edges. Columns are the facts for the first atom, rows those for the second; a filled cell is a pair that joins, labelled with the path it concludes. The three shaded regions are the change of the join. The simple round covers the corner twice.](ch11-delta-join.svg){.technical-figure}

Five firings for three new facts is still more than one each. `path(n0, n3)`
is concluded twice, by two different instances, and so is `path(n1, n4)`. That
repetition belongs to the program, not to the evaluation: `reach_double` has
more derivation trees than `reach_linear`. Semi-naive evaluation fires every
instance once. It does not choose among derivations.

#### Checking Against the Reference

The naive evaluation is slow and simple, which makes it the reference model.
The claim to check is that the three kinds of rounds compute the same
database, and that this database is the least model that `levels` reaches:

```ocaml env=datalog
let all_rounds =
  Engine.[naive_round; simple_round; delta_round]

let agree p =
  let reference = least_model p in
  List.for_all
    (fun round ->
      Db.equal (fst (Engine.saturate_with round p)) reference)
    all_rounds

let () =
  let open Examples in
  List.iter (fun p -> assert (agree p))
    [ program; chain10; double10; reach_linear @ cycle 5;
      reach_double @ cycle 5; same_generation; points_to ]
```

`Examples.cycle n` closes $n$ nodes into a ring; the last two programs appear
below and in the exercises. The three evaluations differ only in the number of
firings:

```ocaml env=datalog
let counts p = List.map (fun round -> firings round p) all_rounds
```

```ocaml env=datalog
# counts chain10;;
- : int list = [440; 55; 55]
# counts double10;;
- : int list = [525; 208; 175]
# counts program;;
- : int list = [40; 16; 16]
```

On the triangle the semi-naive evaluation fires 16 instances for 12 paths.
The four extra firings are its last round. `path(a, b)`, for one, is concluded
a second time, from `edge(a, b)` and the new fact `path(b, b)`: the edge
followed by a trip around the triangle. Likewise `path(c, d)` is concluded
again from `edge(c, a)` and `path(a, d)`.

```ocaml env=datalog
let () =
  let rounds = trace Engine.delta_round program in
  List.iter
    (fun twice ->
      assert (List.mem twice (List.nth rounds 0));
      assert (List.mem twice (List.nth rounds 3)))
    ["path", ["a"; "b"]; "path", ["c"; "d"]]
```

The driver subtracts the known facts from the heads of a round, finds nothing
left, and stops. That subtraction is the cutoff of Section 11.3: a fact derived
again is a change that changes nothing, and it is not passed on. It is also
what ends the loop on a graph with a cycle.

Seven examples are not much evidence. The test `laws` of `projects/datalog`
generates 400 random programs from a fixed seed and checks more on each of
them: that the three evaluations agree round by round, that the result is a
fixpoint of `step` which contains the given facts, that every derived fact has
a derivation from facts of earlier rounds, and that `delta_round` never fires
an instance twice in a run.

#### Facts That Arrive Later

Nothing in the driver says where its first delta comes from. So far it was the
given facts of the program. It can as well be a few facts that arrive after the
database was saturated:

<!-- $MDX file=../projects/datalog/engine.ml,part=extend -->
```ocaml
(* New base facts for a saturated database: the facts not known
   yet are the first delta, and the rounds continue from there. *)
let extend ?observe (p : program) saturated new_facts =
  let fresh = Db.diff (Db.of_list new_facts) saturated in
  let db = Db.union saturated fresh in
  run ?observe delta_round (rules p) db fresh
```

Saturate the chain of ten edges, and then add an eleventh edge at its end.
How many instances must fire?

```ocaml env=datalog
let () =
  let saturated, _ = Engine.semi_naive chain10 in
  let edge = "edge", ["n10"; "n11"] in
  let extended, stats = Engine.extend chain10 saturated [edge] in
  let chain11 = Examples.reach_linear @ Examples.chain 11 in
  let scratch, full = Engine.semi_naive chain11 in
  assert (Db.equal extended scratch);
  assert (stats.firings = 11 && full.firings = 66);
  assert (stats.derived = [1; 1; 1; 1; 1; 1; 1; 1; 1; 1; 1; 0])
```

Eleven: one for each new path, the paths that end at `n11`. Starting again
from the eleven edges fires 66 instances, 55 of them to find what we had. The
test `laws` checks on its random programs that `extend` returns the database
that saturating from scratch returns.

This is the incremental computing of Section 11.3 for a recursive definition.
The new facts play the part of a changed input. The rounds fire only the
instances that the change reaches, as a sample ran only the nodes that depend
on a changed input. A fact derived again stops at the subtraction, as an
unchanged value stopped at a cutoff. Two things differ. A `Signal` node that
is reached runs its whole function again on its new arguments, because the
engine knows nothing about that function. A round knows that its function is
a join, so it computes the change of the result from the change of the
arguments. And where the dependencies form a cycle, the rounds follow the
change around it until the delta is empty.

Two kinds of change do not come this cheaply.

**Deletion.** Everything above relied on a database that only grows. Suppose
we take `edge(c, a)` out of the triangle. `path(c, a)` must go, and so must
`path(b, b)`, whose every derivation goes through that edge. `path(a, b)` must
stay. It is concluded twice, and its first derivation, from `edge(a, b)`
alone, is untouched. Removing the conclusions of all instances that used a
deleted fact therefore removes too much.

Two repairs are known. *Counting* keeps with each fact the number of instances
that conclude it, and removes the fact when the number reaches zero. It goes
wrong on recursive programs. Take `edge(c, d)` out of the triangle instead.
No path to `d` should remain. But `path(c, d)` is also concluded from
`edge(c, a)` and `path(a, d)`, which rests on `path(b, d)`, which rests on
`path(c, d)`. Each of the three keeps a count of one. They support each other
in a circle, as `q(a)` supported itself above. *Delete and rederive* first
removes too much, by a semi-naive run that propagates the deletions, and then
puts back whatever still has a derivation from the facts that remain.
Exercise 7 builds both.

**Negation.** Suppose we add a predicate for the pairs without a path:

```text
unreachable(X, Y) :- node(X), node(Y), not path(X, Y).
```

With `not` in a body, `step` is no longer monotone: more paths mean fewer
unreachable pairs. The first round would conclude `unreachable(a, d)`, because
`path(a, d)` is not in the database yet, and no later round takes a fact back.
The repair is an order of work. Saturate `path` first, and evaluate the new
rule afterwards, when the absence of a path fact is final. A program is
**stratified** when its predicates can be arranged in layers so that a negated
atom always refers to a lower layer. Each layer is then saturated in turn, by
the engine we have. Not every program can be arranged so: in
`win(X) :- move(X, Y), not win(Y)` the predicate `win` depends on its own
negation. Exercise 6 adds stratified negation to the engine.

#### A Program Analysis in Four Rules

Reachability is the textbook example, and the rules can say more than that.
Here is a question about programs. A language has variables that hold
references to objects, and objects with fields. For each variable, which
objects can it refer to when the program runs? A compiler wants to know, for
instance to decide whether two variables can ever name the same object. The
statements of the program become facts, and four rules answer the question:

<!-- $MDX file=../projects/datalog/examples.ml,part=points_to -->
```ocaml
(* Andersen's points-to analysis: pt(V, H) says that variable V
   may point to the object allocated at site H, hpt(G, F, H) that
   field F of object G may point to H. *)
let points_to = parse {|
  pt(V, H) :- new(V, H).                           % v = new h
  pt(V, H) :- assign(V, W), pt(W, H).              % v = w
  pt(V, H) :- load(V, W, F), pt(W, G), hpt(G, F, H). % v = w.f
  hpt(G, F, H) :- store(V, F, W), pt(V, G), pt(W, H). % v.f = w
  % The program, one statement per line.
  new(a, h1).                                      % a = new h1
  new(b, h2).                                      % b = new h2
  assign(c, a).                                    % c = a
  store(c, f, b).                                  % c.f = b
  load(d, a, f).                                   % d = a.f
  new(e, h3).                                      % e = new h3
  assign(a, e).                                    % a = e
  store(e, g, d).                                  % e.g = d
  load(x, c, g).                                   % x = c.g
  assign(y, x).                                    % y = x
|}
```

An object is named by the place where it is created: `h1` is whatever the
first `new` creates. The analysis does not run the program. It ignores the
order of the statements and treats every statement as one that may run at any
time. So its answer covers every run: if a variable can refer to an object in
some run, the fact is derived. The price is that it may also derive facts that
no run makes true. The predicates `pt` and `hpt` depend on each other, and the
longest derivation needs seven rounds:

```ocaml env=datalog
let () =
  let db, stats = Engine.semi_naive Examples.points_to in
  let targets v =
    List.filter_map
      (function [w; h] when w = v -> Some h | _ -> None)
      (Db.tuples "pt" db) in
  assert (targets "a" = ["h1"; "h3"]);
  assert (targets "c" = ["h1"; "h3"]);
  assert (targets "x" = ["h2"] && targets "y" = ["h2"]);
  assert (stats.rounds = 8 && stats.firings = 13);
  assert (firings Engine.naive_round Examples.points_to = 73)
```

Follow `x`. The statement `x = c.g` reads the field `g` of whatever `c` refers
to. `c` was assigned from `a`, and `a` is later assigned from `e`, so `c` may
refer to `h3` as well as to `h1`. The statement `e.g = d` stores into field
`g` of `h3` what `d` refers to, and `d` got `h2` out of field `f` of `h1`. So
`x` may refer to `h2`. Run in order, the program copies `a` into `c` before
`a` is reassigned. Then `c` refers to `h1` only, whose field `g` is never
set, and `x` never refers to `h2`. This is a fact that the analysis derives
and no run makes true.

This is an inclusion-based points-to analysis, of the kind named after Lars
Andersen, in the form used for object-oriented languages. Analyses of whole
programming languages have been written in the same style, with many more
predicates and rules. Datalog engines run them by semi-naive evaluation, with
indexes in place of the linear scan of `matches` (Exercise 8).

Chapter 13 gives two notions of this section a general setting. Saturation,
as a function from the given facts to a database, is monotone, returns at
least what it was given, and changes nothing when applied twice. Chapter 13
calls such a function a *closure operator*. And replacing what a program
computes by a coarser description that covers it is the subject of its section
on *abstract interpretation*.

### 11.5 Summary

Each of the three techniques of this chapter makes something explicit that a
naive program leaves implicit, and each lets work stay local.

**Zippers** make *where we are* explicit. A location is a subtree together with
its context, the path back to the root. Navigation and local rewriting, as in
the pull-out example, become pattern matching on the top of the context, and
an edit costs the depth of the focus.

**Incremental computing** makes *what depends on what* explicit. We write
ordinary-looking code and the engine builds a dependency graph, caches every
node and recomputes only what a change reaches. Dynamic dependencies make
reachability part of the meaning. `Lwd` invalidates eagerly and recomputes on
sampling, with explicit resource lifetimes, and suits view trees.
`Incremental` stabilizes in height order with cutoffs, and suits large shared
graphs.

Our own engine, the module `Signal`, pulls changes from the root at sampling
time and compares revisions. Its four promises (no glitches, at most one run
per change, reachability under `bind`, and cutoffs that stop exactly the
unchanged values) are tested in `projects/reactive`.

**Semi-naive evaluation** makes *what is new* explicit. A Datalog program
defines a set of facts by rules, possibly in terms of itself, where a
dependency graph of values would have a cycle. Its meaning is the set of facts
with a derivation tree, which is the least fixpoint of the function `step`.
Naive evaluation applies `step` until nothing changes and derives everything
again in every round. Semi-naive evaluation hands each round the delta of the
round before. It joins the delta with the rest by the product rule for
differences and keeps the corner term, and in its non-overlapping form every
rule instance fires once. Started from facts that arrive later, the same loop
maintains a saturated database under insertion. Deletion and negation need
more: rederivation, and an order among the predicates. The engine is tested
against naive evaluation in `projects/datalog`.

Chapter 12 goes back to the dependency graphs of Section 11.3 and adds time
to them: an input that changes at every tick, and nodes that remember the
previous tick.

### 11.6 Exercises

#### Exercise 1: Non-Commutative Context Rewriting

**Practice.** Extend the "pull out a subexpression" example of Section 11.2 to
expressions with `-` and `/`. These operators are not commutative, so the rule
that swaps sides needs a replacement, and the direction of the grandparent step
can no longer be ignored. Extend the `eval` check, and say which inputs you must
exclude from it for division.

#### Exercise 2: Text Editor Zipper

**Practice.** Implement a simple text-editor buffer as a zipper.

1. Define a buffer type as a zipper over characters, with the cursor at the
   split between the text to its left and the text to its right.
2. Implement `insert_char`, `delete_char`, `move_left`, `move_right`,
   `move_to_start` and `move_to_end`.
3. Add word-based movement: `move_word_left` and `move_word_right`.

#### Exercise 3: Zipper Laws

**Proof.** For the document zipper of Section 11.1:

1. Prove that `go_up (go_down loc) = loc` whenever `go_down loc` is defined, and
   that `go_left (go_right loc) = loc` whenever `go_right loc` is defined.
2. List the partial moves and test each at the root and at the first and last
   sibling.
3. Replace one `Text` deep inside a large document in two ways: with the zipper,
   and with a recursive function that rebuilds the document from the root. How
   many nodes does each allocate?

#### Exercise 4: Reactive Spreadsheet

**Project.** Build a tiny spreadsheet on the `Signal` module of Section 11.3
(or on `Lwd` or `Incremental` if you have them installed). Some cells are input
variables, and others are formulas over cells. Count how many formulas are
recomputed when one input cell changes, and compare with the number of cells
that depend on it.

#### Exercise 5: Dynamic Dependency Graphs

**Practice.** Using `bind`, build a computation with a toggle that chooses
which of two subgraphs is active. Log recomputations as in Section 11.3 and
explain what is recomputed when the toggle flips, and what is recomputed when
an input of the inactive subgraph changes.

#### Exercise 6: Stratified Negation

**Project.** Extend a copy of the engine of `projects/datalog` with negated
atoms in rule bodies, as described in Section 11.4.

1. Extend the syntax and the parser so that a body atom can be written
   `not path(X, Y)`. Extend `check`: every variable of a negated atom must
   also occur in an atom of the same body that is not negated. What would go
   wrong in `join` without this requirement?
2. Compute the layers. Give every predicate a number such that the predicate
   in the head of a rule is at least as high as each predicate in the body, and
   strictly higher than each negated one. Report an error when no such
   numbering exists.
3. Saturate the layers in order, each with `semi_naive` on the rules whose
   heads belong to it. In `join`, a negated atom keeps a substitution exactly
   when the atom, with the substitution applied, is absent from the database.
4. Test on `unreachable` over the triangle with an exit. Predict the answer
   first: sixteen pairs of nodes, twelve paths. Check that the `win` program
   is rejected.

#### Exercise 7: Deletion

**Project.** Write `retract`, which takes a program, its saturated database
and a list of given facts to remove, and returns the saturated database of the
program without those facts.

1. *Counting.* While saturating, record for every fact the number of rule
   instances that conclude it; a given fact counts as one more. To retract,
   lower the counts of the conclusions of all instances that use a removed
   fact, and remove a fact when its count reaches zero. Check the result
   against saturating from scratch on `reach_linear` over `chain n`. Then
   reproduce the failure described in Section 11.4 on the triangle.
2. *Delete and rederive.* First collect every fact that is concluded by an
   instance using a removed fact, round after round, with the removed facts as
   the first delta. Take all of these out. Then put back each of them that is
   still the conclusion of an instance whose premises remain, and continue
   with `extend`.
3. State the law that `retract` should satisfy, and test it on random graphs
   in the manner of `projects/datalog/laws.ml`. Compare the firings of a
   retraction with those of saturating from scratch.

#### Exercise 8: An Index on the First Argument

**Experiment.** `Engine.matches` tries every tuple of a predicate, and most
attempts fail.

1. In a copy of the engine, count the calls of `match_atom` during
   `semi_naive` on `reach_linear` over `chain n` for $n = 10, 20, 40$. How
   does the count grow, compared with the number of firings?
2. Keep, next to the set of tuples of each predicate, a map from a constant to
   the tuples that begin with it. Use it in `matches` whenever the first
   argument of the atom is a constant under the current substitution. Measure
   again.
3. In the recursive rule of `reach_linear`, the atom `path(Y, Z)` is matched
   after `edge(X, Y)`, so its first argument is known. Now swap the two atoms
   of the body. The program means the same. What happens to the number of
   attempts, with and without the index? Which atom of a variant would you
   match first?

#### Exercise 9: Same Generation

**Practice.** Two people are of the same generation if they are siblings, or
if they have parents of the same generation:

<!-- $MDX file=../projects/datalog/examples.ml,part=same_generation -->
```ocaml
let same_generation = parse {|
  % parent(P, C): P is a parent of C.
  sg(X, Y) :- parent(P, X), parent(P, Y).          % siblings
  sg(X, Y) :- parent(P, X), sg(P, Q), parent(Q, Y). % cousins
  parent(ann, bob). parent(ann, cat).
  parent(bob, dan). parent(cat, eve). parent(cat, fay).
  parent(dan, gus). parent(eve, hal).
|}
```

1. Draw the family tree and predict the `sg` facts. Note that the first rule
   also concludes `sg(bob, bob)`. Check your prediction with
   `Engine.semi_naive Examples.same_generation`.
2. Write out the three variants of the second rule in the non-overlapping
   form, and say which database each atom is matched against. All `parent`
   facts are given. Which of the variants can fire after round 1?
3. Compare `fired Engine.simple_round` with `fired Engine.delta_round` on this
   program, and explain the difference in round 1.

#### Exercise 10: The Book as a Database

**Practice.** Every chapter of this book begins with a line of prerequisites.

1. Write them down as facts such as `needs(11, 2)`; a number is a constant.
   Define `requires`, the chapters a chapter depends on directly or through
   other chapters.
2. Ask the engine which chapters Chapter 13 requires, and which chapters
   require Chapter 2. Add the rule `cyclic :- requires(X, X).` and confirm
   that `cyclic` is not derived.
3. Suppose a new chapter is added that needs Chapters 6 and 11. Add its facts
   with `Engine.extend` and compare the firings with those of saturating the
   enlarged program from scratch.
4. With the negation of Exercise 6, list the chapters that can be read without
   the optional Chapter 5.

#### Exercise 11: The Derivative of `step`

**Proof.** Section 11.4 argued that a semi-naive round finds exactly the
instances that use a new fact. Stated for databases, this is a law about
`step`. For every program `p` with rules `rules p`, and all databases `db` and
`delta`, let `both` be `Db.union db delta`. Then `step p both` consists of
`step p db` together with the heads of
`delta_round (rules p) both delta`.

1. Prove the law for a rule with $k$ body atoms, by sorting the instances
   over `both` according to the position of their first fact from `delta`.
2. Test the law on the examples of `projects/datalog`, with random subsets of
   the least model as `db` and `delta`.
3. Does the law hold with `simple_round` in place of `delta_round`? Does it
   hold with a round that matches atom $i$ against `delta` and *all* other
   atoms against the old facts only, as the product rule of calculus would
   suggest? Give a proof or the smallest counterexample you can find.
