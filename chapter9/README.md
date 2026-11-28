## Chapter 9: Monads

![Chapter 9 illustration](Curious_OCaml-chapter_9.jpg){.chapter-image}

**Prerequisites:** Chapter 3 (exceptions, `result` and the store), Chapter 4
(modules, signatures and functors), Chapter 6 (folds, Countdown and Honey
Islands) and Chapter 8 (lazy values and lazy lists). The parser combinators
of Chapter 7 return as an instance.
**Route:** Part III. Chapter 10 changes how operations are represented, using
OCaml effects; the shared probability project spans both chapters. Chapter 13
reads the monad laws as the laws of a category.

Chapter 6 wrote backtracking searches as nested calls of `concat_map`. This
chapter names the pattern behind them. A *monad* is a type of computations
together with two operations: `return`, which makes a computation out of a plain
value, and `bind`, which runs one computation and feeds its result to the next.
Lists of alternatives are one example. Delayed values, computations that may
fail, computations that read and write a store, weighted outcomes and
cooperative threads are others.

We start from list comprehensions and OCaml's binding operators, state the laws
that `bind` and `return` have to satisfy, and add failure and choice to obtain
*monad-plus*. A search program asks for alternatives and rejects some results:
does it want all answers, the first successful answer, or only their count? We
describe a search once and interpret it in three ways, and we find that a type
signature alone does not make two interpretations equivalent. The second half
of the chapter builds monads as modules: the lazy, list, exception and state
monads, a monad transformer that combines state with backtracking, probability
as weighted choice, and a small library of cooperative threads.

The material draws on Jeff Newbern's "All About Monads", Martin Erwig and Steve
Kollmansberger's "Probabilistic Functional Programming in Haskell", and Jérôme
Vouillon's "Lwt: a Cooperative Thread Library".

### 9.1 List Comprehensions

Chapter 6 solved the Countdown problem by brute force: generate every
expression over the chosen numbers, then keep those that evaluate to the
target. We reuse its definitions: the expression type with `Val` and `App`,
`eval`, `split ns` (all ways of cutting a list into two nonempty parts) and
`choices ns` (all orderings of all nonempty selections from `ns`). The
generator looked like this:

```ocaml env=list
let combine l r =
  List.map (fun o -> App (o, l, r)) [Add; Sub; Mul; Div]

let rec exprs = function
  | [] -> []
  | [n] -> [Val n]
  | ns ->
      split ns |-> (fun (ls, rs) ->
      exprs ls |-> (fun l ->
      exprs rs |-> (fun r ->
      combine l r)))
```

Each `|->` opens another callback. Written with `|->` throughout, the
generate-and-test scheme nests in the same way:

```ocaml env=list
let guard p e = if p e then [e] else []

let solutions ns n =
  choices ns |-> (fun ns' ->
  exprs ns' |->
    guard (fun e -> eval e = Some n))
```

The operator `|->` is `concat_map` with its arguments swapped:

```ocaml env=list
let ( |-> ) x f = concat_map f x
```

"For each element of a list, compute a list of results, and concatenate the
results" is common enough that several languages have a notation for it. *List
comprehensions* come from Miranda, the precursor of Haskell, and read almost
like set-builder notation:

```text
[i * 2 | i <- from_to 2 22; i mod 3 = 0]
```

Read it as "the list of `i * 2`, for each `i` drawn from `from_to 2 22`, where
`i mod 3 = 0`". The part `i <- from_to 2 22` is a *generator*; the condition
after it is a *guard* that filters the elements. Three translation rules give
the notation its meaning:

- `[expr | ]` translates to `[expr]`: with nothing left to draw, we have one
  result.
- `[expr | v <- generator; more]` translates to
  `generator |-> (fun v -> [expr | more])`: draw each `v`, then continue.
- `[expr | condition; more]` translates to
  `if condition then [expr | more] else []`: continue only if the condition
  holds.

OCaml has no list comprehension syntax. A few syntax extensions provided one,
but none became standard. Read the comprehensions in this section as
pseudo-code; Section 9.2 gives the runnable equivalents.

#### Revisiting Countdown with List Comprehensions

Here is the expression generator again. Compare it with the nested version
above:

```text
let rec exprs = function
  | [] -> []
  | [n] -> [Val n]
  | ns ->
      [App (o, l, r) | (ls, rs) <- split ns;
       l <- exprs ls; r <- exprs rs;
       o <- [Add; Sub; Mul; Div]]
```

We split the numbers, build an expression from each part, and try each
operator. The generate-and-test scheme becomes:

```text
let solutions ns n =
  [e | ns' <- choices ns;
   e <- exprs ns'; eval e = Some n]
```

The guard `eval e = Some n` drops the expressions that do not evaluate to the
target.

#### More List Comprehension Examples

Comprehensions suit combinatorial enumeration. All subsequences of a list:

```text
let rec subseqs l =
  match l with
  | [] -> [[]]
  | x::xs -> [ys | px <- subseqs xs; ys <- [px; x::px]]
```

For each subsequence `px` of the tail there are two subsequences of the whole
list: `px` itself, and `px` with `x` in front.

Permutations by insertion put an element at every possible position:

```text
let rec insert x = function
  | [] -> [[x]]
  | y::ys' as ys ->
      (x::ys) :: [y::zs | zs <- insert x ys']

let rec ins_perms = function
  | [] -> [[]]
  | x::xs -> [zs | ys <- ins_perms xs; zs <- insert x ys]
```

`insert x ys` lists all the ways of inserting `x` into `ys`; `ins_perms`
permutes the tail and then inserts the head everywhere.

Permutations by selection repeatedly choose which element comes first:

```text
let rec select = function
  | [] -> []
  | [x] -> [x, []]
  | x::xs -> (x, xs) :: [y, x::ys | y, ys <- select xs]

let rec sel_perms = function
  | [] -> [[]]
  | xs -> [x::ys | x, xs' <- select xs; ys <- sel_perms xs']
```

`select xs` lists all the ways of picking one element of `xs`, each paired
with the remaining elements.

### 9.2 Generalized Comprehensions: Binding Operators

Chapter 7 defined an operator `let*` for its parsers, so that a sequence of
parsing steps could be written without nested functions. That was one use of
a general mechanism. Since version 4.08, OCaml lets us define **binding
operators**: `let*`, `let+`, `and*`, `and+` and their variants with other
operator characters. They replace older external syntax extensions such as
the Camlp4-based `pa_monad`. A binding operator is an ordinary function with
a special name; the compiler rewrites

```text
let* x = e in body       into       ( let* ) e (fun x -> body)
```

so by choosing the function we choose what "binding `x` to the result of `e`"
means. For lists we choose `concat_map`:

```ocaml env=list
let ( let* ) x f = concat_map f x  (* bind: sequence two steps *)
let ( let+ ) x f = List.map f x   (* map: apply a pure function *)
let ( and* ) x y =                (* pair independent bindings *)
  concat_map (fun a -> List.map (fun b -> (a, b)) y) x
let ( and+ ) = ( and* )
let return x = [x]                (* a computation: one result *)
let fail = []                     (* a computation: no results *)
```

`let*` sequences computations where each step can produce several results.
`let+` is for a last step that produces exactly one result per input, so its
body is a plain value rather than a list. `and*` combines bindings that do not
depend on each other; this definition computes their Cartesian product. The
word "and" does not make anything run concurrently.

```ocaml env=list
let () =
  let products =
    let* x = [1; 2] and* y = [10; 100] in
    return (x * y) in
  assert (products = [10; 100; 20; 200]);
  let doubled = let+ x = [1; 2; 3] in 2 * x in
  assert (doubled = [2; 4; 6])
```

With these operators the expression generator needs neither callbacks nor
comprehension syntax:

```ocaml env=list
let rec exprs = function
  | [] -> []
  | [n] -> [Val n]
  | ns ->
      let* (ls, rs) = split ns in
      let* l = exprs ls in
      let* r = exprs rs in
      let* o = [Add; Sub; Mul; Div] in
      [App (o, l, r)]
```

Each `let*` binds the variable on its left to each value produced on its
right, in turn, and the rest of the expression runs once per value.

A comprehension lets us write a bare condition between generators. There is no
such form of `let*`: the right-hand side of every `let*` has to be a list, and
a condition is a boolean. The type checker rejects this attempt:

<!-- book-skip: intentionally ill-typed, the right-hand side is a bool -->
```ocaml skip
let solutions ns n =
  let* ns' = choices ns in
  let* e = exprs ns' in
  let* () = eval e = Some n in    (* Error: a bool, not a list *)
  [e]
```

We can decide at the end whether to return anything:

```ocaml env=list
let solutions ns n =
  let* ns' = choices ns in
  let* e = exprs ns' in
  if eval e = Some n then [e] else []
```

That works for a final test, but a condition in the middle of a computation,
or several conditions, would bury the rest of the code in `if` expressions.
What we want is a list that stands for the outcome of the test:

```ocaml env=list
let guard p = if p then [()] else []
```

When `p` holds, `guard p` is a list with one element, the unit value. When it
does not, the list is empty. Now a condition is a binding like any other:

```ocaml env=list
let solutions ns n =
  let* ns' = choices ns in
  let* e = exprs ns' in
  let* () = guard (eval e = Some n) in
  [e]
```

Before reading on, work out what `let* () = [()] in rest` and
`let* () = [] in rest` evaluate to, using the definition of `let*`. In the
first case `rest` runs once, for the single element `()`. In the second case
there is no element to run it for, so the result is `[]`: that branch of the
search produces nothing. For the comprehension that opened Section 9.1, the
guard is `[()]` for the seven multiples of three between 2 and 22 and `[]`
for the fourteen other numbers, so the body runs seven times.

![The opening comprehension of Section 9.1, one column per value of i. Where the guard is a one-element list, the rest of the computation runs once. Where it is the empty list, nothing runs, and the empty results vanish when the columns are concatenated.](ch9-guard-filter.svg){.technical-figure}

The check below looks for $2 \times (3 + 4)$ among
the ways of making 14 from 2, 3 and 4.

```ocaml env=list
let () =
  let found = solutions [2; 3; 4] 14 in
  let two_by_seven = App (Mul, Val 2, App (Add, Val 3, Val 4)) in
  assert (List.mem two_by_seven found);
  assert (List.for_all (fun e -> eval e = Some 14) found)
```

The remaining comprehensions of Section 9.1 translate the same way. Try one
or two yourself before comparing with the versions below, which run.
`from_to a b` is the list of integers from `a` to `b`.

```ocaml env=list
let multiples =
  let* i = from_to 2 22 in
  let* () = guard (i mod 3 = 0) in
  return (i * 2)

let rec subseqs l =
  match l with
  | [] -> [[]]
  | x::xs ->
      let* px = subseqs xs in
      let* ys = [px; x::px] in
      return ys

let rec insert x = function
  | [] -> [[x]]
  | y::ys' as ys ->
      (x::ys) :: (let+ zs = insert x ys' in y::zs)

let rec ins_perms = function
  | [] -> [[]]
  | x::xs ->
      let* ys = ins_perms xs in
      insert x ys

let rec select = function
  | [] -> []
  | [x] -> [x, []]
  | x::xs -> (x, xs) :: (let+ y, ys = select xs in y, x::ys)

let rec sel_perms = function
  | [] -> [[]]
  | xs ->
      let* x, xs' = select xs in
      let+ ys = sel_perms xs' in
      x::ys

let () =
  assert (multiples = [6; 12; 18; 24; 30; 36; 42]);
  assert (subseqs [1; 2] = [[]; [1]; [2]; [1; 2]]);
  assert (insert 0 [1; 2] = [[0; 1; 2]; [1; 0; 2]; [1; 2; 0]]);
  assert (sel_perms [1; 2; 3]
          = [[1;2;3]; [1;3;2]; [2;1;3];
             [2;3;1]; [3;1;2]; [3;2;1]]);
  assert (List.sort compare (ins_perms [1; 2; 3])
          = sel_perms [1; 2; 3])
```

### 9.3 Monads

Nothing in the previous section depended on lists except the definitions of
`let*` and `return`. A **monad** is a type constructor `'a monad` (in a module
we will call it `'a Monad.t`) with two operations:

- `return : 'a -> 'a monad` turns a plain value into a computation that does
  nothing except deliver that value.
- `bind : 'a monad -> ('a -> 'b monad) -> 'b monad` runs a computation that
  produces an `'a` and passes the result to a function that builds the next
  computation. The combined computation produces a `'b`.

A value of type `'a monad` is not an `'a`. It is a computation which, when
carried out, yields results of type `'a`: none, one or many of them for lists,
and other things for the monads later in this chapter. The parsers of
Chapter 7 were a monad already: `'a parser` with its `return` and its
sequencing operator `>>=`. `bind` is often written
as an infix operator `>>=`, and `let*` is the same function under a third name:

```ocaml env=list
let bind a b = concat_map b a
let return x = [x]
let ( let* ) = bind
let ( >>= ) a b = bind a b

let solutions ns n =
  let* ns' = choices ns in
  let* e = exprs ns' in
  let* () = guard (eval e = Some n) in
  return e
```

`guard` can be written with `return` and the empty computation, without
mentioning lists:

```ocaml env=list
let fail = []
let guard p = if p then return () else fail
```

A step that fails stops its branch, because `bind` never calls the
continuation. A step that returns `()` calls it once and changes nothing
else. The unit value is a dummy: all that matters is whether there is a
result.

Binding a result that we do not need is common. We write `let* () = ...` when
the result is unit and `let* _ = ...` otherwise. In operator notation there is
a companion to `>>=` that ignores the result:

```ocaml env=list
let ( >> ) m f = m >>= (fun _ -> f)
```

`m >> f` performs `m` for its effect on the computation (here: how many times
the rest is repeated) and then continues with `f`.

#### The Binding Operator Syntax

For reference, binding operators are rewritten as follows:

