## Chapter 6: Folding and Backtracking

![A camel assembles expression trees in a lamplit workshop](Curious_OCaml-chapter_6-third-edition.png){.chapter-image}

**Prerequisites:** Chapter 3's expression language, its two ways of differentiating, its exceptions, and tail recursion; Chapter 4's modules and functors.
**Route:** Part II begins here. Chapter 7 completes it, reusing this chapter's
fold over expressions for the expression problem.

**In this chapter, you will:**

- Identify common recursion patterns and refactor them into `map`/`fold` abstractions
- Make folds tail-recursive using accumulators (and understand the trade-offs)
- Generalize `map`/`fold` beyond lists to trees and to the expression language of Chapter 3
- Differentiate an expression in one pass, by folding it with a different carrier
- Use backtracking (via lists) to solve search problems and puzzles
- State what a search program must return before claiming that a variant of it is faster

This chapter explores two programming techniques: **folding** (also known as reduction) and **backtracking**. We begin with the `map` and `fold` higher-order functions, examine how they generalize to trees and other data structures, and use a fold to differentiate the expressions of Chapter 3. Then we move on to solving puzzles using backtracking with lists.

The material in this chapter draws from Martin Odersky's "Functional Programming Fundamentals," Ralf Laemmel's "Going Bananas," Graham Hutton's "Programming in Haskell" (Chapter 7 on the Countdown Problem), and Tomasz Wierzbicki's Honey Islands Puzzle Solver.

### 6.1 Basic Generic List Operations

Functional programming emphasizes identifying common patterns and abstracting them into reusable higher-order functions. Rather than writing similar code repeatedly, we extract the common structure into a single generic function. Two examples show how.

#### The `map` Function

How do we print a comma-separated list of integers? The `String` module provides a function that joins strings with a separator:

```text
val concat : string -> string list -> string
```

But `String.concat` works on strings, not integers. So first, we need to convert numbers into strings:

```ocaml env=ch6
let rec strings_of_ints = function
  | [] -> []
  | hd::tl -> string_of_int hd :: strings_of_ints tl

let comma_sep_ints = String.concat ", " -| strings_of_ints
```

Recall from Chapter 3 that `f -| g` is backward composition, the function `fun x -> f (g x)`.

```ocaml env=ch6
# comma_sep_ints [3; 1; 4];;
- : string = "3, 1, 4"
```

Here is another common task: how do we sort strings from shortest to longest? We can pair each string with its length and then sort the pairs, which compares the first components first. Let us compute the lengths:

```ocaml env=ch6
let rec strings_lengths = function
  | [] -> []
  | hd::tl -> (String.length hd, hd) :: strings_lengths tl

let by_size = List.sort compare -| strings_lengths
```

Now, look carefully at `strings_of_ints` and `strings_lengths`. Both functions traverse a list and transform each element independently -- one applies `string_of_int`, the other applies a function that pairs a string with its length. The recursive structure is identical; only the transformation differs.

This is our cue to *extract the common pattern* into a generic higher-order function. We call it `map`:

```ocaml env=ch6
let rec list_map f = function
  | [] -> []
  | hd::tl -> f hd :: list_map f tl
```

Now we can rewrite our functions more concisely:

```ocaml env=ch6
let comma_sep_ints =
  String.concat ", " -| list_map string_of_int

let by_size =
  List.sort compare -| list_map (fun s -> String.length s, s)
```

```ocaml env=ch6
# by_size ["camel"; "ox"; "bee"];;
- : (int * string) list = [(2, "ox"); (3, "bee"); (5, "camel")]
```

#### The `fold` Function

Now let us consider a different kind of pattern. How do we sum all the elements of a list?

```ocaml env=ch6
let rec balance = function
  | [] -> 0
  | hd::tl -> hd + balance tl
```

And how do we multiply all the elements together (perhaps to compute a cumulative ratio)?

```ocaml env=ch6
let rec total_ratio = function
  | [] -> 1.
  | hd::tl -> hd *. total_ratio tl
```

Again, the recursive structure is the same. In both cases, we combine each element with the result of processing the rest of the list. The differences are: (1) what we return for the empty list (the "base case"), and (2) how we combine the head with the recursive result. This pattern is called **folding**:

```ocaml env=ch6
let rec list_fold f base = function
  | [] -> base
  | hd::tl -> f hd (list_fold f base tl)
```

With it, `balance` is `list_fold (+) 0` and `total_ratio` is `list_fold ( *. ) 1.`:

```ocaml env=ch6
let () =
  assert (list_fold (+) 0 [1; 2; 3] = balance [1; 2; 3]);
  assert (list_fold ( *. ) 1. [2.; 0.5; 4.]
          = total_ratio [2.; 0.5; 4.])
```

The standard library's version takes its arguments in a different order: `list_fold f base l` equals `List.fold_right f l base`.

The two functions differ in what they keep:

- **`map`** alters the *contents* of a data structure without changing its shape. The output list has the same length as the input; we merely transform each element.
- **`fold`** *collapses* a data structure down to a single value, using the structure itself as scaffolding for the computation.

Consider what happens to the list `[a; b; c; d]`:

- `map f` transforms: `[a; b; c; d]` becomes `[f a; f b; f c; f d]` -- same structure, different contents
- `fold f accu` collapses: `[a; b; c; d]` becomes `f a (f b (f c (f d accu)))` -- structure disappears, single value remains

![The list `[a; b; c; d]` as a spine of `::` cells. `map f` keeps the spine and changes the elements; `fold f accu` puts `f` in place of every `::` and `accu` in place of `[]`.](ch6-map-fold-spine.svg){.technical-figure}

### 6.2 Making Fold Tail-Recursive

Our `list_fold` function above is not tail recursive: each call waits for the fold of the rest of the list before it applies `f`, so, as Chapter 3 explained in its section on tail calls, it needs stack space proportional to the length of the list. Can we make folding tail recursive?

Chapter 3's remedy was an *accumulator*: do the work *before* the recursive call and pass the intermediate result along in an extra argument. Let us look at two functions written that way and find what they have in common. The first is list reversal, with the accumulator as an explicit argument:

```ocaml env=ch6
let rec list_rev acc = function
  | [] -> acc
  | hd::tl -> list_rev (hd::acc) tl
```

The second computes an average, tracking both the running sum and the count:

```ocaml env=ch6
let rec average (sum, tot) = function
  | [] when tot = 0. -> 0.
  | [] -> sum /. tot
  | hd::tl -> average (hd +. sum, 1. +. tot) tl
```

Both functions process elements from left to right, threading an accumulator through the computation. This is the pattern of `fold_left`:

```ocaml env=ch6
let rec fold_left f accu = function
  | [] -> accu
  | a::l -> fold_left f (f accu a) l
```

With `fold_left`, we express the earlier functions by hiding the accumulator inside the initial value:

```ocaml env=ch6
let list_rev l =
  fold_left (fun t h -> h::t) [] l

let average xs =
  let sum, tot =
    fold_left (fun (sum, tot) e -> sum +. e, 1. +. tot)
      (0., 0.) xs in
  if tot = 0. then 0. else sum /. tot

let () = assert (average [2.; 4.; 9.] = 5.)
```

The `average` example is slightly trickier than `list_rev` because the accumulator tracks two values (sum and count) rather than one, and one more step is needed after the fold finishes.

**Why the names `fold_right` and `fold_left`?** The names reflect the associativity of the combining operation:

- `fold_right f` makes `f` **right associative**, like the list constructor `::`:
  `List.fold_right f [a1; ...; an] b` is `f a1 (f a2 (... (f an b) ...))`

- `fold_left f` makes `f` **left associative**, like function application:
  `List.fold_left f a [b1; ...; bn]` is `f (... (f (f a b1) b2) ...) bn`

This "backward" structure of `fold_left` can be visualized by comparing the shape of the input list with the shape of the computation tree. The input list has a right-leaning spine (because `::` associates to the right), while `fold_left` produces a computation tree with a left-leaning spine:

::: {.figure}
```text
    Input list              Result computation

        ::                         f
       /  \                       / \
      a    ::                    f   d
          /  \                  / \
         b    ::               f   c
             /  \             / \
            c    ::          f   b
                /  \        / \
               d    []  accu   a
```
**Figure: List spine vs. fold_left computation tree**
:::

This reversal of structure is why `fold_left` reverses a list when the combining operation is `cons`.

The two folds therefore compute different things in general. They agree when the operation is associative and the starting value is its unit, as with `(+)` and `0`. For other operations, replacing `fold_right` by `fold_left` to gain tail recursion changes the grouping, and often the order in which elements are combined, so the result may change too (Exercise 1).

#### Useful Derived Functions

Many common list operations can be expressed using folds. List filtering selects elements satisfying a predicate; `fold_right` preserves their order:

```ocaml env=ch6
let list_filter p l =
  List.fold_right (fun h t -> if p h then h::t else t) l []
```

When we need a tail-recursive map and can tolerate reversed output, `fold_left` gives us `rev_map`:

```ocaml env=ch6
let list_rev_map f l =
  List.fold_left (fun t h -> f h :: t) [] l
```

```ocaml env=ch6
# list_filter (fun x -> x mod 2 = 0) [1; 2; 3; 4];;
- : int list = [2; 4]
# list_rev_map string_of_int [1; 2; 3];;
- : string list = ["3"; "2"; "1"]
```

### 6.3 Map and Fold for Trees and Other Structures

The `map` and `fold` patterns are not limited to lists. They apply to any recursive data structure: `map` preserves structure while transforming contents, and `fold` collapses structure into a single value.

#### Binary Trees

The binary trees of Chapters 2 and 3 held integers. To map over the elements we let their type vary:

```ocaml env=ch6
type 'a btree = Tip | Node of 'a * 'a btree * 'a btree

let rec bt_map f = function
  | Tip -> Tip
  | Node (e, l, r) -> Node (f e, bt_map f l, bt_map f r)

let test = Node
  (3, Node (5, Tip, Tip), Node (7, Tip, Tip))

let () =
  assert (bt_map ((+) 1) test
          = Node (4, Node (6, Tip, Tip), Node (8, Tip, Tip)))
```

**A note on terminology:** The `map` and `fold` functions we define here preserve and respect the structure of data. They are different from the `map` and `fold` operations you might find in abstract data type container libraries, which often behave more like `List.rev_map` and `List.fold_left` over container elements in arbitrary order. Here we are generalizing `List.map` and `List.fold_right` to other structures.

For binary trees, the most general form of `fold` processes each element together with the partial results already computed for its subtrees:

```ocaml env=ch6
let rec bt_fold f base = function
  | Tip -> base
  | Node (e, l, r) ->
    f e (bt_fold f base l) (bt_fold f base r)
```

Here are two examples showing how `bt_fold` can compute different properties of a tree:

```ocaml env=ch6
let sum_els = bt_fold (fun i l r -> i + l + r) 0
let depth t = bt_fold (fun _ l r -> 1 + max l r) 0 t

let () =
  assert (sum_els test = 15);
  assert (depth test = 2)
```

The first computes the sum of all elements (the combining function adds the current element to the sums of both subtrees). The second computes the depth -- we ignore the element value and take the maximum depth of the subtrees, adding 1 for the current level.

#### The Same Expression Language as Chapter 3

Data types in real programs often have more than two cases. To see `map` and `fold` at work on such a type, let us recall the expression language of Chapter 3, which lives in the module `Expressions.Expr`:

<!-- $MDX file=../projects/expressions/expr.ml,part=syntax -->
```ocaml
type op = Add | Sub | Mul | Div

type t =
  | Number of float
  | Variable of string
  | Binary of op * t * t
  | Let of string * t * t

exception Unbound of string

let apply op x y =
  match op with
  | Add -> x +. y | Sub -> x -. y
  | Mul -> x *. y | Div -> x /. y

let lookup env x =
  match List.assoc_opt x env with
  | Some v -> v
  | None -> raise (Unbound x)
```

`Let (x, value, body)` stands for `let x = value in body`. We will use one small expression, `let x = 3 in x + 4`, as the running example.

```ocaml env=expression_folds
open Expressions.Expr

let example =
  Let ("x", Number 3., Binary (Add, Variable "x", Number 4.))
```

A function over this type written by direct recursion needs a case per constructor. The four arithmetic operators share the constructor `Binary`, so one case covers them all, and an *or-pattern* (Chapter 2) lets us handle `Let` in the same case whenever, as here, we only care about its two subexpressions:

```ocaml env=expression_folds
let rec vars = function
  | Number _ -> []
  | Variable x -> [x]
  | Binary (_, a, b) | Let (_, a, b) -> vars a @ vars b

let () = assert (vars example = ["x"])
```

`vars` lists the variable occurrences from left to right. The name bound by a `Let` is a label on the node, not an occurrence, so it is not listed.

Every function written this way repeats the same recursion; only what happens at each constructor differs. To capture the recursion once, as `list_fold` did for lists, the generic fold must be told what to do in each case. `list_fold` took two arguments, one for `[]` and one for `::`. With four constructors it is more convenient to pack the behaviors into a record with one field per constructor:

