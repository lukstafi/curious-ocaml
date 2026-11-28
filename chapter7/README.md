## Chapter 7: The Expression Problem

![Chapter 7 illustration](Curious_OCaml-chapter_7.jpg){.chapter-image}

*Binding, parsing, and extension*

**Prerequisites:** Chapter 3 (the expression language and its evaluator),
Chapter 4 (modules, signatures and functors, and generalized algebraic data
types) and Chapter 6 (folds over expressions). **Route:** Part II continues
from Chapter 6. Two tools from later chapters appear here and are introduced
from scratch where they are first needed: suspended computations (Chapter 8)
and the sequencing interface of parsers (Chapter 9).

A language grows. Somebody wants a new kind of expression; somebody else wants a
new operation on all expressions; neither wants to edit, or even recompile, the
other's files. How should a program be organized so that both can happen, and
the type checker still tells us when a case has been forgotten? This question is
known as **the expression problem**. It is a question about code organization,
and every answer trades something away, so we will study it by writing the same
small language many times.

**In this chapter, you will:**

- State the expression problem as a checklist of requirements, and judge
  designs against it (Section 7.1)
- Implement capture-avoiding substitution, and learn the precondition of a
  simple supply of new names (Section 7.2)
- Implement one language with ordinary variants, extensible variants, objects,
  visitors, polymorphic variants, recursive modules, GADTs and modules of
  operations, and see what each gives up (Sections 7.3 to 7.12)
- Write a recursive descent parser, and build parser combinators with
  backtracking (Sections 7.13 to 7.15)
- Extend a grammar while the program runs, up to loading a separately compiled
  plugin (Sections 7.16 to 7.18)

### 7.1 The Expression Problem

Recall the expression type of Chapter 3: numbers, variables, binary operations
and `Let`. Since then we have written a printer, several evaluators and a
symbolic differentiator for it, and in Chapter 6 a `size` function and a
simplifier. Each was a new function in a new place; none of them required a
change to the type or to the functions written before.

Now suppose we want unary negation, as an exercise of Chapter 3 did. We must
add a constructor to the type definition, and then visit *every* function that
matches on expressions: the printer, the direct evaluator, the rewriting
function, the symbolic derivative, the CPS evaluator and the machine of
Chapter 3, and the fold of Chapter 6 with each algebra passed to it. The
compiler helps by listing the matches that became incomplete, but the old files
have to be edited and recompiled.

With objects it is the other way round, as Section 7.6 will show: a new kind
of expression is a new class, and a new operation is a new method in every
class.

The **expression problem** asks for an implementation of expressions that can
grow in both directions:

- **Datatype extensibility**: new variants of expressions can be added.
- **Functional extensibility**: new operations on expressions can be added.

By *extensibility* we mean three conditions: **code-level modularization**
(the new variants and operations live in separate files), **separate
compilation** (those files are compiled and distributed separately) and
**static type safety** (we keep the help and the guarantees of type checking).

#### The Requirements We Will Judge By

"Extensible" can mean several incompatible things, so we fix a checklist
before looking at any encoding. Each technique below ends with a paragraph
headed *Against the requirements* that goes through these five points.

1. **Both axes.** We can add new cases and new operations.
2. **Old code untouched.** An extension lives in its own file and is compiled
   separately; the existing definitions are neither edited nor recompiled.
3. **Static safety.** An operation that misses a case is rejected at compile
   time. A design that cannot offer that must at least say explicitly what
   happens to an unknown case at run time.
4. **Free mixing.** New cases nest inside old ones and old ones inside new
   ones, existing expressions keep their meaning, and a value of a smaller
   language can be used where a larger language is expected.
5. **Typed results, where wanted.** The types can distinguish, say,
   expressions that produce numbers from expressions that produce Booleans.

The classic statement of the problem is requirements 1 to 3. Requirement 4 is
what we notice as soon as we use a solution. Requirement 5 is a separate wish
that is easily confused with extensibility: a type index rules out ill-typed
expressions, and Section 7.10 shows that it does not make a language
extensible.

#### The Running Example

The standard test case, which gave the problem its name, is a language of
expressions assembled from two sub-languages that are developed separately:

- **Lambda-expressions**: variables `Var`, function abstractions `Abs`,
  function applications `App`.
- **Arithmetic**: variables `Var`, constants `Num`, addition `Add`,
  multiplication `Mult`.

The operations we want are:

- evaluation, `eval`;
- computing the free variables, `freevars`;
- pretty-printing to strings, `string_of`, which we leave to the exercises.

Lambda-expressions are OCaml's anonymous functions in miniature:
`Abs ("x", body)` stands for `fun x -> body`, and `App (f, a)` for the
application `f a`. The `Let` of the Chapter 3 language is a special case,
because `let x = v in b` behaves like `(fun x -> b) v`. (The optional Chapter 5
studies these three constructors as a language of their own.) The two
sub-languages are chosen because they need each other: an application can
return a number and a sum can contain an application, so neither evaluator can
be completed without the other. That mutual dependence is what makes separate
development difficult.

Put the two lists together as a table, with one row for each kind of
expression and one column for each operation. Every cell is a piece of code:
how to evaluate an application, how to find the free variables of a sum. A
variant type with pattern-matching functions stores this table by columns. A
new column, say `string_of`, is one new function, and a new row, say a
negation `Neg`, cuts through all the existing functions. A class hierarchy
stores the table by rows: a new row is one new class, and a new column cuts
through all the existing classes. We will come back to this table in Section
7.12 with a verdict for each technique.

![The code of the running example as a table of kinds of expression by operations. Functions over a variant type store it by columns, classes store it by rows. In each arrangement one direction of growth is a new slice of code, and the other one cuts through all the old slices.](ch7-extension-grid.svg){.technical-figure}

We return to the Chapter 3 language itself for substitution (Section 7.2),
for parsing (Section 7.13) and for the plugin (Section 7.18).

#### References

- Philip Wadler named the problem in a 1998 note to the Java-genericity mailing
  list, "The Expression Problem".