| Source | Translation |
|--------|-------------|
| `let* x = exp in body` | `( let* ) exp (fun x -> body)` |
| `let+ x = exp in body` | `( let+ ) exp (fun x -> body)` |
| `let* () = exp in body` | `( let* ) exp (fun () -> body)` |
| `let* x = e1 and* y = e2 in body` | `( let* ) (( and* ) e1 e2) (fun (x, y) -> body)` |

The operators have to be in scope where they are used, with any definition we
like. By convention `let*` is a monad's `bind`, `let+` is its `map` with the
arguments swapped, and `and*`/`and+` build a pair.

The left-hand side of a binding is a pattern. If the pattern can fail to
match, as in `let* Some x = e in body`, the compiler warns that the function
`fun (Some x) -> body` is not exhaustive, and a `None` raises `Match_failure`
at run time. Bind a variable and match on it explicitly when the other cases
need handling.

### 9.4 Monad Laws

A type with operations named `bind` and `return` is a monad only if the
operations satisfy three laws:

$$
\begin{aligned}
\text{bind}\ (\text{return}\ a)\ f &\approx f\ a & \text{(left identity)} \\
\text{bind}\ a\ (\lambda x.\text{return}\ x) &\approx a & \text{(right identity)} \\
\text{bind}\ (\text{bind}\ a\ (\lambda x.b))\ (\lambda y.c) &\approx \text{bind}\ a\ (\lambda x.\text{bind}\ b\ (\lambda y.c)) & \text{(associativity)}
\end{aligned}
$$

In `let*` notation they say that three ways of rearranging a program do not
change its meaning:

- **Left identity.** `let* x = return a in f x` can be replaced by `f a`:
  `return` adds no effect of its own.
- **Right identity.** `let* x = m in return x` can be replaced by `m`.
- **Associativity.** `let* y = (let* x = a in b) in c` can be replaced by
  `let* x = a in let* y = b in c`, provided `x` does not occur in `c`. A
  sequence of steps means the same however we group it, so we may extract a
  group of steps into a helper function, or inline one.

The symbol $\approx$ needs a decision: when do two computations count as the
same? The laws are stated relative to that chosen *observational equality*.
For the list monad we compare lists with `=`, so the order of the results and
the number of times each occurs both matter. For the search trees of Section
9.6 we will compare what an interpreter returns, and two different trees can
then be equal. For computations that are functions, such as the state monad,
equality means equal results for every argument.

For lists, left identity is a calculation:
`bind (return a) f` = `concat_map f [a]` = `f a @ []` = `f a`. Right identity
holds because `concat_map (fun x -> [x])` rebuilds its argument. Associativity
follows by induction on the list `a`, using the fact that `concat_map f`
distributes over `@`. A test on a few inputs is weaker than the proof, but it
catches mistakes:

```ocaml env=list
let () =
  let f x = [x; x + 10] in
  let g x = if x mod 2 = 0 then [] else [x + 1] in
  List.iter (fun m ->
      assert (bind m return = m);
      assert (bind (bind m f) g = bind m (fun x -> bind (f x) g)))
    [[]; [1]; [1; 2; 3]];
  List.iter (fun x -> assert (bind (return x) f = f x)) [1; 2; 3];
  assert (bind [1; 2; 3] f = [1; 11; 2; 12; 3; 13]);
  assert (bind (bind [1; 2; 3] f) g = [2; 12; 4; 14])
```

The last two assertions trace one instance of associativity. Grouped to the
left, `f` turns the three elements into six and `g` then yields four results from them.
Grouped to the right, each element goes through `f` and `g` by itself, and
the three partial results are concatenated.

![Both sides of the associativity law for the list monad, with the values of the test. Sending the whole list through f and then through g, or sending each element through both, ends in the same list.](ch9-bind-associativity.svg){.technical-figure}

The laws speak about results. They do not say that the two sides allocate the
same memory, take the same time, or behave alike on a computation that never
finishes.

### 9.5 Monoid Laws and Monad-Plus

The list monad has structure beyond `bind` and `return`: there is a
computation with no results, and two computations can be combined into one
that has the results of both. That structure is a **monoid**. A monoid has

- `mzero : 'a monoid`, an identity element (the empty container), and
- `mplus : 'a monoid -> 'a monoid -> 'a monoid`, a combining operation
  (concatenation),

subject to the monoid laws:

$$
\begin{aligned}
\text{mplus}\ \text{mzero}\ a &\approx a & \text{(left identity)} \\
\text{mplus}\ a\ \text{mzero} &\approx a & \text{(right identity)} \\
\text{mplus}\ a\ (\text{mplus}\ b\ c) &\approx \text{mplus}\ (\text{mplus}\ a\ b)\ c & \text{(associativity)}
\end{aligned}
$$

We write `fail` for `mzero` and infix `++` for `mplus`. For lists, `mzero` is
`[]` and `mplus` is `@`. For the parsers of Chapter 7, `mzero` is the parser
`fail` and `mplus` is the choice `<|>`, apart from the suspension around its
second argument.

A monad that is also a monoid is called a **monad-plus**, after Haskell's
`MonadPlus`. Two more laws relate the "addition" `mplus` to the
"multiplication" `bind`:

$$
\begin{aligned}
\text{bind}\ \text{mzero}\ f &\approx \text{mzero} \\
\text{bind}\ m\ (\lambda x.\text{mzero}) &\approx \text{mzero}
\end{aligned}
$$

`mzero` behaves like zero in arithmetic, where $0 \times x = 0$ and
$x \times 0 = 0$: a computation that starts by failing fails, and so does one
whose every continuation fails.

With $\oplus$ for `mplus`, $\mathbf{0}$ for `mzero`, $\triangleright$ for
`bind` and $\mathbf{1}$ for `return`, the laws so far are:

$$
\begin{aligned}
\mathbf{0} \oplus a &\approx a \\
a \oplus \mathbf{0} &\approx a \\
a \oplus (b \oplus c) &\approx (a \oplus b) \oplus c \\
\mathbf{1}\ x \triangleright f &\approx f\ x \\
a \triangleright \lambda x.\mathbf{1}\ x &\approx a \\
(a \triangleright \lambda x.b) \triangleright \lambda y.c &\approx a \triangleright (\lambda x.b \triangleright \lambda y.c) \\
\mathbf{0} \triangleright f &\approx \mathbf{0} \\
a \triangleright (\lambda x.\mathbf{0}) &\approx \mathbf{0}
\end{aligned}
$$

Arithmetic has one more law connecting addition and multiplication:
$(a + b) \times c = a \times c + b \times c$. Its counterpart here is **left
distribution**:

$$
(a \oplus b) \triangleright f \approx (a \triangleright f) \oplus (b \triangleright f)
$$

It says that continuing after a choice is the same as making the choice
between the two continued computations. Lists satisfy it, because
`concat_map f (a @ b) = concat_map f a @ concat_map f b`. It does not follow
from the eight laws above, and Section 9.6 shows a monad-plus where it fails.

The list instance adds two definitions to `bind` and `return`, and every
monad-plus derives `fail`, `++` and `guard` from its four primitives in the
same way:

```ocaml env=list
let mzero = []
let mplus = ( @ )

let fail = mzero
let ( ++ ) = mplus
let guard p = if p then return () else fail
```

`guard` returns the unit of the "multiplication" on success and the zero on
failure, which is why it works in any monad-plus, not only for lists.

### 9.6 Backtracking: Computation with Choice

In Countdown, `fail` ends a branch that cannot lead to a solution. `mplus`
does the opposite: it opens two branches. A computation `mplus a b` is a
**choice point**: continue as `a`, or continue as `b`.

The Honey Islands puzzle of Chapter 6 is made of such choices. A task lists
the cells of a hexagonal board that contain honey, a number of islands and an
island size. The solver has to choose cells to eat so that the cells it keeps
form exactly that many connected groups, each of the given size. Chapter 6's
reference solver tried every set of cells. As a computation with choice
points, it decides "keep or eat" cell by cell and checks the board at the
end. The compiled module `Honey` in `projects/honey/` supplies the board
geometry and the checker `Honey.valid t eaten`.

```ocaml env=list
let find_to_eat (t : Honey.task) =
  let rec visit eaten = function
    | [] ->
        let* () = guard (Honey.valid t eaten) in
        return (List.rev eaten)
    | cell :: rest ->
        let choose_keep = visit eaten rest in
        let choose_eat = visit (cell :: eaten) rest in
        mplus choose_keep choose_eat           (* Choice point! *)
  in
  visit [] t.honey
```

On Chapter 6's board with honey only at `(-4,0)`, `(2,0)` and `(4,0)`, the
one way to leave a single island of size two is to eat the lonely cell:

```ocaml env=list
let () =
  let lonely =
    Honey.{honey = [-4,0; 2,0; 4,0]; size = 2; islands = 1} in
  assert (find_to_eat lonely = [[(-4, 0)]])
```

The solver never mentions backtracking. It says "keep or eat", and the list
monad explores both: `mplus` concatenates the answers of the two branches, and
`bind` continues after a choice once per alternative.

#### A Small Language of Search

The list monad commits us to one way of running a search: compute every
answer, in order. Sometimes we want only the first answer, or only the number
of answers. To leave that decision open, we can make the search itself a data
structure and decide afterwards how to consume it.

<!-- $MDX file=../projects/choices/search.ml,part=language -->
```ocaml
type 'a t = Return of 'a | Fail | Choice of 'a t list
let return x = Return x
let rec bind m f = match m with
  | Return x -> f x
  | Fail -> Fail
  | Choice branches ->
    Choice (List.map (fun m -> bind m f) branches)
let ( let* ) = bind
let choose xs = Choice (List.map return xs)
let guard b = if b then return () else Fail
```

`Return` supplies an answer, `Fail` supplies none, and `Choice` records
alternatives. `bind m f` replaces each successful leaf of `m` by the next
search `f x`, so a search is a finite tree whose leaves are answers and
failures. The tree is built eagerly, all branches at once; a delayed
representation in the style of Chapter 8 would build branches on demand.

<!-- $MDX file=../projects/choices/search.ml,part=model -->
```ocaml
let pairs target =
  let* x = choose [1;2;3] in
  let* y = choose [1;2;3] in
  let* () = guard (x + y = target) in
  return (x,y)
```

This is the same program text we would write for lists, and the only thing
that changed is the definition of `let*` in scope. Ordinary `let` still means
ordinary OCaml evaluation.

#### Three Interpretations of the Same Tree

<!-- $MDX file=../projects/choices/search.ml,part=interpreters -->
```ocaml
let rec all = function
  | Return x -> [x]
  | Fail -> []
  | Choice branches -> List.concat_map all branches

let rec first = function
  | Return x -> Some x
  | Fail -> None
  | Choice branches ->
    let rec loop = function
      | [] -> None
      | m::ms ->
        match first m with None -> loop ms | answer -> answer in
    loop branches

let rec count = function
  | Return _ -> 1
  | Fail -> 0
  | Choice branches ->
    List.fold_left (fun n m -> n + count m) 0 branches
```

Predict the three results for `pairs 4` before checking them. The tree has
nine leaves, one for each pair `(x, y)`.

```ocaml env=search
let () =
  assert (Search.all (Search.pairs 4) = [1,3; 2,2; 3,1]);
  assert (Search.first (Search.pairs 4) = Some (1,3));
  assert (Search.count (Search.pairs 4) = 3);
  assert (Search.first (Search.pairs 9) = None)
```

![The nine leaves of pairs 4, with three successes. All, first, and count observe the same tree in different ways.](search-interpretations.svg){.technical-figure}

The interpreters are folds over the search tree, in the sense of Chapter 6.
`all` keeps the successful leaves in left-to-right order, with repetitions.
`first` returns the leftmost successful leaf: it walks past the failed leaves
`(1,1)` and `(1,2)` before it finds `(1,3)`. `count` counts successful leaves,
including repeated answers. For finite searches the three agree in this
sense:

```text
first m = List.nth_opt (all m) 0
count m = List.length (all m)
```

`projects/choices/laws.ml` tests these equations, and the monad laws, on a
range of trees. The observational equality of Section 9.4 is "equal `all`
results" here. It identifies trees that differ as data: a choice between
`Fail` and `m` is not the tree `m`, and `bind m (fun _ -> Fail)` is a tree
full of `Fail` leaves rather than the single leaf `Fail`, but `all` cannot
tell them apart, so the monoid and zero laws hold.

The list monad of the earlier sections is the `all` interpretation applied
ahead of time. Interpreting a `bind` of trees gives the list `bind` of the
interpretations:

```ocaml env=search
let () =
  let m = Search.choose [1; 2; 3] in
  let f x = Search.choose [x; 10 * x] in
  let all_f x = Search.all (f x) in
  assert (Search.all (Search.bind m f)
          = List.concat_map all_f (Search.all m))
```

#### A Signature Does Not Certify Backtracking

Could we get `first` without building a tree, by choosing a different
monad-plus? The option type looks like the right candidate: `None` for
failure, `Some x` for an answer, and a choice that takes its left argument if
that succeeded. It is a lawful monad, and `None` and this `plus` satisfy the
monoid laws and both zero laws. Left distribution fails:

```ocaml env=choice_laws
let plus a b = match a with Some _ -> a | None -> b
let f x = if x = 2 then Some x else None
let () =
  let left = Option.bind (plus (Some 1) (Some 2)) f in
  let right =
    plus (Option.bind (Some 1) f) (Option.bind (Some 2) f) in
  assert (left = None && right = Some 2)
```

On the left, `plus` committed to `Some 1` and discarded the alternative before
`f` rejected 1. A search that makes a choice and tests it later needs the
alternative to still be there. `Search.first` has it, because the whole tree
exists before `first` looks for a success:

```ocaml env=search
let () =
  let m =
    Search.bind (Search.choose [1; 2])
      (fun x -> if x = 2 then Search.return x else Search.Fail) in
  assert (Search.first m = Some 2)
```