<!-- $MDX file=../projects/expressions/expr.ml,part=fold -->
```ocaml
type 'a algebra = {
  number : float -> 'a;
  variable : string -> 'a;
  binary : op -> 'a -> 'a -> 'a;
  binding : string -> 'a -> 'a -> 'a;
}

let rec fold alg = function
  | Number n -> alg.number n
  | Variable x -> alg.variable x
  | Binary (op, a, b) ->
    let a' = fold alg a in
    let b' = fold alg b in
    alg.binary op a' b'
  | Let (x, value, body) ->
    let value' = fold alg value in
    let body' = fold alg body in
    alg.binding x value' body'

let rebuild = {
  number = (fun n -> Number n);
  variable = (fun x -> Variable x);
  binary = (fun op a b -> Binary (op, a, b));
  binding = (fun x value body -> Let (x, value, body));
}

let size = fold {
  number = (fun _ -> 1); variable = (fun _ -> 1);
  binary = (fun _ a b -> 1 + a + b);
  binding = (fun _ value body -> 1 + value + body);
}

let eval_fold = fold {
  number = (fun n _env -> n);
  variable = (fun x env -> lookup env x);
  binary = (fun op a b env ->
    let x = a env in let y = b env in apply op x y);
  binding = (fun x value body env ->
    let v = value env in body ((x, v) :: env));
}
```

Such a record of behaviors is called an **algebra**, and the type `'a` of the results is its **carrier**. The carrier is a type parameter because a fold may produce values of any type, not necessarily expressions. Each field receives the results already computed for the subexpressions where the constructor had the subexpressions themselves. The two recursive positions of `Let` are its value and its body; the bound name is passed along unchanged.

Just as `list_fold f base` replaces every `::` by `f` and `[]` by `base`, `fold alg` replaces every constructor by the corresponding field of `alg`.

![The syntax tree of `let x = 3 in x + 4`, and the same tree after `fold`: each constructor has become the field of the algebra with the same role. With the algebra of `size`, the results 1, 1, 1, 3 and 5 flow from the leaves to the root.](ch6-expression-fold.svg){.technical-figure}

The block already contains three algebras. Start with the two simple ones: `size` counts the nodes, and `rebuild` puts every constructor back where it was.

```ocaml env=expression_folds
let () =
  assert (size (Number 3.) = 1 && size (Variable "x") = 1);
  assert (size (Binary (Add, Variable "x", Number 4.)) = 3);
  assert (size example = 5);
  assert (fold rebuild example = example)
```

The second assertion is an instance of a law: `fold rebuild e = e` for every expression `e`. The proof is by induction on `e`, with one case per constructor (Exercise 5). Chapter 13 will identify the equations that make this fold unique.

#### Defaults and Overrides

Writing four fields for every use would be tedious. Often most constructors behave alike, so we build an algebra from a default and override the fields we care about with OCaml's `{record with field = value}` syntax. One useful default treats both kinds of leaves alike and both kinds of two-child nodes alike:

```ocaml env=expression_folds
let make_fold op base = {
  number = (fun _ -> base);
  variable = (fun _ -> base);
  binary = (fun _ -> op);
  binding = (fun _ -> op);
}

let vars' = fold {(make_fold (@) []) with variable = fun x -> [x]}
let size' = fold (make_fold (fun a b -> 1 + a + b) 1)

let () =
  assert (vars' example = vars example);
  assert (size' example = size example)
```

The other useful default is `rebuild`. For lists and trees, `map` changed the elements and kept the shape. The type `t` has no type parameter and so no "elements" in that sense; what plays the role of `map` for expressions is a fold whose carrier is `t` itself. We override the constructors to be rewritten, and `rebuild` reconstructs every other node as it was. This function renames every variable, at its binding site and at its uses:

```ocaml env=expression_folds
let prime_vars = fold {rebuild with
  variable = (fun x -> Variable (x ^ "'"));
  binding = (fun x value body -> Let (x ^ "'", value, body))}

let () =
  assert (prime_vars example
          = Let ("x'", Number 3.,
                 Binary (Add, Variable "x'", Number 4.)));
  assert (eval [] (prime_vars example) = eval [] example)
```

Unlike a list `map`, such a fold is free to change the shape: a handler may return any expression in place of a node. The shared module's `simplify` uses that freedom to compute operations whose operands are both literal numbers:

<!-- $MDX file=../projects/expressions/expr.ml,part=simplify -->
```ocaml
let simplify = fold {
  rebuild with binary = (fun op a b ->
    match a, b with
    | Number x, Number y -> Number (apply op x y)
    | _ -> Binary (op, a, b));
}
```

```ocaml env=expression_folds
let () =
  let product = Binary (Mul, Number 2., Number 3.) in
  let e = Binary (Add, product, Variable "x") in
  assert (simplify e = Binary (Add, Number 6., Variable "x"));
  assert (eval ["x", 1.] (simplify e) = eval ["x", 1.] e)
```

One traversal suffices. The fold works bottom-up, so when the `binary` handler runs, `a` and `b` are already simplified, and a product that has just become a number can take part in the sum above it. Because `simplify` performs the same floating-point operation as `eval`, it preserves the value of every expression. It does not use shortcuts such as $0 \cdot x = 0$; Exercise 8 asks which of them are safe.

#### When a Handler Needs Context

Let us try to substitute expressions for variables in the same style:

```ocaml env=expression_folds
let replace_vars s = fold {rebuild with
  variable = fun x ->
    match List.assoc_opt x s with
    | Some e -> e
    | None -> Variable x}
```

On an expression without `Let` this does what we want. Before reading on, predict the result of `replace_vars ["x", Number 5.] example`, where `example` is `let x = 3 in x + 4`.

```ocaml env=expression_folds
let () =
  let result =
    Let ("x", Number 3., Binary (Add, Number 5., Number 4.)) in
  assert (replace_vars ["x", Number 5.] example = result)
```

The `x` in the body refers to the `x` bound by the `Let` and should have been left alone. But the `variable` handler sees one node at a time. It cannot tell whether the occurrence lies below a binder of the same name, because a fold passes information upward only, from subexpressions to the node above them.

Evaluation meets the same obstacle. To evaluate the body of a `Let` we need the value of the bound variable, yet by the time the `binding` handler runs, the fold has already processed the body. The way out is to change the carrier. In `eval_fold` the result of folding a subexpression is not a number but a function from environments (lists of name-value pairs) to numbers: a computation waiting for an environment. No arithmetic happens while the fold climbs the tree. When the finished function is finally applied to an environment, the `binding` handler passes the extended environment *down* to the body's function:

```ocaml env=expression_folds
let () =
  assert (eval_fold example [] = 7.);
  assert (eval_fold example [] = eval [] example)
```

The explicit `let`s in the `binary` and `binding` handlers fix the order in which the operand functions are called, matching the left-to-right evaluation order of Chapter 3's `eval`.

The same change of carrier repairs substitution when the replacement expressions contain no variables (Exercise 9). In general a replacement may mention variables that a binder would capture; the shared module's `subst` handles that case by direct recursion, and Chapter 7 studies it. Chapter 7 also returns to this fold, with an algebra record passed to it, when it asks how a new constructor can be added without editing the functions already written.

### 6.4 Worked Example: Automatic Differentiation

Chapter 3 computed derivatives in two ways. The numerical `derivative` of its section on function composition evaluates a function at two nearby points and divides the difference of the results by the distance. That costs two evaluations, and it is inexact for two reasons: a finite difference only approximates a limit, and it subtracts two nearly equal floating-point numbers. The symbolic `deriv` of its worked example on symbolic differentiation applies the rules of calculus to an expression tree and returns the tree of the derivative. It approximates nothing, but its result has to be built and then evaluated, and that result was already unwieldy for a small polynomial.

How large does it get? Let us measure it on a product of $n$ factors. Chapter 3 took its definitions from the compiled library `expressions` (`projects/expressions`), opening each module where its code first appeared: the module `Notation` has the infix constructors `!:`, `+:`, `-:`, `*:`, `/:` and the printer `to_string`, and `Symbolic` has `expand` and `deriv`. The code of this section is compiled too, as the library `projects/autodiff` with the single module `Autodiff`. We open all of them:

```ocaml env=autodiff
open Expressions.Expr
open Expressions.Notation
open Expressions.Symbolic
open Autodiff

let x = Variable "x" and y = Variable "y"
```

<!-- $MDX file=../projects/autodiff/autodiff.ml,part=chain -->
```ocaml
(* x * x * ... * x with n factors, nested to the left *)
let rec chain n =
  if n <= 1 then Variable "x"
  else Binary (Mul, chain (n - 1), Variable "x")
```

```ocaml env=autodiff
# to_string (chain 3);;
- : string = "x * x * x"
# to_string (deriv (chain 3) "x");;
- : string = "x * x * 1 + (x * 1 + 1 * x) * x"
```

The product rule $(f \cdot g)' = f \cdot g' + f' \cdot g$ mentions $f$ twice: once as it is, and once differentiated. So the derivative of `chain n` contains a copy of `chain (n - 1)` next to the derivative of `chain (n - 1)`, which in turn contains a copy of `chain (n - 2)`, and so on down. The copies add up:

```ocaml env=autodiff
# List.map (fun n -> size (deriv (chain n) "x")) [2; 4; 8; 16];;
- : int list = [7; 25; 85; 301]
```

Doubling the number of factors more than triples the derivative: for $n$ factors it has $n^2 + 3n - 3$ nodes. Evaluating such a tree repeats work as well, because each copy of `x * x` is multiplied out again.

Now recall how Chapter 3 used `deriv`. Each time, the tree went straight into `eval`: what we wanted was the derivative *at a point*. If only that number is wanted, is the tree needed at all? In this section we compute the number directly, by the same rules, in one pass over the expression. The technique is called **automatic differentiation**, and the pass is a fold.

#### Dual Numbers

Look at the product rule again, at one point. To know the number $(f \cdot g)'$ there we need four numbers: the values of $f$ and $g$ at the point, and the values of $f'$ and $g'$ at the point. Nothing else about $f$ and $g$ matters. The other rules are alike in this respect. So for each subexpression we keep a pair of numbers: its value at the point, and its derivative at the point. Such a pair is called a **dual number**. Its second component is called the **tangent**, after the tangent line whose slope it is.

<!-- $MDX file=../projects/autodiff/autodiff.ml,part=dual -->
```ocaml
type dual = {value : float; tangent : float}

let constant n = {value = n; tangent = 0.}

let apply_dual op a b =
  let tangent =
    match op with
    | Add -> a.tangent +. b.tangent
    | Sub -> a.tangent -. b.tangent
    | Mul -> a.value *. b.tangent +. a.tangent *. b.value
    | Div ->
      (a.tangent *. b.value -. a.value *. b.tangent)
      /. (b.value *. b.value) in
  {value = apply op a.value b.value; tangent}
```

`apply_dual` is arithmetic on dual numbers. Read it against `deriv`, case by case. The value of the result is computed by `apply`, exactly as in `eval`. The tangent of a sum is the sum of the tangents, and likewise for a difference. The tangent of a product is $f \cdot g' + f' \cdot g$, and the tangent of a quotient is $(f' \cdot g - f \cdot g') / g^2$. These are the rules of `deriv`, written in the same order. Where `deriv` built a node such as `f *: deriv g dv`, `apply_dual` multiplies two floats. A literal number is a constant, so `constant` gives it the tangent 0.

We can compute with dual numbers before there is any fold. Take the point $x = 1$, $y = 2$ and differentiate with respect to $x$. The variable $x$ has the value 1 and the derivative 1, because $dx/dx = 1$. The variable $y$ has the value 2 and the derivative 0: it does not change when $x$ does. Predict the dual number of $x \cdot x \cdot y$ before reading the last assertion.

```ocaml env=autodiff
let () =
  let dual_x = {value = 1.; tangent = 1.} in
  let dual_y = {value = 2.; tangent = 0.} in
  let square = apply_dual Mul dual_x dual_x in
  assert (square = {value = 1.; tangent = 2.});
  assert (apply_dual Mul square dual_y
          = {value = 2.; tangent = 4.})
```

The derivative of $x^2 y$ with respect to $x$ is $2xy$, which is 4 at this point.

#### The Fold

A fold replaces each constructor by a function, and the carrier decides what is computed. Let the results be dual numbers. Two of the four fields are then ready: `number` is `constant`, and `binary` is `apply_dual`.

The `variable` field has to produce the dual number of a variable. The value comes from the point. The tangent depends on the variable we differentiate with respect to: it is 1 for that variable and 0 for every other one, as in the example above. Choosing these tangents is called **seeding**. `seed` turns a point into an environment of dual numbers, in which a variable can then be looked up:

<!-- $MDX file=../projects/autodiff/autodiff.ml,part=seed -->
```ocaml
let seed point dv =
  List.map (fun (x, n) ->
    x, {value = n; tangent = if x = dv then 1. else 0.}) point
```

That leaves `Let`, and with it the obstacle of Section 6.3 returns. The `binding` field should hand the dual number of the bound expression to the body. With the carrier `dual` it cannot: by the time `binding` runs, the fold has already turned the body into a dual number, without knowing the variable. The way out is the one `eval_fold` took. The carrier becomes a function from environments to dual numbers:

<!-- $MDX file=../projects/autodiff/autodiff.ml,part=forward -->
```ocaml
let forward = {
  number = (fun n _env -> constant n);
  variable = (fun x env -> lookup env x);
  binary = (fun op a b env ->
    let x = a env in let y = b env in apply_dual op x y);
  binding = (fun x value body env ->
    let v = value env in body ((x, v) :: env));
}

let eval_dual env e = fold forward e env

let diff point e dv = (eval_dual (seed point dv) e).tangent
```

Put the algebra `forward` next to the algebra of `eval_fold` in Section 6.3. The two differ in two places: `n` became `constant n`, and `apply` became `apply_dual`. The lookup of variables, the order of evaluation and the treatment of `Let` are the same, word for word. This way of differentiating is called **forward mode**, because the tangents travel in the same direction as the values, from the leaves to the root. It is evaluation with dual numbers in place of numbers.