- Ralf Lämmel's lectures on MSDN's Channel 9:
  [The Expression Problem](http://channel9.msdn.com/Shows/Going+Deep/C9-Lectures-Dr-Ralf-Laemmel-Advanced-Functional-Programming-The-Expression-Problem)
  and
  [Haskell's Type Classes](http://channel9.msdn.com/Shows/Going+Deep/C9-Lectures-Dr-Ralf-Lmmel-Advanced-Functional-Programming-Type-Classes).
- The book *Developing Applications with Objective Caml*:
  [Comparison of Modules and Objects](http://caml.inria.fr/pub/docs/oreilly-book/html/book-ora153.html)
  and
  [Extending Components](http://caml.inria.fr/pub/docs/oreilly-book/html/book-ora154.html).
- *Real World OCaml*:
  [Objects](https://realworldocaml.org/v1/en/html/objects.html) and
  [Classes](https://realworldocaml.org/v1/en/html/classes.html).
- Jacques Garrigue,
  [Code reuse through polymorphic variants](http://www.math.nagoya-u.ac.jp/~garrigue/papers/variant-reuse.ps.gz);
  with Keiko Nakata,
  [Recursive Modules for Programming](http://www.math.nagoya-u.ac.jp/~garrigue/papers/nakata-icfp2006.pdf);
  and the slides *Structural Types, Recursive Modules, and the Expression
  Problem*.
- The OCaml manual on
  [extensible variant types](https://ocaml.org/manual/extensiblevariants.html).
- Jacques Carette, Oleg Kiselyov and Chung-chieh Shan, *Finally Tagless,
  Partially Evaluated* (Journal of Functional Programming, 2009).
- Graham Hutton and Erik Meijer,
  [Monadic Parser Combinators](https://www.cs.nott.ac.uk/~gmh/monparsing.pdf).

### 7.2 Binding Is Shared Machinery

Every evaluator in this chapter replaces variables by expressions. That step
has one well-known trap, and it is the same trap in every encoding, so we deal
with it once before we start comparing.

#### Free Variables and Substitution in the Common Language

Chapter 3 defined the substitution of an expression for the free occurrences
of a variable, warned that it must be *capture-avoiding*, and used the function
`subst` of the expression project without looking inside. Chapter 6 tried to
write substitution as a fold and had to stop where a replacement mentions
variables. Here we read the code.

Recall that `Let (x, value, body)` binds `x` only in `body`. An occurrence of
`x` in `value` is *free* there: it refers to whatever an outer binding supplies.

Take the expression `let y = 1 in x + y` and replace `x` by the expression `y`,
meaning the `y` of some outer scope. Copying the text gives
`let y = 1 in y + y`. The replacement has been *captured*: its `y` now refers to
the inner binding, and the expression means 2 instead of "outer `y` plus 1". The
remedy is to rename the inner binder first, to a name that occurs nowhere
nearby: `let y' = 1 in y + y'`.

![Substituting `y` for `x` in `let y = 1 in x + y`. Copied without renaming, the inserted `y` is captured by the inner binding and the expression always evaluates to 2 (middle). With the binder renamed first, the inserted `y` stays free (right).](ch7-capture.svg){.technical-figure}

The expression project implements this next to the evaluators of Chapter 3:

<!-- $MDX file=../projects/expressions/expr.ml,part=binding -->
```ocaml
module Names = Set.Make (String)

let rec free = function
  | Number _ -> Names.empty
  | Variable x -> Names.singleton x
  | Binary (_, a, b) -> Names.union (free a) (free b)
  | Let (x, value, body) ->
    Names.union (free value) (Names.remove x (free body))

let rec names = function
  | Number _ -> Names.empty
  | Variable x -> Names.singleton x
  | Binary (_, a, b) -> Names.union (names a) (names b)
  | Let (x, value, body) ->
    Names.add x (Names.union (names value) (names body))

let fresh used x =
  let rec loop x =
    if Names.mem x used then loop (x ^ "'") else x in
  loop x

let rec subst x replacement = function
  | Number _ as e -> e
  | Variable y as e -> if x = y then replacement else e
  | Binary (op, a, b) ->
    Binary (op, subst x replacement a, subst x replacement b)
  | Let (y, value, body) ->
    let value' = subst x replacement value in
    if x = y then Let (y, value', body)
    else if not (Names.mem y (free replacement)) then
      Let (y, value', subst x replacement body)
    else
      let used =
        Names.add x
          (Names.union (names body) (names replacement)) in
      let z = fresh used y in
      let renamed = subst y (Variable z) body in
      Let (z, value', subst x replacement renamed)
```

`free` computes the free variables. In the `Let` case the bound name is removed
from the free variables of the body only, because the value expression is
outside its scope. `names` collects every name that occurs at all, bound or
free, and `fresh used x` appends primes to `x` until the result is outside the
set `used`.

`subst x replacement e` replaces the free occurrences of `x` in `e`. The work
is in the `Let (y, value, body)` case, which always substitutes into `value`
and then distinguishes three situations:

- If `y` is `x` itself, the body's occurrences of `x` belong to this binding.
  They are not free, and the body is left alone.
- If `y` does not occur free in the replacement, nothing can be captured, and
  we substitute into the body.
- Otherwise we pick a name `z` outside all names of the body and of the
  replacement, and different from `x`. We rename this binding's occurrences
  to `z` and only then substitute.

The renaming step is itself a call to `subst`, so it respects inner bindings
that shadow `y`; it is not a textual replacement. No names are reserved for the
generated ones: `fresh` looks at the names that are actually in play.

Predict the result for the example above before reading the check:

```ocaml env=binding
open Expressions.Expr
let x = Variable "x" and y = Variable "y"
let example = Let ("y", Number 1., Binary (Add, x, y))

let () =
  assert (subst "x" y example
          = Let ("y'", Number 1., Binary (Add, y, Variable "y'")))
```

The binder and its occurrence became `y'`, and the inserted `y` stayed free.
The following checks state the same facts without looking at the generated
name. After the substitution exactly the outer `y` is free, and with `y = 10`
outside the result is 11, where the naive copy `captured` gives 2. The last
two lines exercise the first situation:
in `let x = x in x`, the `x` of the value expression is free and gets replaced,
the `x` of the body is bound and does not.

```ocaml env=binding
let () =
  let e' = subst "x" y example in
  assert (Names.elements (free e') = ["y"]);
  assert (eval ["y", 10.] e' = 11.);
  let captured = Let ("y", Number 1., Binary (Add, y, y)) in
  assert (eval ["y", 10.] captured = 2.);
  let shadow = Let ("x", x, x) in
  assert (eval [] (subst "x" (Number 7.) shadow) = 7.)
```

The lambda-calculus interpreter of the optional Chapter 5 meets the same
obligation differently: it replaces names by de Bruijn indices, so there is
nothing to rename. Named binders with fresh names and nameless indices are two
representations of one notion of scope.

#### The Running Example in One Closed Type

Lambda-expressions bind variables too: `Abs (x, body)` binds `x` in `body`.
Before cutting the running example into separately written pieces, here it is
in one piece, as a single closed variant with its two operations. All the later
sections implement this algorithm.

```ocaml env=reference
type var_name = string

type term =
  | Var of var_name
  | Abs of var_name * term         (* fun x -> body *)
  | App of term * term             (* f a *)
  | Num of int
  | Add of term * term
  | Mult of term * term
```

The evaluator is *symbolic*: its result is again a term, because a term with
free variables, such as `x + 1`, cannot be reduced to a number. The argument
`subst` is an environment that maps variables to the terms which replace
them, all at once.

```ocaml env=reference
let gensym =
  let n = ref 0 in
  fun () -> incr n; "_" ^ string_of_int !n

let rec eval subst = function
  | Var x as v -> (try List.assoc x subst with Not_found -> v)
  | Abs (x, body) ->
    (* Rename the binder to avoid capture, then go under it. *)
    let x' = gensym () in
    Abs (x', eval ((x, Var x') :: subst) body)
  | App (f, a) ->
    (* The function part may itself be an application:
       evaluate it before looking at it. *)
    let f' = eval subst f in
    let a' = eval subst a in
    (match f' with
     | Abs (x, body) -> eval [x, a'] body   (* A beta-reduction. *)
     | _ -> App (f', a'))
  | Num _ as n -> n
  | Add (a, b) ->
    (match eval subst a, eval subst b with
     | Num m, Num n -> Num (m + n)
     | a', b' -> Add (a', b'))
  | Mult (a, b) ->
    (match eval subst a, eval subst b with
     | Num m, Num n -> Num (m * n)
     | a', b' -> Mult (a', b'))

let rec freevars = function
  | Var x -> [x]
  | Abs (x, body) -> List.filter (fun y -> y <> x) (freevars body)
  | App (a, b) | Add (a, b) | Mult (a, b) ->
    freevars a @ freevars b
  | Num _ -> []
```

Read the cases of `eval` in order.

- A variable is looked up; a variable without an entry stays as it is.
- An abstraction is evaluated *under* its binder, since its body may contain
  work to do. The terms in `subst` may mention a variable that happens to be
  called `x`, and placing them below a binder named `x` would capture it. So
  the binder gets a new name `x'`, and inside the body `x` is replaced by
  `x'`.
- An application evaluates both parts. If the function part *has become* an
  abstraction, we evaluate its body with the parameter mapped to the argument.
  This step, replacing `(fun x -> body) a` by `body` with `a` for `x`, is
  called a *beta-reduction*. Testing `f` instead of `f'` would miss a function
  position that is itself an application, as in `((fun x -> x) (fun x -> x)) 7`.
- Arithmetic computes when both sides have become numbers, and rebuilds the
  term otherwise.

Where does the new name come from? `fresh` above examined the names in play.
`gensym` is a cheaper device, a counter hidden in a closure: `ref 0` creates a
mutable cell, `incr n` adds one to it and `!n` reads it. Each call produces a
different name, `_1`, `_2`, and so on. Is that always enough? Predict what the
evaluator returns for `fun x -> _1`:

```ocaml env=reference
# eval [] (Abs ("x", Var "_1"));;
- : term = Abs ("_1", Var "_1")
```

The constant function has turned into the identity: the first generated name
was `_1`, and it captured the free variable `_1`. A counter knows nothing about
the names already in use, so it comes with a **precondition**: the names `_1`,
`_2`, ... are reserved. No term handed to the evaluator, and no term in its
environment, may contain one of them as a free variable. Under that
precondition each generated name differs from every name it can meet. The
evaluators of Sections 7.3 to 7.9 all use this `gensym`, without repeating
its definition, and inherit the precondition. Exercise 20 asks you to enforce
it with `freevars`.

Within the precondition, binders merely change their names:

```ocaml env=reference
# eval [] (Abs ("x", Abs ("y", Var "x")));;
- : term = Abs ("_2", Abs ("_3", Var "_2"))
```

Here are six checks that we will repeat, in each encoding's own notation, for
every implementation that follows.

```ocaml env=reference
let id = Abs ("x", Var "x")
let poly x = Add (Mult (Num 3, x), Num 1)         (* 3 * x + 1 *)

let () =
  (* 1. The identity applied to y is y. *)
  assert (eval [] (App (id, Var "y")) = Var "y");
  (* 2. A function part that is an application is evaluated. *)
  assert (eval [] (App (App (id, id), Num 7)) = Num 7);
  (* 3. A substitution reaches into arithmetic. *)
  assert (eval ["x", Num 2] (poly (Var "x")) = Num 7);
  (* 4. The two sub-languages work together. *)
  assert (eval [] (App (Abs ("x", poly (Var "x")), Num 2))
          = Num 7);
  (* 5. A free variable keeps the term symbolic. *)
  assert (eval [] (poly (Var "x")) = poly (Var "x"));
  (* 6. A binder removes only the occurrences in its own body:
        the argument x of (fun x -> x) x stays free. *)
  assert (freevars (App (id, Var "x")) = ["x"])
```

This closed type is the baseline. Against the requirements: `freevars` was
written after `eval` and did not touch it, so new operations are easy, and both
functions are checked for exhaustiveness. But the three arithmetic constructors
could only be added by editing the type and both functions. The remaining
sections keep the algorithm and change one thing: how it is cut into pieces that
different people can write.

### 7.3 Ordinary Algebraic Datatypes

Suppose one author writes the lambda-expressions and another the arithmetic,
in separate files. Neither may mention the other's constructors. Two things
stand in the way. The subterms of an application may be sums, so the *type* of
lambda-expressions cannot be closed on its own. And evaluating those subterms
needs the arithmetic evaluator, so the *function* cannot be closed either.

Both obstacles yield to the same move: take the missing part as a parameter.
The type `'a lambda` has a parameter `'a` standing for "the completed language"
in which its subterms live. The evaluator has a parameter `eval_rec` standing
for "the completed evaluator". Two more parameters translate between the
completed language and this sub-language: `wrap` injects one of our
constructors into it, and `unwrap` asks whether a term of the completed
language is one of ours.

```ocaml env=sol1
(* Variables constitute a sub-language of its own.
   We treat it differently: no dedicated variant. *)
type var = string

let eval_var wrap subst (s : var) =
  try List.assoc s subst with Not_found -> wrap s

type 'a lambda =     (* The sub-language of lambda-expressions. *)
  | VarL of var
  | Abs of string * 'a
  | App of 'a * 'a

let eval_lambda eval_rec wrap unwrap subst e =
  (* Unwrapping could use an exception instead, but the option
     type is safer and more flexible. *)
  match unwrap e with
  | Some (VarL v) ->
    eval_var (fun v -> wrap (VarL v)) subst v
  | Some (App (l1, l2)) ->
    (* Recursive processing returns terms of the completed
       language, which we unwrap into the current sub-language. *)
    let l1' = eval_rec subst l1 in
    let l2' = eval_rec subst l2 in
    (match unwrap l1' with
     | Some (Abs (s, body)) ->
       eval_rec [s, l2'] body       (* The result is wrapped. *)
     | _ -> wrap (App (l1', l2')))  (* Wrap into the completed. *)
  | Some (Abs (s, l1)) ->
    let s' = gensym () in  (* Rename the binder: avoid capture. *)
    wrap (Abs (s', eval_rec ((s, wrap (VarL s')) :: subst) l1))
  | None -> e      (* Fall through: not in this sub-language. *)
```

Compare with the `Var`, `Abs` and `App` cases of the reference evaluator: the
algorithm is unchanged, and every place where a term is inspected or built has
acquired an `unwrap` or a `wrap`.

To use the sub-language on its own we must say that it *is* the completed
language. This is called **tying the recursive knot**, and it happens twice: for
the type, with a constructor `Lambda_t`, and for the function, with `let rec`.

```ocaml env=sol1
type lambda_t =               (* Lambda-expressions, completed. *)
  | Lambda_t of lambda_t lambda

let rec eval1 subst e =       (* The corresponding evaluator. *)
  eval_lambda eval1
    (fun e -> Lambda_t e) (fun (Lambda_t e) -> Some e) subst e

let () =
  let var x = Lambda_t (VarL x) in
  let id = Lambda_t (Abs ("x", var "x")) in
  assert (eval1 [] (Lambda_t (App (id, var "y"))) = var "y")
```

The arithmetic sub-language follows the same recipe:

```ocaml env=sol1
type 'a expr =    (* The sub-language of arithmetic expressions. *)
  | VarE of var
  | Num of int
  | Add of 'a * 'a
  | Mult of 'a * 'a

let eval_expr eval_rec wrap unwrap subst e =
  match unwrap e with
  | Some (Num _) -> e
  | Some (VarE v) ->
    eval_var (fun x -> wrap (VarE x)) subst v
  | Some (Add (m, n)) ->
    let m' = eval_rec subst m in
    let n' = eval_rec subst n in
    (* Unwrap to check whether the subterms became numbers. *)
    (match unwrap m', unwrap n' with
     | Some (Num m'), Some (Num n') ->
       wrap (Num (m' + n'))
     | _ -> wrap (Add (m', n')))  (* Here m' and n' are wrapped. *)
  | Some (Mult (m, n)) ->
    let m' = eval_rec subst m in
    let n' = eval_rec subst n in
    (match unwrap m', unwrap n' with
     | Some (Num m'), Some (Num n') ->
       wrap (Num (m' * n'))
     | _ -> wrap (Mult (m', n')))
  | None -> e

type expr_t = Expr_t of expr_t expr  (* Arithmetic, completed. *)

let rec eval2 subst e =              (* Tying the knot again. *)
  eval_expr eval2
    (fun e -> Expr_t e) (fun (Expr_t e) -> Some e) subst e

let () =
  let num n = Expr_t (Num n) in
  let poly x = Expr_t (Add (Expr_t (Mult (num 3, x)), num 1)) in
  assert (eval2 ["x", num 2] (poly (Expr_t (VarE "x"))) = num 7)
```

Now a third author merges the two, in a third file. The merged language is a
sum of the two sub-languages, with one tag for each. Its evaluator looks at the
tag and hands the term to the evaluator of that sub-language, adjusting `wrap`
and `unwrap` so that they add and remove the extra tag:

```ocaml env=sol1
type 'a lexpr =      (* The merged language; it can be extended. *)
  | Lambda of 'a lambda
  | Expr of 'a expr

let eval_lexpr eval_rec wrap unwrap subst e =
  match unwrap e with
  | Some (Lambda _) ->
    eval_lambda eval_rec
      (fun l -> wrap (Lambda l))
      (fun e ->
         match unwrap e with Some (Lambda l) -> Some l | _ -> None)
      subst e
  | Some (Expr _) ->
    eval_expr eval_rec
      (fun a -> wrap (Expr a))
      (fun e ->
         match unwrap e with Some (Expr a) -> Some a | _ -> None)
      subst e
  | None -> e    (* Fall through, for languages extending this. *)

type lexpr_t =                 (* Tying the knot one last time. *)
  | LExpr_t of lexpr_t lexpr

let rec eval3 subst e =
  eval_lexpr eval3
    (fun e -> LExpr_t e) (fun (LExpr_t e) -> Some e) subst e
```

Each term must go to exactly one of the two evaluators. It is tempting to
exploit the fall-through and write the merge as a pipeline that passes the
output of `eval_expr` on to `eval_lambda`. That applies the substitution
twice to some terms, which is a different operation: with `y` mapped to `x`,
the body of `fun x -> y` would first become `x` and then, on the second pass,
the renamed binder. The last check below guards against it.

```ocaml env=sol1
let lam l = LExpr_t (Lambda l)       (* Two tags on every node. *)
let ari a = LExpr_t (Expr a)

let var x = lam (VarL x)
let num n = ari (Num n)
let app f a = lam (App (f, a))
let abs x body = lam (Abs (x, body))

let id = abs "x" (var "x")
let poly x = ari (Add (ari (Mult (num 3, x)), num 1))

let () =
  assert (eval3 [] (app id (num 7)) = num 7);
  assert (eval3 [] (app id (var "y")) = var "y");
  assert (eval3 [] (app (app id id) (num 7)) = num 7);
  assert (eval3 ["x", num 2] (poly (ari (VarE "x"))) = num 7);
  assert (eval3 [] (app (abs "x" (poly (ari (VarE "x")))) (num 2))
          = num 7);
  assert (eval3 [] (poly (var "x")) = poly (var "x"));
  match eval3 ["y", var "x"] (abs "x" (ari (VarE "y"))) with
  | LExpr_t (Lambda (Abs (_, LExpr_t (Lambda (VarL "x"))))) -> ()
  | _ -> assert false
```

The term of the first check, `(fun x -> x) 7`, is `app id (num 7)`. Written
out, it shows what the helper functions hide:

![The term `(fun x -> x) 7` as a value of the closed type of Section 7.2 and as a value of `lexpr_t`. Each node of the merged language carries two tags, `LExpr_t` and `Lambda` or `Expr`, which `unwrap` removes and `wrap` puts back at every step of evaluation.](ch7-tag-layers.svg){.technical-figure}

A new operation is a new set of functions that leaves the existing ones alone.
Free variables need no `wrap`, because they do not build terms:

```ocaml env=sol1
let freevars_lambda freevars_rec unwrap e =
  match unwrap e with
  | Some (VarL v) -> [v]
  | Some (App (l1, l2)) -> freevars_rec l1 @ freevars_rec l2
  | Some (Abs (s, l1)) ->
    List.filter (fun v -> v <> s) (freevars_rec l1)
  | None -> []

let freevars_expr freevars_rec unwrap e =
  match unwrap e with
  | Some (VarE v) -> [v]
  | Some (Num _) -> []
  | Some (Add (m, n)) | Some (Mult (m, n)) ->
    freevars_rec m @ freevars_rec n
  | None -> []

let rec freevars3 e =    (* At most one of the two knows a term. *)
  freevars_lambda freevars3
    (function LExpr_t (Lambda l) -> Some l | _ -> None) e
  @ freevars_expr freevars3
      (function LExpr_t (Expr a) -> Some a | _ -> None) e

let () =
  assert (freevars3 (app id (var "x")) = ["x"]);
  assert (freevars3 (poly (ari (VarE "z"))) = ["z"])
```

We wrote everything in one place for brevity. The type and function
definitions of the three authors are not mutually recursive, so they can be put
into separate modules and compiled separately.

**Against the requirements.** Both axes are open and old code stays untouched,
and each `match` is checked for exhaustiveness. The failure is in the mixing:

- Functions for a broader language cannot be used with a value of a narrower
  one. `eval3` rejects an `expr_t`, although every arithmetic expression ought
  to be an expression of the merged language; a conversion that rebuilds the
  whole term with different tags is needed.
- The tags cost memory and time: every node of a merged term carries the tags
  `LExpr_t` and `Lambda` or `Expr`, and every step runs `wrap` and `unwrap`.
- The tags also bloat the code. A deep pattern such as "an addition of two
  numbers" has to be unrolled by hand into nested matches interleaved with
  calls to `unwrap`.
- Variables exist twice, as `VarL` and as `VarE`.

**Verdict.** Not a solution, though better than the extensible variants and the
direct object-oriented attempt that follow: the compiler still checks every
match.

### 7.4 Extensible Variant Types

OCaml has always had one variant type that can grow: the type `exn` of
exceptions. Each `exception E of ...` declaration adds a constructor to it, in
any file, and `try ... with` matches on the constructors it knows. Since OCaml
4.02 the same mechanism is available for types of our own, as **extensible
variant types**: `type expr = ..` declares a type that is open for extension,
and `type expr += Var of string` adds a case to it.

That is datatype extensibility as a language feature, on top of the functional
extensibility that pattern matching already gives. We no longer need type
parameters or tags, since all sub-languages extend the one type `expr`:

```ocaml env=sol2
type expr = ..              (* An extensible variant type. *)

type expr += Var of string  (* We add a variant case. *)

let eval_var subst = function
  | Var s as v -> (try List.assoc s subst with Not_found -> v)
  | e -> e

type expr += Abs of string * expr | App of expr * expr
(* The sub-languages are not differentiated by types,
   a shortcoming of this non-solution. *)

let eval_lambda eval_rec subst = function
  | Var _ as v -> eval_var subst v
  | App (l1, l2) ->
    let l2' = eval_rec subst l2 in
    (match eval_rec subst l1 with
     | Abs (s, body) -> eval_rec [s, l2'] body
     | l1' -> App (l1', l2'))
  | Abs (s, l1) ->
    let s' = gensym () in
    Abs (s', eval_rec ((s, Var s') :: subst) l1)
  | e -> e

let freevars_lambda freevars_rec = function
  | Var v -> [v]
  | App (l1, l2) -> freevars_rec l1 @ freevars_rec l2
  | Abs (s, l1) -> List.filter (fun v -> v <> s) (freevars_rec l1)
  | _ -> []

let rec eval1 subst e = eval_lambda eval1 subst e
let rec freevars1 e = freevars_lambda freevars1 e

let test1 = App (Abs ("x", Var "x"), Var "y")
let () =
  assert (eval1 [] test1 = Var "y");
  assert (freevars1 test1 = ["y"])
```

The functions still take the completed function as the parameter `eval_rec` or
`freevars_rec`, and the knot is still tied with `let rec`. The knot for the
type has disappeared. Every function ends with a catch-all case, which the
compiler insists on: a match on an open type can never list all constructors.

The arithmetic sub-language can now use deep patterns such as
`Add (Num m, Num n)`:

```ocaml env=sol2
type expr += Num of int | Add of expr * expr | Mult of expr * expr

let map_expr f = function
  | Add (e1, e2) -> Add (f e1, f e2)
  | Mult (e1, e2) -> Mult (f e1, f e2)
  | e -> e

let eval_expr eval_rec subst e =
  match map_expr (eval_rec subst) e with
  | Var _ as v -> eval_var subst v
  | Add (Num m, Num n) -> Num (m + n)
  | Mult (Num m, Num n) -> Num (m * n)
  | e -> e

let freevars_expr freevars_rec = function
  | Var v -> [v]
  | Add (e1, e2) | Mult (e1, e2) ->
    freevars_rec e1 @ freevars_rec e2
  | _ -> []

let rec eval2 subst e = eval_expr eval2 subst e
let rec freevars2 e = freevars_expr freevars2 e

let test2 = Add (Mult (Num 3, Var "x"), Num 1)
let () =
  assert (eval2 ["x", Num 2] test2 = Num 7);
  assert (eval2 [] test2 = test2);
  assert (freevars2 test2 = ["x"])
```

To merge the sub-languages, a dispatcher sends each term to one of the two
evaluators. The types cannot tell which sub-language a term belongs to, so the
dispatcher lists the constructors of one of them:

```ocaml env=sol2
let eval_lexpr eval_rec subst = function
  | (Var _ | Abs _ | App _) as e -> eval_lambda eval_rec subst e
  | e -> eval_expr eval_rec subst e

let freevars_lexpr freevars_rec = function
  | (Var _ | Abs _ | App _) as e -> freevars_lambda freevars_rec e
  | e -> freevars_expr freevars_rec e

let rec eval3 subst e = eval_lexpr eval3 subst e
let rec freevars3 e = freevars_lexpr freevars3 e

let id = Abs ("x", Var "x")
let () =
  assert (eval3 [] (App (id, Var "y")) = Var "y");
  assert (eval3 [] (App (App (id, id), Num 7)) = Num 7);
  assert (eval3 ["x", Num 2] test2 = Num 7);
  assert (eval3 [] (App (Abs ("x", test2), Num 2)) = Num 7);
  assert (eval3 [] test2 = test2);
  assert (freevars3 (App (id, Var "x")) = ["x"])
```

The six checks pass, and the code is the shortest in this chapter. Now watch
what happens when the language grows and an operation is not updated. A third
author adds negation and writes no evaluator for it:

```ocaml env=sol2
type expr += Neg of expr

let () =
  let e = Neg (Add (Num 1, Num 2)) in
  assert (eval3 [] e = e);
  assert (freevars3 (Neg (Var "x")) = [])
```

Nothing warned us. The evaluator fell through to its catch-all and returned the
term untouched, without even computing `1 + 2` inside it, and `freevars3`
reports that `-x` has no free variables. The same happens inside one
sub-language: delete the line `| Var v -> [v]` from `freevars_expr`, and the
program compiles as before while `freevars2 test2` returns the empty list.

**Against the requirements.** Both axes are open, old code is untouched, and
separate compilation is as simple as for exceptions. The price is requirement
3, and the price is high:

- **No exhaustiveness checking.** New cases can appear at any time, so the
  compiler cannot warn about a forgotten one. Each catch-all is a failure
  policy that somebody chose, here "leave the term alone" and "no free
  variables", and a wrong choice is discovered at run time, if it is noticed at
  all.
- The sub-languages are not distinguished by types. Extension works most
  naturally in single chains, each language extending the previous one; merging
  is possible, as shown, by listing constructors.
- Functions still need the recursive knot.

**Verdict.** Pleasant to read and the most concise approach, which makes it a
reasonable choice for prototyping. For code that has to be right it is arguably
the worst one, because its failures are silent.

### 7.5 Objects: Subtyping and Inheritance

Object-oriented programming was designed with data extensibility in mind, so
we should try it. First, what OCaml's object system offers.

OCaml's **objects** are values, somewhat like records. Seen from outside, an
object has only **methods**, which say with what code it responds to a message,
that is, to a method invocation `obj#m`. All methods are **late-bound**: the
object decides at run time which code runs (they are *virtual* in C++ terms).
A record field, by contrast, is resolved at compile time.

**Subtyping** determines whether an object can be used in a given context.
OCaml's subtyping is **structural**: what counts is the set of methods an object
provides and their types, not the name of a class. Type inference finds out
which methods a function requires:

```ocaml env=oop_intro
let f x = x#m  (* Method invocation: object#method *)
(* val f : < m : 'a; .. > -> 'a *)
(* Polymorphic in two ways: 'a is the type of the method, and *)
(* .. means that objects with more methods are accepted too. *)
```

A method is computed each time it is invoked, even when it takes no arguments;
a record field is computed once, when the record is built. We define objects
inside `object ... end` (compare records, `{...}`) using the keywords

- `method` for methods, which are always late-bound;
- `val` for constant fields, which are accessible only inside the object;
- `val mutable` for mutable fields.

Constructor arguments can often be used instead of constant fields:

```ocaml env=oop_intro
let square w = object
  method area = float_of_int (w * w)
  method width = w
end
```

Subtyping often has to be requested explicitly: we write `(obj :> supertype)`,
or `(obj : type :> supertype)` in more complex cases. Strictly speaking,
subtyping in OCaml is always explicit, and *open types*, the ones containing
`..`, use **row polymorphism** rather than subtyping.

```ocaml env=oop_intro
(* Toy objects whose types share only the method m. *)
let a = object method m = 7  method x = "a" end
let b = object method m = 42 method y = "b" end

(* let l = [a; b]  -- Error: the exact types do not agree:
   This expression has type < m : int; y : string >
   but an expression was expected of type < m : int; x : string >
   The second object type has no method y *)

(* But the types share a supertype. *)
let l = [(a :> <m : 'a>); (b :> <m : 'a>)]
(* val l : < m : int > list *)
```

#### Classes and Inheritance

The system of object classes in OCaml resembles the module system. Classes are
not types. A class is a way to build object *constructors*, functions that
return objects. Classes have types of their own, called class types, as modules
have signatures.

OCaml's vocabulary differs from that of C++:

- **Late binding** has no special name, since all methods are late-bound.
- A method or field that is declared but left to be defined in sub-classes is
  **virtual** (*abstract* in C++); a class with virtual methods or fields is
  also called virtual and cannot be instantiated.
- A method that is visible only in sub-classes is **private** (*protected* in
  C++).
- To hide a method from the outside altogether (*private* in C++), give the
  class a class type that omits the method, as a signature or an `.mli` file
  would for a module.

OCaml allows **multiple inheritance**, which can implement *mixins*: small
classes, often virtual, that add one capability. Inheritance works somewhat
like textual inclusion: the methods and fields of the inherited class are
copied into the inheriting one, and late binding is preserved.

The expression `{< ... >}` creates a *clone* of the current object with some
fields changed. It is the basis of functional-style object programming, where
we create new objects instead of mutating existing ones.

Here are these features in one small example. Before reading the assertions,
decide which `area` the method `describe` will report for a rectangle.

```ocaml env=oop_intro
class virtual shape = object (self)  (* `self`: this object. *)
  method virtual area : float       (* Defined in sub-classes. *)
  method describe =
    Printf.sprintf "area %.1f" self#area
end

class rectangle (w : float) (h : float) = object
  inherit shape                 (* Copies in `describe`. *)
  val w = w
  method area = w *. h
  method widen dw =             (* A clone with a changed field. *)
    {< w = w +. dw >}
end

let r = new rectangle 2. 3.
let () =
  assert (r#describe = "area 6.0");
  assert ((r#widen 1.)#describe = "area 9.0");
  assert (r#area = 6.)          (* r itself is unchanged. *)
```

`describe` was written in `shape`, before any `area` existed. Because of late
binding, `self#area` in it runs the code of whatever object it finds itself in.

### 7.6 The Direct Object-Oriented Attempt

The plan is one class for each kind of expression and one method for each
operation, so that a new kind of expression is simply a new class. The class
parameter `'lang` plays the role that the type parameter `'a` played in
Section 7.3: it is the type of objects of the completed language.

An object cannot look inside another object. Where the variant-based
evaluators pattern-match on the result of a recursive call, an object can only
send it a message. That is why the lambda-expressions need two helper methods
besides `eval`:

- `apply arg fallback` asks an evaluated function part to reduce itself with
  the argument `arg`. Only an abstraction can; every other object answers by
  calling `fallback`.
- `rename v1 v2` renames the free variable `v1`. The earlier evaluators put
  the renaming into the substitution, as a new variable term. A class does
  not know how to construct objects of the completed language `'lang`. It
  can only clone itself, unless it is handed a constructor function, as
  `operation` is below.

```ocaml env=sol3
type var_name = string

class virtual ['lang] evaluable =
object
  method virtual eval : (var_name * 'lang) list -> 'lang
  method virtual rename : var_name -> var_name -> 'lang
  method apply (_arg : 'lang) (fallback : unit -> 'lang) =
    fallback ()
end

class ['lang] var (v : var_name) =
object (self)  (* We name the current object `self`. *)
  inherit ['lang] evaluable
  val v = v
  method eval subst =
    try List.assoc v subst with Not_found -> self
  method rename v1 v2 =     (* Renaming: clone it if it matches. *)
    if v = v1 then {< v = v2 >} else self
end

class ['lang] abs (v : var_name) (body : 'lang) =
object (self)
  inherit ['lang] evaluable
  val v = v
  val body = body
  method eval subst =       (* We rename prior to evaluation, *)
    let v' = gensym () in   (* to a new name, to avoid capture. *)
    {< v = v'; body = (body#rename v v')#eval subst >}
  method rename v1 v2 =     (* Renaming the free variable v1: *)
    if v = v1 then self     (* if v = v1 then v1 is bound here, *)
    else {< body = body#rename v1 v2 >}  (* not free: no work. *)
  method apply arg _ =      (* Beta-reduction: arg for v in body *)
    body#eval [v, arg]
end

class ['lang] app (f : 'lang) (arg : 'lang) =
object (self)
  inherit ['lang] evaluable
  val f = f
  val arg = arg
  method eval subst =
    (* `apply` tells apart the case when f' is an abstraction
       (a beta-redex) from the case when it is not. *)
    let f' = f#eval subst in
    let arg' = arg#eval subst in
    f'#apply arg' (fun () -> {< f = f'; arg = arg' >})
  method rename v1 v2 =
    (* Cloning makes the result a 'lang, not just a 'lang app. *)
    {< f = f#rename v1 v2; arg = arg#rename v1 v2 >}
end

(* Tying the knot for the type. *)
type evaluable_t = evaluable_t evaluable
let new_var1 v : evaluable_t = new var v
let new_abs1 v (body : evaluable_t) : evaluable_t = new abs v body
let new_app1 (f : evaluable_t) (arg : evaluable_t) : evaluable_t =
  new app f arg

let test1 = new_app1 (new_abs1 "x" (new_var1 "x")) (new_var1 "y")
let e_test1 = test1#eval []
```

`apply` is sent to the *evaluated* function part `f'`, so a function position
that is itself an application is handled.

Now the arithmetic. Addition must ask its evaluated arguments "are you a
number, and which?", which is one more helper method, `compute`. The existing
lambda-expression classes do not have it. They have to be upgraded with a mixin
that supplies a default answer, and the upgraded classes replace the old ones:

```ocaml env=sol3
class virtual compute_mixin = object
  method compute : int option = None
end

class ['lang] var_c v = object
  inherit ['lang] var v
  inherit compute_mixin
end

class ['lang] abs_c v body = object
  inherit ['lang] abs v body
  inherit compute_mixin
end

class ['lang] app_c f arg = object
  inherit ['lang] app f arg
  inherit compute_mixin
end

class ['lang] num (i : int) =
object (self)
  inherit ['lang] evaluable
  val i = i
  method eval _subst = self
  method rename _ _ = self
  method compute = Some i
end

class virtual ['lang] operation
    (num_inst : int -> 'lang) (n1 : 'lang) (n2 : 'lang) =
object (self)
  inherit ['lang] evaluable
  val n1 = n1
  val n2 = n2
  method eval subst =
    let self' = {< n1 = n1#eval subst; n2 = n2#eval subst >} in
    (* The class cannot build a 'lang number itself:
       it is given a constructor function. *)
    match self'#compute with
    | Some i -> num_inst i
    | _ -> self'
  method rename v1 v2 =
    {< n1 = n1#rename v1 v2; n2 = n2#rename v1 v2 >}
end

class ['lang] add num_inst n1 n2 =
object
  inherit ['lang] operation num_inst n1 n2
  method compute =
    match n1#compute, n2#compute with
    | Some i1, Some i2 -> Some (i1 + i2)
    | _ -> None
end

class ['lang] mult num_inst n1 n2 =
object
  inherit ['lang] operation num_inst n1 n2
  method compute =
    match n1#compute, n2#compute with
    | Some i1, Some i2 -> Some (i1 * i2)
    | _ -> None
end

class virtual ['lang] computable =
object
  inherit ['lang] evaluable
  inherit compute_mixin
end

type computable_t = computable_t computable
type c = computable_t                (* A shorter name. *)
let new_var2 v : c = new var_c v
let new_abs2 v (body : c) : c = new abs_c v body
let new_app2 (f : c) (arg : c) : c = new app_c f arg
let new_num2 i : c = new num i
let new_add2 (n1 : c) (n2 : c) : c = new add new_num2 n1 n2
let new_mult2 (n1 : c) (n2 : c) : c = new mult new_num2 n1 n2
```

We cannot compare objects structurally, so the checks observe results through
`compute`:

```ocaml env=sol3
let id = new_abs2 "x" (new_var2 "x")
let poly x = new_add2 (new_mult2 (new_num2 3) x) (new_num2 1)

let () =
  let value e = (e#eval [])#compute in
  let x = new_var2 "x" and seven = new_num2 7 in
  assert (value (new_app2 id seven) = Some 7);
  assert (value (new_app2 (new_app2 id id) seven) = Some 7);
  assert (((poly x)#eval ["x", new_num2 2])#compute = Some 7);
  assert (value (new_app2 (new_abs2 "x" (poly x)) (new_num2 2))
          = Some 7);
  assert (value (poly x) = None)
```

There is no sixth check, because there is no `freevars`. Adding it means adding
a virtual method to `evaluable` and an implementation to every class above.

**Against the requirements.** New cases are new classes, as promised. The other
axis is closed:

- A new operation cannot be added without modifying old code: the abstract
  class and all concrete classes need the new method. Even a new *case* forced
  an upgrade of the old classes here, because arithmetic needed `compute` from
  them.
- Functions written for a broader language cannot handle values of a narrower
  one: an `evaluable_t` is not a `computable_t`.
- There is no deep pattern matching. Each question about the shape of a
  subterm becomes a helper method (`apply`, `compute`) present in all classes.

**Verdict.** Not a solution, and probably the worst approach for this kind of
recursive data: it gives one kind of extensibility and makes the other
impossible without editing.

### 7.7 The Visitor Pattern

The **visitor pattern** is an object-oriented technique that turns objects back
into variants with shallow pattern matching, that is, with dispatch on the kind
of a value. It exchanges the two kinds of extensibility: operations become easy
to add, and data variants hard.

Each data variant has a method `accept`. It takes a *visitor* object and calls
that visitor's method for its own kind: a variable calls `visitVar`, an
abstraction calls `visitAbs`. An operation is a visitor class with one `visit`
method for each variant, which are the branches of a `match`. Ordinary pattern
matching lets the function choose a branch by looking at the data; here the
data selects the branch by calling it.

```ocaml env=sol4
type 'visitor visitable = < accept : 'visitor -> unit >
(* The variants need to be visitable.
   We store the result of a computation as a side effect: it is
   difficult to keep the visitor type polymorphic and at the same
   time let the result type depend on the visitor. *)

type var_name = string

class ['visitor] var (v : var_name) =
object (self)  (* The 'visitor will determine the (sub)language *)
               (* to which a given var variant belongs. *)
  method v = v
  (* The visitor pattern inverts pattern matching:
     the variant selects the computation. *)
  method accept : 'visitor -> unit =
    fun visitor -> visitor#visitVar self
end
let new_var v = (new var v :> 'a visitable)

class ['visitor] abs (v : var_name) (body : 'visitor visitable) =
object (self)
  method v = v
  method body = body
  method accept : 'visitor -> unit =
    fun visitor -> visitor#visitAbs self
end
let new_abs v body = (new abs v body :> 'a visitable)

class ['visitor] app
  (f : 'visitor visitable) (arg : 'visitor visitable) =
object (self)
  method f = f
  method arg = arg
  method accept : 'visitor -> unit =
    fun visitor -> visitor#visitApp self
end
let new_app f arg = (new app f arg :> 'a visitable)

class virtual ['visitor] lambda_visit =
object
  method virtual visitVar : 'visitor var -> unit
  method virtual visitAbs : 'visitor abs -> unit
  method virtual visitApp : 'visitor app -> unit
end
```

The data classes are now small and know nothing about evaluation. The class
`lambda_visit` is the interface of all operations on lambda-expressions.

The evaluator is a visitor. It leaves its result in the reference `result`. As
in Section 7.6, it cannot pattern-match on that result to see whether it is an
abstraction. Instead it keeps notes in a mutable field: after every visit,
`beta_redex` holds the parameter and body of the result if the result is an
abstraction, and `None` otherwise. Every `visit` method, before it stores
its result, calls `self#forget` and then writes down what it knows. A term
taken from the substitution comes without notes, so `visitVar` visits it
again, with an empty substitution, to have them written.

```ocaml env=sol4
class ['visitor] eval_lambda
  (subst : (var_name * 'visitor visitable) list)
  (result : 'visitor visitable ref) =
object (self)
  inherit ['visitor] lambda_visit
  val mutable subst = subst
  val mutable beta_redex
    : (var_name * 'visitor visitable) option = None
  method private forget = beta_redex <- None
  method visitVar var =
    match List.assoc_opt var#v subst with
    | None -> self#forget; result := (var :> 'visitor visitable)
    | Some value ->   (* Visit the value again: learn its shape. *)
      let orig_subst = subst in
      subst <- [];
      value#accept self;
      subst <- orig_subst
  method visitAbs abs =
    let v' = gensym () in
    let orig_subst = subst in
    subst <- (abs#v, new_var v') :: subst;
    abs#body#accept self;
    let body' = !result in
    subst <- orig_subst;
    self#forget;
    beta_redex <- Some (v', body');
    result := new_abs v' body'
  method visitApp app =
    app#arg#accept self;
    let arg' = !result in
    app#f#accept self;  (* Visit f last: the notes describe f'. *)
    let f' = !result in
    match beta_redex with
    | Some (v', body') ->
      let orig_subst = subst in
      subst <- [v', arg'];
      body'#accept self;
      subst <- orig_subst
    | None -> self#forget; result := new_app f' arg'
end

class ['visitor] freevars_lambda (result : var_name list ref) =
object (self)
  inherit ['visitor] lambda_visit
  method visitVar var =
    result := var#v :: !result
  method visitAbs abs =
    (* Set aside what was collected outside the body, so that the
       binder filters only the occurrences in its own body. *)
    let outside = !result in
    result := [];
    abs#body#accept self;
    result := List.filter (fun v' -> v' <> abs#v) !result @ outside
  method visitApp app =
    app#arg#accept self; app#f#accept self
end

type lambda_visit_t = lambda_visit_t lambda_visit
type lambda_t = lambda_visit_t visitable

let eval1 (e : lambda_t) subst : lambda_t =
  let result = ref (new_var "") in
  e#accept (new eval_lambda subst result :> lambda_visit_t);
  !result

let freevars1 (e : lambda_t) =
  let result = ref [] in
  e#accept (new freevars_lambda result);
  !result

let test1 =
  (new_app (new_abs "x" (new_var "x")) (new_var "y") :> lambda_t)
let () =
  assert (freevars1 test1 = ["y"]);
  assert (freevars1 (eval1 test1 []) = ["y"]);
  let e = new_app (new_abs "x" (new_var "x")) (new_var "x") in
  assert (freevars1 e = ["x"])
```

Follow the calls for the small term `fun x -> y`. `eval1` sends `accept` to
the abstraction, which answers by calling `visitAbs` on the visitor. The
visitor renames the binder and sends `accept` to the body. The body is a
variable, so it answers with `visitVar`, and the visitor stores `y`, for
which the substitution has no entry, as the result. Back in `visitAbs`, the
visitor stores the rebuilt abstraction. Its free variable is still `y`:

```ocaml env=sol4
let () =
  let e = eval1 (new_abs "x" (new_var "y")) [] in
  assert (freevars1 e = ["y"])
```

![The calls made while `eval1` evaluates `fun x -> y`. An object answers `accept` by calling the `visit` method of its own kind (steps 2 and 4), so the data, not the function, chooses the branch. The result travels through the reference `result`.](ch7-visitor-dispatch.svg){.technical-figure}

`freevars_lambda` is a second operation, and it was added without touching
the data classes or the evaluator. That is the gain over Section 7.6.

The arithmetic sub-language has its own data classes and its own visitor
interface. Its evaluator keeps a note of the same kind, `num_redex`, telling
whether the latest result is a number. This sub-language has no variables of
its own; in the merged language they come from the lambda-expressions.

```ocaml env=sol4
class ['visitor] num (i : int) =
object (self)
  method i = i
  method accept : 'visitor -> unit =
    fun visitor -> visitor#visitNum self
end
let new_num i = (new num i :> 'a visitable)

class virtual ['visitor] operation
  (arg1 : 'visitor visitable) (arg2 : 'visitor visitable) =
object
  method arg1 = arg1
  method arg2 = arg2
end

class ['visitor] add arg1 arg2 =
object (self)
  inherit ['visitor] operation arg1 arg2
  method accept : 'visitor -> unit =
    fun visitor -> visitor#visitAdd self
end
let new_add arg1 arg2 = (new add arg1 arg2 :> 'a visitable)

class ['visitor] mult arg1 arg2 =
object (self)
  inherit ['visitor] operation arg1 arg2
  method accept : 'visitor -> unit =
    fun visitor -> visitor#visitMult self
end
let new_mult arg1 arg2 = (new mult arg1 arg2 :> 'a visitable)

class virtual ['visitor] expr_visit =
object
  method virtual visitNum : 'visitor num -> unit
  method virtual visitAdd : 'visitor add -> unit
  method virtual visitMult : 'visitor mult -> unit
end

class ['visitor] eval_expr (result : 'visitor visitable ref) =
object (self)
  inherit ['visitor] expr_visit
  val mutable num_redex : int option = None
  method private forget = num_redex <- None
  method visitNum num =
    self#forget;
    num_redex <- Some num#i;
    result := (num :> 'visitor visitable)
  method private visitOperation new_e op e =
    e#arg1#accept self;
    let arg1' = !result and i1 = num_redex in
    e#arg2#accept self;
    let arg2' = !result and i2 = num_redex in
    self#forget;
    match i1, i2 with
    | Some i1, Some i2 ->
      num_redex <- Some (op i1 i2);
      result := new_num (op i1 i2)
    | _ -> result := new_e arg1' arg2'
  method visitAdd add = self#visitOperation new_add ( + ) add
  method visitMult mult = self#visitOperation new_mult ( * ) mult
end

class ['visitor] freevars_expr (_result : var_name list ref) =
object (self)
  inherit ['visitor] expr_visit
  method visitNum _ = ()
  method visitAdd add =
    add#arg1#accept self; add#arg2#accept self
  method visitMult mult =
    mult#arg1#accept self; mult#arg2#accept self
end

type expr_visit_t = expr_visit_t expr_visit
type expr_t = expr_visit_t visitable

let eval2 (e : expr_t) : expr_t =
  let result = ref (new_num 0) in
  e#accept (new eval_expr result);
  !result

let test2 : expr_t =
  new_add (new_mult (new_num 3) (new_num 3)) (new_num 1)
```

The merged language is obtained by multiple inheritance. Its visitor interface
inherits both interfaces, and its evaluator inherits both evaluators:

```ocaml env=sol4
class virtual ['visitor] lexpr_visit =
object
  inherit ['visitor] lambda_visit
  inherit ['visitor] expr_visit
end

class ['visitor] eval_lexpr subst result =
object
  inherit ['visitor] eval_expr result as arith
  inherit ['visitor] eval_lambda subst result as lambda
  method! private forget = arith#forget; lambda#forget
end

class ['visitor] freevars_lexpr result =
object
  inherit ['visitor] freevars_expr result
  inherit ['visitor] freevars_lambda result
end

type lexpr_visit_t = lexpr_visit_t lexpr_visit
type lexpr_t = lexpr_visit_t visitable

let eval3 (e : lexpr_t) subst : lexpr_t =
  let result = ref (new_num 0) in
  e#accept (new eval_lexpr subst result);
  !result

let freevars3 (e : lexpr_t) =
  let result = ref [] in
  e#accept (new freevars_lexpr result);
  !result
```

Inheritance merges the methods of the two evaluators, and it keeps their
fields apart: `beta_redex` and `num_redex` are separate notes about one shared
`result`. Without help, visiting a variable would clear one note and leave a
stale number in the other. The single line of glue is the overridden `forget`.
Since `self#forget` is late-bound, every inherited `visit` method now clears
both notes.

To observe results we write one more operation, directly as an object:

```ocaml env=sol4
let as_num (e : lexpr_t) =
  let result = ref None in
  e#accept (object
    method visitVar _ = ()
    method visitAbs _ = ()
    method visitApp _ = ()
    method visitNum n = result := Some n#i
    method visitAdd _ = ()
    method visitMult _ = ()
  end);
  !result

let id = new_abs "x" (new_var "x")
let poly x = new_add (new_mult (new_num 3) x) (new_num 1)

let () =
  let value e = as_num (eval3 e []) in
  let x = new_var "x" and seven = new_num 7 in
  assert (value (new_app id seven) = Some 7);
  assert (value (new_app (new_app id id) seven) = Some 7);
  assert (as_num (eval3 (poly x) ["x", new_num 2]) = Some 7);
  assert (value (new_app (new_abs "x" (poly x)) (new_num 2))
          = Some 7);
  assert (value (poly x) = None);
  assert (freevars3 (new_app id x) = ["x"]);
  assert (value (test2 :> lexpr_t) = Some 10)
```

The last line uses an old arithmetic value in the merged language, after an
explicit coercion. Two more checks concern the notes. A function that arrives
through a variable must still be applied, and a sum that contains an
abstraction must not be mistaken for one:

```ocaml env=sol4
let () =
  let apply_to_7 =
    new_abs "f" (new_app (new_var "f") (new_num 7)) in
  assert (as_num (eval3 (new_app apply_to_7 id) []) = Some 7);
  let stuck = new_app (new_add id (new_num 1)) (new_num 2) in
  assert (as_num (eval3 stuck []) = None)
```

**Against the requirements.** The visitor pattern moves the difficulty to the
other axis and softens it:

- A new operation is a new visitor class; nothing old changes.
- A new data variant needs a new visitor interface with one more `visit`
  method. Existing visitors are reused by inheritance, not edited, and a
  visitor that lacks a `visit` method is rejected by the type checker, so
  static safety is kept.
- The code is much heavier than pattern matching, and matching is shallow:
  dispatch looks at the outermost constructor only, and any deeper question
  needs mutable notes like `beta_redex`.
- Results travel through side effects, and merged visitors need glue for
  their separate state.

**Verdict.** A poor solution. It is better than the approaches seen so far,
and worse than the ones that follow.

### 7.8 Polymorphic Variants

**Polymorphic variants**, mentioned in passing in Chapter 1, are variants
whose tags are not declared in advance and do not belong to any one type. A tag is written with a backtick, and its
type is inferred from how it is used:

```ocaml env=pv_intro
# `Num 3;;
- : [> `Num of int ] = `Num 3
# let describe = function `Num n -> string_of_int n | `Neg -> "-";;
val describe : [< `Neg | `Num of int ] -> string = <fun>
```

The signs in these types say in which direction a type is open:

- ``[> `Num of int]`` means "these tags or more": the value `` `Num 3 `` can
  be used wherever `` `Num `` is among the accepted tags.
- ``[< `Neg | `Num of int]`` means "these tags or fewer": `describe` handles
  two tags and accepts any value built from a subset of them.
- No sign means a closed type with exactly the listed tags.

Polymorphic variants are to ordinary variants what objects are to records.
Both allow open types and subtyping, and both let different types share
components. Objects generalize products and polymorphic variants generalize
sums, the two ways of combining types from Chapter 2, and so their behaviors
are mirror images. An object type is a subtype when it has
*more* methods; a polymorphic variant type is a subtype when it has *fewer*
tags.

Because distinct types can share tags, sub-languages can overlap and be
combined without wrapping. Here is the idea at the smallest scale, with numbers
and addition as the base language and negation as the extension. The recursion
is an argument of the base cases, so that an extension can decide where
recursive calls go. This arrangement is called **open recursion**.

```ocaml env=poly
let eval_base recur = function
  | `Number n -> n
  | `Add (a, b) -> let x = recur a in let y = recur b in x +. y

let rec eval = function
  | (`Number _ | `Add _) as e -> eval_base eval e
  | `Neg e -> -. eval e

let () = assert (eval (`Add (`Number 2., `Neg (`Number 3.))) = -1.)
```

The extended evaluator passes *itself* to the base cases, so a negation may
occur below an old addition. Had we closed the recursion over the base
evaluator alone, with `let rec eval_old e = eval_base eval_old e`, the type of
`eval_old` would admit only numbers and additions, and a term with a negation
inside an addition would be rejected at compile time. The type inferred for
`eval` admits these three tags and no others. A fourth tag needs another
dispatcher, and the compiler checks that each dispatcher covers its tags.

Now the full running example.

```ocaml env=sol5
type var = [`Var of string]

let eval_var sub (`Var s as v : var) =
  try List.assoc s sub with Not_found -> v

type 'a lambda =
  [`Var of string | `Abs of string * 'a | `App of 'a * 'a]

let eval_lambda eval_rec subst : 'a lambda -> 'a = function
  | #var as v -> eval_var subst v  (* We could leave the type *)
  | `App (l1, l2) ->               (* open, not close it. *)
    let l2' = eval_rec subst l2 in
    (match eval_rec subst l1 with
     | `Abs (s, body) -> eval_rec [s, l2'] body
     | l1' -> `App (l1', l2'))
  | `Abs (s, l1) ->
    let s' = gensym () in
    `Abs (s', eval_rec ((s, `Var s') :: subst) l1)

let freevars_lambda freevars_rec : 'a lambda -> 'b = function
  | `Var v -> [v]
  | `App (l1, l2) -> freevars_rec l1 @ freevars_rec l2
  | `Abs (s, l1) ->
    List.filter (fun v -> v <> s) (freevars_rec l1)

type lambda_t = lambda_t lambda

let rec eval1 subst e : lambda_t = eval_lambda eval1 subst e
let rec freevars1 (e : lambda_t) = freevars_lambda freevars1 e

let test1 = (`App (`Abs ("x", `Var "x"), `Var "y") :> lambda_t)
let () =
  assert (eval1 [] test1 = `Var "y");
  assert (freevars1 test1 = ["y"])
```

The type `'a lambda` again has a parameter for the completed language, and the
functions a parameter for the completed function. What has gone is the
tagging: the knot for the type is the plain recursive abbreviation
`type lambda_t = lambda_t lambda`, with no constructor, and there is no `wrap`
or `unwrap`. The pattern `#var` abbreviates all the tags of the type `var`, and
there is no catch-all case: the matches are exhaustive and checked.

The arithmetic sub-language shares the tag `` `Var `` with the
lambda-expressions:

```ocaml env=sol5
type 'a expr =
  [ `Var of string | `Num of int
  | `Add of 'a * 'a | `Mult of 'a * 'a ]

let map_expr (f : _ -> 'a) : 'a expr -> 'a = function
  | #var as v -> v
  | `Num _ as n -> n
  | `Add (e1, e2) -> `Add (f e1, f e2)
  | `Mult (e1, e2) -> `Mult (f e1, f e2)

let eval_expr eval_rec subst (e : 'a expr) : 'a =
  (* Here and elsewhere we could factor out the sub-language
     of variables. *)
  match map_expr (eval_rec subst) e with
  | #var as v -> eval_var subst v
  | `Add (`Num m, `Num n) -> `Num (m + n)
  | `Mult (`Num m, `Num n) -> `Num (m * n)
  | e -> e

let freevars_expr freevars_rec : 'a expr -> 'b = function
  | `Var v -> [v]
  | `Num _ -> []
  | `Add (e1, e2) | `Mult (e1, e2) ->
    freevars_rec e1 @ freevars_rec e2

type expr_t = expr_t expr

let rec eval2 subst e : expr_t = eval_expr eval2 subst e
let rec freevars2 (e : expr_t) = freevars_expr freevars2 e

let test2 = (`Add (`Mult (`Num 3, `Var "x"), `Num 1) : expr_t)
let () =
  assert (eval2 ["x", `Num 2] test2 = `Num 7);
  assert (freevars2 test2 = ["x"])
```

The catch-all `| e -> e` in `eval_expr` is not a hole in the type checking: it
covers the remaining shapes of the closed type `'a expr`, namely sums and
products that did not turn into numbers.

The merged type is the union of the two, written by listing them. The
dispatcher uses the `#` patterns, and a shared tag goes to the first branch
that lists it:

```ocaml env=sol5
type 'a lexpr = ['a lambda | 'a expr]

let eval_lexpr eval_rec subst : 'a lexpr -> 'a = function
  | #lambda as x -> eval_lambda eval_rec subst x
  | #expr as x -> eval_expr eval_rec subst x

let freevars_lexpr freevars_rec : 'a lexpr -> 'b = function
  | #lambda as x -> freevars_lambda freevars_rec x
  | #expr as x -> freevars_expr freevars_rec x

type lexpr_t = lexpr_t lexpr

let rec eval3 subst e : lexpr_t = eval_lexpr eval3 subst e
let rec freevars3 (e : lexpr_t) = freevars_lexpr freevars3 e

let id = `Abs ("x", `Var "x")
let poly x = `Add (`Mult (`Num 3, x), `Num 1)

let () =
  assert (eval3 [] (`App (id, `Var "y")) = `Var "y");
  assert (eval3 [] (`App (`App (id, id), `Num 7)) = `Num 7);
  assert (eval3 ["x", `Num 2] (poly (`Var "x")) = `Num 7);
  assert (eval3 [] (`App (`Abs ("x", poly (`Var "x")), `Num 2))
          = `Num 7);
  assert (eval3 [] (poly (`Var "x")) = poly (`Var "x"));
  assert (freevars3 (`App (id, `Var "x")) = ["x"])

let () =                   (* Old values in the merged language. *)
  assert (eval3 ["x", `Num 2] (test2 :> lexpr_t) = `Num 7);
  assert (freevars3 (test2 :> lexpr_t) = ["x"])
```

The last two lines use a value of the arithmetic language as a value of the
merged language. The coercion `(test2 :> lexpr_t)` costs nothing at run time: it
only asks the type checker to verify that `expr_t` is a subtype of `lexpr_t`.

**Against the requirements.** This is the first encoding that meets all of
requirements 1 to 4. Its costs are comparatively small:

- Type annotations are needed more often than with ordinary variants.
- The recursive knot must be tied for types, as in
  `type lambda_t = lambda_t lambda`, and separately for functions. At the
  function level an eta-expansion is sometimes required, such as writing
  `let rec eval1 subst e = ...` with its arguments spelled out, because OCaml
  restricts recursive definitions of values that are not syntactically
  functions.
- There can be a slight time cost compared with the visitor pattern: one more
  dispatch at each level where sub-languages are merged.

**Verdict.** A flexible and concise solution, the second best in our list.

### 7.9 Polymorphic Variants with Recursive Modules

The remaining clutter of Section 7.8 is the knot-tying: the type parameter
`'a` and the function argument `eval_rec` that thread through every definition.
Recursive modules can do this bookkeeping for us. Each sub-language becomes a
functor that takes the completed language as a module `X`, and the knot is
tied by a recursive module definition, `module rec`.

What should the functor require of `X.exp`, the type of completed terms? It
must contain at least our tags, so that we can build and match them, and it
may contain more, which we do not know. Such a requirement is expressed with a
**private row type**. Think of an open type such as
``[> `Int of int | `String of string]`` as having a *row variable* for the
unknown remaining tags:

```text
[`Int of int | `String of string | 'row]
```

A private row type abstracts over that variable:

```text
type t = private [> `Int of int | `String of string]
```

Code that sees this declaration knows that `t` has at least the two tags, can
build values with them and must be prepared for others when matching. (The
actual formalization of private row types is more involved.)

```ocaml env=sol6
type var = [`Var of string]

let eval_var subst (`Var s as v : var) =
  try List.assoc s subst with Not_found -> v

type 'a lambda =
  [`Var of string | `Abs of string * 'a | `App of 'a * 'a]

module type Eval =
sig type exp val eval : (string * exp) list -> exp -> exp end

module LF (X : Eval with type exp = private [> 'a lambda] as 'a) =
struct
  type exp = X.exp lambda

  let eval subst : exp -> X.exp = function
    | #var as v -> eval_var subst v
    | `App (l1, l2) ->
      let l2' = X.eval subst l2 in
      (match X.eval subst l1 with
       | `Abs (s, body) -> X.eval [s, l2'] body
       | l1' -> `App (l1', l2'))
    | `Abs (s, l1) ->
      let s' = gensym () in
      `Abs (s', X.eval ((s, `Var s') :: subst) l1)
end
module rec Lambda : (Eval with type exp = Lambda.exp lambda) =
  LF (Lambda)

module type FreeVars =
sig type exp val freevars : exp -> string list end

module LFVF
  (X : FreeVars with type exp = private [> 'a lambda] as 'a) =
struct
  type exp = X.exp lambda

  let freevars : exp -> 'b = function
    | `Var v -> [v]
    | `App (l1, l2) -> X.freevars l1 @ X.freevars l2
    | `Abs (s, l1) ->
      List.filter (fun v -> v <> s) (X.freevars l1)
end
module rec LambdaFV :
  (FreeVars with type exp = LambdaFV.exp lambda) = LFVF (LambdaFV)

let test1 = (`App (`Abs ("x", `Var "x"), `Var "y") : Lambda.exp)
let () =
  assert (Lambda.eval [] test1 = `Var "y");
  assert (LambdaFV.freevars test1 = ["y"])
```

Read the functor header `X : Eval with type exp = private [> 'a lambda] as 'a`
as: the completed language has an evaluator, and its terms include at least
the lambda-expressions over those same terms. In the body, the evaluator is
written almost as in Section 7.8, with `X.eval` where `eval_rec` used to be.
The line `module rec Lambda : ... = LF (Lambda)` says that the
lambda-expressions on their own are a completed language.

The two operations are separate functors, so `freevars` was added without
touching `LF`. The arithmetic sub-language defines both at once, to show that
this is possible too:

```ocaml env=sol6
type 'a expr =
  [ `Var of string | `Num of int
  | `Add of 'a * 'a | `Mult of 'a * 'a ]

module type Operations =
sig include Eval include FreeVars with type exp := exp end

module EF
  (X : Operations with type exp = private [> 'a expr] as 'a) =
struct
  type exp = X.exp expr

  let map_expr f = function
    | #var as v -> v
    | `Num _ as n -> n
    | `Add (e1, e2) -> `Add (f e1, f e2)
    | `Mult (e1, e2) -> `Mult (f e1, f e2)

  let eval subst (e : exp) : X.exp =
    match map_expr (X.eval subst) e with
    | #var as v -> eval_var subst v
    | `Add (`Num m, `Num n) -> `Num (m + n)
    | `Mult (`Num m, `Num n) -> `Num (m * n)
    | e -> e

  let freevars : exp -> 'b = function
    | `Var v -> [v]
    | `Num _ -> []
    | `Add (e1, e2) | `Mult (e1, e2) ->
      X.freevars e1 @ X.freevars e2
end
module rec Expr : (Operations with type exp = Expr.exp expr) =
  EF (Expr)

let test2 = (`Add (`Mult (`Num 3, `Var "x"), `Num 1) : Expr.exp)
let () =
  assert (Expr.eval ["x", `Num 2] test2 = `Num 7);
  assert (Expr.freevars test2 = ["x"])
```

Merging applies the three functors to the same completed language and
dispatches:

```ocaml env=sol6
type 'a lexpr = ['a lambda | 'a expr]

module LEF
  (X : Operations with type exp = private [> 'a lexpr] as 'a) =
struct
  type exp = X.exp lexpr
  module LambdaX = LF (X)
  module LambdaFVX = LFVF (X)
  module ExprX = EF (X)

  let eval subst : exp -> X.exp = function
    | #LambdaX.exp as x -> LambdaX.eval subst x
    | #ExprX.exp as x -> ExprX.eval subst x

  (* #lambda or #LambdaX.exp, #expr or #ExprX.exp: both work. *)
  let freevars : exp -> 'b = function
    | #lambda as x -> LambdaFVX.freevars x
    | #expr as x -> ExprX.freevars x
end
module rec LExpr : (Operations with type exp = LExpr.exp lexpr) =
  LEF (LExpr)

let id = `Abs ("x", `Var "x")
let poly x = `Add (`Mult (`Num 3, x), `Num 1)

let () =
  assert (LExpr.eval [] (`App (id, `Var "y")) = `Var "y");
  assert (LExpr.eval [] (`App (`App (id, id), `Num 7)) = `Num 7);
  assert (LExpr.eval ["x", `Num 2] (poly (`Var "x")) = `Num 7);
  assert
    (LExpr.eval [] (`App (`Abs ("x", poly (`Var "x")), `Num 2))
     = `Num 7);
  assert (LExpr.eval [] (poly (`Var "x")) = poly (`Var "x"));
  assert (LExpr.freevars (`App (id, `Var "x")) = ["x"])

let () =                   (* Old values in the merged language. *)
  assert (LExpr.eval ["x", `Num 2] (test2 :> LExpr.exp) = `Num 7);
  assert (LExpr.freevars (test2 :> LExpr.exp) = ["x"])
```

![The recursive-module solution as a wiring diagram. The three functors inside `LEF` all receive the same parameter `X` and send their subterms to it. `module rec` feeds the result of `LEF` back in as that parameter, which ties the knot for the types and for the functions at once.](ch7-recursive-knot.svg){.technical-figure}

**Against the requirements.** As in Section 7.8, requirements 1 to 4 are met,
and the functions no longer carry the recursion as an argument. What remains:

- We still tie the knot for types, in the functor headers:
  `private [> 'a lambda] as 'a`.
- There can be slight time costs from the functors and from the dispatch where
  sub-languages are merged.
- The types involved are advanced: private rows, recursive modules, and
  signatures with destructive substitution (`with type exp := exp`).

**Verdict.** A clean solution, and the best in our list. Each sub-language
is a functor of what it needs from the whole, and each operation can live in
its own functor.

### 7.10 Extensible GADTs: Strong Typing, Same Non-Solution

None of the encodings so far addresses requirement 5. Every term has the same
type, so nothing stops us from writing the sum of a function and a number; our
evaluators leave such a term stuck. To let the type checker reject it, the type
of an expression must say what kind of value the expression produces.

Chapter 4 did exactly that with a generalized algebraic data type, whose type
index records what an expression evaluates to. Recall its typed expressions
and their evaluator:

```ocaml env=typed
type _ exp =
  | Number : float -> float exp
  | Add : float exp * float exp -> float exp
  | Less : float exp * float exp -> bool exp
  | If : bool exp * 'a exp * 'a exp -> 'a exp

let rec eval : type a. a exp -> a = function
  | Number n -> n
  | Add (a, b) -> eval a +. eval b
  | Less (a, b) -> eval a < eval b
  | If (condition, yes, no) ->
    if eval condition then eval yes else eval no

let () =
  let test = Less (Number 1., Number 2.) in
  assert (eval (If (test, Number 3., Number 4.)) = 3.)
```

`Add (Less ..., ...)` is a type error, and `eval` returns a plain `float` or
`bool` with no tag to inspect. Chapter 10 returns to GADTs and uses one to
give each effect operation the type of its result.

This type `exp` is closed. Its evaluator lists all four cases, and a
fifth constructor means editing it, which is the position of the closed variant
of Section 7.2. OCaml's extensible variant types (Section 7.4) can be GADTs
too. Does combining the two features, extensible *and* typed, solve the
expression problem?

Almost, but not quite. Extensible GADTs give stronger compile-time guarantees
for each constructor, but OCaml still cannot check exhaustiveness for an open
type, so every pattern match still requires a catch-all case.

#### Syntax and Type Precision

We declare an extensible GADT with `type _ expr = ..`, where `_` is the type
parameter that each constructor fills in:

```ocaml env=sol7
(* Extensible GADT: ['a expr] is an expression that evaluates
   to a value of type ['a]. *)
type _ expr = ..

(* Arithmetic sub-language: all constructors produce [int]. *)
type _ expr +=
  | Num : int -> int expr
  | Add : int expr * int expr -> int expr
  | Mul : int expr * int expr -> int expr
```

With plain extensible variants (`type expr = ..`) all constructors share the
one unindexed type `expr`. Here `Num 3 : int expr` and `Add (...) : int expr`,
so the compiler can statically tell integer expressions from expressions of
other types.

Later we extend the type with a Boolean sub-language. It includes a
**cross-type** constructor `Gt`, whose subexpressions are `int expr` but whose
result is a `bool expr`:

```ocaml env=sol7
type _ expr +=
  | Bool : bool -> bool expr
  | And  : bool expr * bool expr -> bool expr
  | Not  : bool expr -> bool expr
  | Gt   : int expr * int expr -> bool expr
```

#### Typed Evaluation with Required Catch-All

The evaluator is written as for the closed GADT, with one addition:

```ocaml env=sol7
let rec eval_arith : type a. a expr -> a = function
  | Num n        -> n
  | Add (e1, e2) -> eval_arith e1 + eval_arith e2
  | Mul (e1, e2) -> eval_arith e1 * eval_arith e2
  | _            -> failwith "eval_arith: unhandled constructor"
  (* ^^^ Required because [_ expr] is extensible: the compiler
     cannot verify that all constructors are covered. *)
```

```ocaml env=sol7
# eval_arith (Add (Mul (Num 3, Num 4), Num 2));;
- : int = 14
```

The catch-all cannot be the refutation clause `_ -> .` that Chapter 4 used to
state that no other constructor builds a value of the matched type. For an
extensible type the checker cannot verify that claim, since a later
`type _ expr += ...` may add an `int expr` constructor of its own. OCaml
rejects the clause with "This match case could not be refuted". Leaving the
catch-all out instead draws the warning that the match is not exhaustive,
with the example `*extension*` for the constructors yet to come.

The constructor `Gt` benefits directly from the type precision. Since
`e1 : int expr`, the call `eval_arith e1` has type `int`, with no wrapping or
unwrapping. With plain extensible variants a recursive call returns an `expr`,
and we need another pattern match to extract the integer from it:

```ocaml env=sol7
let rec eval_bool : type a. a expr -> a = function
  | Bool b       -> b
  | And (e1, e2) -> eval_bool e1 && eval_bool e2
  | Not e        -> not (eval_bool e)
  | Gt (e1, e2)  -> eval_arith e1 > eval_arith e2
  (* ^^^ eval_arith e1 : int and eval_arith e2 : int,
     known at compile time. *)
  | _            -> failwith "eval_bool: unhandled constructor"
```

```ocaml env=sol7
# eval_bool (Gt (Add (Num 2, Num 3), Num 4));;
- : bool = true
```

#### Handler Composition with Open Recursion

A separate evaluator for each sub-language works only while constructors stay
within their own sub-language. `eval_bool` could call `eval_arith` because the
Boolean language was written later and knows the arithmetic one. For a
*composed* evaluator of an extended language we face the knot-tying problem of
Section 7.4 again. The pattern discussed in an
[OCaml Discuss thread](https://discuss.ocaml.org/t/best-approach-for-implementing-open-recursion-over-extensible-types/11678)
composes partial *layers*. Each layer handles its own constructors and
declines the others:

```ocaml env=sol7
(* A composed evaluator has a universally polymorphic [eval] field,
   so that one value handles expressions of any type index. *)
type eval_chain = { eval : 'a. 'a expr -> 'a }

(* A layer handles some constructors ([Some result])
   or delegates ([None]). *)
type eval_layer =
  { layer : 'a. eval_chain -> 'a expr -> 'a option }
```

These are records because of a typing restriction. As Chapter 4 explained,
only `let`-bound names are generalized: a function parameter such as
`eval_rec` has a single type inside the function that receives it,
`int expr -> int` or `bool expr -> bool`, not both. A record field declared
with `'a.` is polymorphic in itself, so the same `chain.eval` can be applied
to an `int expr` and to a `bool expr` inside one layer:

```ocaml env=sol7
let arith_layer = {
  layer =
    fun (type a) (chain : eval_chain) (e : a expr) : a option ->
    match e with
    | Num n        -> Some n
    | Add (e1, e2) -> Some (chain.eval e1 + chain.eval e2)
    | Mul (e1, e2) -> Some (chain.eval e1 * chain.eval e2)
    | _            -> None }

let bool_layer = {
  layer =
    fun (type a) (chain : eval_chain) (e : a expr) : a option ->
    match e with
    | Bool b       -> Some b
    | And (e1, e2) -> Some (chain.eval e1 && chain.eval e2)
    | Not e        -> Some (not (chain.eval e))
    | Gt (e1, e2)  -> Some (chain.eval e1 > chain.eval e2)
    (* ^^^ chain.eval : 'b. 'b expr -> 'b,
       so chain.eval e1 : int *)
    | _            -> None }
```

`build_eval` ties the knot of the open recursion through a mutable reference.
`chain` is set to the fully composed evaluator once that has been built, so
every call on a subexpression goes through all registered layers:

```ocaml env=sol7
let build_eval (layers : eval_layer list) : eval_chain =
  let chain : eval_chain ref =
    ref { eval = fun _ ->
            failwith "build_eval: not yet initialised" } in
  let full_eval : type a. a expr -> a = fun e ->
    match List.find_map (fun l -> l.layer !chain e) layers with
    | Some v -> v
    | None   ->
      failwith "build_eval: no handler for this constructor"
  in
  chain := { eval = full_eval };
  { eval = full_eval }
```

```ocaml env=sol7
let combined = build_eval [arith_layer; bool_layer]
```

```ocaml env=sol7
# combined.eval (Gt (Add (Num 2, Num 3), Num 4));;
- : bool = true
# combined.eval (Mul (Add (Num 3, Num 4), Num 2));;
- : int = 14
```

The same code is in `chapter7/ExtGADT.ml`, as a file compiled on its own.

#### Why This Is Still a Non-Solution

Add a constructor in a new module, and no warning appears in `arith_layer` or
in `bool_layer`. Their catch-all cases silently decline it:

```ocaml env=sol7
type _ expr += Str : string -> string expr
```

```ocaml env=sol7
# combined.eval (Str "hello");;
Exception: Failure "build_eval: no handler for this constructor".
```

**Against the requirements.** Typed results, requirement 5, are met. For the
rest:

- **No exhaustiveness checking.** This is the core penalty of Section 7.4
  again. At least the failure policy here is an exception and not a silently
  wrong answer.
- **Separate evaluators are not composable without boilerplate.** The
  `build_eval` infrastructure is not trivial, and it must be replicated for
  each operation (Exercise 14).
- **The untyped lambda-expressions do not fit.** The running example of the
  earlier sections has `App` and `Abs` in one uniform type. Fitting them into
  a typed GADT requires either a universal value type, such as
  `type value = VInt of int | VLam of (value -> value)`, or a typed lambda
  calculus whose index describes the variables in scope, which is considerably
  more complex.

To see the last point concretely, consider the most natural attempt:

```ocaml env=sol7_lambda
(* Attempt: lambda-expressions as an extensible GADT. *)
type _ expr = ..
type _ expr +=
  | Var : string -> 'a expr       (* What type has a variable? *)
  | Abs : string * 'b expr -> ('a -> 'b) expr     (* What is 'a? *)
  | App : ('a -> 'b) expr * 'a expr -> 'b expr
```

The declaration is accepted, and that is the problem. `Var "x"` has type
`'a expr` for *every* `'a`: it claims to produce an integer, a Boolean or a
function, as the context wishes, and carries no evidence about a binding of
that type. `Abs` likewise introduces a parameter of type `'a`, and nothing in
its payload relates `'a` to the occurrences of the variable in the body. An
evaluator `eval : 'a expr -> 'a` would have to produce a value of an arbitrary
type from the name `"x"`. Without a typed environment threaded through the
index of the GADT, it cannot be written.

**Verdict.** Not a solution, but with a stronger typing guarantee than plain
extensible variants: the constructors that *are* handled are type-safe without
run-time coercions. The penalty for unhandled constructors is the same.
Compared with polymorphic variants, extensible GADTs provide finer type
indices and give up exhaustiveness checking.

### 7.11 Final (Tagless) Representations

All the encodings so far represent a term as data and an operation as a
function that takes the data apart. A different idea is to represent a term
directly by what the operations do with it.

Recall the fold of Chapter 6. An algebra was a record with one function for
each constructor, and `fold` replaced each constructor of a tree by the
corresponding function. Suppose we skip the tree: write the term as calls to
the functions of an as yet unknown algebra. In OCaml the unknown algebra is a
module parameter:

```ocaml env=final
module type ARITH = sig
  type repr
  val number : float -> repr
  val add : repr -> repr -> repr
end

module Example (S : ARITH) = struct
  let value = S.add (S.number 2.) (S.number 3.)
end

module Evaluate = struct
  type repr = float
  let number x = x
  let add = ( +. )
end

module Print = struct
  type repr = string
  let number = string_of_float
  let add a b = "(+ " ^ a ^ " " ^ b ^ ")"
end

module Value = Example (Evaluate)
module Text = Example (Print)
let () = assert (Value.value = 5. && Text.value = "(+ 2. 3.)")
```

`Example` is the term `2 + 3`. It is a functor, and an operation is a module
it can be applied to. The style is called **final** because a term is
characterized by its interpretations and not by a data structure, and
**tagless** because no constructor tags are built or inspected.

A new operation is a new module, written without touching `Example`,
`Evaluate` or `Print`:

```ocaml env=final
module Size = struct
  type repr = int
  let number _ = 1
  let add a b = 1 + a + b
end

module Nodes = Example (Size)
let () = assert (Nodes.value = 3)
```

A new case is a larger signature. Old interpreters are extended by including
them, and old terms remain usable in the new setting, because a module with
more operations still matches `ARITH`:

```ocaml env=final
module type ARITH_NEG = sig
  include ARITH
  val neg : repr -> repr
end

module EvaluateNeg = struct
  include Evaluate
  let neg x = -. x
end

module PrintNeg = struct
  include Print
  let neg a = "(neg " ^ a ^ ")"
end

module Example2 (S : ARITH_NEG) = struct
  module Old = Example (S)    (* An old term, a new interpreter. *)
  let value = S.add Old.value (S.neg (S.number 1.))
end

module Value2 = Example2 (EvaluateNeg)
module Text2 = Example2 (PrintNeg)
let () =
  assert (Value2.value = 4.);
  assert (Text2.value = "(+ (+ 2. 3.) (neg 1.))")
```

**Against the requirements.** Both axes are open, old code is untouched and
separately compiled, mixing works in both directions, and static safety holds:
applying `Example2` to `Evaluate`, which has no `neg`, is a type error. Typed
results can be had as well, by giving `repr` a type parameter.

The cost lies elsewhere. A term is no longer a value that we can take apart. An
operation that needs to look at the shape of its arguments, such as our symbolic
evaluator asking whether a function part has become an abstraction, or a
simplifier matching two levels deep, must first choose a `repr` that records
enough structure. The simplest such choice is the syntax tree itself, and then
we are back to an encoding of data.

**Verdict.** A solution for operations that are folds, which covers many
interpreters and code generators. It is not a replacement for inspectable
syntax.

### 7.12 The Techniques Side by Side

Return to the table of Section 7.1, with its rows of kinds and columns of
operations, and ask of each technique the questions of that section. Can a
new row be written as new code? Can a new column? And when a cell is
forgotten, who notices?

![The table of Section 7.1 once for each technique, with a new row and a new column. A plus marks cells that are written as new code, an `e` marks cells for which old code is edited; "missed" says when a forgotten case is noticed. Only the closed variant and the objects require edits. Only the two extensible types postpone a missed case to run time.](ch7-verdict-grid.svg){.technical-figure}

The same comparison in words:

| Technique | Adding a case | Adding an operation | A forgotten case |
|----------------------|------------------------------|----------------------|------------------------|
| Closed variant (7.2) | Edit the type and every match | A new function | Compile-time warning |
| Variants with tags and parameters (7.3) | A new type and new functions; tags to wrap and unwrap | New functions | Compile-time warning inside each piece |
| Extensible variants (7.4) | `type expr += ...` anywhere | A new function with a catch-all | Silently takes the catch-all |
| Objects (7.6) | A new class | Edit every class | A class without the method is rejected |
| Visitors (7.7) | A new visitor interface; visitors extended by inheritance | A new visitor class | A visitor without the method is rejected |
| Polymorphic variants (7.8) | A new type that lists the old ones | New functions and a knot | Compile-time error or warning |
| Polymorphic variants with recursive modules (7.9) | A new functor | A new functor | Compile-time error or warning |
| Extensible GADTs (7.10) | `type _ expr += ...` with a result index | A new set of layers and a new knot | Exception at run time |
| Tagless-final modules (7.11) | A signature that includes the old one | A new module | A module without the function is rejected |

The rows are trade-offs more than a ranking. Three of the techniques support
both kinds of extension with little ceremony: extensible variants, extensible
GADTs and polymorphic variants. They differ in a three-way trade:

- **Exhaustiveness checking.** Only polymorphic variants provide it. With
  extensible variants and extensible GADTs, a new constructor is taken by the
  catch-all cases and shows up, if at all, at run time.
- **Type precision.** Extensible GADTs offer the finest guarantees: each
  constructor's result type is indexed, and the handled cases need no run-time
  coercions. Polymorphic variants give row-level precision, since a type
  records which tags may be present. Plain extensible variants make no
  type-level distinction between constructors.
- **Ease of separate compilation.** Extensible variants and GADTs extend
  across module boundaries with a plain `type t += ...`. Polymorphic variants
  with recursive modules require type-level knots across compilation units,
  which makes cross-module composition more intricate.

Which trade is right depends on the goal. A compiler whose passes are all
written by one team benefits most from closed variants and their warnings. A
library that others extend in ways its author cannot foresee may accept a
run-time failure policy in exchange for a simple extension mechanism, and a
program that loads extensions while running has no other choice. The rest of
the chapter builds exactly such a program, after a look at how expressions
come into being from text.

### 7.13 Parsing the Common Language

Every expression in this book so far was written as an OCaml value. Chapter 3
wrote a printer, from such a value to text. A **parser** goes the other way. We start with a parser for the
Chapter 3 language, written by hand for one fixed grammar.

The grammar is fully parenthesized, with the operator in front. That keeps
questions of precedence and associativity out of our first parser: the text
says explicitly how it nests.

```text
expression := number | identifier
            | "(" operator expression expression ")"
            | "(let" identifier expression expression ")"
operator   := "+" | "-" | "*" | "/"
```

For example, `(let x 3 (+ (* x 4) 2))` is the expression
`let x = 3 in x * 4 + 2`.

Parsing proceeds in three stages. First, the text is cut into *tokens*:
parentheses, and maximal runs of characters without spaces or parentheses.
`Sexp.tokens` of the expression project does this and returns an array of
strings. Second, the tokens are grouped into nested *forms*, where a form is a
name followed by arguments, using this type from the same module:

```text
type t = Atom of string | Form of string * t list
```

Third, forms are translated into expressions.

The second stage is where the recursion is. The function `one` reads one
expression starting at token number `i`. It returns the form it has read
*together with the position of the first token after it*, so that its caller
knows where to continue:

```ocaml env=parser
open Expressions

let read (input : string array) : Sexp.t * int =
  let length = Array.length input in
  let error message = raise (Sexp.Parse_error message) in
  let token i = if i < length then input.(i) else ")" in
  let rec one i =    (* Read one expression starting at token i. *)
    if i >= length then error "expected expression"
    else match input.(i) with
      | ")" -> error "unexpected closing parenthesis"
      | "(" ->
        if token (i + 1) = "(" || token (i + 1) = ")"
        then error "expected form name";
        gather input.(i + 1) (i + 2) []
      | atom -> Sexp.Atom atom, i + 1
  and gather name j acc =    (* Read arguments up to the ")". *)
    if j >= length then error "unclosed form"
    else if input.(j) = ")"
    then Sexp.Form (name, List.rev acc), j + 1
    else let arg, k = one j in gather name k (arg :: acc) in
  one 0

let parse_sexp text =
  let input = Sexp.tokens text in
  try
    let form, finish = read input in
    if finish = Array.length input then Ok form
    else Error "trailing input"
  with Sexp.Parse_error message -> Error message
```

A function for each grammar rule, calling the functions for the rules it
mentions, is a **recursive descent parser**. `parse_sexp` adds the requirement
that the whole input is consumed: an expression followed by more tokens is an
error, not a success that ignores the rest.

The third stage is a pattern match on forms. An atom is a number if it reads as
a finite float, and otherwise must be an identifier; `let` and the four
operators have fixed numbers of arguments; everything else is rejected.

```ocaml env=parser
let rec of_sexp : Sexp.t -> Expr.t =
  let error message = raise (Sexp.Parse_error message) in
  function
  | Atom token ->
    (match float_of_string_opt token with
     | Some value when Float.is_finite value -> Number value
     | _ when Parser.identifier token -> Variable token
     | _ -> error "expected finite number or identifier")
  | Form ("let", [Atom x; value; body]) when Parser.identifier x ->
    Let (x, of_sexp value, of_sexp body)
  | Form (("+" | "-" | "*" | "/") as name, [a; b]) ->
    let op : Expr.op =
      match name with
      | "+" -> Add | "-" -> Sub | "*" -> Mul | _ -> Div in
    Binary (op, of_sexp a, of_sexp b)
  | _ -> error "unknown form or wrong arity"

let parse text =
  match parse_sexp text with
  | Error message -> Error message
  | Ok form ->
    try Ok (of_sexp form)
    with Sexp.Parse_error message -> Error message
```

Parsing does not evaluate anything. The scope of a `let` is recorded by the
`Let` node; no substitution happens.

The expression project contains this parser as its modules `Sexp` and `Parser`,
with a test suite of their own. The following check keeps the listing above in
agreement with them, on accepted and on rejected inputs:

```ocaml env=parser
let () =
  List.iter (fun text -> assert (parse text = Parser.parse text))
    ["(let x 3 (+ (* x 4) 2))"; "x'"; "-2.5"; "(+ 1 2) extra";
     "(+ 1)"; "(+ 1 2"; ")"; "("; "(neg 1)"; "(let 3 x x)"; "nan";
     ""]
```

`Parser` also has the inverse direction, a printer. Parsing, evaluating and
printing fit together like this:

```ocaml env=parser
let () =
  let text = "(let x 3 (+ (* x 4) 2))" in
  match Parser.parse text with
  | Error message -> failwith message
  | Ok e ->
    assert (Expr.eval [] e = 14.);
    assert (Parser.parse (Parser.print e) = Ok e);
    assert (Result.is_error (Parser.parse "(+ 1 2) extra"));
    assert (Result.is_error (Parser.parse "(+ 1)"))
```

The second assertion is a *round trip*: printing an expression and parsing the
text gives the expression back. It holds for expressions that the grammar can
write, those with finite numbers and with identifiers made of letters, digits,
underscores and primes. The printer emits 17 significant digits, which is
enough to recover every 64-bit float exactly. NaN and the infinities have no
literals in this grammar, although evaluation can still produce them.

### 7.14 Parser Combinators

The parser of Section 7.13 has its grammar built in. To add a form we would
edit `of_sexp`, and we are back at the closed variant of Section 7.2. Can a
grammar be extended the way our evaluators were?

Large-scale parsing in OCaml is usually done with external languages such as
ocamllex and Menhir, which generate efficient parsers from grammar
specifications. But it is often convenient to have parsers written directly in
OCaml, for small grammars, and when a parser has to grow while the program
runs. For that we want parsers to be ordinary values that can be combined and
passed around.

Language **combinators** are ways of defining a language by composing
definitions of smaller languages. The combinators of the **Extended
Backus-Naur Form** notation, for example, are:

- **Concatenation**: $S = A, B$ stands for
  $S = \{ ab \mid a \in A, b \in B \}$.
- **Alternation**: $S = A \mid B$ stands for
  $S = \{ a \mid a \in A \vee a \in B \}$.
- **Option**: $S = [A]$ stands for $S = \{ \epsilon \} \cup A$, where
  $\epsilon$ is the empty string.
- **Repetition**: $S = \{ A \}$ stands for
  $S = \{ \epsilon \} \cup \{ as \mid a \in A, s \in S \}$.
- **Terminal string**: $S = \texttt{"a"}$ stands for $S = \{ a \}$.

A parser, in the functional style, is a function from the text that remains to
be read to the values parsed from it, like `one` above. **Parser combinators**
build such functions from smaller ones. A type `'a parser`, of parsers that
produce values of type `'a`, needs four basic operations.

Suppose we have a parser for a digit and a parser for a letter, and want a
parser for a digit followed by a letter that returns both. We must run the
first, then run the second from the place where the first stopped, and keep
the first result available for the end. Sequencing therefore takes a parser
and a *function* from its result to the parser that continues:

- **Sequencing**: `val (>>=) : 'a parser -> ('a -> 'b parser) -> 'b parser`.
  `p >>= f` first parses with `p`, and hands its result to `f` to obtain the
  parser for the rest of the input.
- **Success without input**: `val return : 'a -> 'a parser`. `return x`
  parses the empty string, symbolically $S = \{ \epsilon \}$, and produces
  `x`.
- **Failure**: `val fail : 'a parser`. It parses nothing, symbolically
  $S = \varnothing$.
- **Choice**:
  `val (<|>) : 'a parser -> 'a parser Lazy.t -> 'a parser`.
  `p <|> lazy q` combines the alternatives `p` and `q`. The second
  alternative is passed suspended, as `lazy q`; Section 7.15 explains
  suspensions and why choice needs one.

One more operation must be built in, a way to consume a single character:

- `val satisfy : (char -> bool) -> char parser`.
  `satisfy (fun c -> c = 'a')` consumes the character `a` from the input and
  returns it; if the input starts with another character, the parser fails.

The digit-then-letter parser is then
`digit >>= fun d -> letter >>= fun l -> return (d, l)`.

Chapter 9 studies this interface in general. A type with `return` and `>>=`
that satisfy three laws is called a *monad*, and one that also has a failure
and a choice is a monad with choice, or *monad-plus*; search with backtracking
and computations that pass a state along fit the same four operations. Nothing
below depends on that vocabulary. We only need to implement the operations
for parsers.

What does choice mean when both alternatives succeed? In our implementation
`p <|> lazy q` does not commit to `p`. It *enumerates*: all the parses of
`p`, then all the parses of `q`. If something later in the input rejects the
first answer, the next one is tried. This is **backtracking**, and it lets grammar
rules share common prefixes freely.

Such parsers have one well-known limitation. They **do not allow**
*left recursion*. Define numbers by $N := D \mid N D$, where $D$ stands for a
digit. To parse an $N$ the parser tries the rule $N \rightarrow N D$, whose
first step is to parse an $N$ at the same position, whose first step is to
parse an $N$ at the same position, and so on. No character is ever consumed,
and the calls pile up without end. The rule has to be rewritten so that it
consumes something before it recurs, for example as $N := D \mid D N$.

### 7.15 Parser Combinators: Implementation

A parser needs the text and a position in it, as `one` did. What should it
return? `one` returned a single result and the next position, and raised an
exception on failure. A parser that can backtrack returns a *collection* of
results, each with its own next position. No results means failure, and several
results are alternatives still to be explored:

```text
type 'a parser = string -> int -> ('a * int) collection
```

Two ideas are layered here. Passing the position along, from each parser to
the next, is a form of *state*. Returning a collection of alternatives is
*backtracking*. Chapter 9 shows how to separate such layers into reusable
components, called monad transformers; here we build the combination
directly.

#### Results on Demand

Which collection? An ordinary list would compute all the alternatives at once,
and we usually want only the first parse that reaches the end of the text. We
want a list whose elements are computed when they are asked for.

OCaml offers suspended computations for this. The expression `lazy e` does not
evaluate `e`. It builds a value of type `'a Lazy.t` that remembers how to.
`Lazy.force` runs the suspended computation when first called, and returns the
remembered result on later calls. A *lazy list* is a list whose tail is
suspended. (Chapter 8 is devoted to this idea and its costs.)

```ocaml env=parsec
type 'a llist = LNil | LCons of 'a * 'a llist Lazy.t

let rec ltake n = function
  | LCons (a, l) when n > 1 -> a :: ltake (n - 1) (Lazy.force l)
  | LCons (a, _) when n = 1 -> [a]  (* Leave the tail unforced. *)
  | _ -> []

let rec lappend l1 l2 =         (* The second list is suspended. *)
  match l1 with
  | LNil -> Lazy.force l2
  | LCons (hd, tl) -> LCons (hd, lazy (lappend (Lazy.force tl) l2))

let rec lconcat_map f = function
  | LNil -> LNil
  | LCons (a, l) ->
    lappend (f a) (lazy (lconcat_map f (Lazy.force l)))
```

`lappend` and `lconcat_map` are the lazy counterparts of `List.append` and of
the `concat_map` of Chapter 6. `ltake 1` computes the first element and leaves
the rest untouched.

#### The Four Operations

```ocaml env=parsec
type 'a parser = string -> int -> ('a * int) llist

let one x = LCons (x, lazy LNil)   (* A list with one element. *)

let return (x : 'a) : 'a parser =  (* One result; no input used. *)
  fun _s p -> one (x, p)

let ( >>= ) (m : 'a parser) (f : 'a -> 'b parser) : 'b parser =
  (* For each result of m, continue with f from where m ended. *)
  fun s p -> lconcat_map (fun (a, p') -> f a s p') (m s p)

let fail : 'a parser = fun _s _p -> LNil         (* No results. *)

let ( <|> ) (m : 'a parser) (alt : 'a parser Lazy.t) : 'a parser =
  (* The results of m, then those of alt. *)
  fun s p -> lappend (m s p) (lazy (Lazy.force alt s p))

let satisfy (f : char -> bool) : char parser =
  (* Consuming a character means reading it and advancing. *)
  fun s p ->
    if p < String.length s && f s.[p] then one (s.[p], p + 1)
    else LNil

let end_of_text : unit parser =   (* Succeeds at the text's end. *)
  fun s p -> if p >= String.length s then one ((), p) else LNil

let first_parse (m : 'a parser) (s : string) : 'a option =
  match ltake 1 (m s 0) with
  | [] -> None
  | (x, _) :: _ -> Some x
```

The second argument of `<|>` is suspended. An alternative that is never
reached is then never even constructed, which matters when the alternatives
of a grammar refer to the grammar itself (Section 7.16).

Chains of `>>=` with nested functions are hard to read. OCaml lets a library
define a *binding operator* `let*`, so that `let* x = p in e` means
`p >>= fun x -> e`. Two more operators cover the frequent cases of
transforming a result and of ignoring one:

```ocaml env=parsec
let ( let* ) = ( >>= )
let ( >>| ) m f = let* x = m in return (f x)   (* Transform. *)
let ( >>- ) m1 m2 = let* _ = m1 in m2          (* Ignore one. *)
```

Here is the digit-then-letter parser. Predict the three answers.

```ocaml env=parsec
let digit_then_letter =
  let* d = satisfy (fun c -> '0' <= c && c <= '9') in
  let* l = satisfy (fun c -> 'a' <= c && c <= 'z') in
  return (d, l)
```

```ocaml env=parsec
# first_parse digit_then_letter "7x!";;
- : (char * char) option = Some ('7', 'x')
# first_parse digit_then_letter "x7";;
- : (char * char) option = None
# let whole p = let* r = p in end_of_text >>- return r;;
val whole : 'a parser -> 'a parser = <fun>
# first_parse (whole digit_then_letter) "7x!";;
- : (char * char) option = None
```

The first parse succeeds without reaching the end of the text; a parser says
nothing about the input it has not looked at. The third line requires the end
explicitly, with `whole`, and fails.

#### Additional Parser Operations

The remaining combinators are derived from the basic ones. They include the
EBNF option and repetition:

```ocaml env=parsec
let consuming (m : 'a parser) : 'a parser =
  fun s p ->
    lconcat_map
      (fun (x, p') ->
         if p' <= p then invalid_arg "many: no input consumed";
         one (x, p'))
      (m s p)

let rec many p =         (* Repetition: the longest parse first. *)
  (let* r = consuming p in
   let* rs = many p in
   return (r :: rs))
  <|> lazy (return [])

let opt p = (let* x = p in return (Some x)) <|> lazy (return None)
let ( ?| ) p = opt p

let seq p q =              (* Exercise 21: why is q suspended? *)
  let* x = p in
  let* y = Lazy.force q in
  return (x, y)
let ( <*> ) p q = seq p q  (* A synonym for seq. *)

let lowercase = satisfy (fun c -> c >= 'a' && c <= 'z')
let uppercase = satisfy (fun c -> c >= 'A' && c <= 'Z')
let digit = satisfy (fun c -> c >= '0' && c <= '9')
let alpha = lowercase <|> lazy uppercase
let alphanum = alpha <|> lazy digit

let literal l =           (* Consume the characters of a string. *)
  let rec loop pos =
    if pos = String.length l then return ()
    else satisfy (fun c -> c = l.[pos]) >>- loop (pos + 1) in
  loop 0

let ( <<> ) bra p = literal bra >>- p    (* A keyword in front, *)
let ( <>> ) p ket =                      (* a keyword behind. *)
  let* x = p in
  literal ket >>- return x
```

With `literal` we can watch choice enumerate. In the next parser the first
alternative succeeds on the input `"ab"`, by reading `"a"`. Then `end_of_text`
rejects that answer, and the second alternative gets its turn:

```ocaml env=parsec
let a_or_ab =
  let* n =
    (literal "a" >>- return 1)
    <|> lazy (literal "ab" >>- return 2) in
  let* () = end_of_text in
  return n
```

```ocaml env=parsec
# first_parse a_or_ab "ab";;
- : int option = Some 2
```

#### Repetition Needs a Consumption Contract

`many p` applies `p` as often as it can. What if `p` can succeed without
consuming any input, as `return ()` does, or `opt digit`? Then after one
success we are at the same position with the same parser, and repetition has
no reason ever to stop. For that reason `many` wraps `p` in `consuming`, which
insists that every result of `p` ends strictly to the right of where it
started, and raises `Invalid_argument` otherwise.

```ocaml env=parsec
let rec to_list = function
  | LNil -> []
  | LCons (x, tail) -> x :: to_list (Lazy.force tail)

let () =
  assert (to_list (many (literal "a") "aab" 0)
          = [[(); ()], 2; [()], 1; [], 0]);
  assert (try ignore (to_list (many (return ()) "" 0)); false
          with Invalid_argument _ -> true)
```

The first assertion shows all the results of `many`: two repetitions, one, or
none, each with the position where it stopped. The second shows the contract
at work.

The results are a lazy list, so they exist only as far as somebody has asked
for them. `Lazy.is_val` tells whether a suspended computation has been run.
After `many digit` has produced its first answer on the text `"12"`, the tail
of the list is still suspended; `to_list` forces everything:

```ocaml env=parsec
let () =
  (match many digit "12" 0 with
   | LCons ((['1'; '2'], 2), tail) ->
     assert (not (Lazy.is_val tail))
   | _ -> assert false);
  assert (to_list (many digit "12" 0)
          = [['1'; '2'], 2; ['1'], 1; [], 0])
```

![The results of `many digit` on the text `"12"`. `first_parse` computes one answer and leaves the tail of the list suspended; forcing the tails produces the shorter repetitions, each with the position where it stopped.](ch7-lazy-results.svg){.technical-figure}

Progress bounds the depth of the recursion by the number of characters that
remain, provided each call of `p` itself terminates with finitely many
results. It does not make a left-recursive grammar safe: there the parser
loops *before* it produces any result that could be checked. Left recursion
has to be removed from the grammar, as we did for numbers above.

### 7.16 Parser Combinators: Tying the Recursive Knot

Now we can connect parser combinators with the expression problem. How do we
let a grammar be extended by code that is written, compiled and even loaded
later?

We reuse the idea of Sections 7.3 to 7.9. An extension of the evaluator was
a function such as `eval_lambda` that took the completed evaluator `eval_rec`
as an argument. An extension of the grammar is a *rule*: a function that takes
the parser of the completed language and returns a parser for one more form of
expression. The rules are kept in a mutable list, and the knot is tied over
whatever the list contains when a parser is requested:

```ocaml env=parsec
let grammar_rules : (int parser -> int parser) list ref = ref []

let get_language () : int parser =
  let rec result =
    lazy
      (* A left fold, but each alternative is put after acc:
         the order of the list is kept. *)
      (List.fold_left
         (fun acc lang -> acc <|> lazy (lang (Lazy.force result)))
         fail !grammar_rules) in
  let* r = Lazy.force result in
  let* () = end_of_text in    (* Ensure we parse the whole text. *)
  return r
```

For simplicity our parsers compute the value of an expression, an `int`,
instead of building a syntax tree.

`result` is the completed language: the choice among all rules, each of which
is given `result` itself. A definition of a value in terms of itself is
normally rejected by OCaml, and would loop if it ran. Laziness makes it
legitimate. The right-hand side is suspended, and the inner reference
`Lazy.force result` sits under another `lazy`, so it is forced only while
parsing, by which time `result` exists. This is the eta-expansion trick of
Section 7.8 in another form: delay the recursive reference until it is used.

In all earlier sections the knot was tied once, at compile time, with
`let rec` or `module rec`. Here it is tied at run time, each time
`get_language` is called. Rules added to the list afterwards are picked up by
the next call.

### 7.17 Parser Combinators: A Toy Example

We define two extensions: one for numbers and addition, another for
multiplication. Each registers its rules by adding them to `grammar_rules`.
The first one:

```ocaml env=parsec
let digit_of_char d = int_of_char d - int_of_char '0'

(* Numbers: N := D N | D where D stands for a digit.
   We avoid left recursion by having the digit first. *)
let number _ =
  let rec num =
    lazy ((let* d = digit in
           let* (n, b) = Lazy.force num in
           return (digit_of_char d * b + n, b * 10))
          <|> lazy (let* d = digit in
                    return (digit_of_char d, 10))) in
  Lazy.force num >>| fst

let addition lang =  (* Addition rule: S -> (S + S). *)
  (* Requiring the parenthesis '(' makes the rule not
     left-recursive: we consume a character before we recur. *)
  let* () = literal "(" in
  let* n1 = lang in
  let* () = literal "+" in
  let* n2 = lang in
  let* () = literal ")" in
  return (n1 + n2)

let () = grammar_rules := number :: addition :: !grammar_rules
```

The parser `num` returns a pair: the value of the digits read so far and the
power of ten by which a digit in front of them must be multiplied. The rule
`number` ignores its argument, since numbers contain no subexpressions, and
`addition` uses `lang` for both operands, so that an operand can be any
expression of the completed language.

With these two rules the language has sums of numbers and nothing else:

```ocaml env=parsec
let parse_int s = first_parse (get_language ()) s

let () =
  assert (parse_int "(12+(3+40))" = Some 55);
  assert (parse_int "(12+" = None);
  assert (parse_int "(2*3)" = None)
```

The second extension adds multiplication, without modifying anything above:

```ocaml env=parsec
let multiplication lang =  (* Multiplication rule: S -> (S * S). *)
  let* () = literal "(" in
  let* n1 = lang in
  let* () = literal "*" in
  let* n2 = lang in
  let* () = literal ")" in
  return (n1 * n2)

let () = grammar_rules := multiplication :: !grammar_rules
```

```ocaml env=parsec
let () =
  assert (parse_int "(2*3)" = Some 6);
  assert (parse_int "((2*3)+4)" = Some 10);
  assert (parse_int "(12+(3+40))" = Some 55)
```

The text `(2*3)`, rejected a moment ago, is now accepted, also as an operand
of the old addition rule. Both rules for parenthesized expressions start with
the same character, and backtracking sorts them out. On `((2*3)+4)` the
multiplication rule, registered last and tried first, reads `(2*3)` as its
first operand and fails at the `+`. The addition rule then starts again from
the opening parenthesis and reads the operand a second time: backtracking
pays for its convenience with repeated work.

### 7.18 Dynamic Code Loading

![A camel slides a new drawer into a merchant's cabinet of rows and columns while customers are still being served](Curious_OCaml-chapter_7-scene.jpg){.chapter-image width=100%}<!-- inline illustration -->

In the toy example the second extension was "loaded" by evaluating one more
block of code. OCaml can do this for real. The `Dynlink` library loads a
compiled module into a running program and executes its top-level
definitions. A top-level `let () = grammar_rules := ...` is all a module needs
in order to announce itself: the host program and the plugin share a module
that holds the registry, and loading the plugin updates it.

Suppose the code of Sections 7.15 and 7.16 is the file `PluginBase.ml`, and
the two extensions of Section 7.17 are the files `Plugin1.ml` and
`Plugin2.ml`, each beginning with `open PluginBase`. (The files with these
names in `chapter7/` are the original lecture versions, written with a
syntax extension that current OCaml no longer supports.) The host program,
`PluginRun.ml`, takes the text to parse and the plugins to load from the
command line:

<!-- book-skip: needs the Dynlink library and separately compiled plugin files -->
```ocaml skip
let load_plug fname =
  (* In native code, .cma becomes .cmxs. *)
  let fname = Dynlink.adapt_filename fname in
  try Dynlink.loadfile fname
  with Dynlink.Error err ->
    Printf.eprintf "Cannot load %s: %s\n%!" fname
      (Dynlink.error_message err);
    exit 2

let () =
  for i = 2 to Array.length Sys.argv - 1 do
    load_plug Sys.argv.(i) done;
  let lang = PluginBase.get_language () in
  match PluginBase.first_parse lang Sys.argv.(1) with
  | None -> print_endline "Parse error"
  | Some r -> Printf.printf "Result: %d\n%!" r
```

The host is linked with `PluginBase` and `Dynlink`, and not with the plugins.
Each plugin is compiled to a shared object of its own:

```text
ocamlfind ocamlopt -package dynlink -linkpkg \
    PluginBase.ml PluginRun.ml -o plugin_run
ocamlfind ocamlopt -shared Plugin1.ml -o Plugin1.cmxs
ocamlfind ocamlopt -shared Plugin2.ml -o Plugin2.cmxs

./plugin_run "((2*3)+4)" Plugin1.cmxs
Parse error
./plugin_run "((2*3)+4)" Plugin1.cmxs Plugin2.cmxs
Result: 10
```

What is checked, and when? A plugin is compiled against the interface of
`PluginBase`, so the rules it registers have the right type. When it is
loaded, `Dynlink` verifies that the interfaces it was compiled against are the
ones present in the host, and refuses with `Dynlink.Error` otherwise. Whether
some rule accepts a given text is known only when the text is parsed, with
whatever plugins happen to be loaded.

#### A Genuinely Separately Compiled Plugin

The directory `projects/plugins` contains a complete dynamic-loading project
with a test suite, for the Chapter 3 language. It combines three things from
this chapter. Its syntax is an extensible variant (Section 7.4). Its
operations consult a registry of handlers, each of which may decline, like the
layers of Section 7.10. And its concrete syntax goes through the
S-expression reader of Section 7.13, so a plugin can add a new form to the
*parser* as well.

The project has three files:

- `plugin_api.ml` defines the extensible type `term` with the four core
  constructors, evaluation and printing for them, parsing through the shared
  reader, and the registration interface.
- `negate_plugin.ml` defines a new constructor and registers its builder and
  its handlers for evaluation and printing. It is compiled to
  `negate_plugin.cmxs`.
- `host.ml` is linked with the API and `Dynlink`, and *not* with the plugin.
  It checks the behavior before and after loading the compiled plugin.

![The plugin project. The host and the plugin are each compiled against `plugin_api` and know nothing of each other. At run time the host loads the plugin file (1), and the plugin's top-level code registers its extension in the registry of the API (2), where the host's operations find it.](ch7-plugin-loading.svg){.technical-figure}

An extension is described by a record:

```ocaml env=plugins
open Plugin_api
```

```ocaml env=plugins
# #show extension;;
type nonrec extension = {
  name : string;
  arity : int;
  build : term list -> term;
  evaluate : (term -> float) -> term -> float option;
  print : (term -> string) -> term -> string option;
}
```

`name` and `arity` tell the parser which form to accept, and `build` makes the
term from the parsed arguments. `evaluate` and `print` are handlers in open
recursion. Each receives the completed operation as its first argument, and
answers `None` for a term that is not its own.

The API is an ordinary library, so we can try the mechanism here without
`Dynlink`. Before anything is registered, the form `neg` is unknown:

```ocaml env=plugins
let () =
  assert (try ignore (parse "(neg 3)"); false
          with Unknown_form "neg" -> true)
```

The next block is the entire negation plugin:

```ocaml env=plugins
type term += Negate of term

let () = register {
  name = "neg"; arity = 1;
  build = (function
    | [e] -> Negate e
    | _ -> invalid_arg "neg arity");
  evaluate = (fun recur -> function
    | Negate e -> Some (-. recur e)
    | _ -> None);
  print = (fun recur -> function
    | Negate e -> Some ("(neg " ^ recur e ^ ")")
    | _ -> None);
}
```

After registration, the new form nests inside old ones and old ones inside it.
It evaluates and prints, and the printed text parses back:

```ocaml env=plugins
let () =
  let e = parse "(+ 2 (neg (let x 3 (* x 4))))" in
  assert (eval [] e = -10.);
  assert (print e = "(+ 2 (neg (let x 3 (* x 4))))");
  assert (eval [] (parse (print e)) = -10.)
```

Closed expressions of Chapter 3 can be brought into the extensible type with
the fold of Chapter 6, and keep their values:

```ocaml env=plugins
let () =
  let module E = Expressions.Expr in
  let closed =
    E.(Let ("x", Number 3.,
            Binary (Add, Variable "x", Number 4.))) in
  assert (eval [] (of_closed closed) = E.eval [] closed)
```

An open type cannot have exhaustive matches, so the design states its failure
policy and tests it. A constructor that no handler recognizes raises
`Missing_operation`; nothing is silently returned. A known form with the
wrong number of arguments is a parse error, and a second registration of the
same name is refused:

```ocaml env=plugins
type term += Alien         (* A constructor without any handler. *)

let () =
  assert (try ignore (eval [] Alien); false
          with Missing_operation _ -> true);
  assert (try ignore (parse "(neg 1 2)"); false
          with Expressions.Sexp.Parse_error _ -> true);
  let again =
    { name = "neg"; arity = 0; build = (fun _ -> Alien);
      evaluate = (fun _ _ -> None); print = (fun _ _ -> None) } in
  assert (try register again; false
          with Invalid_argument _ -> true)
```

The real plugin is the same code in a file of its own, loaded by `Dynlink`.
To build the separate artifacts and run the host's checks:

```text
dune runtest projects/plugins
```

The host's test repeats the checks above across the loading boundary: `neg` is
unknown before the plugin is loaded and works after. It adds the failures that
belong to loading itself. A missing plugin file raises `Dynlink.Error`, and so
does loading the same plugin twice. Registration also refuses the reserved
core names `let`, `+`, `-`, `*` and `/`.

Two cautions apply to every use of `Dynlink`. A native plugin must be compiled
against exactly the interfaces of its host, with the same compiler; in
practice, both come from the same build. And a loaded plugin is trusted code:
it runs with all the rights of the host program. Dynamic loading is not a
sandbox.

**Against the requirements.** New syntax arrives in a separately compiled
file, without editing or relinking the host, and it mixes freely with the old
syntax. Static exhaustiveness is given up, and replaced by a declared
failure. A new *operation* still needs a handler for every extension it is to
support, and a registry for those handlers.

### 7.19 Chapter Summary

- The expression problem asks for *two independent dimensions of extension*,
  new cases of data and new operations, together with separate compilation
  and static type safety. Stating the requirements first shows which of them a
  given technique gives up.
- Binding is a concern of every evaluator. Substitution must not capture free
  variables: either choose new names against the names in play, or use a
  global name supply and respect its reserved-name precondition.
- Ordinary variants make new operations easy and new cases hard; objects make
  new cases easy and new operations hard; the visitor pattern swaps the two
  again. Parameterizing variants by "the completed language" opens both
  dimensions, at the cost of tags.
- Extensible variants make new cases a one-line declaration and lose
  exhaustiveness checking. Extensible GADTs add a typed result index to each
  constructor and lose exhaustiveness in the same way.
- Polymorphic variants, especially with recursive modules, support a
  structural style of extension: languages grow in separate files, without
  tags, and matches are still checked. The price is more sophisticated types.
- Tagless-final modules open both dimensions for operations that are folds;
  terms are then no longer data that can be inspected.
- The recurring device is **open recursion**: an extension takes the completed
  whole as a parameter, and a knot is tied afterwards, by `let rec`, by
  `module rec`, or at run time over a mutable registry.
- Parser combinators are a library of language combinators. A parser maps a
  position to a lazy list of answers with next positions; choice enumerates
  alternatives, repetition requires progress, and left recursion must be
  removed from the grammar.
- Dynamic loading turns the registry into a plugin interface. It needs an
  explicit policy, and tests, for the failures that the type checker can no
  longer exclude.

### 7.20 Exercises

#### Exercise 1: Pretty-Printers for Evaluators

**Practice.** Implement the `string_of_` functions or methods, covering all
data cases, that correspond to the `eval_` functions in at least two of the
implementations of Sections 7.3 to 7.9. Include one object-based example
and one variant-based example (with standard, polymorphic or extensible
variants). Notice which existing definitions you have to edit in each.

#### Exercise 2: Separate Compilation Split

**Practice.** Split at least one of the examples from the previous exercise
into several files, one for each sub-language and one for the merged language,
and demonstrate separate compilation.

#### Exercise 3: Removing Variant Tags

**Experiment.** Can we drop the tags `Lambda_t`, `Expr_t` and `LExpr_t` used
in the implementation with standard variants (Section 7.3)? Try it and
explain what the type checker says. With polymorphic variants such tags are
not needed.

#### Exercise 4: Factoring the Variable Sub-Language

**Practice.** Factor out the sub-language consisting only of variables, and
so eliminate the duplication of the tags `VarL` and `VarE` in the
implementation with standard variants (Section 7.3).

#### Exercise 5: Extensible-Variant Bug Hunt

**Experiment.** Come up with a scenario in which the solution based on
extensible variant types (Section 7.4) leads to a bug that is not obvious or
is hard to locate. Would exhaustiveness checking have caught it?

#### Exercise 6: Object Solution Cleanup

**Project.** Re-implement the direct object-based solution (Section 7.6) to
make it more satisfying. For example, eliminate the need for some of the
methods `rename`, `apply` and `compute`.

#### Exercise 7: Functional Visitor Refactor

**Project.** Re-implement the visitor-based solution (Section 7.7) in a
functional way: replace the mutable fields `subst` and `beta_redex` of the
class `eval_lambda` with a different solution to the problem of treating
`abs` and non-`abs` expressions differently.

#### Exercise 8: Visitor with Variables and Substitution

**Practice.** Extend the sub-language `expr_visit` of Section 7.7 with
variables, and add the substitution to the arguments of the evaluation class
`eval_expr`. Handle the problem of the potentially duplicate fields `subst`
in the merged evaluator. (One approach might use ideas from Exercise 6.)

#### Exercise 9: Polymorphic Variant Feature Extensions

**Practice.** Make the following modifications to the code of Section 7.8.

1. Factor out the sub-language of variables, around the type `var` that is
   already present.
2. Open the types of `eval3`, `freevars3` and of other functions as required,
   so that explicit subtyping, as in `eval3 [] (test2 :> lexpr_t)`, is not
   necessary.
3. Remove the double dispatch that currently happens in `eval_lexpr` and
   `freevars_lexpr`, by implementing a cascading design instead of a
   "divide-and-conquer" design.

#### Exercise 10: Streamlined Recursive Modules

**Practice.** Streamline the solution of Section 7.9 by *extending* the
language of lambda-expressions with arithmetic expressions, instead of
defining the sub-languages separately and then merging them. See the slide on
page 15 of Jacques Garrigue's *Structural Types, Recursive Modules, and the
Expression Problem*.

#### Exercise 11: Parser State with Positions

**Practice.** Add state for line and column numbers to the parsers of Section
7.15, either by transforming the parser type or by rewriting its basic
operations. Use it to report where a failed parse got stuck.

#### Exercise 12: Parsers for the Running Example

**Project.** Implement `_of_string` functions as parser combinators on top of
the recursive-module solution of Section 7.9. Sections 5.3 and 6.2 of
*Monadic Parser Combinators* by Graham Hutton and Erik Meijer may be helpful.
Split the result into several files as in Exercise 2 and demonstrate dynamic
loading of code.

#### Exercise 13: Odd and Even Lazy Lists

**Experiment.** Our lazy lists are *odd*: the first element is computed and
only the tail is suspended. In an *even* lazy list the whole list, including
the question of whether it is empty, is suspended. The choice affects when
computation happens. Our choice operator `<|>` compensates by taking its
second argument suspended. What are the benefits and drawbacks of this
combination, compared with an ordinary choice operator on even lazy lists? To
illustrate your answer:

1. Rewrite the parser combinators to use even lazy lists and a choice
   operator with two ordinary arguments.
2. After reading Chapter 9, select one of its search examples and rewrite it
   with odd lazy lists and a choice operator whose second argument is
   suspended.

#### Exercise 14: Extensible GADT Pretty-Printer

**Practice.** Use the extensible GADT infrastructure of Section 7.10 (also in
`chapter7/ExtGADT.ml`).

1. The type `eval_layer` is `{ layer : 'a. eval_chain -> 'a expr -> 'a option }`:
   its result type varies with the type index of the expression. A
   pretty-printer always returns a `string`, so it cannot reuse `eval_layer`
   directly. Define record types `string_chain` and `string_layer`, analogous
   to `eval_chain` and `eval_layer`, in which a handler returns
   `string option` whatever the type index. Then implement
   `arith_string_layer` and `bool_string_layer`, which convert arithmetic and
   Boolean expressions to strings and use the `string_chain` for recursive
   calls.
2. Write a function `build_string_eval`, analogous to `build_eval`, that ties
   the knot of the open recursion for `string_layer` values and produces a
   `string_chain`. Compose your layers to obtain a complete
   `string_of_expr : 'a expr -> string`. Test it on expressions such as
   `Add (Num 2, Num 3)` and `Gt (Num 1, Num 0)`.
3. Build a program that applies both operations to the same expressions:
   `build_eval` with `arith_layer` and `bool_layer`, and `build_string_eval`
   with your string layers. Observe that the two operations need separate
   composition pipelines.
4. Identify the parts of `build_eval` that had to be duplicated for
   `build_string_eval`: the mutable reference, the `List.find_map` loop, the
   initialization. Is this duplication acceptable, or does it suggest a
   further abstraction? Optionally, factor the common pattern into a functor
   or a higher-order function parameterized by the chain and layer types.

#### Exercise 15: Substitution under Nested Binders

**Practice.** In the common language, substitute `y` for `x` in an expression
with two nested binders named `y` and `y'`, both of whose bodies mention `x`.
Check the set of free variables of the result, and evaluate it with an outer
value for `y`.

#### Exercise 16: Free Variables of a Binding

**Proof.** Justify the free-variable formula for `Let`. Explain why removing
the bound name from the free variables of the value expression as well would
be wrong.

#### Exercise 17: Repetition and Progress

**Experiment.** Give `many` a parser that consumes nothing and then one that
consumes input. Then find a parser on which `many` diverges without the
progress check ever raising its exception, and explain why the check cannot
diagnose every divergent parser.

#### Exercise 18: An Absolute-Value Plugin

**Project.** Add a separately compiled absolute-value plugin to
`projects/plugins`, without editing `plugin_api.ml`. Test that old and new
syntax nest in both directions, that printing and parsing round-trip, and
that a wrong arity and a missing handler fail in the declared way.

#### Exercise 19: Which Files Change?

**Practice.** For each technique in the table of Section 7.12, identify which
files change when a constructor is added and when an operation is added. For
each, state whether recompilation, a run-time failure or a change of an
interface is acceptable under the goal that the technique serves.

#### Exercise 20: Enforcing the Name-Supply Precondition

**Practice.** Using `freevars`, write a wrapper `eval_checked` around the
reference evaluator of Section 7.2 that raises `Invalid_argument` when the
term or the environment violates the reserved-name precondition. Then remove
the precondition altogether: replace `gensym` by a function that chooses a
name outside the free variables of the terms involved, in the manner of
`fresh`. Which of the encodings of Sections 7.3 to 7.9 already have the
`freevars` operation that this needs?

#### Exercise 21: A Suspended Second Argument

**Experiment.** The second argument of `seq` in Section 7.15 is suspended.
Rewrite the parser `num` of Section 7.17 with `<*>`, and find out what
happens when the second argument is an ordinary parser.

#### Selected Answer: Free Variables of a Binding (Exercise 16)

$FV(\mathtt{Let}(x, v, b)) = FV(v) \cup (FV(b) \setminus \{x\})$. The scope
of `x` is the body `b` only. In `let x = x in x`, the occurrence in the value
expression refers to an outer `x` and is free; the occurrence in the body is
bound. Removing `x` from $FV(v)$ too would report this expression as closed,
although evaluating it in an empty environment raises `Unbound "x"`. The
`shadow` example of Section 7.2 checks this boundary: substituting 7 for `x`
changes the value expression and leaves the body alone, and the result
evaluates to 7.