So an implementation of `return`, `bind`, `mzero` and `mplus` with the right
types, even one that satisfies the monoid and zero laws, is not enough to run
a backtracking algorithm. The algorithm relies on left distribution, and we
have to check that law for the instance we use. Chapter 7 made the same
point about one instance when it said that `p <|> q` enumerates the parses of
both alternatives and does not commit to `p`: that is what lets a later step
of the grammar reject the first parse and still see the second.

Other plausible laws also depend on the chosen equality. List choice is
neither commutative nor idempotent when order and multiplicity are observed:
`[1] @ [2]` differs from `[2] @ [1]`, and `[1] @ [1]` from `[1]`. Right
distribution,
$a \triangleright (\lambda x.\,f\,x \oplus g\,x) \approx (a \triangleright f) \oplus (a \triangleright g)$,
changes the order of results: with `a = [1; 2]`, `f x = [x]` and
`g x = [10 * x]` the left side is `[1; 10; 2; 20]` and the right side is
`[1; 2; 10; 20]`. An interpreter that returns a set forgets those
differences; a probability interpreter (Section 9.13) depends on the
multiplicities. When an optimization rearranges a search, name the law it
uses and the equality under which that law holds.

### 9.7 Monad Flavors

Monad-plus is a monad with two extra operations. Other useful monads come
about the same way: start from `return` and `bind`, and add the operations
that characterize one kind of computation. Here are the common flavors.

Some of them need an extra type parameter, such as the type of the store in a
monad with state. That type usually stays fixed throughout a computation, so
we keep writing `'a monad` and treat the store type as a parameter of the
whole module, rather than writing `('s, 'a) monad`.

**Monads with access:**

```text
access : 'a monad -> 'a
```

`access` extracts the value of a computation. Not every monad has it; some can
only be *run* at the top level of a program. Example: the lazy monad, where
`access` is `Lazy.force`.

**Monad-plus (non-deterministic computation):**

```text
mzero : 'a monad
mplus : 'a monad -> 'a monad -> 'a monad
```

Failure and choice, as in the previous two sections.

**Monads with state (parameterized by a type `store`):**

```text
get : store monad
put : store -> unit monad
```

`get` reads a piece of state that is threaded through the computation, and
`put` replaces it. Section 9.11 implements the standard state monad. Two
relatives restrict it:

- The **writer monad** can only add to the state: `tell` appends to a log and
  `listen` reads the log produced by a sub-computation.
- The **reader monad** can only read it: `ask` returns an environment, and
  `local` runs a sub-computation in a modified environment:

```text
local : (store -> store) -> 'a monad -> 'a monad
```

**Exception or error monads (parameterized by a type `excn`):**

```text
throw : excn -> 'a monad
catch : 'a monad -> (excn -> 'a monad) -> 'a monad
```

`throw` abandons the rest of the computation with an error value; `catch`
supplies a handler that takes over if its first argument threw.

**Continuation monad:**

```text
callCC : (('a -> 'b monad) -> 'a monad) -> 'a monad
```

`callCC` hands the computation its own continuation, "the rest of the
program", as a function it may call or ignore. Chapter 3 passed such
continuations by hand, in continuation-passing style. We do not cover the
monad here; Chapter 10 obtains continuations from effect handlers instead.

**Probabilistic computation:**

```text
choose : float -> 'a monad -> 'a monad -> 'a monad
```

`choose p a b` behaves as `a` with probability `p` and as `b` with probability
`1 - p`. Writing it $a \oplus_p b$, it satisfies these laws (the third
requires $p + q - pq \neq 0$):

$$
\begin{aligned}
a \oplus_0 b &\approx b \\
a \oplus_p b &\approx b \oplus_{1-p} a \\
a \oplus_p (b \oplus_q c) &\approx (a \oplus_{\frac{p}{p+q-pq}} b) \oplus_{p+q-pq} c \\
a \oplus_p a &\approx a
\end{aligned}
$$

They are the weighted versions of the monoid laws: a branch with probability
zero disappears, and regrouping a three-way choice has to keep the probability
of each branch. Unlike list choice, this one is commutative (up to swapping
the weights) and idempotent, because a distribution has no order.

**Parallel computation (a monad with access and a parallel bind):**

```text
parallel :
  'a monad -> 'b monad -> ('a -> 'b -> 'c monad) -> 'c monad
```

`parallel a b f` lets `a` and `b` make progress independently and continues
with both results. Example: lightweight threads, as in the Lwt library and in
Section 9.14.

### 9.8 Interlude: The Module System

To define `guard` once for every monad-plus, and to write a solver that works
with any of them, we need code that is parameterized by a monad. OCaml's
module system provides that. Chapter 4 introduced it; this section collects
the features the rest of the chapter uses.

A **structure** `struct ... end` packages type definitions and values. A
**signature** `sig ... end` is the type of a structure: it lists what the
structure provides. Modules are named with `module ModuleName = ...` or
`module ModuleName : MODULE_TYPE = ...`, and signatures with
`module type MODULE_TYPE = ...`. A source file `source.ml` defines a module
`Source`, and `source.mli`, if present, gives its signature. Inside an
expression, `let module M = ... in ...` defines a local module.

`open Module` makes the contents of a module visible without qualification;
`Module.(expr)` and `let open Module in expr` do the same for one expression.
The module `Stdlib` is opened initially. `include Module` copies the contents
of a module into the structure being defined, and `include MODULE_TYPE` does
the same for signatures.

A **functor** is a function from modules to modules:

```text
module Funct = functor (Arg : sig ... end) -> struct ... end
(* or, equivalently: *)
module Funct (Arg : sig ... end) = struct ... end
```

Functors can take several arguments and can return functors. Functor
application always uses parentheses: `Funct (struct ... end)`.

A signature can be refined. `MODULE_TYPE with type t = int` is `MODULE_TYPE`
with the abstract type `t` revealed to be `int`. The variant with `:=`
substitutes the type and removes its declaration: in
`MODULE_TYPE with type 'a t := 'a monad`, every `'a t` is rewritten to
`'a monad` and the signature no longer contains a type `t`. We use it to
include two signatures that would otherwise both declare `t`.

Finally, a module can be packed into an ordinary value, a **first-class
module**, and passed to a function:

```ocaml env=ch9
module type T = sig val g : int -> int end

let f mod_v x =
  let module M = (val mod_v : T) in
  M.g x
(* val f : (module T) -> int -> int *)

let square = f (module struct let g i = i * i end : T)
let () = assert (square 7 = 49)
```

### 9.9 The Two Metaphors

Two pictures help with monads. Neither is a definition, and each fits some
monads better than others.

#### Monads as Containers

The first picture is a sealed box. We can put a value into a box with
`return`. We can operate on the contents, but the result stays in a box: there
is no general function of type `'a monad -> 'a`.

`lift` applies an ordinary function to the contents:

```ocaml env=list
let lift f m =
  let* x = m in
  return (f x)
(* val lift : ('a -> 'b) -> 'a monad -> 'b monad *)
```

A box inside a box can be flattened by `join`, which removes one layer and
still leaves us inside a box:

```ocaml env=list
let join m =
  let* x = m in
  x
(* val join : 'a monad monad -> 'a monad *)
```

For lists, `lift` is `List.map` and `join` is `List.concat`:

```ocaml env=list
let () =
  assert (lift succ [1; 2; 3] = [2; 3; 4]);
  assert (join [[1]; []; [2; 3]] = [1; 2; 3]);
  let f x = [x; 10 * x] in
  assert (lift f [1; 2] = [[1; 10]; [2; 20]]);
  assert (join (lift f [1; 2]) = [1; 10; 2; 20])
```

In the last two assertions `f` itself returns a box. Lifting it gives a
box of boxes, `[[1; 10]; [2; 20]]`, and `join` removes the inner walls.

![The list 1, 2 as a box of values. Lifting a function that returns lists gives a box of boxes, and join flattens it. Every stage is a box: no step takes a value out of the monad.](ch9-lift-join.svg){.technical-figure}

A monad-plus box is a collection: empty for failure, one element for success,
several elements for several answers. A monad with access lets us take the
element out. Other monads provide a `run` operation that shows what the box
is made of. For the state monad, `run` gives a function from the initial state
to the result and the final state.

#### Monads as Computation

![Camels along a workbench: each takes a tray from its neighbour, does one step, and hands on a tray of the same shape](Curious_OCaml-chapter_9-scene.jpg){.chapter-image width=100%}<!-- inline illustration -->

The second picture is an assembly line. Each `let*` is a station that takes
what the previous station produced and passes something on:

<!-- book-skip: schematic, the worker functions are not defined -->
```ocaml skip
let assembly_line w =
  let* c = make_chopsticks w in    (* Worker makes chopsticks *)
  let* c' = polish_chopsticks c in (* Worker polishes them *)
  let* c'' = wrap_chopsticks c' in (* Worker wraps them *)
  return c''                       (* Final product goes out *)
```

The monad decides what happens between stations. For lists: do the rest once
for each element. For state: hand the current store to the next station. For
exceptions: if a station failed, skip the remaining ones.

Any expression can be spread over a monad in this way. For lambda-terms the
translation is:

$$
\begin{aligned}
[\![ N ]\!] &= \text{return}\ N & \text{(constant)} \\
[\![ x ]\!] &= \text{return}\ x & \text{(variable)} \\
[\![ \lambda x.a ]\!] &= \text{return}\ (\lambda x.[\![ a ]\!]) & \text{(function)} \\
[\![ \text{let}\ x = a\ \text{in}\ b ]\!] &= \text{bind}\ [\![ a ]\!]\ (\lambda x.[\![ b ]\!]) & \text{(local definition)} \\
[\![ a\ b ]\!] &= \text{bind}\ [\![ a ]\!]\ (\lambda v_a.\text{bind}\ [\![ b ]\!]\ (\lambda v_b.v_a\ v_b)) & \text{(application)}
\end{aligned}
$$

The translation inserts a `bind` wherever control passes from one
subexpression to the next. Once a program is written in this form, the monad
can observe or change what happens at each of those points (count steps, log
them, pass a store along, try alternatives) without any change to the program
text. This is how state, exceptions and non-determinism are expressed in a
language of pure functions.

### 9.10 Monad Classes

We now express "a monad" as a signature, and "the operations every monad
has" as a functor. The minimal signature has the type and the two operations:

```ocaml env=ch9
module type MONAD = sig
  type 'a t
  val return : 'a -> 'a t
  val bind : 'a t -> ('a -> 'b t) -> 'b t
end
```

(We could equally start from `return`, `lift` and `join`; Exercise 5 asks for
`bind` in terms of those.) Given just these two operations, a functor can
define a whole library that works for any monad:

```ocaml env=ch9
module type MONAD_OPS = sig
  type 'a monad
  include MONAD with type 'a t := 'a monad
  val ( let* ) : 'a monad -> ('a -> 'b monad) -> 'b monad
  val ( let+ ) : 'a monad -> ('a -> 'b) -> 'b monad
  val ( >>= ) : 'a monad -> ('a -> 'b monad) -> 'b monad
  val foldM : ('a -> 'b -> 'a monad) -> 'a -> 'b list -> 'a monad
  val whenM : bool -> unit monad -> unit monad
  val lift : ('a -> 'b) -> 'a monad -> 'b monad
  val ( >>| ) : 'a monad -> ('a -> 'b) -> 'b monad
  val join : 'a monad monad -> 'a monad
  val ( >=> ) :
    ('a -> 'b monad) -> ('b -> 'c monad) -> 'a -> 'c monad
end

module MonadOps (M : MONAD) = struct
  open M
  type 'a monad = 'a t
  let run x = x
  let ( let* ) a b = bind a b
  let ( let+ ) a f = bind a (fun x -> return (f x))
  let ( >>= ) a b = bind a b
  let rec foldM f a = function
    | [] -> return a
    | x::xs ->
        let* a' = f a x in
        foldM f a' xs
  let whenM p s = if p then s else return ()
  let lift f m =
    let* x = m in
    return (f x)
  let ( >>| ) a b = lift b a
  let join m =
    let* x = m in
    x
  let ( >=> ) f g = fun x ->
    let* y = f x in
    g y
end
```

`foldM` is a left fold whose step function is a computation; `whenM` performs
a computation only if a condition holds; `>>|` is `lift` with its arguments
swapped. The operator `>=>` composes two functions that return computations.
In terms of it the monad laws take a compact form: `return >=> f` and
`f >=> return` are both `f`, and `>=>` is associative. These are the laws of
a category whose arrows are functions returning computations; Chapter 13
studies it as the Kleisli category of the monad.

We want users of a monad to go through its operations, so the final module
keeps the type `'a monad` abstract. The function `run` is the one door out of
the abstraction: it reveals the representation.

```ocaml env=ch9
module Monad (M : MONAD) : sig
  include MONAD_OPS
  val run : 'a monad -> 'a M.t
end = struct
  include M
  include MonadOps(M)
end
```

`Monad` takes a minimal implementation `M` and returns the full-featured
module. We will follow this pattern for every flavor.

#### Monad-Plus Classes

A monad-plus implementation supplies `mzero` and `mplus` in addition to
`return` and `bind`, and gets `fail`, `++`, `guard` and `msum_map` on top of
the monad operations:

```ocaml env=ch9
module type MONAD_PLUS = sig
  include MONAD
  val mzero : 'a t
  val mplus : 'a t -> 'a t -> 'a t
end

module type MONAD_PLUS_OPS = sig
  include MONAD_OPS
  val mzero : 'a monad
  val mplus : 'a monad -> 'a monad -> 'a monad
  val fail : 'a monad
  val ( ++ ) : 'a monad -> 'a monad -> 'a monad
  val guard : bool -> unit monad
  val msum_map : ('a -> 'b monad) -> 'a list -> 'b monad
end

module MonadPlusOps (M : MONAD_PLUS) = struct
  open M
  include MonadOps(M)
  let fail = mzero
  let ( ++ ) a b = mplus a b
  let guard p = if p then return () else fail
  let msum_map f l = List.fold_right
    (fun a acc -> mplus (f a) acc) l mzero
end

module MonadPlus (M : MONAD_PLUS) : sig
  include MONAD_PLUS_OPS
  val run : 'a monad -> 'a M.t
end = struct
  include M
  include MonadPlusOps(M)
end
```