`eval_dual env e` evaluates `e` to a dual number, and `diff point e dv` seeds the point, evaluates, and reads off the tangent. We try both on Chapter 3's polynomial $3x + 2y + x^2 y$, at the point used there:

```ocaml env=autodiff
let example = !:3. *: x +: !:2. *: y +: x *: x *: y
let point = ["x", 1.; "y", 2.]

let () =
  assert (seed point "x"
          = ["x", {value = 1.; tangent = 1.};
             "y", {value = 2.; tangent = 0.}]);
  assert (eval_dual (seed point "x") example
          = {value = 9.; tangent = 7.});
  assert (diff point example "x" = 7.);
  assert (diff point example "y" = 3.)
```

Chapter 3 obtained the same three numbers as `eval env example`, `eval env (deriv example "x")` and `eval env (deriv example "y")`. This time no tree was built.

![The fold of `example` with dual numbers at $x = 1$, $y = 2$, seeded for the derivative with respect to $x$. Each edge carries the pair (value, tangent) of the subexpression below it. The leaves hold the seeds; the root holds the value 9 and the derivative 7.](ch6-dual-number-fold.svg){.technical-figure}

A dual number travels up every edge of the tree, and each of them can be checked by folding the subexpression below the edge:

```ocaml env=autodiff
let () =
  let pair e =
    let r = eval_dual (seed point "x") e in
    r.value, r.tangent in
  assert (pair !:3. = (3., 0.) && pair !:2. = (2., 0.));
  assert (pair x = (1., 1.) && pair y = (2., 0.));
  assert (pair (!:3. *: x) = (3., 3.));
  assert (pair (!:2. *: y) = (4., 0.));
  assert (pair (!:3. *: x +: !:2. *: y) = (7., 3.));
  assert (pair (x *: x) = (1., 2.));
  assert (pair (x *: x *: y) = (2., 4.));
  assert (pair example = (9., 7.))
```

The derivative with respect to $y$ took a second pass, with the other seed. We return to this limit at the end of the section.

#### `Let` Without Inlining

`deriv` had no rule for `Let`. It called `expand`, which substitutes the bound expression for every use of the variable, and differentiated what came out. With $s = x \cdot x$, the expression $s \cdot s$ became `x * x * (x * x)`: the computation of $s$ was written out twice and then differentiated twice.

In `forward`, the `binding` field evaluates the bound expression once, to a dual number, and puts that into the environment. Each use of the variable in the body looks it up and receives the value and the tangent together. Follow this on Chapter 3's example, at $x = 2$:

```ocaml env=autodiff
let s = Variable "s"
let fourth = Let ("s", x *: x, s *: s)

let () =
  let env = seed ["x", 2.] "x" in
  let bound = eval_dual env (x *: x) in
  assert (bound = {value = 4.; tangent = 4.});
  assert (eval_dual (("s", bound) :: env) (s *: s)
          = {value = 16.; tangent = 32.});
  assert (eval_dual env fourth = {value = 16.; tangent = 32.})
```

The tangent 32 is $4x^3$ at $x = 2$. It was computed as $s \cdot s' + s' \cdot s$ with $s = 4$ and $s' = 4$. A calculus text would invoke the chain rule here: if $g$ depends on $s$ and $s$ depends on $x$, then $\frac{dg}{dx} = \frac{dg}{ds} \cdot \frac{ds}{dx}$. We added no rule for it. Every rule of `apply_dual` multiplies by the tangents of its operands, and the environment delivers the tangent of `s` to each place where `s` is used.

The symbolic route is longer. The expanded tree has 7 nodes, and its derivative has 23:

```ocaml env=autodiff
let () =
  assert (to_string (expand fourth) = "x * x * (x * x)");
  assert (size (expand fourth) = 7);
  assert (to_string (deriv fourth "x")
          = "x * x * (x * 1 + 1 * x) "
            ^ "+ (x * 1 + 1 * x) * (x * x)");
  assert (size (deriv fourth "x") = 23)
```

![`let s = x * x in s * s` at $x = 2$, differentiated in two ways. The fold evaluates the bound expression once and both uses of `s` read its dual number from the environment. `expand` copies the bound expression into both uses, and `deriv` then turns the tree of 7 nodes into one of 23.](ch6-let-dual-sharing.svg){.technical-figure}

The environment also takes care of scope. In `let x = y * y in x * 3`, the inner `x` is not the variable we differentiate with respect to. `expand` relied on capture-avoiding substitution to keep such names apart. The fold only looks names up: the inner `x` finds the dual number of `y * y`, whose tangent with respect to the outer `x` is 0.

```ocaml env=autodiff
let () =
  let shadowed = Let ("x", y *: y, x *: !:3.) in
  assert (diff ["x", 7.; "y", 2.] shadowed "x" = 0.);
  assert (diff ["x", 7.; "y", 2.] shadowed "y" = 12.)
```

How much does sharing save? As much as we like. Here is a program that squares a number $k$ times and so computes $x^{2^k}$:

<!-- $MDX file=../projects/autodiff/autodiff.ml,part=squarings -->
```ocaml
(* let s = x in let s = s * s in ... in s, with k squarings:
   x to the power 2^k as a straight-line program *)
let squarings k =
  let s = Variable "s" in
  let rec square k =
    if k = 0 then s
    else Let ("s", Binary (Mul, s, s), square (k - 1)) in
  Let ("s", Variable "x", square k)
```

```ocaml env=autodiff
# to_string (squarings 2);;
- : string = "let s = x in let s = s * s in let s = s * s in s"
```

Each `let` uses the previous `s` twice, so `expand` doubles the tree at every step, and the expanded `squarings k` has $2^{k+1} - 1$ nodes. The fold performs one multiplication of dual numbers per squaring. For $k = 200$ no computer could store the expanded tree; the fold answers at once. At $x = 1$ the derivative of $x^{2^k}$ is $2^k$:

```ocaml env=autodiff
let () =
  assert (size (expand (squarings 10)) = 2047);
  assert (eval_dual (seed ["x", 1.] "x") (squarings 200)
          = {value = 1.; tangent = 2. ** 200.})
```

#### Three Ways to Differentiate, Side by Side

We now have three ways to compute the derivative of an expression at a point. `three_ways` runs them all; `derivative` is Chapter 3's one-line finite difference, restated here because it is not part of a compiled module.

```ocaml env=autodiff
let derivative dx f x = (f (x +. dx) -. f x) /. dx

let three_ways e point dv =
  let f v = eval ((dv, v) :: point) e in
  derivative 1e-6 f (lookup point dv),
  eval point (deriv e dv),
  diff point e dv

let close a b =
  abs_float (a -. b) <= 1e-9 *. (1. +. abs_float b)
```

`close` allows for rounding: a relative error of $10^{-9}$, or the same absolute error near zero. For the polynomial `example` every number that the two rule-based methods meet is a small integer, so both are exact. For a quotient they agree up to rounding. The finite difference is wrong from about the sixth decimal place on, both times:

```ocaml env=autodiff
let () =
  let numerical, symbolic, automatic =
    three_ways example point "x" in
  assert (symbolic = 7. && automatic = 7.);
  assert (not (close numerical 7.));
  assert (abs_float (numerical -. 7.) < 1e-5);
  let ratio = x /: (!:1. +: x *: x) in
  let numerical, symbolic, automatic =
    three_ways ratio ["x", 0.5] "x" in
  assert (close symbolic 0.48 && close automatic symbolic);
  assert (not (close numerical symbolic));
  assert (abs_float (numerical -. symbolic) < 1e-5)
```

The error of the finite difference is the one Chapter 3 explained. With the step $10^{-6}$ the approximation error is of about that size, and a smaller step would trade it for rounding error. The symbolic and the automatic derivative apply the same rules to the same numbers, so they can differ only in how individual operations are rounded. (A native-code compiler may, for instance, merge a multiplication and an addition of `apply_dual` into one machine instruction that rounds once.) The project's test `projects/autodiff/laws.ml` compares the two on two thousand generated expressions with bindings and quotients, at random points and with denominators that are at least 1, within the tolerance of `close`.

To compare costs without a clock, we count floating-point operations. `eval` performs one for each `Binary` node. `apply_dual` performs two for a sum or a difference (one for the value, one for the tangent), four for a product and six for a quotient, as counting the operators in its definition shows. Both counts are folds with the carrier `int`:

<!-- $MDX file=../projects/autodiff/autodiff.ml,part=cost -->
```ocaml
let operations = fold {
  number = (fun _ -> 0); variable = (fun _ -> 0);
  binary = (fun _ a b -> 1 + a + b);
  binding = (fun _ value body -> value + body);
}

let dual_cost = function Add | Sub -> 2 | Mul -> 4 | Div -> 6

let dual_operations = fold {
  number = (fun _ -> 0); variable = (fun _ -> 0);
  binary = (fun op a b -> dual_cost op + a + b);
  binding = (fun _ value body -> value + body);
}
```

On `fourth`, evaluating the symbolic derivative takes 11 operations, and the fold takes 8 for its two products of dual numbers:

```ocaml env=autodiff
let () =
  assert (operations (deriv fourth "x") = 11);
  assert (dual_operations fourth = 8)
```

For the product of $n$ factors the counts are these:

| Factors $n$ | 2 | 4 | 8 | 16 | 32 |
|:--|--:|--:|--:|--:|--:|
| Nodes of `deriv (chain n) "x"` | 7 | 25 | 85 | 301 | 1117 |
| Operations to evaluate it | 3 | 12 | 42 | 150 | 558 |
| Operations of `eval_dual` on `chain n` | 4 | 12 | 28 | 60 | 124 |

```ocaml env=autodiff
let () =
  let row n =
    let d = deriv (chain n) "x" in
    size d, operations d, dual_operations (chain n) in
  assert (List.map row [2; 4; 8; 16; 32]
          = [7, 3, 4; 25, 12, 12; 85, 42, 28;
             301, 150, 60; 1117, 558, 124])
```

The comparison favors the symbolic method in two ways: the fold's count includes the $n - 1$ multiplications that compute the value of the expression, and the symbolic count leaves out building the tree. Even so, the two are level at four factors and the symbolic method falls behind after that. Its count grows with the square of $n$. The fold needs $4(n - 1)$ operations: a fixed amount of work for each node of the expression. A simplifier that removed the factors 1 and the terms with a factor 0 would shrink the symbolic derivative, but it would not remove the repeated subproducts, which are what makes the growth quadratic.

With bindings the gap is exponential. For `squarings k` the symbolic derivative has $(2k + 2) \cdot 2^k - 1$ nodes, and the fold needs $4k$ operations:

```ocaml env=autodiff
let () =
  let row k =
    let e = squarings k in
    size (deriv e "x"), dual_operations e in
  assert (List.map row [2; 4; 8; 12]
          = [23, 8; 159, 16; 4607, 32; 106495, 48])
```

#### What Forward Mode Does Not Do

**One pass serves one variable.** The seed selects the variable, so the two partial derivatives of `example` took two passes. A function of a thousand variables takes a thousand passes, or one pass that carries a thousand tangents (Exercise 12); the work is about the same. When a function has many inputs and one result, one wants **reverse mode** instead. It first evaluates the expression and then goes back from the result toward the inputs, computing for each intermediate value the derivative *of the result with respect to that value*. One backward pass yields all the partial derivatives. But now information flows down the tree after it has flowed up, and a value that is used in several places must collect a contribution from each use before it passes anything on. That takes a record of the computation, a list of the operations performed and of what each was applied to, which a fold with dual numbers as its carrier does not keep. Exercise 14 builds it.

**Exact means that the rules are followed.** Each rule is carried out in floating-point arithmetic, so the float caveats of Chapter 3 apply unchanged. A variable without a value raises `Unbound`, as in `eval`. A division by zero is not an error; it produces infinities or NaN in both components. And `diff` differentiates the expression as written, not the function that a person would simplify it to: $x / x$ is 1 wherever it is defined, with derivative 0, and at $x = 0$ both its value and its tangent are NaN.

```ocaml env=autodiff
let () =
  let at_zero e = eval_dual (seed ["x", 0.] "x") e in
  assert (at_zero (!:1. /: x)
          = {value = infinity; tangent = neg_infinity});
  assert (Float.is_nan (at_zero (x /: x)).value);
  assert (Float.is_nan (at_zero (x /: x)).tangent);
  assert (try ignore (diff [] x "x"); false
          with Unbound _ -> true)
```

The same pairing of a value with its change returns for relations in Chapter 11, where an incremental evaluator of rules carries a set of facts together with the facts that are new.

### 6.5 Point-Free Programming

In 1977/78, John Backus -- the designer of FORTRAN and of the BNF notation -- introduced **FP**, the first *function-level programming* language. Rather than manipulating variables and values, FP programs were built entirely by combining functions. Over the next decade, FP evolved into the **FL** language, whose designers put the idea this way:

> "Clarity is achieved when programs are written at the function level -- that is, by putting together existing programs to form new ones, rather than by manipulating objects and then abstracting from those objects to produce programs."
> -- *The FL Project: The Design of a Functional Language*

This style is sometimes called **point-free** or **tacit** programming, because we never mention the "points" (values) that functions operate on -- we only talk about the functions themselves and how they combine. We have already written this way: `comma_sep_ints` was defined as a composition, without naming its argument.

To write in this style, we need a toolkit of **combinators** -- higher-order functions that combine other functions. Here are some common ones, similar to what you will find in the *OCaml Batteries* library; the two composition operators are those of Chapter 3:

```ocaml env=ch6
let const x _ = x
let ( |- ) f g x = g (f x)          (* forward composition *)
let ( -| ) f g x = f (g x)          (* backward composition *)
let flip f x y = f y x
let ( *** ) f g = fun (x,y) -> (f x, g y)
let ( &&& ) f g = fun x -> (f x, g x)
let first f x = fst (f x)
let second f x = snd (f x)
let curry f x y = f (x,y)
let uncurry f (x,y) = f x y
```

One way to understand point-free programming is to picture the flow of computation as a circuit. Values flow along the wires and are transformed by a function at each node. A cross-section of the circuit, cutting several wires at once, corresponds to a tuple of intermediate values.

Consider this simple function that converts a character and an integer to a string:

```ocaml env=ch6
let print2 c i =
  let a = Char.escaped c in
  let b = string_of_int i in
  a ^ b
```

As a circuit: the pair `(c, i)` enters, `c` flows through `Char.escaped`, `i` flows through `string_of_int`, and the two results meet at `(^)`.

![`print2` as a circuit. The two boxes side by side are `Char.escaped *** string_of_int`; a cut across the wires is a tuple of intermediate values, here `('a', 42)` before the boxes and `("a", "42")` after them.](ch6-print2-circuit.svg){.technical-figure}

In point-free style, we write the circuit down directly:

```ocaml env=ch6
let print2 = curry
  ((Char.escaped *** string_of_int) |- uncurry (^))

let () =
  assert ((Char.escaped *** string_of_int) ('a', 42)
          = ("a", "42"));
  assert (print2 'a' 42 = "a42")
```

Here `f *** g` acts on a pair, applying `f` to the first component and `g` to the second; `|-` is forward composition; `uncurry` converts a curried function into one that takes a pair, and `curry` converts back.

**Why the names `curry` and `uncurry`?** Chapter 2 called a function that takes its arguments one at a time *curried*, after the logician Haskell Curry. Converting a C/Pascal-style function, which takes all its arguments as one tuple, into that form is *currying*. Since OCaml functions are normally curried, we often need `uncurry` to interface with tuple-based operations, and `curry` to convert back.

Another approach to point-free style avoids tuples entirely, using function composition, `flip`, and the **S** combinator:

```ocaml env=ch6
let s x y z = x z (y z)
```

The S combinator passes one argument to two different functions and combines their results. With it we can bring a particular argument of a function to the "front" and pass it to another function.

Here is an extended example: a function that filters a mapped list, transformed step by step into point-free style. Each line defines the same function as the one before it.

```ocaml env=ch6
let func2 f g l = List.filter f (List.map g l)
(* Step 1: Recognize that filter-after-map is composition *)
let func2 f g = (-|) (List.filter f) (List.map g)
(* Step 2: Eliminate g by composing with List.map *)
let func2 f = (-|) (List.filter f) -| List.map
(* Step 3: Rewrite without infix notation to see the structure *)
let func2 f = (-|) ((-|) (List.filter f)) List.map
(* Step 4: Use flip to rearrange arguments *)
let func2 f = flip (-|) List.map ((-|) (List.filter f))
(* Step 5: Factor out f using composition *)
let func2 f = (((|-) List.map) -| ((-|) -| List.filter)) f
(* Step 6: Finally, f disappears (eta-reduction) *)
let func2 = (|-) List.map -| ((-|) -| List.filter)

let () =
  assert (func2 (fun x -> x > 2) ((+) 1) [1; 2; 3] = [3; 4])
```

The last definition is hard to read, and that is the lesson of the exercise: point-free style clarifies a pipeline of two or three stages and obscures most programs beyond that. Name the arguments whenever doing so makes the data flow easier to see.

### 6.6 Reductions and More Higher-Order Functions

Mathematics has a convenient notation for sums over intervals: $\sum_{n=a}^{b} f(n)$.

Can we express this in OCaml? The challenge is that OCaml does not have a universal addition operator -- `+` works only on integers, `+.` only on floats. So we end up writing two versions:

```ocaml env=ch6
let rec i_sum_fromto f a b =
  if a > b then 0
  else f a + i_sum_fromto f (a+1) b

let rec f_sum_fromto f a b =
  if a > b then 0.
  else f a +. f_sum_fromto f (a+1) b

let pi2_over6 =
  f_sum_fromto (fun i -> 1. /. float_of_int (i*i)) 1 5000
```

(The last example computes an approximation to $\pi^2/6$ using the Basel series.)

The natural generalization is to make the combining operation a parameter:

```ocaml env=ch6
let rec op_fromto op base f a b =
  if a > b then base
  else op (f a) (op_fromto op base f (a+1) b)

let () =
  assert (op_fromto (+) 0 (fun i -> i * i) 1 4 = 30);
  assert (op_fromto ( * ) 1 (fun i -> i) 1 5 = 120)
```

This is a fold again: `op_fromto op base f a b` computes what `list_fold op base` computes on the list `[f a; ...; f b]`, without building the list.

#### Collecting Results: concat_map

Sometimes a function produces not a single result but a *collection* of results. In mathematics, such a function is called a **multifunction** or set-valued function. If we have a multifunction $f$ and want to apply it to every element of a set $A$, we take the union of all results:

$$f(A) = \bigcup_{p \in A} f(p)$$

When we represent sets as lists, "union" becomes "append". This gives us the `concat_map` operation:

```ocaml env=ch6
let rec concat_map f = function
  | [] -> []
  | a::l -> f a @ concat_map f l
```

For better efficiency on long lists, here is a tail-recursive version:

```ocaml env=ch6
let concat_map f l =
  let rec cmap_f accu = function
    | [] -> accu
    | a::l -> cmap_f (List.rev_append (f a) accu) l in
  List.rev (cmap_f [] l)
```

```ocaml env=ch6
# concat_map (fun x -> [x; 10 * x]) [1; 2; 3];;
- : int list = [1; 10; 2; 20; 3; 30]
```

Backtracking algorithms are built on `concat_map`: a function that returns the list of all ways to continue is applied to every way of getting this far. We will use it throughout the puzzle-solving sections below. (The standard library provides the same function as `List.concat_map`.)

#### All Subsequences of a List

Here is a function that produces multiple results: given a list, generate all its subsequences (sublists that keep the order of the elements). For each element, we either include it or exclude it.

```ocaml env=ch6
let rec subseqs l =
  match l with
    | [] -> [[]]
    | x::xs ->
      let pxs = subseqs xs in
      List.map (fun px -> x::px) pxs @ pxs
```

```ocaml env=ch6
let () =
  assert (subseqs [1; 2; 3]
          = [[1; 2; 3]; [1; 2]; [1; 3]; [1]; [2; 3]; [2]; [3]; []])
```

A list of length $n$ has $2^n$ subsequences. Using a tail-recursive mapping helper (the call to `subseqs` itself is still not in tail position):

```ocaml env=ch6
let rec rmap_append f accu = function
  | [] -> accu
  | a::l -> rmap_append f (f a :: accu) l

let rec subseqs l =
  match l with
    | [] -> [[]]
    | x::xs ->
      let pxs = subseqs xs in
      rmap_append (fun px -> x::px) pxs pxs
```

This version produces the same subsequences in a different order.

#### Permutations and Choices

Generating all permutations of a list is another combinatorial problem of this kind. The helper function `interleave` does the main work: given an element `x` and a list, it produces all ways of inserting `x` into the list:

```ocaml env=ch6
let rec interleave x = function
  | [] -> [[x]]                 (* x can only go in one place *)
  | y::ys ->
    (x::y::ys)                  (* x goes at the front, OR *)
    :: List.map (fun zs -> y::zs)   (* x goes somewhere after y *)
         (interleave x ys)

let rec perms = function
  | [] -> [[]]                  (* [] has one permutation: [] *)
  | x::xs -> concat_map (interleave x) (perms xs)
```

```ocaml env=ch6
# interleave 1 [2; 3];;
- : int list list = [[1; 2; 3]; [2; 1; 3]; [2; 3; 1]]
# perms [1; 2; 3];;
- : int list list =
[[1; 2; 3]; [2; 1; 3]; [2; 3; 1]; [1; 3; 2]; [3; 1; 2]; [3; 2; 1]]
```

For the Countdown problem below, we will need all non-empty subsequences with all their permutations -- that is, all ways of choosing and ordering elements from a list:

```ocaml env=ch6
let choices l =
  concat_map perms (List.filter ((<>) []) (subseqs l))
```

```ocaml env=ch6
# choices [1; 2];;
- : int list list = [[1]; [1; 2]; [2; 1]; [2]]
```

`choices` works with positions, not values: if the same number occurs twice in `l`, the two occurrences are chosen independently, and some results appear more than once (Exercise 16).

### 6.7 Grouping and Map-Reduce

When processing large datasets, it is often useful to organize values by some property -- grouping all items with the same key together, then processing each group. The pattern has a name, **map-reduce**, popularized by Google's system for distributed computing.

#### Collecting by Key

The first step is to collect elements from an association list, grouping all values that share the same key:

```ocaml env=ch6
let collect l =
  match List.sort (fun x y -> compare (fst x) (fst y)) l with
  | [] -> []                   (* Associations sorted by key *)
  | (k0, v0)::tl ->
    let k0, vs, l = List.fold_left
      (fun (k0, vs, l) (kn, vn) -> (* Collect values for a key *)
        if k0 = kn
        then k0, vn::vs, l         (* Same key: extend the group *)
        else                       (* New key: save the group *)
          kn, [vn], (k0, List.rev vs)::l)
      (k0, [v0], []) tl in         (* List.rev: keep input order *)
    List.rev ((k0, List.rev vs)::l)
```

```ocaml env=ch6
# collect [2, "b"; 1, "a"; 2, "c"];;
- : (int * string list) list = [(1, ["a"]); (2, ["b"; "c"])]
```

`List.sort` is stable, so values with the same key keep their relative order from the input.

Now we can group elements by an arbitrary property -- we just need to extract the property as the key:

```ocaml env=ch6
let group_by p l = collect (List.map (fun e -> p e, e) l)
```

#### Reduction (Aggregation)

Grouping alone is often not enough -- we want to *aggregate* each group into a summary value, like SQL's `SUM`, `COUNT`, or `AVG`. This aggregation step is called **reduction**, and it is a fold over each group:

```ocaml env=ch6
let aggregate_by p red base l =
  let ags = group_by p l in
  List.map (fun (k, vs) -> k, List.fold_right red vs base) ags
```

The same function reads more naturally with the pipeline operator of Chapter 3, where `x |> f` means `f x`:

```ocaml env=ch6
let aggregate_by p redf base l =
  group_by p l
  |> List.map (fun (k, vs) -> k, List.fold_right redf vs base)
```

Often it is cleaner to extract both the key and the value we care about upfront, before grouping. Since we first **map** elements into key-value pairs, then group and **reduce**, we call this pattern `map_reduce`:

```ocaml env=ch6
let map_reduce mapf redf base l =
  List.map mapf l
  |> collect
  |> List.map (fun (k, vs) -> k, List.fold_right redf vs base)
```

#### Map-Reduce Examples

Sometimes our mapping function produces multiple key-value pairs per input (for example, when processing documents word by word). For this we use `concat_reduce`, which uses `concat_map` instead of `map`:

```ocaml env=ch6
let concat_reduce mapf redf base l =
  concat_map mapf l
  |> collect
  |> List.map (fun (k, vs) -> k, List.fold_right redf vs base)
```

**Example 1: Word histogram.** Count how many times each word appears across a collection of documents:

```ocaml env=ch6
let histogram documents =
  let mapf doc =
    Str.split (Str.regexp "[ \t.,;]+") doc
    |> List.map (fun word -> word, 1) in
  concat_reduce mapf (+) 0 documents
```

```ocaml env=ch6
# histogram ["to be or not to be"; "to do"];;
- : (string * int) list =
[("be", 2); ("do", 1); ("not", 1); ("or", 1); ("to", 3)]
```

**Example 2: Inverted index.** Build an index mapping each word to the sorted list of documents (identified by address) containing it:

```ocaml env=ch6
let cons hd tl = hd::tl

let inverted_index documents =
  let mapf (addr, doc) =
    Str.split (Str.regexp "[ \t.,;]+") doc
    |> List.map (fun word -> word, addr) in
  concat_reduce mapf cons [] documents
  |> List.map (fun (word, addresses) ->
       word, List.sort_uniq compare addresses)
```

A word may occur several times in a document, and documents may arrive in any order; `List.sort_uniq` leaves each address once, in increasing order.

**Example 3: Simple search engine.** Once we have an inverted index, we can search for documents containing all of a given set of words. We need set intersection -- here implemented for sets represented as sorted lists:

```ocaml env=ch6
let intersect xs ys =                 (* Sets as sorted lists *)
  let rec aux acc = function
    | [], _ | _, [] -> acc
    | (x::xs' as xs), (y::ys' as ys) ->
      let c = compare x y in
      if c = 0 then aux (x::acc) (xs', ys')
      else if c < 0 then aux acc (xs', ys)
      else aux acc (xs, ys') in
  List.rev (aux [] (xs, ys))
```

The search function finds all documents containing every word in a query. A word missing from the index has an empty list of documents:

```ocaml env=ch6
let search index words =
  let documents word =
    Option.value (List.assoc_opt word index) ~default:[] in
  match List.map documents words with
  | [] -> []
  | idx::idcs -> List.fold_left intersect idx idcs
```

```ocaml env=ch6
let () =
  let index =
    inverted_index [3, "cat cat dog"; 1, "dog cat"; 2, "dog"] in
  assert (search index ["cat"; "dog"] = [1; 3]);
  assert (search index ["missing"] = [])
```