`msum_map f l` is the choice between `f x` for every `x` in `l`.

The signature `MONAD_PLUS` records types, not laws. Section 9.6 showed that a
well-typed instance can break the law a search depends on, so for the
instances below we ask each time whether they support backtracking.

Computations with state get a signature of their own, to be included in the
state monads:

```ocaml env=ch9
module type STATE = sig
  type store
  type 'a t
  val get : store t
  val put : store -> unit t
end
```

### 9.11 Monad Instances

#### The Lazy Monad

If writing `lazy` and `Lazy.force` throughout a program feels heavy, a monad
can place them for us:

```ocaml env=ch9
module LazyM = Monad (struct
  type 'a t = 'a Lazy.t
  let bind a b = lazy (Lazy.force (b (Lazy.force a)))
  let return a = lazy a
end)

let laccess m = Lazy.force (LazyM.run m)
```

`bind a b` builds a suspension. Forcing it forces `a`, passes the value to
`b`, and forces the suspension that `b` returns. Nothing after a `let*` runs
until somebody calls `laccess`, and then it runs once, since `Lazy.t`
remembers its value (Chapter 8):

```ocaml env=ch9
let () =
  let ran = ref 0 in
  let m =
    LazyM.(let* x = return 20 in
           incr ran;
           return (x + 1)) in
  assert (!ran = 0);                     (* nothing has run yet *)
  assert (laccess m = 21 && laccess m = 21);
  assert (!ran = 1)                      (* and it ran only once *)
```

#### The List Monad

The list monad is our monad-plus for non-deterministic computation. We name
the implementation structure, because we will need it again:

```ocaml env=ch9
module ListPlus = struct
  type 'a t = 'a list
  let bind a b = concat_map b a
  let return a = [a]
  let mzero = []
  let mplus = List.append
end

module ListM = MonadPlus (ListPlus)
```

It satisfies the monad laws, the monoid laws, both zero laws and left
distribution (Sections 9.4 and 9.5).

#### Backtracking Parameterized by Monad-Plus

Now we can write the Countdown solver once, for any `MONAD_PLUS_OPS`. Every
place where Chapter 6 produced a list of alternatives becomes a computation
in the monad, so `insert`, `choices` and `split` are rewritten with `return`
and `++`. The validity test is the stricter one from Chapter 6, called
`strict` there, which drops symmetric and trivial operations.

```ocaml env=ch9
module Countdown (M : MONAD_PLUS_OPS) = struct
  open M  (* Open the module to make monad operations visible *)

  let rec insert x = function  (* All operations that introduce *)
    | [] -> return [x]        (* choice must happen in the monad *)
    | y::ys as xs ->
        return (x::xs) ++
        (let* xys = insert x ys in return (y::xys))

  let rec choices = function
    | [] -> return []
    | x::xs ->           (* Choosing which numbers in what order *)
        let* cxs = choices xs in
        return cxs ++ insert x cxs  (* and now with or without x *)

  type op = Add | Sub | Mul | Div

  let apply op x y =
    match op with
    | Add -> x + y
    | Sub -> x - y
    | Mul -> x * y
    | Div -> x / y

  let valid op x y =
    match op with
    | Add -> x <= y
    | Sub -> x > y
    | Mul -> x <= y && x <> 1 && y <> 1
    | Div -> x mod y = 0 && y <> 1

  type expr = Val of int | App of op * expr * expr

  let op2str = function
    | Add -> "+" | Sub -> "-" | Mul -> "*" | Div -> "/"

  let rec expr2str = function  (* Solutions are given as strings *)
    | Val n -> string_of_int n
    | App (op, l, r) ->
        "(" ^ expr2str l ^ op2str op ^ expr2str r ^ ")"

  let combine (l, x) (r, y) o =  (* Try out an operator *)
    let* () = guard (valid o x y) in
    return (App (o, l, r), apply o x y)

  let split l =   (* Another choice: which numbers on which side *)
    let rec aux lhs = function
      | [] | [_] -> fail        (* Both arguments need numbers *)
      | [y; z] -> return (List.rev (y::lhs), [z])
      | hd::rhs ->
          let lhs = hd::lhs in
          return (List.rev lhs, rhs)
            ++ aux lhs rhs in
    aux [] l

  let rec results = function  (* Build possible expressions once *)
    | [] -> fail              (* numbers have been picked *)
    | [n] ->
        let* () = guard (n > 0) in
        return (Val n, n)
    | ns ->
        let* (ls, rs) = split ns in
        let* lx = results ls in
        let* ly = results rs in  (* Collect the solutions *)
        msum_map (combine lx ly)  (* for each operator *)
          [Add; Sub; Mul; Div]

  let solutions ns n =  (* Solve the problem: *)
    let* ns' = choices ns in    (* pick numbers and their order, *)
    let* (e, m) = results ns' in  (* build possible expressions, *)
    let* () = guard (m = n) in  (* check that we hit the target, *)
    return (expr2str e)         (* "print" the solution *)
end
```

`insert` has one alternative per position, so inserting into a two-element
list gives three results. With the stricter validity test, the solver reports
each way of making 14 once:

```ocaml env=ch9
module ListCountdown = Countdown (ListM)

let () =
  assert (ListM.run (ListCountdown.insert 0 [1; 2])
          = [[0; 1; 2]; [1; 0; 2]; [1; 2; 0]]);
  assert (ListM.run (ListCountdown.solutions [2; 3; 4] 14)
          = ["(2*(3+4))"; "(2+(3*4))"])
```

#### Understanding Laziness

What if we want one solution and not all of them? With the list monad the
whole list of solutions is computed even if we only look at its head. For the
full-size puzzle of Chapter 6 that is a noticeable amount of work. The
transcript below is from one machine and is not run when the book is tested;
your times will differ.

```ocaml env=ch9
let time f =
  let tbeg = Sys.time () in
  let res = f () in
  let tend = Sys.time () in
  tend -. tbeg, res
```

<!-- book-skip: timing output varies between machines and runs -->
```ocaml skip
# let test1 () =
    ListM.run (ListCountdown.solutions [1;3;7;10;25;50] 765);;
# let t1, sol1 = time test1;;
val t1 : float = 2.2856600284576416
val sol1 : string list =
  ["((25-(3+7))*(1+50))"; "(((25-3)-7)*(1+50))"; ...]
```

To measure something reproducible, we count instead of timing. The functor
`Counting` wraps a monad-plus so that a global counter goes up every time a
`bind` passes a value to its continuation, which is one unit of search work:

```ocaml env=ch9
let steps = ref 0

module Counting (M : MONAD_PLUS) = struct
  include M
  let bind m f = M.bind m (fun x -> incr steps; f x)
end

let count_steps f =
  steps := 0;
  let res = f () in
  !steps, res
```

With lists, all of the work happens before we see the first solution of a
five-number puzzle:

```ocaml env=ch9
module CountedList = MonadPlus (Counting (ListPlus))
module CountedListCountdown = Countdown (CountedList)

let puzzle solutions = solutions [1; 3; 7; 10; 25] 100

let () =
  let n, sols =
    count_steps (fun () ->
      CountedList.run (puzzle CountedListCountdown.solutions)) in
  assert (List.length sols = 9 && List.hd sols = "((3+7)*10)");
  assert (n = 74_208)
```

Laziness should help. Our first attempt uses the lazy lists of Chapter 8,
the type `llist`, where the tail of a list is suspended but its head is not.
Chapter 8 called them *odd* lazy lists. We give them an append and a `concat_map`
with the same argument types as the list versions.

```ocaml env=ch9
type 'a llist = LNil | LCons of 'a * 'a llist Lazy.t

let rec ltake n = function
  | LCons (a, _) when n = 1 -> [a]
  | LCons (a, l) when n > 1 -> a :: ltake (n-1) (Lazy.force l)
  | _ -> []

let rec lappend l1 l2 =
  match l1 with
  | LNil -> l2
  | LCons (hd, tl) ->
      LCons (hd, lazy (lappend (Lazy.force tl) l2))

let rec lconcat_map f = function
  | LNil -> LNil
  | LCons (a, lazy l) ->
      lappend (f a) (lconcat_map f l)

module LListPlus = struct
  type 'a t = 'a llist
  let bind a b = lconcat_map b a
  let return a = LCons (a, lazy LNil)
  let mzero = LNil
  let mplus = lappend
end

module LListM = MonadPlus (LListPlus)
```

Predict how many steps it takes to build the lazy list of solutions, before
we take any element from it.

```ocaml env=ch9
module CountedLList = MonadPlus (Counting (LListPlus))
module CountedLListCountdown = Countdown (CountedLList)

let () =
  let n, sols =
    count_steps (fun () ->
      CountedLList.run (puzzle CountedLListCountdown.solutions)) in
  assert (n = 74_208);                 (* All the work, up front *)
  let n', first = count_steps (fun () -> ltake 1 sols) in
  assert (n' = 0 && first = ["((3+7)*10)"]);
  let n'', all = count_steps (fun () -> ltake max_int sols) in
  assert (n'' = 0 && List.length all = 9)
```

All 74,208 steps happen while the list is being built; taking the first
solution afterwards costs nothing. (On the six-number puzzle above, building
this list took 2.5 seconds, slightly more than the plain list.) Two things
force the work. An `'a llist` value is `LNil` or `LCons`, so merely producing
one means knowing whether there is a first element: `mplus a b` receives both
arguments already evaluated that far, and each choice computes the first
candidate of every alternative. And `lconcat_map` passes its recursive call
as an argument to `lappend`. OCaml evaluates arguments before a call, so the
recursion walks the entire list of candidates, forcing every tail, before
the first `lappend` starts.

The parsers of Chapter 7 used this same type and still produced their first
parse on demand. They could because their `lappend` and their choice `<|>`
took the second argument as a suspension, and their `lconcat_map` suspended
its recursive call. That removes the second cause. It also changes the type
of choice, so it does not fit `MONAD_PLUS`, whose `mplus` takes two ordinary
arguments; an exercise of Chapter 7 asks you to compare the two designs.
We look for a list type that is lazy enough with the ordinary signature.

If storing all candidates is the problem, perhaps we should store only one.
The option monad is a monad-plus:

```ocaml env=ch9
module OptionPlus = struct
  type 'a t = 'a option
  let bind a b =
    match a with None -> None | Some x -> b x
  let return a = Some a
  let mzero = None
  let mplus a b = match a with None -> b | Some _ -> a
end

module OptionM = MonadPlus (OptionPlus)
module OptCountdown = Countdown (OptionM)

let () =
  assert (OptionM.run (puzzle OptCountdown.solutions) = None)
```