### 6.8 Higher-Order Functions for the Option Type

The `option` type of Chapter 2 represents values that might be absent. Rather than using null pointers (a common source of bugs), we explicitly mark possibly-missing values with `Some x` or `None`. Here are two higher-order functions for working with options.

First, applying a function that may itself fail to an optional value. If there is no value, there is nothing to apply the function to, and the result is `None`:

```ocaml env=ch6
let map_option f = function
  | None -> None
  | Some e -> f e
```

The standard library has the same function with its arguments in the other order, as `Option.bind`. It lets us chain steps each of which may fail, as we will do when evaluating Countdown expressions.

Second, mapping a partial function over a list and keeping only the successful results:

```ocaml env=ch6
let rec map_some f = function
  | [] -> []
  | e::l -> match f e with
    | None -> map_some f l
    | Some r -> r :: map_some f l
```

Tail-recursively:

```ocaml env=ch6
let map_some f l =
  let rec maps_f accu = function
    | [] -> accu
    | a::l -> maps_f (match f a with None -> accu
      | Some r -> r::accu) l in
  List.rev (maps_f [] l)
```

```ocaml env=ch6
# map_some (fun x -> if x > 0 then Some (10 / x) else None)
    [5; 0; 2];;
- : int list = [2; 5]
```

The standard library calls this function `List.filter_map`.

### 6.9 The Countdown Problem Puzzle

We now turn to puzzles, which we solve by backtracking with lists. The **Countdown Problem** comes from a British TV game show:

- Using a given collection of numbers and the arithmetic operators +, -, *, /, construct an expression with a given value.
- All numbers, including intermediate results, must be positive integers.
- Each source number can be used at most once.

**Example:**

- Source numbers: 1, 3, 7, 10, 25, 50
- Target: 765
- One possible solution: (25-10) * (50+1) = 15 * 51 = 765

This example has 780 different solutions. Changing the target to 831 gives an example with no solutions at all.

Let us develop a solver step by step, starting with the data types.

#### Data Types

```ocaml env=ch6
type op = Add | Sub | Mul | Div

let apply op x y =
  match op with
  | Add -> x + y
  | Sub -> x - y
  | Mul -> x * y
  | Div -> x / y

let valid op x y =
  match op with
  | Add -> true
  | Sub -> x > y
  | Mul -> true
  | Div -> x mod y = 0

type expr = Val of int | App of op * expr * expr

let rec eval = function
  | Val n -> if n > 0 then Some n else None
  | App (o, l, r) ->
    eval l |> map_option (fun x ->
      eval r |> map_option (fun y ->
      if valid o x y then Some (apply o x y)
      else None))
```

`valid` says when applying an operator to two positive integers yields a positive integer: subtraction must not reach zero or below, and division must be exact. `eval` returns `None` as soon as any step of the expression breaks the rules.

A solution must also respect the supply of source numbers. They form a multiset: equal numbers may be used as many times as they occur, but no more.

```ocaml env=ch6
let rec values = function
  | Val n -> [n]
  | App (_, l, r) -> values l @ values r

let rec remove_one x = function
  | [] -> None
  | y::ys when x = y -> Some ys
  | y::ys -> Option.map (fun rest -> y::rest) (remove_one x ys)

let rec uses_available numbers available =
  match numbers with
  | [] -> true
  | x::xs ->
      match remove_one x available with
      | None -> false
      | Some rest -> uses_available xs rest

let solution e ns n =
  uses_available (values e) ns && eval e = Some n
```

```ocaml env=ch6
let () =
  let two = App (Add, Val 1, Val 1) in
  assert (solution two [1; 1] 2);
  assert (not (solution two [1] 2))
```

The predicate `solution` is the specification of the puzzle. Everything that follows is a way of finding expressions that satisfy it. To read such expressions comfortably we also define a printer:

```ocaml env=ch6
let rec show = function
  | Val n -> string_of_int n
  | App (o, l, r) ->
    let sym =
      match o with
      | Add -> "+" | Sub -> "-" | Mul -> "*" | Div -> "/" in
    "(" ^ show l ^ sym ^ show r ^ ")"
```

#### Brute Force Solution

Our strategy is to generate all possible expressions from the source numbers, then filter for those that evaluate to the target. To build expressions, we need to split the numbers into two groups (for the left and right operands of an operator).

First, a helper to split a list into two non-empty parts in all possible ways:

```ocaml env=ch6
let split l =
  let rec aux lhs acc = function
    | [] | [_] -> []
    | [y; z] -> (List.rev (y::lhs), [z])::acc
    | hd::rhs ->
      let lhs = hd::lhs in
      aux lhs ((List.rev lhs, rhs)::acc) rhs in
  aux [] [] l
```

```ocaml env=ch6
# split [1; 2; 3; 4];;
- : (int list * int list) list =
[([1; 2; 3], [4]); ([1; 2], [3; 4]); ([1], [2; 3; 4])]
```

Next, an operator for working with multiple data sources. The "bind" operator `|->` takes a list of values and a function that produces a list from each value, then concatenates all results:

```ocaml env=ch6
let ( |-> ) x f = concat_map f x
```

Now we can generate all expressions from a list of numbers. The shape of the code follows the shape of the search:

```ocaml env=ch6
let combine l r =              (* Combine l, r with each op *)
  List.map (fun o -> App (o, l, r)) [Add; Sub; Mul; Div]

let rec exprs = function
  | [] -> []                   (* No expressions from empty list *)
  | [n] -> [Val n]             (* Single number: just Val n *)
  | ns ->
    split ns |-> (fun (ls, rs) ->   (* For each split of ns... *)
      exprs ls |-> (fun l ->        (* ...for each l from ls... *)
        exprs rs |-> (fun r ->      (* ...for each r from rs... *)
          combine l r)))            (* ...produce every l op r *)
```

Read the nested `|->` as "for each ... for each ... for each ...". This is **backtracking**: at every point where there are several ways to continue we follow each of them in turn, and a way that leads nowhere contributes the empty list.

![The choices made by `exprs [1; 2; 3]`: two splits, four pairs of subexpressions under each, and four operators for every pair, 32 leaves in all. The four leaves under the first pair are shown with the result of `eval`.](ch6-exprs-tree.svg){.technical-figure}

The tree of choices for three numbers is small enough to draw. It has 32 leaves; here are the first four, each with its value:

```ocaml env=ch6
# List.length (exprs [1; 2; 3]);;
- : int = 32
# List.filteri (fun i _ -> i < 4) (exprs [1; 2; 3])
  |> List.map (fun e -> show e, eval e);;
- : (string * int option) list =
[("((1+2)+3)", Some 6); ("((1+2)-3)", None); ("((1+2)*3)", Some 9);
 ("((1+2)/3)", Some 1)]
```

`exprs` uses the numbers in the given order and uses all of them. To find solutions, we therefore try all choices of source numbers (all non-empty subsequences in all orders) and keep the expressions that evaluate to the target:

```ocaml env=ch6
let guard n =
  List.filter (fun e -> eval e = Some n)

let solutions ns n =
  choices ns |-> (fun ns' ->
    exprs ns' |> guard n)
```

```ocaml env=ch6
let () =
  assert (List.map show (solutions [1; 2; 3] 7)
          = ["(1+(2*3))"; "((2*3)+1)"; "(1+(3*2))"; "((3*2)+1)"])
```

#### Optimization: Fuse Generation with Testing

The brute force approach generates many invalid expressions (like `5 - 7` which gives a negative result, or `5 / 3` which is not an integer), and then builds larger expressions on top of them, all of which are invalid too. We can do better by *fusing* generation with evaluation: we track the value alongside each expression, and never build on a subexpression that has no value.

So we work with pairs `(e, v)` where `eval e = Some v`:

```ocaml env=ch6
let combine' valid (l, x) (r, y) =
  [Add; Sub; Mul; Div]
  |> List.filter (fun o -> valid o x y)
  |> List.map (fun o -> App (o, l, r), apply o x y)

let rec results valid = function
  | [] -> []
  | [n] -> if n > 0 then [Val n, n] else []
  | ns ->
    split ns |-> (fun (ls, rs) ->
      results valid ls |-> (fun lx ->
        results valid rs |-> (fun ry ->
          combine' valid lx ry)))

let solutions_with valid ns n =
  choices ns |-> (fun ns' ->
    results valid ns'
    |> List.filter (fun (e, m) -> m = n)
    |> List.map fst)                 (* Discard memorized values *)

let solutions' = solutions_with valid
```

The validity predicate is a parameter of `combine'` and `results` because we are about to try a different one.

#### Eliminating Symmetric Cases

Addition and multiplication are commutative: `3 + 5` and `5 + 3` give the same result. Multiplying or dividing by 1 changes nothing. Expressions that differ only in such ways are not interestingly different solutions, and we can skip them by strengthening the validity predicate:

```ocaml env=ch6
let strict op x y =
  match op with
  | Add -> x <= y
  | Sub -> x > y
  | Mul -> x <= y && x <> 1 && y <> 1
  | Div -> x mod y = 0 && y <> 1

let solutions_optimized = solutions_with strict
```

Passing the predicate as an argument is what lets us swap it. Had `results` referred to `valid` directly, as `eval` does, a later definition named `valid` would not have affected it: a function keeps the definitions that were in scope where it was written.

`strict` eliminates symmetrical solutions on the *semantic* level (it compares values) rather than the *syntactic* level (comparing expression structure). This is both easier to implement and prunes more of the search. With sources 1, 3, 7 and target 21, the difference is already visible:

```ocaml env=ch6
# List.length (solutions' [1; 3; 7] 21);;
- : int = 20
# List.map show (solutions_optimized [1; 3; 7] 21);;
- : string list = ["(3*7)"]
```

### 6.10 A Search Contract Before a Speed Claim

We now have three solvers, each meant to be faster than the one before. But `solutions_optimized` just returned fewer answers than `solutions'`. Is it still solving the puzzle? Comparing speed makes sense only between programs that do the same job, so we first say what the job is. For a search problem it has two halves:

- **Soundness:** every answer returned is a solution. For Countdown that is the predicate `solution e ns n`: the expression draws its numbers from the multiset of sources, every intermediate result is a positive integer, and the final value is the target.
- **Completeness:** every solution is returned.

The two are independent. A solver that always returns the empty list is sound and not complete. A solver that answers `1+1` for the sources `[1]` and target 2 returns the right value and is not sound.

**The brute-force solver** is sound because `guard` keeps only expressions that `eval` accepts and `choices` hands out each source position at most once. It is also complete. Take any solution and read its numbers from left to right; this sequence is one of the `choices`. Now argue by induction on the expression that `exprs` produces it from its sequence of numbers. A single number comes from the singleton case. An expression `App (o, l, r)` cuts its numbers into those of `l` followed by those of `r`, both non-empty, and `split` produces this cut; by the induction hypothesis `exprs` produces `l` and `r` from the two parts, and `combine` tries all four operators.

**The fused solver** returns the same expressions. An expression has a value exactly when its two subexpressions have values and the operator is valid on them, which is what `results valid` requires at each step.

**The strict solver** drops solutions on purpose, so it cannot be complete in the sense above. Its contract is weaker: *whenever the puzzle has a solution, the strict solver returns at least one*. The argument is that every solution can be rewritten into one that `strict` accepts, without changing its value. Swapping the operands of an addition or multiplication keeps the value. A multiplication or division by 1 can be deleted, together with the subexpression that produced the 1; this uses fewer source numbers, which the rules permit. Under a rule that required *every* source number to be used, deleting would not be allowed, and `strict` would lose solvable puzzles.

These arguments are about mathematical integers. OCaml's `int` wraps around on overflow, which the handful of small source numbers used here cannot cause.

Such arguments are easy to get subtly wrong, so we also test them. The brute-force solver is the simplest of the three; we take it as the **reference** and compare the others with it on inputs small enough to enumerate completely:

```ocaml env=ch6
let reachable ns =             (* Every target with a solution *)
  choices ns |-> exprs |> List.filter_map eval
  |> List.sort_uniq compare

let reachable_strict ns =
  choices ns |-> results strict |> List.map snd
  |> List.sort_uniq compare

let () =
  let as_set = List.sort_uniq compare in
  [[1]; [1; 1]; [1; 2]; [2; 3]; [1; 2; 3]; [2; 2; 3]]
  |> List.iter (fun ns ->
    let targets = reachable ns in
    assert (reachable_strict ns = targets);
    targets |> List.iter (fun n ->
      assert (as_set (solutions' ns n) = as_set (solutions ns n));
      let found = solutions_optimized ns n in
      assert (found <> []);
      assert (List.for_all (fun e -> solution e ns n) found));
    let unreachable = 1 + List.fold_left max 0 targets in
    assert (solutions_optimized ns unreachable = []))
```

For each input, the strict solver reaches exactly the targets that have solutions, fusion preserves the set of solutions, and every answer of the strict solver satisfies the specification. The input `[2; 2; 3]` exercises repeated source numbers.

Now we can ask what the optimizations bought. The number of candidates each solver constructs is a measure that does not depend on the machine:

```ocaml env=ch6
# let count gen ns = List.length (choices ns |-> gen) in
  let ns = [1; 3; 7; 10] in
  count exprs ns, count (results valid) ns,
  count (results strict) ns;;
- : int * int * int = (8500, 2768, 425)
```

On the example from the beginning of the section the fused solver finds all 780 solutions, and the strict solver finds 49 representatives of them:

```ocaml env=ch6
let () =
  let ns = [1; 3; 7; 10; 25; 50] in
  assert (List.length (solutions' ns 765) = 780);
  assert (List.length (solutions_optimized ns 765) = 49);
  assert (solutions_optimized ns 831 = [])
```

The same order of work -- specification, reference solver, comparison, and only then optimization -- organizes the next puzzle. Chapter 9 returns to Countdown twice: it rewrites the generator with list comprehensions, and then writes the solver once for any monad with choice.

### 6.11 The Honey Islands Puzzle

![A camel beekeeper holds a honeycomb frame to a lantern: a few cells are scooped dark, leaving three golden clusters](Curious_OCaml-chapter_6-scene.jpg){.chapter-image width=100%}<!-- inline illustration -->

In Countdown any two expressions could be combined into a larger one. In the next puzzle the choices interact through the geometry of a board, so the search has to carry a state along, and a candidate can fail before it is complete.

**Be a bee!** Imagine a honeycomb in which honey goes sour, and sourness spreads through contact. (Honey sourness is made up for the occasion.) You want to eat honey out of some cells so that the remaining honey is divided into isolated "islands", each small enough to be consumed before it spoils.

More precisely: given a honeycomb with some cells initially marked black (empty), mark additional cells as empty so that the remaining honey cells form exactly `islands` connected components, each with exactly `size` cells.

| Task: 3 islands × 3 cells | Solution |
|:-------------------------:|:--------:|
| ![Task](honey0.png){width=45%} | ![Solution](honey1.png){width=45%} |

In the solution, yellow cells contain honey, black cells were initially empty, and purple cells are the newly "eaten" cells that separate the honey into 3 islands of 3 cells each.

#### Representing the Honeycomb

We address cells by a pair of integer coordinates. Cells in the same row have the same `y`, and neighbors in a row differ by 2 in `x`. Each row is shifted by half a cell against the rows next to it, so going one row up or down changes `x` by 1.

```ocaml env=ch6
type cell = int * int          (* Cartesian coordinates *)

let adjacent (x, y) =
  [x-1,y-1; x+1,y-1; x+2,y;
   x+1,y+1; x-1,y+1; x-2,y]
```

We will often ask whether a cell belongs to some collection of cells, so besides lists we store cells in sets. `Set.Make`, like `Map.Make` in Chapter 4, takes a module with a type and a comparison function and returns a module of sets over that type:

```ocaml env=ch6
module Cells =
  Set.Make (struct type t = cell let compare = compare end)

let set cells =                (* List into set *)
  List.fold_left (fun s cell -> Cells.add cell s) Cells.empty cells
```

A task consists of the cells that hold honey at the start and the two numbers; the island size must be at least 1.

```ocaml env=ch6
type task = {
  honey : cell list;           (* Cells that hold honey at first *)
  islands : int;               (* Required number of islands *)
  size : int;                  (* Required cells per island *)
}
```

**Building the honeycomb.** A board of size $N$ is itself hexagonal: it has $2N+1$ rows, and its coordinates range from $(-2N, -N)$ to $(2N, N)$. Not every pair in that range is a cell. A step to a neighbor changes `x` by 2, or both coordinates by 1, so the coordinates of a cell are both even or both odd; and the corners of the coordinate rectangle are cut off.

```ocaml env=ch6
let even x = x mod 2 = 0

let inside_board n (x, y) =
  even x = even y && abs y <= n && abs x + abs y <= 2*n
```

We generate the cells with the same "for each ... for each ..." pattern as in Countdown, using two small helpers: `fromto a b` is the list of integers from `a` to `b`, and `pred_guard p x` keeps a candidate `x` only if it satisfies `p`.

```ocaml env=ch6
let rec fromto a b = if a > b then [] else a :: fromto (a+1) b

let pred_guard p x = if p x then [x] else []

let board n =
  fromto (-2*n) (2*n) |-> (fun x ->
    fromto (-n) n |-> (fun y ->
      pred_guard (inside_board n) (x, y)))

let honey_cells n empty =      (* The board minus empty cells *)
  List.filter (fun cell -> not (List.mem cell empty)) (board n)
```

A board of size $N$ has $3N^2 + 3N + 1$ cells: one in the middle, and $6k$ in the $k$-th ring around it.

```ocaml env=ch6
let () =
  assert (List.length (board 1) = 7);
  assert (List.length (board 2) = 19);
  assert (List.for_all
            (fun n -> List.length (board n) = 3*n*n + 3*n + 1)
            (fromto 0 6))
```

The task from the picture is played on a board of size 2 with six empty cells. In our coordinates `y` grows downward, as on a computer screen, so the top row of the picture has `y = -2`.

```ocaml env=ch6
let task0 = {
  honey = honey_cells 2 [2,0; 1,-1; -3,-1; 2,2; -2,2; -4,0];
  islands = 3; size = 3;
}

let solution0 = [0,0; -2,0; 1,1; 2,-2]     (* The purple cells *)
```

With the coordinates written into the board, both lists can be checked against the picture of the task: the six cells removed from the board are the black ones, and the four cells of `solution0` separate the remaining honey into three islands.

![Left: a cell and its six neighbors, as listed by `adjacent`. Right: the board of size 2 with the coordinates of every cell; the initially empty cells of `task0` are dark and the cells of `solution0` have a thick outline.](ch6-honeycomb-coordinates.svg){.technical-figure}

#### Drawing Honeycombs

A picture is the quickest check that we have the coordinates right. We first compute *what* to draw, a list of colored polygons, and separately decide how to output it. Each cell becomes a hexagon given by 7 points on a circle (the last point repeats the first, closing the outline).

```ocaml env=ch6
let draw_honeycomb ~w ~h n t eaten =
  let i2f = float_of_int in
  let nx = i2f (4 * n + 2) in
  let ny = i2f (3 * n + 2) in
  let radius = min (i2f w /. nx) (i2f h /. ny) in
  let x0 = w / 2 and y0 = h / 2 in
  (* dx, dy: the distance between (x,y) and (x+1,y+1) *)
  let dx = (sqrt 3. /. 2.) *. radius +. 1. in
  let dy = (3. /. 2.) *. radius +. 2. in
  let draw_cell (x, y) =
    (* A closed polygon: 6 points evenly spaced on a circle *)
    Array.init 7
      (fun i ->
        let phi = i2f i *. Float.pi /. 3. in
        x0 + int_of_float (radius *. sin phi +. i2f x *. dx),
        y0 + int_of_float (radius *. cos phi +. i2f y *. dy)) in
  let paint color cells =
    List.map (fun cell -> draw_cell cell, color) cells in
  let kept =
    List.filter (fun cell -> not (List.mem cell eaten)) t.honey in
  let empty =
    List.filter (fun cell -> not (List.mem cell t.honey))
      (board n) in
  paint (255, 255, 0) kept             (* Yellow: honey *)
  @ paint (50, 0, 50) eaten            (* Purple: eaten *)
  @ paint (0, 0, 0) empty              (* Black: initially empty *)
```

The radius is chosen so that the board fits into a `w` by `h` rectangle: the board is $4N+2$ half-widths of a cell wide, each less than `radius`, and $3N+2$ radii high. The small constants added to `dx` and `dy` leave a gap between cells.

**Drawing to SVG.** An SVG image is a text file listing shapes, so rendering our polygons is a matter of formatting each one and concatenating the pieces -- `map` followed by `String.concat`, as in the first example of this chapter:

```ocaml env=ch6
let svg_of_shapes ~w ~h ?title ?desc shapes =
  let optional tag = function
    | None -> ""
    | Some text -> Printf.sprintf "  <%s>%s</%s>\n" tag text tag in
  let path (points, (r, g, b)) =
    let point (x, y) = Printf.sprintf "%d %d" x y in
    let d =
      Array.to_list points |> List.map point
      |> String.concat " L " in
    Printf.sprintf
      "  <path d=\"M %s\" fill=\"rgb(%d, %d, %d)\" />\n" d r g b in
  String.concat "" (
    [Printf.sprintf
       "<svg width=\"%d\" height=\"%d\" viewBox=\"0 0 %d %d\"\n\
       \     xmlns=\"http://www.w3.org/2000/svg\"\n\
       \     version=\"1.1\">\n"
       w h w h;
     optional "title" title; optional "desc" desc]
    @ List.map path shapes
    @ ["</svg>\n"])
```

In a path, `M x y` moves the pen to a point and `L x y` draws a line to the next one. Since the function returns a string, we can inspect the result without touching the file system. The picture of the solution has one path per cell of the board, nine of them yellow:

```ocaml env=ch6
let count_matches pattern text =
  let pieces = Str.split_delim (Str.regexp_string pattern) text in
  List.length pieces - 1

let () =
  let w = 800 and h = 800 in
  let svg =
    svg_of_shapes ~w ~h ~title:"Honey Islands"
      (draw_honeycomb ~w ~h 2 task0 solution0) in
  assert (count_matches "<path" svg = 19);
  assert (count_matches "rgb(255, 255, 0)" svg = 9);
  assert (count_matches "rgb(50, 0, 50)" svg = 4);
  assert (count_matches "<title>Honey Islands</title>" svg = 1)
```

Writing the string to a file is a separate, small step. `Fun.protect` makes sure the file is closed even if writing fails:

```ocaml env=ch6
let write_file file contents =
  let out = open_out file in
  Fun.protect ~finally:(fun () -> close_out_noerr out)
    (fun () -> output_string out contents)
```

The two pictures above were produced by calls like this one:

<!-- book-skip: writes a file into the current directory -->
```ocaml skip
let () =
  let w = 800 and h = 800 in
  write_file "honey1.svg"
    (svg_of_shapes ~w ~h (draw_honeycomb ~w ~h 2 task0 solution0))
```

**Drawing to screen.** The same list of polygons can be shown in a window. Here is a version for the *Bogue* GUI library. Bogue has no filled polygons, so this version draws the outlines of the hexagons. The book's tests have to run without a GUI library, so this code is the compiled module `Honey_screen` of `projects/gui`, built when Bogue is installed, and the listing is kept identical to that source.

<!-- $MDX file=../projects/gui/honey_screen.ml,part=screen -->
```ocaml
let screen_board ~w ~h curves =
  let open Bogue in
  let area_widget = Widget.sdl_area ~w ~h () in
  let area = Widget.get_sdl_area area_widget in
  (* The area measures w by h in Bogue's units; on a dense display
     its drawing surface has more pixels than that *)
  let pw, ph = Sdl_area.drawing_size area in
  let px (x, y) = x * pw / w, y * ph / h in
  (* Queue drawing commands for when the area is rendered *)
  (* Draw brown background *)
  Sdl_area.fill_rectangle area
    ~color:(Draw.opaque (Draw.find_color "saddlebrown"))
    ~w:pw ~h:ph (0, 0);
  (* Draw each hexagon as connected line segments *)
  List.iter (fun (points, (r, g, b)) ->
    let color = Draw.opaque (r, g, b) in
    let n = Array.length points in
    for i = 0 to n - 2 do
      Sdl_area.draw_line area ~color ~thick:3
        (px points.(i)) (px points.(i + 1))
    done) curves;
  Main.of_layout (Layout.resident area_widget)

let draw_to_screen ~w ~h curves =
  Bogue.Main.run (screen_board ~w ~h curves)
```

A Bogue drawing area keeps a queue of drawing commands and executes it whenever the window is painted. Its origin is the top-left corner and `y` grows downward, as in SVG and in our coordinates, so the points need no flip. They do need scaling: the area measures `w` by `h` in Bogue's units, and on a high-density display its drawing surface has more pixels than that.

`screen_board` builds the contents of the window, and `draw_to_screen` opens the window and runs Bogue's main loop until it is closed. They are separate so that the repository's test `bogue_laws` can render the board without a screen and check, pixel by pixel, that the outlines are where the SVG picture has them. `projects/gui/README.md` explains how to run `honey_window.exe`, which shows a solution of `task0`. That program computes its polygons with a copy of `draw_honeycomb` for the task type of `projects/honey`, a project we meet in the next subsection. The copy must agree with the function above:

```ocaml env=ch6
let () =
  let w = 800 and h = 800 in
  let t = {Honey.honey = task0.honey; islands = 3; size = 3} in
  assert (t = Honey_shapes.task0);
  assert (Honey_shapes.draw_honeycomb ~w ~h 2 t solution0
          = draw_honeycomb ~w ~h 2 task0 solution0)
```

#### Testing Correctness

Before generating solutions, let us write the code that *tests* whether a proposed list of eaten cells is a solution. This is the specification of the puzzle, the counterpart of `solution` in Countdown.

We walk through the remaining honey one island at a time, counting cells. `check_board` scans the honey cells for one not visited yet; it belongs to a new island. `check_island` explores that island depth-first: from the current cell it walks into each neighboring honey cell not yet visited, and from there further, marking and counting every cell it reaches. When it returns, the whole island has been visited, and `check_board` goes on scanning.

```ocaml env=ch6
let correct t eaten =
  let eaten = set eaten in
  let retained = Cells.diff (set t.honey) eaten in
  let neighbors cell =
    List.filter (fun c -> Cells.mem c retained) (adjacent cell) in

  let rec check_board been_islands unvisited visited =
    match unvisited with
    | [] -> been_islands = t.islands
    | cell::remaining when Cells.mem cell visited ->
      check_board been_islands remaining visited (* Keep looking *)
    | cell::remaining (* when not visited *) ->
      let been_size, visited =           (* Visit another island *)
        check_island cell (1, Cells.add cell visited) in
      been_size = t.size
      && check_board (been_islands+1) remaining visited

  and check_island current state =
    neighbors current
    |> List.fold_left                (* Walk into each direction *)
      (fun (been_size, visited as state) neighbor ->
        if Cells.mem neighbor visited then state
        else
          check_island neighbor
            (been_size+1, Cells.add neighbor visited))
      state in                         (* Initial been_size is 1 *)

  Cells.subset eaten (set t.honey)
  && check_board 0 (Cells.elements retained) Cells.empty
```