It very quickly computes nothing. This is the counterexample of Section 9.6
at work: the first alternative of `choices` is the empty selection of
numbers, `mplus` commits to it, `results` cannot build an expression from no
numbers, and there is no alternative left to fall back on. `OptionM`
(Haskell's `Maybe` monad) suits computations that may fail, where a failure
is final. Its `mplus` means "use the second if the first failed already",
which is not search.

Our lazy lists were not lazy enough. We need the whole list to be a
suspension, including the decision whether it is empty. These are the *even*
lazy lists of Chapter 8, its `elist`, here with constructors of their own:

```ocaml env=ch9
type 'a lazy_list = 'a lazy_list_ Lazy.t
and 'a lazy_list_ = LazNil | LazCons of 'a * 'a lazy_list

let rec laztake n l =
  if n <= 0 then [] else
  match Lazy.force l with
  | LazCons (a, tail) -> a :: laztake (n-1) tail
  | LazNil -> []

let rec append_aux l1 l2 =
  match l1 with
  | lazy LazNil -> Lazy.force l2
  | lazy (LazCons (hd, tl)) ->
      LazCons (hd, lazy (append_aux tl l2))

let lazappend l1 l2 = lazy (append_aux l1 l2)

let rec concat_map_aux f = function
  | lazy LazNil -> LazNil
  | lazy (LazCons (a, l)) ->
      append_aux (f a) (lazy (concat_map_aux f l))

let lazconcat_map f l = lazy (concat_map_aux f l)

module LazyListPlus = struct
  type 'a t = 'a lazy_list
  let bind a b = lazconcat_map b a
  let return a = lazy (LazCons (a, lazy LazNil))
  let mzero = lazy LazNil
  let mplus = lazappend
end

module LazyListM = MonadPlus (LazyListPlus)
```

Now building the list of solutions does no search at all, and each solution
costs only the work needed to reach it:

```ocaml env=ch9
module CountedLazyList = MonadPlus (Counting (LazyListPlus))
module CountedLazyCountdown = Countdown (CountedLazyList)

let () =
  let n0, sols =
    count_steps (fun () ->
      CountedLazyList.run
        (puzzle CountedLazyCountdown.solutions)) in
  let n1, first = count_steps (fun () -> laztake 1 sols) in
  let n3, _ = count_steps (fun () -> laztake 3 sols) in
  let n_all, all = count_steps (fun () -> laztake max_int sols) in
  assert (n0 = 0 && first = ["((3+7)*10)"]);
  assert (n1 = 616);                  (* the first solution *)
  assert (n1 + n3 = 3_763);           (* the first three *)
  assert (n1 + n3 + n_all = 74_208);  (* all nine: the same work *)
  assert (List.length all = 9)
```

The first solution takes 616 steps out of 74,208. The counts add up because a
forced suspension is not computed again: `laztake 3` reuses the first
solution, and taking everything finishes the remaining work. On the
six-number puzzle the first solution arrived after 0.37 seconds, against 2.3
seconds for all solutions with plain lists. Computing all 49 solutions lazily
took about 4 seconds there: the number of steps is the same as for lists, and
each step pays for allocating and forcing suspensions.

The even lazy list satisfies the same laws as the list monad, including left
distribution, when we compare the lists of elements. It is the `all`
interpreter of Section 9.6 computed on demand, and the `first` interpreter is
its head. So we choose the monad by what we want from a search: plain lists
when we need every answer, even lazy lists when we may stop early.

![An odd lazy list has its first cell computed as soon as it exists; an even lazy list is a suspension from the outside in. The counted steps for the five-number puzzle show the consequence: all three lists do the same total work, and only the even lazy list delivers a first solution after 616 steps.](ch9-odd-even-lazy-lists.svg){.technical-figure}

#### The Exception Monad

OCaml has built-in exceptions, which are efficient and flexible. Exceptions
as a monad are still worth having:

- The possibility of failure is visible in the type of a computation.
- They combine with other monads through monad transformers (Section 9.12).
- They stay inside the computation, which matters when computations are
  interleaved, as with threads. The lightweight-thread library Lwt has
  `throw` (called `fail` there) and `catch` in its monad for this reason.

```ocaml env=ch9
module ExceptionM (Excn : sig type t end) : sig
  type excn = Excn.t
  type 'a t = OK of 'a | Bad of excn
  include MONAD_OPS
  val run : 'a monad -> 'a t
  val throw : excn -> 'a monad
  val catch : 'a monad -> (excn -> 'a monad) -> 'a monad
end = struct
  type excn = Excn.t
  module M = struct
    type 'a t = OK of 'a | Bad of excn
    let return a = OK a
    let bind m b = match m with
      | OK a -> b a
      | Bad e -> Bad e
  end
  include M
  include MonadOps(M)
  let throw e = Bad e
  let catch m handler = match m with
    | OK _ -> m
    | Bad e -> handler e
end
```

The type `'a t` is the `result` type of Chapter 3 with other constructor
names. `bind`
passes an `OK` value on and lets a `Bad` one skip the continuation: it is the
propagation rule that Chapter 3's `total_opt` wrote out by hand at every
call, written once. `catch` is the only operation that looks inside a failed
computation.

```ocaml env=ch9
module Checked = ExceptionM (struct type t = string end)

let () =
  let open Checked in
  let div x y =
    if y = 0 then throw "division by zero" else return (x / y) in
  let compute a b c =
    let* q = div a b in
    let* r = div q c in
    return (q + r) in
  assert (run (compute 12 3 2) = OK 6);
  assert (run (compute 12 0 2) = Bad "division by zero");
  assert (run (catch (compute 12 0 2) (fun _ -> return 0)) = OK 0)
```

#### The State Monad

Chapter 3 explained mutable state by pairing the expression with a store,
which `ref`, `!` and `:=` read and change from one step to the next. The state
monad writes that pairing into the program itself: it threads a store through
a computation without mutation. A computation with state is represented as a function from the current store to
a result paired with the new store:

```ocaml env=ch9
module StateM (Store : sig type t end) : sig
  type store = Store.t
  type 'a t = store -> 'a * store  (* A stateful computation *)
  include MONAD_OPS
  include STATE with type 'a t := 'a monad
                 and type store := store
  val run : 'a monad -> 'a t
end = struct
  type store = Store.t
  module M = struct
    type 'a t = store -> 'a * store
    let return a = fun s -> a, s   (* Keep the state unchanged *)
    let bind m b = fun s -> let a, s' = m s in b a s'
  end            (* Run m, then pass result and new state to b *)
  include M
  include MonadOps(M)
  let get = fun s -> s, s          (* Return the current state *)
  let put s' = fun _ -> (), s'     (* Replace the state *)
end
```

`bind m b` runs `m` on the incoming store, then gives the result and the
store that `m` left behind to `b`.

The state monad hides the plumbing of a "current" value. As an example we
rename the bound variables of a lambda-term so that every binder gets a
distinct name. A lambda-term (the subject of the optional Chapter 5) is a
variable, a function `Lam (x, body)` that binds `x` in `body`, or an
application:

```ocaml env=ch9
type term =
  | Var of string
  | Lam of string * term
  | App of term * term

module TermOps = struct
  let ( ! ) x = Var x
  let ( |-> ) x t = Lam (x, t)
  let ( @ ) t1 t2 = App (t1, t2)
end

let test = TermOps.("x" |-> ("x" |-> !"y" @ !"x") @ !"x")
```

The store holds a counter for making fresh names and an environment that
maps each bound variable in scope to its new name:

```ocaml env=ch9
module S = StateM (struct
  type t = int * (string * string) list
end)

let rec alpha_conv t =          (* From terms to the state monad *)
  let open S in
  match t with
  | Var x as v ->
      let* (_, env) = get in    (* A variable does not change *)
      let v =                   (* state; we need its new name *)
        try Var (List.assoc x env)
        with Not_found -> v in  (* Free variables keep names *)
      return v
  | Lam (x, t) ->               (* Rename each bound variable *)
      let* (fresh, env) = get in  (* We need a fresh number *)
      let x' = x ^ string_of_int fresh in
      let* () =                 (* Remember the new name *)
        put (fresh+1, (x, x')::env) in
      let* t' = alpha_conv t in
      let* (fresh', _) = get in  (* We need to restore names, *)
      let* () =                 (* but keep the number fresh *)
        put (fresh', env) in
      return (Lam (x', t'))
  | App (t1, t2) ->
      let* t1 = alpha_conv t1 in  (* Passing around of names *)
      let* t2 = alpha_conv t2 in  (* and the fresh number *)
      return (App (t1, t2))     (* is done by the monad *)
```

Running the computation from counter 5 and an empty environment renames the
outer `x` to `x5` and the inner one to `x6`; the free variable `y` stays:

```ocaml env=ch9
let () =
  assert (fst (S.run (alpha_conv test) (5, []))
          = Lam ("x5", App (Lam ("x6", App (Var "y", Var "x6")),
                            Var "x5")))
```

Without the monad, every recursive call would take the counter and the
environment as arguments and return the new counter next to its result, and
we would have to pass each one to the right place by hand.

The renamer assumes that the names it generates (`x5`, `x6`, ...) do not
already occur in the term. Starting from counter 0, a term that binds `x` and
also mentions a free variable `x0` would have that free variable captured. A
robust version first collects the names that occur in the term and skips
them when it generates new ones.

### 9.12 Monad Transformers

Sometimes one computation needs the operations of two monads: state to keep
track of something, and choice to explore alternatives. Before combining
them we have to decide what the combination means.

#### Branch-Local or Shared State?

Suppose a branch of a search increments a counter and then fails. Should the
alternative branch see the increment? There are two useful answers.

- **Branch-local state:** a failed branch takes its changes with it, and
  every alternative starts from the state at the choice point. A computation
  is a function `state -> (answer * state) list`: each answer comes with the
  state of its own branch.
- **Shared state:** the exploration updates one state, and a later branch
  sees what earlier branches did, even failed ones. A possible representation
  is `state -> answer list * state`. Counting how many candidates a search
  examined needs this kind of state.

Here is the first meaning, written out for an integer state:

```ocaml env=state_choice
type 'a local = int -> ('a * int) list
let return x s = [x, s]
let bind m f s = List.concat_map (fun (x, s') -> f x s') (m s)
let ( let* ) = bind
let get s = [s, s]
let put s _ = [(), s]
let fail _ = []
let plus a b s = a s @ b s
let losing = let* () = put 1 in fail
let () = assert (plus losing get 0 = [0, 0])
```

`plus` gives both alternatives the original state, so `get` in the second
branch returns zero although the first branch stored one. An OCaml reference
gives the second meaning:

```ocaml env=state_choice
let shared_counter = ref 0
let losing_shared () = shared_counter := 1; []
let alternative_shared () = [!shared_counter]
let () =
  let a = losing_shared () in
  let b = alternative_shared () in
  assert (a @ b = [1])
```

For a backtracking solver whose state describes the current partial solution
(which cells are eaten so far), shared state would be a bug: a choice
abandoned in one branch would leak into the next. This is also why we cannot
simply use `ref` cells inside the list monad. Monads are contagious in this
sense: although OCaml has built-in state and exceptions, a computation inside
a monad needs *monadic* state and exceptions to get the interaction right.
Lwt is both a concurrency monad and an exception monad for the same reason.

![The experiment of this section drawn as two trees. With branch-local state the second branch starts from the state at the choice point, and the failed branch takes its update with it. With one shared reference the second branch reads what the failed first branch wrote.](ch9-state-and-choice.svg){.technical-figure}

#### Transforming a Monad

Nesting one monad's type inside the other, `'a AM.monad BM.monad`, gives a
type but no single `bind` that performs both kinds of step. A **monad
transformer** builds the combined monad for us: a transformer `AT` takes a
monad `BM` and returns a monad `AT(BM)` that has the operations of both.

We develop `StateT`, which adds state to any monad-plus. The result has
`return`, `bind`, `mzero`, `mplus`, `get`, `put` and everything derived from
them. To see how it is built, compare it with the ordinary state monad, which
sequences two steps with OCaml's `let`:

```ocaml env=state_sketch
type store = int                       (* any type will do *)
type 'a state = store -> ('a * store)