The island walk is a `fold_left` over the neighbors. Its accumulator pairs the island's size so far with the set of visited cells, and the state that comes back from walking in one direction is the state with which we enter the next.

```ocaml env=ch6
let () =
  assert (correct task0 solution0);
  assert (not (correct task0 []));           (* One island of 13 *)
  assert (not (correct task0 [0,0; -2,0; 1,1]))  (* One of 4 *)
```

#### A Reference Solver

With the specification in hand, the simplest solver tries every set of honey cells as the set to eat. The sets are the subsequences of the list of honey cells, which we already know how to generate:

```ocaml env=ch6
let reference t = List.filter (correct t) (subseqs t.honey)

let normalize answers =        (* Compare as sets of sets *)
  List.sort compare (List.map (List.sort compare) answers)
```

It is sound because it filters by `correct`, and complete because `subseqs` leaves no set out. It is also exponential: our example task has 13 honey cells, so the reference examines $2^{13} = 8192$ candidates. It finds that the solution in the picture is the only one:

```ocaml env=ch6
let () =
  assert (normalize (reference task0) = normalize [solution0])
```

Everything else will be judged against the reference, so it deserves a second opinion. The book's repository has an independently written checker, `Honey.valid`, and exhaustive solver, `Honey.reference`, in `projects/honey/honey.ml`; that checker floods each island from a work list instead of walking it recursively. The two implementations agree on every candidate, for every one of the $2^7 = 128$ ways to place honey on the board of size 1:

```ocaml env=ch6
let project (t : task) =
  {Honey.honey = t.honey; islands = t.islands; size = t.size}

let small_tasks =
  subseqs (board 1) |-> (fun honey ->
    fromto 1 3 |-> (fun size ->
      fromto 0 3 |-> (fun islands ->
        [{honey; islands; size}])))

let () =
  assert (List.for_all (fun n -> board n = Honey.board n)
            (fromto 0 3));
  small_tasks |> List.iter (fun t ->
    subseqs t.honey |> List.iter (fun eaten ->
      assert (correct t eaten = Honey.valid (project t) eaten));
    assert (normalize (reference t)
            = normalize (Honey.reference (project t))))
```

#### Multiple Results per Step: concat_fold

A better solver must build the set of eaten cells step by step and give up on a partial set as soon as it cannot be completed. The checker suggests how: follow the same walk, and wherever the checker *looks up* whether a cell is eaten, *decide* it instead, both ways.

The island walk is a `fold_left`, and now each of its steps can have several outcomes. We need a hybrid of our two list operations: process the elements in sequence while threading a state, like `fold_left`, but let every step return a list of possible next states and continue from each of them, like `concat_map`. This is `concat_fold`:

```ocaml env=ch6
let rec concat_fold f a = function
  | [] -> [a]
  | x::xs ->
    f x a |-> (fun a' -> concat_fold f a' xs)
```

For example, let each step either skip a number or add it to the accumulator. The fold then returns the sums of all subsequences:

```ocaml env=ch6
# concat_fold (fun x sum -> [sum; sum + x]) 0 [1; 2; 4];;
- : int list = [0; 4; 2; 6; 1; 5; 3; 7]
```

![`concat_fold` on `[1; 2; 4]` starting from 0. Each element makes every state branch into the states returned by the step function; the leaves, from left to right, are the result.](ch6-concat-fold-tree.svg){.technical-figure}

If a step returns the empty list for some state, that state is dropped and nothing further is computed from it: this is how a partial candidate fails.

#### Generating Solutions

We transform the *testing* code into *generation* code:

1. We pass around the current partial solution, the list `eaten`.
2. We return a list of results; the empty list means that there is no solution along this path.
3. Each time we meet a cell for the first time, we explore *both* possibilities: the cell is eaten (we add it to `eaten` and do not walk through it), or it keeps its honey (we continue to walk the island through it).

```ocaml env=ch6
let find_to_eat t =
  let honey = set t.honey in
  let neighbors cell =
    List.filter (fun c -> Cells.mem c honey) (adjacent cell) in

  let rec find_board been_islands unvisited visited eaten =
    match unvisited with
    | [] ->
      if been_islands = t.islands then [eaten] else []
    | cell::remaining when Cells.mem cell visited ->
      find_board been_islands remaining visited eaten
    | cell::remaining (* when not visited *) ->
      let visited = Cells.add cell visited in
      (* Solutions where cell is eaten: no island starts here *)
      find_board been_islands remaining visited (cell::eaten)
      @
      (* Solutions where cell is honey: walk its island *)
      (find_island cell (1, visited, eaten)
       |->                            (* Concatenate solutions *)
       (fun (been_size, visited, eaten) ->
         if been_size = t.size
         then find_board (been_islands+1) remaining visited eaten
         else []))

  and find_island current state =
    neighbors current
    |> concat_fold                           (* Multiple results *)
      (fun neighbor (been_size, visited, eaten as state) ->
        if Cells.mem neighbor visited then [state]
        else
          let visited = Cells.add neighbor visited in
          (* Solutions where neighbor is eaten *)
          (been_size, visited, neighbor::eaten)
          (* Solutions where neighbor is honey *)
          :: find_island neighbor (been_size+1, visited, eaten))
      state in

  find_board 0 t.honey Cells.empty []
```

Compare the code with `correct` line by line. `fold_left` became `concat_fold`, the Boolean `&&` became `|->` with the empty list for failure, and `visited` now holds every cell whose fate has been decided, eaten or not. When an island walk returns, every honey cell next to the island has been decided: it is part of the island or eaten. Nothing can join the island later.

```ocaml env=ch6
let () =
  assert (normalize (find_to_eat task0) = normalize [solution0])
```

A cell is met for the first time in one of two places: as a neighbor during an island walk, or as the next unvisited cell in `find_board`. The second is easy to overlook. The walk is about to start an island at `cell`, so it is tempting to take for granted that `cell` is honey. Consider a board where only three cells hold honey, `(-4,0)` alone on the left and `(2,0)`, `(4,0)` side by side on the right, and ask for one island of size two. The only solution is to eat the lonely cell. It is nobody's neighbor, so it can only be eaten at the moment `find_board` picks it:

```ocaml env=ch6
let lonely = {honey = [-4,0; 2,0; 4,0]; islands = 1; size = 2}

let () =
  assert (reference lonely = [[-4,0]]);
  assert (find_to_eat lonely = [[-4,0]])
```

![The search of `find_to_eat` on the three-cell board. Every cell gets an eat-or-keep decision when it is first met. Four of the five paths fail; the one that eats the lonely cell and keeps the other two ends in the only solution.](ch6-lonely-search-tree.svg){.technical-figure}

If we delete the branch of `find_board` that eats `cell`, the last assertion fails: the solver returns no answers. Such a solver is still sound, and it still solves `task0`, so a test on one natural-looking example would not catch the loss. A comparison with the reference on all small boards does:

```ocaml env=ch6
let agrees_with_reference solver =
  List.for_all (fun t ->
    let answers = solver t in
    List.for_all (correct t) answers                (* Sound *)
    && normalize answers = normalize (reference t)) (* Complete *)
    small_tasks

let () = assert (agrees_with_reference find_to_eat)
```

`normalize` keeps duplicates, so the test also shows that each solution is generated exactly once: a solution determines the decision at every cell the walk meets.

#### Optimizations

`find_to_eat` gives up on an island of the wrong size only when the island is finished. It will grow an island far beyond the required size before noticing, and it eats cells without counting them. The principle for speeding up a backtracking search is: **fail (drop solution candidates) as early as possible**. We add guards that cut a branch when it can no longer lead to a solution:

- Do not eat a cell when enough cells have been eaten already. The number is known in advance: every solution eats all honey cells except `islands * size` of them.
- Do not add a cell to an island that is already full.
- Do not start an island when the required number of islands has been reached.

Each guard states a condition that every solution satisfies, so cutting the branches that violate it loses no solution.

The search now threads six pieces of state. We collect them in a record, with a small function for each way the state changes:

```ocaml env=ch6
type state = {
  been_size : int;             (* Honey cells in current island *)
  been_islands : int;          (* Islands visited so far *)
  unvisited : cell list;       (* Cells that may start an island *)
  visited : Cells.t;           (* Cells already decided *)
  eaten : cell list;           (* Current solution candidate *)
  more_to_eat : int;           (* Remaining cells to eat *)
}

let init_state unvisited more_to_eat = {
  been_size = 0; been_islands = 0;
  unvisited; visited = Cells.empty;
  eaten = []; more_to_eat;
}

let rec visit_cell s =         (* Find the next undecided cell *)
  match s.unvisited with
  | [] -> None
  | c::remaining when Cells.mem c s.visited ->
    visit_cell {s with unvisited = remaining}
  | c::remaining (* when c not visited *) ->
    Some (c, {s with unvisited = remaining})

let eat_cell c s =
  {s with eaten = c::s.eaten;
    visited = Cells.add c s.visited;
    more_to_eat = s.more_to_eat - 1}

let keep_cell c s =
  {s with been_size = s.been_size + 1;
    visited = Cells.add c s.visited}

let fresh_island s =           (* keep_cell counts the 1st cell *)
  {s with been_size = 0;
    been_islands = s.been_islands + 1}
```

The search has the same structure as before, with a guard in front of each choice:

```ocaml env=ch6
let find_to_eat_pruned t =
  let honey = set t.honey in
  let neighbors cell =
    List.filter (fun c -> Cells.mem c honey) (adjacent cell) in

  let rec find_board s =
    match visit_cell s with
    | None ->
      if s.been_islands = t.islands then [s.eaten] else []
    | Some (cell, s) ->
      let choose_eat =                     (* Guard both actions *)
        if s.more_to_eat = 0 then []
        else find_board (eat_cell cell s)
      and choose_keep =
        if s.been_islands = t.islands then []
        else
          find_island cell (fresh_island s)
          |-> (fun s ->
            if s.been_size = t.size then find_board s else []) in
      choose_eat @ choose_keep

  and find_island current s =
    let s = keep_cell current s in
    neighbors current
    |> concat_fold
      (fun neighbor s ->
        if Cells.mem neighbor s.visited then [s]
        else
          let choose_eat =                 (* Guard both actions *)
            if s.more_to_eat = 0 then []
            else [eat_cell neighbor s]
          and choose_keep =
            if s.been_size >= t.size then []
            else find_island neighbor s in
          choose_eat @ choose_keep)
      s in

  (* Compute the number of cells to eat and start searching *)
  let cells = List.length t.honey in
  if t.islands > cells / t.size then []      (* Not enough honey *)
  else find_board (init_state t.honey (cells - t.islands * t.size))
```

Before we look at what the guards gained, we check what they might have lost:

```ocaml env=ch6
let () =
  assert (agrees_with_reference find_to_eat_pruned);
  assert (find_to_eat_pruned lonely = [[-4,0]]);
  assert (normalize (find_to_eat_pruned task0)
          = normalize [solution0])
```

The pruned solver handles boards that are out of reach for the reference. The next task has 29 honey cells, hence $2^{29}$ candidate sets, more than five hundred million. The pruned solver finds a single solution:

```ocaml env=ch6
let task3 = {
  honey = honey_cells 3
    [3,3; -4,2; 5,-1; -5,-1; -4,-2; 4,-2; -1,-3; 1,-3];
  islands = 4; size = 5;
}

let () =
  match find_to_eat_pruned task3 with
  | [eaten] ->
    assert (List.length eaten = 9);
    assert (correct task3 eaten)
  | _ -> assert false
```

Here the reference cannot confirm completeness; we rely on the argument that each guard is a necessary condition, and on the agreement on small boards. Exercise 18 measures the search and strengthens the pruning further.

Chapter 9 returns to the Honey Islands solver too and rewrites its plumbing -- the lists of alternatives and the state passed from step to step -- with monads.

### 6.12 Constraint-Based Puzzles

Many puzzles can be presented in the same two parts as Honey Islands:

1. the *general form* of a solution, which often decomposes into a fixed number of **variables**, each with a **domain** of possible values;
2. the **constraints** that the values must satisfy together.

In Sudoku, the variables are the 81 cells, each with the domain $\{1, \ldots, 9\}$, and the constraints require each row, column, and 3×3 box to contain all digits.

In Honey Islands, the variables correspond to the cells and every domain is $\{\text{Honey}, \text{Empty}\}$ (without distinguishing "initially empty" from "eaten"). The constraints are the selection of cells that must be empty, and the number and size of the connected components of the cells with honey. The neighborhood graph, which says which cell-variable is connected to which, is part of the constraints.

Our Honey Islands solver assigned values to variables one at a time and used guards to notice dead ends. The guard on `more_to_eat` reasoned about the values still *possible* for the undecided cells. Constraint solvers make this their main activity.

#### Finite Domain Constraint Programming

**Constraint propagation** tracks a *set of possible values* for each variable and removes values that cannot occur in any solution. A small example shows the idea. Let $x$, $y$, $z$ range over $\{1, 2, 3\}$, with the constraints $x < y$ and $y < z$.

- From $x < y$: the value $x = 3$ needs some $y > 3$, and there is none, so 3 leaves the set of $x$. Likewise $y = 1$ needs some $x < 1$. Now $x \in \{1, 2\}$ and $y \in \{2, 3\}$.
- From $y < z$: $y = 3$ needs some $z > 3$, so $y \in \{2\}$. Then $z$ must exceed 2, so $z \in \{3\}$.
- From $x < y$ again, since the set of $y$ has shrunk: $x = 2$ needs some $y > 2$, so $x \in \{1\}$.

Every set is now a singleton, and we have found the solution $x = 1$, $y = 2$, $z = 3$ without a single guess. Brute force would have tested 27 assignments.

![The domains of $x$, $y$ and $z$ after each propagation step. A crossed-out value has been eliminated; three steps leave one value per variable.](ch6-propagation-domains.svg){.technical-figure}

Propagation alone does not always finish. With $x, y \in \{1, 2\}$ and the constraint $x \neq y$, every value of each variable is compatible with some value of the other, and nothing can be removed. Then we have to guess: split the problem into the case $x = 1$ and the case $x = 2$, and propagate in each. This is backtracking again, but over sets of possibilities rather than single choices.

The general scheme:

1. **Initialize:** With each variable, associate a set of values, initially its whole domain. This association is one *partial solution*; we maintain a collection of them, starting with just this one.

2. **Propagate and split:** While some partial solution has a variable with more than one possible value, select it and:
   - (a) **Propagate constraints:** If some possible value of a variable is inconsistent with *every* combination of possible values of the other variables, remove it from the variable's set. Repeat until nothing changes.
   - (b) **Prune failures:** If some variable is left with an empty set, this partial solution has no completions -- discard it.
   - (c) **Split:** Otherwise select a variable with more than one possible value, preferably the one with the fewest. Split its set into two parts and replace the partial solution by two copies, one for each part.

3. **Extract solutions:** A partial solution in which every set is a singleton assigns one value to each variable. Check it against the constraints; if it passes, it is a solution.

The scheme leaves room for variation. In step (2c) we can split into one value and the rest, or all the way into single values. In step (2a), practical solvers examine one constraint at a time, as we did in the example, instead of all combinations of the other variables; that removes fewer values per step and is much cheaper.

The efficiency comes from *early pruning*: propagation eliminates many possibilities without trying them one by one, and each split gives propagation new information to work with. We do not develop an implementation here; the ideas apply directly to the puzzles in the exercises below.

### 6.13 Exercises

#### Exercise 1: Folding in Both Directions

**Experiment.** Compute `List.fold_left (-) 0 [1; 2; 3]` and `List.fold_right (-) [1; 2; 3] 0` by hand, writing out the fully parenthesized expression each one stands for, then check in the toplevel. Explain why tail recursion alone does not justify replacing one fold with the other. Find a condition on `f` and the starting value under which the two folds agree.

Selected answer: the results are `-6` and `2`.

#### Exercise 2: Rewriting with Folds

**Practice.** Express in terms of `fold_left` or `fold_right`:

- `indexed : 'a list -> (int * 'a) list`, which pairs elements with their indices in the list.
- `concat_fold`, as used in the solution of the Honey Islands puzzle.
- Run-length encoding of a list: `encode ['a';'a';'a';'a';'b';'c';'c';'a';'a';'d']` should return `[4,'a'; 1,'b'; 2,'c'; 2,'a'; 1,'d']`.

Hint for `concat_fold`: consider the following function. How does its second argument differ from that of `concat_fold`?

```ocaml env=ch6
let rec concat_foldl f a = function
  | [] -> a
  | x::xs -> concat_foldl f (concat_map (f x) a) xs
```

#### Exercise 3: Composing a List of Functions

**Practice.** Write functions `compose` and `perform` that take a list of functions and return their composition:

- `compose [f1; ...; fn]` is the function `fun x -> f1 (... (fn x) ...)`
- `perform [f1; ...; fn]` is the function `fun x -> fn (... (f1 x) ...)`

Write each as a single fold. What should they return for the empty list?

#### Exercise 4: Efficient List Utilities

**Practice.** A simpler reading of the Countdown rules treats the source numbers as a set. Its specification can be written with two helpers:

```ocaml env=ch6
let list_diff a b = List.filter (fun e -> not (List.mem e b)) a

let is_unique xs =
  let rec aux = function
    | [] -> true
    | x :: xs when List.mem x xs -> false
    | x :: xs -> aux xs in
  aux xs

let solution_as_set e ns n =
  list_diff (values e) ns = [] && is_unique (values e)
  && eval e = Some n
```

Both helpers take time proportional to the product of the lengths of the lists involved.

- Write a more efficient `list_diff` for sets represented as sorted lists.
- Write an `is_unique` that takes time $O(n \log n)$ and constant stack space.
- Find an expression and sources on which `solution_as_set` and the chapter's `solution` disagree.

#### Exercise 5: The Reconstruction Law

**Proof.** Prove that `fold rebuild e = e` for every expression `e`, by induction on `e`. Include the case of `Let`: its binding name is unchanged even though both subexpressions are folded.

#### Exercise 6: Variables Through a Fold

**Practice.** Use `fold` to count the variable occurrences in an expression, including bound occurrences. Then compute the set of *free* variables: at `Let (x, value, body)`, remove `x` only from the body's set, not from the value's set. Check your function on `let x = x + 1 in x * y`, whose free variables are `x` and `y`.

#### Exercise 7: Polynomial Degree via Fold

**Practice.** An expression without `Let` whose divisors are all numbers denotes a polynomial in its variables. Using `fold`, compute an upper bound on the degree of that polynomial, for instance 2 for `(x + 1) * (y - 3)`. Why is the result only an upper bound?

#### Exercise 8: Simplification

**Practice.** The shared `simplify` only computes operations on two literal numbers. Consider the rewrites $e + 0 \to e$, $e \cdot 1 \to e$, $e / 1 \to e$, $e - e \to 0$, and $e \cdot 0 \to 0$. For each, decide whether it preserves the result of `eval` for *every* expression `e` and every environment; remember unbound variables, infinities and `nan`. Extend `simplify` with the rewrites that do.

#### Exercise 9: Substitution Through a Fold

**Practice.** `replace_vars` replaces bound occurrences too. Write `subst_closed : (string * t) list -> t -> t` as a fold whose carrier is the function type `(string * t) list -> t`, in the manner of `eval_fold`: the `binding` handler removes the bound name from the substitution before passing it to the body. Assume that the replacement expressions contain no variables. Check that `subst_closed ["x", Number 5.]` turns `x + (let x = 3 in x)` into `5 + (let x = 3 in x)`.

#### Exercise 10: Two Derivatives Agree

**Proof.** Let `e` be an expression without `Let`, and let `point` give a value to each of its variables. Reading the arithmetic over the real numbers, prove by induction on `e` that `eval_dual (seed point dv) e` is the dual number whose value is `eval point e` and whose tangent is `eval point (deriv e dv)`. Then say what the case for `Let` would need: which property relates `subst` to an extended environment?

#### Exercise 11: Second Derivatives

**Practice.** Define a carrier of triples: the value, the first derivative and the second derivative of a subexpression at a point. A variable is seeded with $(v, 1, 0)$ or with $(v, 0, 0)$. For a product, $(f \cdot g)'' = f'' \cdot g + 2 f' \cdot g' + f \cdot g''$. For a quotient $q = f / g$, differentiate $f = q \cdot g$ twice and solve: $q' = (f' - q \cdot g') / g$ and $q'' = (f'' - 2 q' \cdot g' - q \cdot g'') / g$. Write the algebra in the manner of `forward` and check that $x^4$ at $x = 2$ gives $(16, 32, 48)$. Since `deriv e "x"` is itself an expression, `diff point (deriv e "x") "x"` is another way to compute a second derivative; compare the two on a few expressions of your choice.

#### Exercise 12: All Partial Derivatives in One Pass

**Practice.** Replace the tangent by a *gradient*: a map from variable names to partial derivatives, in which an absent name stands for 0. Use `Map.Make (String)`, as in Chapter 4. Seed every variable of the point with the gradient that maps its own name to 1. A variable bound by `Let` has the gradient of its bound expression, so the environment holds pairs of a value and a gradient. Check each partial derivative against `diff`. How many floating-point operations does a product cost when both operands depend on $m$ variables? Is one pass with gradients cheaper than $m$ passes of `diff`?

#### Exercise 13: A New Primitive

**Experiment.** Suppose the language is to have the sine function, as a new constructor `Sin of t`. Work out what has to change, on paper or in a copy of the code.

1. `algebra` gets a field and `fold` a case. Which of the algebras in this chapter does the compiler then reject? Which ones, built with `{rebuild with ...}` or `make_fold`, pick up a default, and is the default right for each of them?
2. For numerical differentiation, `eval` needs one new case and `derivative` needs nothing. Why?
3. For automatic differentiation, write the one new rule on dual numbers. It uses OCaml's `sin` and `cos`.
4. For `deriv`, the derivative of a sine has to be an *expression*. Can it be written in the language extended by `Sin` alone? What is the smallest set of new constructors with which `deriv` stays inside the language?

Explain why the automatic method needs less than the symbolic one. (Chapter 7 asks how such a case could be added without editing the existing code.)

#### Exercise 14: Reverse Mode

**Project.** Compute all partial derivatives of an expression at a point with one evaluation and one backward pass.

1. Evaluate the expression into a *trace*: a list of numbered steps, each recording its value and how it arose: as an input variable, as a literal number, or as an operation applied to two earlier steps. Begin with one input step for each variable of the point. The environment maps a name to the number of the step that holds its value, so a variable bound by `Let` and used twice is one step referred to twice.
2. Walk the trace from the last step to the first. Maintain for every step its *adjoint*: the derivative of the final result with respect to that step. The adjoint of the last step is 1. A step $c = a \cdot b$ with adjoint $\bar{c}$ adds $\bar{c} \cdot b$ to the adjoint of $a$ and $\bar{c} \cdot a$ to the adjoint of $b$; find the contributions for the other three operations. Keep the adjoints in a map from step numbers to floats.
3. The partial derivative with respect to a variable is the adjoint of its input step.

Explain why the walk must go backward, and why the adjoint of a step is complete when the walk reaches it.

Acceptance criteria: for every variable the result agrees with `diff`, within the tolerance of this chapter's `close`, on `example`, on `squarings 5` and on generated expressions with bindings; and the number of floating-point operations of the backward pass does not depend on the number of variables. Count them in the manner of `dual_operations`, and compare with $m$ passes of `diff` on a product of $m$ different variables.

#### Exercise 15: Combinatorial Generation

**Practice.** Recall how we generated all subsequences of a list. Generate all:

- permutations of a list, this time by choosing each element in turn as the first one (the chapter's `perms` inserts instead);
- ways of choosing without repetition from a list: all sequences of distinct positions, of every length;
- combinations of `k` distinct objects chosen from the `n` elements of a list.

For each, state how many results a list of length `n` gives, and check the formula in an assertion.

#### Exercise 16: Positions and Values

**Practice.** Generate the permutations of `[1; 2; 3]`, then of `[1; 1; 2]`. Are repeated permutations retained when values repeat? Write `distinct_perms`, which returns each distinct sequence once without generating the duplicates first. How many times does `solutions [1; 1] 2` report `1+1`, and why?

#### Exercise 17: Completeness of Countdown

**Proof.** Write out the completeness argument for the brute-force Countdown solver. State precisely what is proved by induction (a property of `exprs`), identify the induction hypotheses, and say where `split` and `choices` are used. Then explain why pruning `1 * e` would be invalid if all source numbers had to be used exactly once, and give sources and a target that demonstrate it.

#### Exercise 18: Stronger Pruning for Honey Islands

**Project.** First measure. Thread a counter through `find_to_eat` and `find_to_eat_pruned`, as one more component of the state, that counts the eat-or-keep decisions made, and compare the counts on `task0`.

Then prune more. `find_to_eat_pruned` discovers that an island is too small only when the island is finished. Add a guard that looks ahead: for instance, when the current island still needs `k` cells, at least `k` undecided cells must be reachable from it through undecided cells. State each new guard as a necessary condition for a partial assignment to be completable, and justify it before using it.

Acceptance criteria: the solver passes `agrees_with_reference`, also when the list of honey cells is given in a different order, and every bug you find on the way becomes a test. Only then compare decision counts on boards of size 3 and 4. A faster solver that loses a solution has failed the project.

#### Exercise 19: Tents Puzzle Solver

**Project.** Write a solver for the *Tents Puzzle* (<https://www.mathsisfun.com/games/tents-puzzle.html>). A rectangular grid contains some trees. Place tents on empty cells so that every tree has its own tent in a horizontally or vertically adjacent cell, no two tents touch (not even diagonally), and the number of tents in each row and each column equals the number given for it. Work in the order of this chapter: a checker first, then a reference solver for tiny grids, then a solver that prunes, compared with the reference.

#### Exercise 20: Robot Squad

**Project.** We are given a map of terrain, a grid of empty cells and walls, and lidar readings for several robots: for each robot, eight distances to the nearest wall or other robot, in the directions E, NE, N, NW, W, SW, S, SE (the robots have compasses). Determine all possible placements of the robots on the map. Decide and document how distance is measured along diagonals. The finite-domain scheme fits well: the variables are the robots, the domains are sets of cells, and each reading constrains one robot (if it sees a wall) or two (if it sees another robot).

#### Exercise 21: Plinx Puzzle Solver

**Project.** Write a solver for the *Plinx Puzzle* (<https://www.mathsisfun.com/games/plinx-puzzle.html>; the rules are explained there). It does not need to solve every level, but it should correctly solve the initial levels of the game. State which contract your solver satisfies: is every answer it returns a solution, and does it find a solution whenever there is one?