let return (a : 'a) : 'a state =
  fun s -> (a, s)

let bind (u : 'a state) (f : 'a -> 'b state) : 'b state =
  fun s -> let (a, s') = u s in f a s'
```

The transformed monad produces its result and new store *inside* the
underlying monad `M`, and sequences with `M.bind`:

```text
(* Monad M transformed to add state, in pseudo-code: *)
type 'a stateT(M) = store -> ('a * store) M
(* notice this is not an ('a M) state *)

let return (a : 'a) : 'a stateT(M) =
  fun s -> M.return (a, s)   (* M.return instead of a plain pair *)

let bind (u : 'a stateT(M)) (f : 'a -> 'b stateT(M))
  : 'b stateT(M) =
  fun s ->                   (* M.bind instead of let *)
    M.bind (u s) (fun (a, s') -> f a s')
```

With lists for `M`, the type `store -> ('a * store) M` is exactly the
branch-local representation above: every answer travels with its own store.
The other nesting, `('a M) state` or `store -> 'a list * store`, is the
shared one. The order in which effects are layered is the decision about
their meaning.

Chapter 7 built this combination by hand. Its parser type,
`string -> int -> ('a * int) llist`, is a state transformer over lazy lists
whose store is the position in the text: every alternative parse carries the
position where it stopped.

#### State Transformer Implementation

```ocaml env=ch9
module StateT (MP : MONAD_PLUS_OPS) (Store : sig type t end) : sig
  type store = Store.t
  type 'a t = store -> ('a * store) MP.monad
  include MONAD_PLUS_OPS     (* Export the monad-plus operations *)
  include STATE with type 'a t := 'a monad   (* and the state *)
                 and type store := store     (* operations *)
  val run : 'a monad -> 'a t  (* Expose the resulting states *)
  val runT : 'a monad -> store -> 'a MP.monad
end = struct                 (* Run and get the resulting values *)
  type store = Store.t
  module M = struct
    type 'a t = store -> ('a * store) MP.monad
    let return a = fun s -> MP.return (a, s)
    let bind m b = fun s ->
      MP.bind (m s) (fun (a, s') -> b a s')
    let mzero = fun _ -> MP.mzero    (* Lift the monad-plus *)
    let mplus ma mb = fun s ->       (* operations *)
      MP.mplus (ma s) (mb s)
  end
  include M
  include MonadPlusOps(M)
  let get = fun s -> MP.return (s, s)      (* Not just returning *)
  let put s' = fun _ -> MP.return ((), s')  (* but MP.return *)
  let runT m s = MP.lift fst (m s)
end
```

`mplus ma mb` passes the same incoming store `s` to both alternatives. The
experiment from the start of this section gives the branch-local answer:

```ocaml env=ch9
module CounterSearch = StateT (ListM) (struct type t = int end)

let () =
  let open CounterSearch in
  let losing = let* () = put 1 in fail in
  assert (ListM.run (run (losing ++ get) 0) = [0, 0])
```

If the underlying monad-plus satisfies left distribution, so does the
transformed one, since its `bind` and `mplus` apply the underlying ones to
each store.

#### Backtracking with State

Trying every set of cells, as in Section 9.6, is hopeless beyond small
boards. Chapter 6's pruned solver for Honey Islands walks the board instead.
It picks the next undecided cell and either eats it or starts an island
there. It explores an island depth-first, and every neighbor it meets for the
first time is either eaten or added to the island. Guards cut a branch as
soon as it has eaten too many cells, grown an island too large, or started
too many islands.

That solver passed a record of six fields from step to step by hand and
combined lists of alternative records with `concat_fold`. Here the record
becomes the store of `StateT`, the lists become the underlying monad-plus,
and the code that remains is the algorithm. The state must be branch-local:
it describes one partial solution.

```ocaml env=ch9
module HoneyIslands (M : MONAD_PLUS_OPS) = struct
  module Cells = Honey.Cells

  type state = {
    been_size : int;             (* Cells in the current island *)
    been_islands : int;          (* Islands visited so far *)
    unvisited : Honey.cell list; (* Cells that may start one *)
    visited : Cells.t;           (* Cells already decided *)
    eaten : Honey.cell list;     (* Current solution candidate *)
    more_to_eat : int;           (* Remaining cells to eat *)
  }

  let init_state unvisited more_to_eat = {
    been_size = 0; been_islands = 0;
    unvisited; visited = Cells.empty;
    eaten = []; more_to_eat;
  }

  module BacktrackingM = StateT (M) (struct type t = state end)
  open BacktrackingM

  let rec visit_cell () =        (* State update actions *)
    let* s = get in
    match s.unvisited with
    | [] -> return None
    | c::remaining when Cells.mem c s.visited ->
        let* () = put {s with unvisited = remaining} in
        visit_cell ()            (* Takes () so it can recurse *)
    | c::remaining ->
        let* () = put {s with unvisited = remaining} in
        return (Some c)          (* This action returns a value *)

  let eat_cell c =               (* The remaining actions only *)
    let* s = get in              (* affect the state *)
    put {s with eaten = c::s.eaten;
         visited = Cells.add c s.visited;
         more_to_eat = s.more_to_eat - 1}

  let keep_cell c =
    let* s = get in
    put {s with visited = Cells.add c s.visited;
         been_size = s.been_size + 1}

  let fresh_island =             (* keep_cell counts the first *)
    let* s = get in
    put {s with been_size = 0;
         been_islands = s.been_islands + 1}

  let find_to_eat (t : Honey.task) =
    Honey.validate t;
    let honey = Honey.set t.honey in
    let neighbors cell =
      List.filter (fun c -> Cells.mem c honey)
        (Honey.adjacent cell) in

    let rec find_board () =
      let* cell = visit_cell () in
      match cell with
      | None ->
          let* s = get in
          let* () = guard (s.been_islands = t.islands) in
          return s.eaten
      | Some cell ->
          let* s = get in
          let choose_eat =       (* The first cell of a possible *)
            let* () =            (* island is a choice too *)
              guard (s.more_to_eat > 0) in
            eat_cell cell
          and choose_keep =
            let* () = guard (s.been_islands < t.islands) in
            let* () = fresh_island in
            let* () = find_island cell in
            let* s = get in
            guard (s.been_size = t.size) in
          let* () = choose_eat ++ choose_keep in
          find_board ()

    and find_island current =
      let* () = keep_cell current in
      neighbors current
      |> foldM
           (fun () neighbor ->
              let* s = get in
              whenM (not (Cells.mem neighbor s.visited))
                (let choose_eat =
                   let* () = guard (s.more_to_eat > 0) in
                   eat_cell neighbor
                 and choose_keep =
                   let* () = guard (s.been_size < t.size) in
                   find_island neighbor in
                 choose_eat ++ choose_keep)) () in

    match Honey.number_to_eat t with
    | None -> M.fail                (* Not enough honey *)
    | Some cells_to_eat ->
        init_state t.honey cells_to_eat
        |> runT (find_board ())
end

module HoneyL = HoneyIslands (ListM)
let find_to_eat t = ListM.run (HoneyL.find_to_eat t)
```

The actions `visit_cell`, `eat_cell`, `keep_cell` and `fresh_island` are the
record-updating functions of Chapter 6 with the state argument and result
gone. `choose_eat ++ choose_keep` is a choice point: both alternatives start
from the state before the choice, and whatever follows the choice runs after
each alternative with the state that alternative left. `foldM` walks the
neighbors and threads the state through, which is the job `concat_fold` did
by hand.

Each guard states a condition that every solution satisfies, so the guards
should lose no solution. We test that. `Honey.reference` enumerates all
subsets of cells and filters them with `Honey.valid`. We compare our solver
with it on every pattern of honey on the seven-cell board of radius one, for
island sizes 1 to 3 and island counts 0 to 3, and on the lonely-cell board.
Sorting without removing duplicates also checks that each solution is found
once.

```ocaml env=ch9
let () =
  let normalize answers =
    List.sort compare (List.map (List.sort compare) answers) in
  let check t =
    assert (normalize (find_to_eat t)
            = normalize (Honey.reference t)) in
  List.iter (fun honey ->
      for size = 1 to 3 do
        for islands = 0 to 3 do
          check Honey.{honey; size; islands}
        done
      done)
    (Honey.subsets (Honey.board 1));
  let lonely =
    Honey.{honey = [-4,0; 2,0; 4,0]; size = 2; islands = 1} in
  check lonely;
  assert (find_to_eat lonely = [[(-4, 0)]])
```

Because the solver is a functor over the monad-plus, the lazy lists of
Section 9.11 give us a single solution of a larger board without computing
the others. The board of radius two has 19 cells; we ask for three islands of
four cells.

```ocaml env=ch9
module HoneyLazy = HoneyIslands (LazyListM)

let () =
  let t = Honey.{honey = Honey.board 2; size = 4; islands = 3} in
  match laztake 1 (LazyListM.run (HoneyLazy.find_to_eat t)) with
  | [eaten] ->
      assert (List.length eaten = 7 && Honey.valid t eaten)
  | _ -> assert false
```

`projects/honey/` keeps a simpler family of solvers, direct, pruned, monadic
and with a state transformer, under the same comparison with exhaustive
search.

### 9.13 Probabilistic Programming

A procedure that calls a random number generator can return different
results for the same arguments, so it is not a function in the mathematical
sense. As the state monad models mutable variables and the list monad models
non-determinism, a **probability monad** models random choice. It does more
than simulate randomness: because a probabilistic program is a value, we can
ask what the probability of an outcome is, or what the whole distribution of
results looks like.

Probability is weighted choice. Where the list monad keeps a list of
alternatives, a probability monad attaches a weight to each alternative, and
`bind` multiplies the weights along a path. We give two implementations with
different trade-offs:

- **Exact distribution:** track every possible outcome with its probability.
- **Sampling (Monte Carlo):** run the program many times with random choices
  and count the outcomes.

#### The Probability Monad

Operations used *inside* a probabilistic computation build it up:

- `choose : float -> 'a monad -> 'a monad -> 'a monad`. `choose p a b` is
  `a` with probability `p` and `b` with probability `1 - p`.
- `pick : ('a * float) list -> 'a monad`. Draws a result from a list of
  outcomes with weights. The weights have to be finite and nonnegative with a
  positive total; they are normalized to probabilities.
- `uniform : 'a list -> 'a monad`. Each element of a nonempty list is equally
  likely.
- `flip : float -> bool monad`. A biased coin: `true` with probability `p`.
- `coin : bool monad`. A fair coin, `flip 0.5`.

Probabilities passed to `choose` and `flip` have to lie between 0 and 1.
Operations used *outside* query a computation:

- `prob : ('a -> bool) -> 'a monad -> float`. The probability that a
  predicate holds of the result.
- `distrib : 'a monad -> ('a * float) list`. The distribution over results.
- `access : 'a monad -> 'a`. One random result. This is the operation that
  is not a function: two calls may return different values.

`choose` and `distrib` would suffice to define the rest; each instance
provides the others directly for efficiency.

```ocaml env=ch9
module type PROBABILITY = sig
  include MONAD_OPS
  val choose : float -> 'a monad -> 'a monad -> 'a monad
  val pick : ('a * float) list -> 'a monad
  val uniform : 'a list -> 'a monad
  val coin : bool monad
  val flip : float -> bool monad
  val prob : ('a -> bool) -> 'a monad -> float
  val distrib : 'a monad -> ('a * float) list
  val access : 'a monad -> 'a
end
```

Both implementations use a few helper functions on lists of weighted
outcomes. `merge` adds up the weights of equal outcomes with Chapter 6's
`map_reduce`, which compares outcomes with the polymorphic `compare`.
`normalize` turns weights into probabilities. `roulette` selects one outcome
with probability proportional to its weight, by walking through the
normalized list until a random number between 0 and 1 falls into an
outcome's interval.

```ocaml env=ch9
let total dist =
  List.fold_left (fun a (_, w) -> a +. w) 0. dist

let merge dist =                (* Merge repeating outcomes *)
  map_reduce (fun x -> x) (+.) 0. dist

let normalize dist =            (* Measure into a distribution *)
  if List.exists
       (fun (_, w) -> not (Float.is_finite w) || w < 0.) dist
  then invalid_arg
         "normalize: weights must be finite and nonnegative";
  let tot = total dist in
  if not (Float.is_finite tot) || tot <= 0. then
    invalid_arg
      "normalize: total weight must be finite and positive";
  List.map (fun (e, w) -> e, w /. tot) dist

let roulette dist =             (* Roulette wheel from a measure *)
  let rec aux r = function
    | [] -> assert false
    | [e, _] -> e               (* Absorb rounding error *)
    | (e, w)::_ when r < w -> e
    | (_, w)::tl -> aux (r -. w) tl in
  normalize dist                (* Never select the impossible *)
  |> List.filter (fun (_, w) -> w > 0.)
  |> aux (Random.float 1.)
```

An outcome of weight zero is never selected, whatever the random number, and
weights that cannot be normalized are rejected:

```ocaml env=ch9
let () =
  for _ = 1 to 100 do
    assert (roulette ["impossible", 0.; "certain", 3.] = "certain")
  done;
  List.iter (fun bad ->
      assert (try ignore (roulette bad); false
              with Invalid_argument _ -> true))
    [[]; ["a", 0.]; ["a", -1.; "b", 2.]; ["a", nan]]
```

#### Exact Distribution Monad

A computation is the list of its outcomes with their weights. `return a` is
certainly `a`. To bind, we run the continuation on each outcome and multiply:
if `x` happens with probability `p`, and then `y` with probability `q`, the
path to `y` has probability `p * q`.

```ocaml env=ch9
module Distrib = struct       (* Exact distribution, naively *)
  module M = struct
    type 'a t = ('a * float) list
    let bind a b = merge        (* x w.p. p and then y w.p. q *)
      (List.concat_map (fun (x, p) ->       (* means y w.p. p*q *)
        List.map (fun (y, q) -> (y, q *. p)) (b x)) a)
    let return a = [a, 1.]      (* Certainly a *)
  end
  include M
  include MonadOps (M)
  let choose p a b =
    List.map (fun (e, w) -> e, p *. w) a @
    List.map (fun (e, w) -> e, (1. -. p) *. w) b
  let pick dist = normalize dist
  let uniform elems = normalize
    (List.map (fun e -> e, 1.) elems)
  let coin = [true, 0.5; false, 0.5]
  let flip p = [true, p; false, 1. -. p]
  let prob p m = m
    |> List.filter (fun (e, _) -> p e)   (* Cases where p holds, *)
    |> List.map snd |> List.fold_left (+.) 0.          (* add up *)
  let distrib m = merge m
  let access m = roulette m
end

module DistribM : PROBABILITY = Distrib
```

"Exact" means that the whole finite set of outcomes is enumerated. The
weights are still floating-point numbers, and the list grows with the number
of distinct outcomes, so this is a reference implementation for small models.

#### Sampling Monad

Here a computation is a procedure that produces one random result each time
it is called. `bind` runs the first procedure and then the continuation on
its result. The queries `prob` and `distrib` call the procedure a fixed
number of times and report frequencies.

```ocaml env=ch9
module Sampling (S : sig val samples : int end) = struct
  module M = struct              (* Parameterized by how many *)
    type 'a t = unit -> 'a       (* samples approximate prob *)
    let bind a b () = b (a ()) ()  (* Random computation: each *)
    let return a = fun () -> a   (* call a () is an independent *)
  end                            (* sample. return: always a. *)
  include M
  include MonadOps (M)
  let choose p a b () =
    if Random.float 1. < p then a () else b ()
  let pick dist = fun () -> roulette dist
  let uniform elems =
    let n = List.length elems in
    fun () -> List.nth elems (Random.int n)
  let coin = Random.bool
  let flip p = choose p (return true) (return false)
  let prob p m =
    let count = ref 0 in
    for _ = 1 to S.samples do
      if p (m ()) then incr count
    done;
    float_of_int !count /. float_of_int S.samples
  let distrib m =
    let dist = ref [] in
    for _ = 1 to S.samples do
      dist := (m (), 1.) :: !dist done;
    normalize (merge !dist)
  let access m = m ()
end

module SamplingM (S : sig val samples : int end) : PROBABILITY =
  Sampling (S)
```

#### Example: The Monty Hall Problem

In search of a new car, a player picks one of three doors, say door A. The
game host, who knows where the car is, opens one of the other doors, say
door C, to reveal a goat, and offers the player the chance to switch to door
B. Should the player switch?

Most people answer that it makes no difference. Make your own guess, then
let the program compute. The model draws the prize door and the player's
door, lets the host open a door that is neither, and reports whether the
final choice wins. `list_diff l1 l2` removes the elements of `l2` from `l1`.

```ocaml env=ch9
let list_diff l1 l2 = List.filter (fun x -> not (List.mem x l2)) l1

module MontyHall (P : PROBABILITY) = struct
  open P
  type door = A | B | C
  let doors = [A; B; C]

  let monty_win switch =
    let* prize = uniform doors in
    let* chosen = uniform doors in
    let* opened = uniform (list_diff doors [prize; chosen]) in
    let final =
      if switch then List.hd (list_diff doors [opened; chosen])
      else chosen in
    return (final = prize)
end

module MontyExact = MontyHall (DistribM)
```

The same functor runs with either implementation. Exact enumeration gives a
winning probability of 1/3 for staying and 2/3 for switching:

```ocaml env=ch9
let close_to ?(eps = 1e-9) x y = abs_float (x -. y) < eps

let () =
  let win switch =
    DistribM.prob Fun.id (MontyExact.monty_win switch) in
  assert (close_to (win false) (1. /. 3.));
  assert (close_to (win true) (2. /. 3.))
```

Switching doubles the chance of winning. The host's choice carries
information: he never opens the prize door, so switching wins exactly when
the first pick was wrong, which happens two times out of three. To see it
without the program, fix the player's pick at door A and go through the
three places where the car can be.

![The three equally likely positions of the car after the player has picked door A. When the car is behind A the host may open either other door and switching loses. In the other two cases the host has only one door to open, and switching wins.](ch9-monty-hall.svg){.technical-figure}

For the simulation we fix the seed of the random number generator, so that
the run is reproducible, and allow for sampling error. With 1000 samples the
standard deviation of the estimate is about 0.015.

```ocaml env=ch9
module Sampling1000 =
  SamplingM (struct let samples = 1000 end)
module MontySimul = MontyHall (Sampling1000)

let () =
  Random.init 2012;
  let win switch =
    Sampling1000.prob Fun.id (MontySimul.monty_win switch) in
  assert (close_to ~eps:0.06 (win false) (1. /. 3.));
  assert (close_to ~eps:0.06 (win true) (2. /. 3.))
```

A test with a fixed seed shows that this run came out near the exact value.
It is evidence against programming mistakes, not a proof that the estimator
converges.

#### Conditional Probabilities

So far every query was about a whole distribution. Often we know that
something happened and ask how likely something else is given that: the
conditional probability $P(A|B)$. In a search we expressed "only the cases
where `B` holds" with `guard`. The same works here:

1. compute what is needed for both $A$ and $B$,
2. guard $B$,
3. return $A$.

For that the monad needs a failing computation, the `mzero` of a monad-plus.
It does not need a new `mplus`: `choose` is already the choice of this monad.

```ocaml env=ch9
module type COND_PROBAB = sig
  include PROBABILITY
  val fail : 'a monad             (* An impossible outcome *)
  val guard : bool -> unit monad  (* Keep cases where b holds *)
end
```

In the exact implementation, a failed branch is an empty list, so the weights
that remain add up to less than one: the lists are now *measures* rather
than distributions. We normalize once, at the end, when a query leaves the
monad. `bind` and `choose` need no change, because they only scale weights.

```ocaml env=ch9
module DistribMP : COND_PROBAB = struct
  include Distrib        (* Measures are no longer restricted to *)
  let fail = []          (* distributions: 0 everywhere is OK *)
  let guard p = if p then return () else fail
  let distrib m = normalize (merge m)  (* Final normalization *)
  let prob p m = Distrib.prob p (distrib m)
  let access m = roulette m
end
```

Dividing by the total mass is the definition
$P(A|B) = P(A \wedge B) / P(B)$. If the condition is impossible the total is
zero, no conditional distribution exists, and `normalize` raises
`Invalid_argument`.

For sampling we use *rejection sampling*: a failed guard abandons the current
run, and the query starts another one, until it has collected the required
number of accepted runs.

```ocaml env=ch9
module SamplingMP (S : sig val samples : int end)
  : COND_PROBAB = struct
  include Sampling (S)         (* Monad operations as before, *)
  exception Rejected           (* but now we can reject a sample *)
  let fail = fun () -> raise Rejected
  let guard p = if p then return () else fail
  let rec access m =           (* Getting out of the monad: *)
    try m ()                   (* m () can fail, keep sampling *)
    with Rejected -> access m
  let prob p m =
    let count = ref 0 in
    for _ = 1 to S.samples do  (* Count the required number *)
      if p (access m) then incr count   (* of accepted samples *)
    done;
    float_of_int !count /. float_of_int S.samples
  let distrib m =
    let dist = ref [] in
    for _ = 1 to S.samples do
      dist := (access m, 1.) :: !dist done;
    normalize (merge !dist)
end
```

Rejection sampling spends most of its time on rejected runs when the
condition is rare, and it does not terminate when the condition is
impossible.

Here is a small model to check our understanding. A fair coin `b` is hidden
from us. A sensor reports `true` with probability 0.8 if `b` is true and with
probability 0.2 if it is false, and the sensor reported `true`. The paths
with `b` true have mass $0.5 \times 0.8 = 0.4$, those with `b` false have
$0.5 \times 0.2 = 0.1$, so the posterior probability of `b` is
$0.4 / (0.4 + 0.1) = 0.8$. Drawing another, unrelated coin afterwards must
not change that.

```ocaml env=ch9
module Sensor (P : COND_PROBAB) = struct
  open P
  let observe likelihood =           (* Weigh the current path *)
    let* seen = flip likelihood in
    guard seen

  let hidden_coin ~extra_draw =
    let* b = coin in
    let* () = observe (if b then 0.8 else 0.2) in
    let* _ = if extra_draw then coin else return true in
    return b
end

module SensorExact = Sensor (DistribMP)

let () =
  List.iter (fun extra_draw ->
      let m = SensorExact.hidden_coin ~extra_draw in
      assert (close_to (DistribMP.prob Fun.id m) 0.8))
    [false; true]
```

`observe w` multiplies the mass of the current path by `w`. It is derived
from `flip` and `guard`: we imagine a coin that came up `true` with
probability `w`. Chapter 10 makes `observe` an operation of its own, next to
random choice, and interprets the two by rejection sampling, importance
sampling, exact enumeration and a particle filter. It writes the Monty Hall
model above and the burglary network below with those operations, and returns to
this model, with the same posterior 0.8, to check that a particle filter
counts each observation once. It then tracks a robot whose observations
arrive between its moves, a model in which the particle filter's resampling
pays off. The compiled inference module is in
`projects/probability/`.

#### Burglary Example: Encoding a Bayes Net

A larger model has several interdependent random variables:

- A house alarm can be set off by a burglary or by an earthquake.
- We are on vacation, and the neighbors John and Mary have promised to call
  if they hear the alarm.
- Mary calls only when she is really sure about the alarm; John has better
  hearing but sometimes mistakes other sounds for it.
- Earthquakes are twice as probable as burglaries, and an earthquake sets off
  the alarm about 30% of the time.
- If there was an earthquake, the radio may have reported it, but we might
  have missed the news.

The probability tables:

- $P(\text{Burglary}) = 0.001$ and $P(\text{Earthquake}) = 0.002$.
- $P(\text{Alarm}|\text{Burglary}, \text{Earthquake})$ is 0.001 with neither,
  0.29 with an earthquake only, 0.94 with a burglary only, 0.95 with both.
- $P(\text{John calls}|\text{Alarm})$ is 0.9 if the alarm rang, 0.05
  otherwise.
- $P(\text{Mary calls}|\text{Alarm})$ is 0.7 if the alarm rang, 0.01
  otherwise.

![The dependencies of the burglary model with their probability tables. Burglary and Earthquake have no parents, Alarm depends on both, each call depends on Alarm only, and the radio report depends on Earthquake. The three observed variables are the ones the program guards.](ch9-burglary-net.svg){.technical-figure}

The program follows the dependencies: draw the causes first, then the
variables that depend on them, and guard each observation as soon as its
variable is known. The argument `radio` is `None` if we have not heard the
news and `Some b` if we know whether there was an earthquake.

```ocaml env=ch9
module Burglary (P : COND_PROBAB) = struct
  open P
  type what_happened =
    | Safe | Burgl | Earthq | Burgl_n_earthq

  let check ~john_called ~mary_called ~radio =
    let* earthquake = flip 0.002 in
    let* () = guard (radio = None || radio = Some earthquake) in
    let* burglary = flip 0.001 in
    let alarm_p =
      match burglary, earthquake with
      | false, false -> 0.001
      | false, true -> 0.29
      | true, false -> 0.94
      | true, true -> 0.95 in
    let* alarm = flip alarm_p in
    let john_p = if alarm then 0.9 else 0.05 in
    let* john_calls = flip john_p in
    let* () = guard (john_calls = john_called) in
    let mary_p = if alarm then 0.7 else 0.01 in
    let* mary_calls = flip mary_p in
    let* () = guard (mary_calls = mary_called) in
    match burglary, earthquake with
    | false, false -> return Safe
    | true, false -> return Burgl
    | false, true -> return Earthq
    | true, true -> return Burgl_n_earthq
end

module BurglaryExact = Burglary (DistribMP)
```

If only John called, a burglary is unlikely: he probably misheard. If both
called, the probability of a burglary rises to 28%, and of an earthquake to
18%. If the radio also reported an earthquake, the earthquake explains the
alarm and the burglary hypothesis nearly disappears.

```ocaml env=ch9
let () =
  let open BurglaryExact in
  let query ~john_called ~mary_called ~radio what =
    DistribMP.prob (( = ) what)
      (check ~john_called ~mary_called ~radio) in
  let close_to = close_to ~eps:1e-4 in
  let john_only =
    query ~john_called:true ~mary_called:false ~radio:None in
  assert (close_to (john_only Safe) 0.9903);
  assert (close_to (john_only Burgl) 0.0051);
  let both =
    query ~john_called:true ~mary_called:true ~radio:None in
  assert (close_to (both Safe) 0.5403);
  assert (close_to (both Burgl) 0.2836);
  assert (close_to (both Earthq) 0.1755);
  let news =
    query ~john_called:true ~mary_called:true ~radio:(Some true) in
  assert (close_to (news Earthq) 0.9967);
  assert (close_to (news Burgl_n_earthq) 0.0033)
```

Rejection sampling answers the same queries approximately. The evidence
"both called" has probability about 0.002, so each accepted sample costs
about 500 runs of the model:

```ocaml env=ch9
module Sampling400 =
  SamplingMP (struct let samples = 400 end)
module BurglarySimul = Burglary (Sampling400)

let () =
  Random.init 2012;
  let burglary_given_calls =
    Sampling400.prob (( = ) BurglarySimul.Burgl)
      (BurglarySimul.check
         ~john_called:true ~mary_called:true ~radio:None) in
  assert (close_to ~eps:0.1 burglary_given_calls 0.2836)
```

### 9.14 Lightweight Cooperative Threads

Running several tasks concurrently hides the latency of input and output and
keeps a program responsive. Operating-system threads are heavyweight:
creating one and switching between them cost time and memory. **Lightweight
threads** are managed by the program itself, so there can be very many of
them. They come in two kinds:

- **Preemptive** threads are interrupted by a scheduler at arbitrary points.
- **Cooperative** threads give up control voluntarily, at known points.

**Lwt** is a widely used OCaml library of cooperative threads, and it is a
monad. A thread is a computation; `bind` waits for a thread and continues
with its result; switching between threads can happen only at a `bind`.

`bind` is sequential by nature: `bind a (fun x -> b)` computes `a` and resumes
with `b` only once the result `x` is known. For concurrency we need to start
two computations before waiting for either. The operation for that is a
parallel bind:

```text
parallel :
  'a monad -> 'b monad -> ('a -> 'b -> 'c monad) -> 'c monad
```

In `parallel ea eb f`, the computations `ea` and `eb` proceed concurrently,
and `f` runs when both results are available. If a thread starts running as
soon as it is created, as in Lwt and in our implementation below,
`parallel ea eb f` is the same as

```text
let a = ea in
let b = eb in
let* x = a in
let* y = b in
f x y
```

because the two ordinary `let`s have already started both threads.

#### Fine-Grained and Coarse-Grained Concurrency

When does a thread let others run?

With **fine-grained** concurrency, every `bind` suspends the thread. The
scheduler runs the other threads and returns to complete the `bind` before it
runs threads created after the suspension. Interleaving is maximal, and so is
the overhead.

With **coarse-grained** concurrency, a thread is suspended only when it asks
for it with an operation `suspend` (often called `yield`). Library
operations that wait for input or output call `suspend` internally. This is
cheaper, and it leaves the placement of suspension points to the programmer.

#### Thread Monad Signatures

A thread monad is a monad with `parallel`. The derived operations add a
parallel map over a list and two infix forms:

```ocaml env=ch9
module type THREADS = sig
  include MONAD
  val parallel :
    'a t -> 'b t -> ('a -> 'b -> 'c t) -> 'c t
end

module type THREAD_OPS = sig
  include MONAD_OPS
  include THREADS with type 'a t := 'a monad
  val parallel_map :
    'a list -> ('a -> 'b monad) -> 'b list monad
  val ( >||= ) :
    'a monad -> 'b monad -> ('a -> 'b -> 'c monad) -> 'c monad
  val ( >|| ) :
    'a monad -> 'b monad -> (unit -> 'c monad) -> 'c monad
end

module type THREADSYS = sig
  include THREADS
  val access : 'a t -> 'a
  val kill_threads : unit -> unit
end

module ThreadOps (M : THREADS) = struct
  open M
  include MonadOps (M)
  let parallel_map l f =
    List.fold_right (fun a bs ->
      parallel (f a) bs
        (fun a bs -> return (a::bs))) l (return [])
  let ( >||= ) = parallel
  let ( >|| ) a b c = parallel a b (fun _ _ -> c ())
end

module Threads (M : THREADSYS) : sig
  include THREAD_OPS
  val access : 'a monad -> 'a
  val kill_threads : unit -> unit
end = struct
  include M
  include ThreadOps(M)
end
```

#### Cooperative Thread Implementation

A thread is a mutable cell in one of three states. It has returned a value
(`Return`); or it is still running, and holds the list of callbacks to invoke
when it finishes (`Sleep`); or it has been identified with another thread
(`Link`), in which case we follow the link, as in a union-find structure.
Suspended work waits in a global queue of jobs.

```ocaml env=ch9
module Cooperative = Threads(struct
  type 'a state =
    | Return of 'a             (* The thread has returned *)
    | Sleep of ('a -> unit) list  (* On return, wake the waiters *)
    | Link of 'a t             (* A link to the actual thread *)
  and 'a t = {mutable state : 'a state}
               (* The state can change: the thread can return, *)
               (* or more waiters can be added *)
  let rec find t =             (* Union-find style link chasing *)
    match t.state with
    | Link t -> find t
    | _ -> t

  let jobs = Queue.create ()   (* Queue of unit -> unit jobs *)

  let wakeup m a =             (* Thread m has finished: *)
    let m = find m in          (* update its state *)
    match m.state with
    | Return _ -> assert false
    | Sleep waiters ->
        m.state <- Return a;        (* Set the state, and only *)
        List.iter ((|>) a) waiters  (* then wake up the waiters *)
    | Link _ -> assert false

  let return a = {state = Return a}

  let connect t t' =           (* t was a placeholder for t' *)
    let t' = find t' in
    match t'.state with
    | Sleep waiters' ->
        let t = find t in
        (match t.state with
        | Sleep waiters ->     (* If both sleep, collect waiters *)
            t.state <- Sleep (waiters' @ waiters);
            t'.state <- Link t  (* and link one to the other *)
        | _ -> assert false)
    | Return x -> wakeup t x   (* If t' returned, wake up t *)
    | Link _ -> assert false

  let bind a b =
    let a = find a in
    let m = {state = Sleep []} in (* The resulting monad *)
    (match a.state with
    | Return x ->              (* If a returned, suspend b *)
        let job () = connect m (b x) in
        Queue.push job jobs    (* (In Exercise 17 this should *)
                                  (* happen only after suspend) *)
    | Sleep waiters ->         (* If a sleeps, wait for it *)
        let job x = connect m (b x) in
        a.state <- Sleep (job::waiters)
    | Link _ -> assert false);
    m

  let parallel a b c =         (* In our implementation threads *)
    bind a (fun x ->           (* run as soon as they are *)
    bind b (fun y ->           (* created: parallel is redundant *)
    c x y))

  let rec access m =           (* Not only gets the result of m *)
    let m = find m in          (* but runs jobs until m ends *)
    match m.state with
    | Return x -> x            (* No further work *)
    | Sleep _ ->
        (try Queue.pop jobs ()  (* Perform suspended work *)
         with Queue.Empty ->
           failwith "access: result not available");
        access m
    | Link _ -> assert false

  let kill_threads () = Queue.clear jobs  (* Remove pending work *)
end)
```

`bind a b` immediately returns a fresh sleeping thread `m` as a placeholder
for the result. If `a` has already returned, the continuation is not run on
the spot: it is queued as a job, which is what makes every `bind` a
suspension point. If `a` is still running, the continuation is added to its
waiters. Either way, when the continuation eventually produces a thread
`b x`, `connect` makes `m` stand for it. `access` is the scheduler: it pops
and runs jobs until the thread it was asked about has returned.

#### Testing the Thread Implementation

Two threads each print a countdown:

```ocaml env=ch9
module TTest (T : THREAD_OPS) = struct
  open T
  let rec loop s n =
    let* () = return (Printf.printf "-- %s(%d)\n%!" s n) in
    if n > 0 then loop s (n-1)  (* Not whenM: its argument, the *)
    else return ()            (* thread, would be created anyway *)
end

module TT = TTest (Cooperative)
```

Predict the output before reading it. Creating `thread1` runs `loop "A" 5` up
to its first `bind`, which prints the first line and queues the rest.

```ocaml env=ch9
# let () =
    Cooperative.kill_threads ();  (* Clean up after other tests *)
    let thread1 = TT.loop "A" 5 in
    let thread2 = TT.loop "B" 4 in
    Cooperative.access thread1;  (* Make sure the threads finish *)
    Cooperative.access thread2    (* before we proceed *);;
-- A(5)
-- B(4)
-- A(4)
-- B(3)
-- A(3)
-- B(2)
-- A(2)
-- B(1)
-- A(1)
-- B(0)
-- A(0)
```

The threads alternate. Each `let*` puts the rest of its thread at the back of
the job queue, behind the pending job of the other thread, so control changes
hands at every `bind`: fine-grained concurrency. The first `access` drives
both threads, because the scheduler runs whichever job is next in the queue.

![The eleven printed lines in order, thread A above and thread B below. The first two lines appear while the threads are created. The other nine appear while the scheduler runs queued jobs, one line per job, and the jobs of the two threads alternate.](ch9-thread-timeline.svg){.technical-figure}

The monadic structure tells us where a thread can be interrupted: at a `let*`
and nowhere else. That makes cooperative code easier to reason about than
preemptive threads, where a switch can happen between any two instructions.

This implementation is the monadic view of threads at its smallest. Its job
queue is global, a thread cannot be cancelled, and a thread that raises an
exception takes the scheduler down with it. Chapter 10 rebuilds threads with
effect handlers, where a thread body is an ordinary function, and develops a
scheduler that owns its queue and handles failure, cancellation and cleanup.

### 9.15 Exercises

#### Exercise 1: Oleg's Monad Puzzle

**Practice.** (Puzzle via Oleg Kiselyov.) "U2" has a concert that starts in
17 minutes, and they must all cross a bridge to get there. All four men begin
on the same side of the bridge. It is night. There is one flashlight. A
maximum of two people can cross at one time. Any party who crosses, either
one or two people, must have the flashlight with them. The flashlight must be
walked back and forth; it cannot be thrown. Each band member walks at a
different speed, and a pair walks together at the rate of the slower man:

- Bono: 1 minute to cross
- Edge: 2 minutes to cross
- Adam: 5 minutes to cross
- Larry: 10 minutes to cross

For example, if Bono and Larry walk across first, 10 minutes have elapsed
when they get to the other side. If Larry then returns with the flashlight, a
total of 20 minutes have passed and the mission has failed.

Find all answers to the puzzle using `let*` notation in the list monad. The
expression will be a bit long, but recursion is not needed.

#### Exercise 2: Predict Monadic Results

**Practice.** With the list definitions of `let*`, `return` and `guard` from
Sections 9.2 and 9.3, what do the following expressions return, and why?

1. `let* _ = return 5 in return 7`
2. `let guard p = if p then [()] else [] in let* () = guard false in return 7`
3. `let* _ = return 5 in let* () = guard false in return 7`

Check your answers in the toplevel.

#### Exercise 3: The Last Answer

**Practice.** Add an interpreter `last` to the search language of Section
9.6 that returns the last successful result. State its relation to `all`,
including the case of no answers, and check it on `Search.pairs`.

#### Exercise 4: Counting Distinct Answers

**Practice.** Write an interpreter for the search language that counts
*distinct* answers by collecting them in a set. It needs a comparison
function for the answers; decide how the caller supplies one. Give a search
on which the result differs from `Search.count`.

#### Exercise 5: Bind from Lift and Join

**Practice.** Define `bind` in terms of `lift` and `join`. Then define `lift`
and `join` in terms of `bind` and `return`, and check on the list monad that
going there and back gives the `bind` you started with.

#### Exercise 6: Tree-Based Monad-Plus

**Practice.** Define a monad-plus implementation based on binary trees, with
constant-time `mzero` and `mplus`. Starter code:

<!-- book-skip: starter code with holes for the reader to fill in -->
```ocaml skip
type 'a tree = Empty | Leaf of 'a | T of 'a tree * 'a tree

module TreeM = MonadPlus (struct
  type 'a t = 'a tree
  let bind a b = (* TODO *)
  let return a = (* TODO *)
  let mzero = (* TODO *)
  let mplus a b = (* TODO *)
end)
```

Write a function from trees to lists under which your instance is observed,
and run `Countdown (TreeM)` on a small puzzle.

#### Exercise 7: Prove the Monad-Plus Laws

**Proof.** Show the monad laws, the monoid laws and the two zero laws for one
of:

1. `TreeM` from your solution of Exercise 6. State the equality you use: the
   monoid laws do not all hold for trees compared with `=`.
2. `ListM` from Section 9.11.

#### Exercise 8: Distribution Laws for Lists

**Proof.** Prove left distribution for the list monad:
`bind (a @ b) f = bind a f @ bind b f`. Then exhibit the difference in order
between the two sides of right distribution, using a two-element list and two
functions that each return one result.

#### Exercise 9: When a Passing Test Proves Nothing

**Experiment.** Run the option counterexample of Section 9.6 after changing
`f` so that both inputs succeed. The two sides are now equal. Explain why
that passing case does not establish left distribution, and describe the
inputs a test of this law has to include.

#### Exercise 10: Laziness Diagnosis

**Experiment.** The following monad-plus uses the even lazy lists of Section
9.11. Why is it not lazy enough?

```ocaml env=ch9
let rec badappend l1 l2 =
  match l1 with lazy LazNil -> l2
  | lazy (LazCons (hd, tl)) ->
      lazy (LazCons (hd, badappend tl l2))

let rec badconcat_map f = function
  | lazy LazNil -> lazy LazNil
  | lazy (LazCons (a, l)) ->
      badappend (f a) (badconcat_map f l)

module BadLazyListPlus = struct
  type 'a t = 'a lazy_list
  let bind a b = badconcat_map b a
  let return a = lazy (LazCons (a, lazy LazNil))
  let mzero = lazy LazNil
  let mplus = badappend
end
```

Make a prediction, then wrap it in `Counting` and count the steps before and
after `laztake 1`, as we did for `LazyListPlus`.

#### Exercise 11: Column-Aligned Matrix Printing

**Practice.** Convert a "rectangular" list of lists of strings, representing
a matrix whose inner lists are rows, into a string in which the elements are
column-aligned. (This exercise is unrelated to monads.)

#### Exercise 12: Enriched Exception Signatures

**Practice.** A monad signature can carry an additional type parameter that
its operations leave alone:

```ocaml env=ch9
module type RMONAD = sig
  type ('s, 'a) t
  val return : 'a -> ('s, 'a) t
  val bind : ('s, 'a) t -> ('a -> ('s, 'b) t) -> ('s, 'b) t
end
```

1. Design the signatures of `throw` and `catch` for an exception monad of
   type `('e, 'a) t`, where `'e` is the type of exceptions, so that they are
   more flexible than those of `ExceptionM`. Hint: a handler may raise
   exceptions of a different type.
2. Does the implementation of the exception monad need to change? The same
   code can serve both signatures, but the implementation in Section 9.11
   needs one very small change. Find it by reasoning about types, then check
   by implementing `ExceptionRM`.

#### Exercise 13: Generic Monadic Control Constructs

**Practice.** Implement the following constructs for *all* monads, as
additions to `MonadOps`:

1. `for`...`to`...
2. `for`...`downto`...
3. `while`...`do`...
4. `do`...`while`...
5. `repeat`...`until`...

A loop body is a computation of type `unit monad` (or a function from the
loop index to one), and a loop condition is a `bool monad`. Explain how
instantiating your implementation with `StateM` gives *state-passing loops*:
functions such as `for_to f beg_i end_i s`, which hand the state returned by
one step to the next step and return the final state, with no reference
cell. (An exercise of the optional Chapter 5 asks for these loops written
directly.)

#### Exercise 14: A Pruning Rule for Honey Islands

**Project.** `HoneyIslands` in Section 9.12 discovers that an island is too
small only when the island is finished. Add a guard that looks ahead: for
instance, when the current island still needs `k` cells, at least `k`
undecided cells must be reachable from it through undecided cells. State the
guard as a condition that every solution satisfies before you use it. Keep
the comparison against `Honey.reference` on all boards of radius one and the
lonely-cell board, also with the list of honey cells in a different order.
Then wrap the monad-plus in `Counting` and compare the number of `bind`
steps with and without the new guard on the board of radius two. A faster
solver that loses a solution has failed the project.

#### Exercise 15: Wet-Grass Inference Model

**Practice.** A standard example of a probabilistic model is a lawn whose
grass may be wet because it rained or because the sprinkler was on. Oleg
Kiselyov's version adds the variables `cloudy` and `wet_roof`. The
probability tables are:

$$
\begin{aligned}
P(\text{cloudy}) &= 0.5 \\
P(\text{rain}|\text{cloudy}) &= 0.8 \\
P(\text{rain}|\neg\text{cloudy}) &= 0.2 \\
P(\text{sprinkler}|\text{cloudy}) &= 0.1 \\
P(\text{sprinkler}|\neg\text{cloudy}) &= 0.5 \\
P(\text{wet\_roof}|\neg\text{rain}) &= 0 \\
P(\text{wet\_roof}|\text{rain}) &= 0.7 \\
P(\text{wet\_grass}|\text{rain} \land \neg\text{sprinkler}) &= 0.9 \\
P(\text{wet\_grass}|\text{sprinkler} \land \neg\text{rain}) &= 0.9
\end{aligned}
$$

Rain and the sprinkler wet the grass independently of each other, so
$P(\text{wet\_grass}|\text{rain} \land \text{sprinkler}) = 1 - 0.1 \times 0.1 = 0.99$,
and the grass stays dry when there is neither. Given `rain`, the roof and the
grass are independent.

We observe whether the grass is wet and whether the roof is wet. Write the
model as a functor over `COND_PROBAB` and compute the probability that it
rained for each of the four possible observations. One of the four needs no
computation; say which and why.

#### Exercise 16: Evidence Counted Once

**Proof.** Derive the posterior 0.8 of the hidden-coin model in Section 9.13
by hand, and compare with `DistribMP` and with `SamplingMP`. Suppose an
inference procedure re-runs the beginning of the model for the extra coin
draw and multiplies in the sensor's likelihood a second time. Which posterior
does it report? Explain why an extra, unrelated draw must not change the
answer, and why a test with a fixed random seed is weaker than a theorem
about the sampler.

#### Exercise 17: Coarse-Grained Concurrency

**Project.** Implement the coarse-grained concurrency model.

- Modify `bind` to compute the resulting monad straight away if the input
  monad has returned.
- Introduce `suspend` to do what `bind (return a) b` did in the fine-grained
  model: suspend the work although it could already be started.
- One possibility is to introduce `suspend` of type `unit monad`, add a
  "dummy" monadic value `Suspend` (besides `Return` and `Sleep`), and define
  `bind suspend b` to do what `bind (return ()) b` did before.

Predict the output of the two countdown threads of Section 9.14 without any
`suspend`, then with a `suspend` in each iteration.

#### Selected Answers

**Exercise 2.** (1) `[7]`: the first computation has one result, which is
ignored, so the rest runs once. (2) `[]`: the guard has no result, so the
rest never runs. (3) `[]`, for the same reason; where a failing step stands
among the others does not matter.

**Exercise 5.** `bind m f = join (lift f m)`: apply `f` inside the box,
which gives a box of boxes, and flatten.

**Exercise 8.** With `a = [1; 2]`, `f x = [x]` and `g x = [10 * x]`,
choosing inside the bind gives `[1; 10; 2; 20]`, and choosing between the two
bound computations gives `[1; 2; 10; 20]`. They are equal as multisets, not
as lists.

**Exercise 16.** Counting the likelihood twice gives masses
$0.5 \times 0.8^2 = 0.32$ and $0.5 \times 0.2^2 = 0.02$, hence the posterior
$0.32 / 0.34 \approx 0.94$ instead of $0.8$.
