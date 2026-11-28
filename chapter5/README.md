## Chapter 5: Functions as a Language (Optional)

![Chapter 5 illustration](Curious_OCaml-chapter_5.jpg){.chapter-image}

*Programming in the untyped lambda calculus*

**Prerequisites:** Chapter 3's reduction rules, including the `fix` primitive;
variants and pattern matching from Chapter 2; Section 5.11 also uses the value
restriction from Chapter 4. **Route:** this optional chapter closes Part I.
Part II does not depend on it, so continue with Chapter 6 if you would rather
keep building programs.

Can functions alone represent booleans, numbers, lists and recursion? The
untyped lambda calculus asks this question with three syntax forms: variables,
functions and applications. In this chapter we program in that tiny language.
We encode data as functions, obtain recursion without `let rec`, and watch how
the choice of evaluation order decides whether a correct definition terminates.

OCaml's type checker rejects many of the terms we will write, so we cannot
simply type them in as OCaml functions. We write a small interpreter instead.
The interpreter is ordinary typed OCaml; the language it interprets is untyped.
Every claim of the form "this term reduces to that one" is checked by running
it.

**In this chapter, you will:**

- rehearse reduction by hand on a recursive program;
- learn the syntax of the lambda calculus, its three equations, and the
  difference between an equation and an evaluation strategy;
- read an interpreter with capture-avoiding substitution and two strategies;
- encode booleans, pairs, natural numbers, lists and trees as functions;
- define recursion with fixpoint combinators, and see why strict evaluation
  needs a different combinator and guarded branches;
- find out which of the encodings OCaml's type system accepts.

**References:**

- Henk Barendregt and Erik Barendsen, "Introduction to Lambda Calculus"
- Peter Selinger, "Lecture Notes on the Lambda Calculus"

### 5.1 Review: Computation by Hand

Before stripping the language down, let us use the full reduction rules of
Chapter 3 once more, on a recursive program. Recall that those rules describe
recursion with a primitive `fix` instead of `let rec`, and that `fun x y -> e`
stands for `fun x -> (fun y -> e)`.

The program computes the length of a two-element list. To run it we define
`fix` in OCaml as Chapter 3 did:

```ocaml env=byhand
let fix f =
  let rec self x = f self x in
  self

type int_list = Nil | Cons of int * int_list

let program () =
  let length =
    fix (fun f l ->
      match l with
      | Nil -> 0
      | Cons (x, xs) -> 1 + f xs) in
  length (Cons (1, Cons (2, Nil)))
```

We evaluate the body of `program` by hand. Before reading on, predict how many
times `fix` will be unfolded.

The bound expression `fix (fun f l -> ...)` is already a value: `fix` has arity
two and has received one argument. So the first step eliminates `let`:

$$\texttt{let } x = v \texttt{ in } a \rightsquigarrow a[x := v]$$

```text
fix (fun f l ->
    match l with
    | Nil -> 0
    | Cons (x, xs) -> 1 + f xs) (Cons (1, Cons (2, Nil)))
```

Now `fix` has both of its arguments, and its rule applies:

$$\texttt{fix}^2 \; v_1 \; v_2 \rightsquigarrow v_1 \; (\texttt{fix}^2 \; v_1) \; v_2$$

```text
(fun f l ->
    match l with
    | Nil -> 0
    | Cons (x, xs) -> 1 + f xs)
  (fix (fun f l ->
    match l with
    | Nil -> 0
    | Cons (x, xs) -> 1 + f xs))
  (Cons (1, Cons (2, Nil)))
```

The function receives itself, wrapped in `fix`, as its first argument. Function
application substitutes a value for a parameter:

$$(\texttt{fun } x \texttt{ -> } a) \; v \rightsquigarrow a[x := v]$$

Two such steps, one for `f` and one for `l`, give:

```text
match Cons (1, Cons (2, Nil)) with
| Nil -> 0
| Cons (x, xs) -> 1 + (fix (fun f l ->
    match l with
    | Nil -> 0
    | Cons (x, xs) -> 1 + f xs)) xs
```

The first pattern has a different constructor than the value, so the branch is
dropped:

$$
\begin{aligned}
& \texttt{match } C_1^n(v_1, \ldots, v_n) \texttt{ with }
  C_2^k(p_1, \ldots, p_k) \texttt{ -> } a \texttt{ | } pm \\
& \quad \rightsquigarrow \texttt{match } C_1^n(v_1, \ldots, v_n) \texttt{ with } pm
  \qquad (C_1 \neq C_2)
\end{aligned}
$$

The second pattern has the same constructor, so its variables are replaced by
the constructor's arguments:

$$
\begin{aligned}
& \texttt{match } C_1^n(v_1, \ldots, v_n) \texttt{ with }
  C_1^n(x_1, \ldots, x_n) \texttt{ -> } a \texttt{ | } \ldots \\
& \quad \rightsquigarrow a[x_1 := v_1; \ldots; x_n := v_n]
\end{aligned}
$$

```text
1 + (fix (fun f l ->
    match l with
    | Nil -> 0
    | Cons (x, xs) -> 1 + f xs)) (Cons (2, Nil))
```

We are back at an application of `fix` to two values, now under `1 + ...` and
with a shorter list. The same sequence of steps, applied to `Cons (2, Nil)`,
leads to:

```text
1 + (1 + (fix (fun f l ->
    match l with
    | Nil -> 0
    | Cons (x, xs) -> 1 + f xs)) Nil)
```

A third unfolding meets `Nil`, whose branch returns `0` without calling `f`:

```text
1 + (1 + 0)
```

Finally the built-in addition applies twice, innermost first:

$$f^n \; v_1 \; \ldots \; v_n \rightsquigarrow f(v_1, \ldots, v_n)$$

The result is `2`, after three unfoldings of `fix`: one per `Cons` and one for
`Nil`. OCaml agrees:

```ocaml env=byhand
# program ();;
- : int = 2
```

Notice what kept this computation finite. `fix v` on its own is a value, and
nothing happens to it until the function body applies `f` to an argument. We
will meet the same idea again, in a language where `fix` is not a primitive.

### 5.2 The Untyped Lambda Calculus

The lambda calculus, introduced by Alonzo Church in the 1930s, is what remains
of our language when we keep only functions. Three simplifications take us
there:

1. **Forget about types.** No type system restricts which terms can be
   combined. Any function can be applied to any argument, including itself.
2. **Keep three forms.** A term is a variable, a function, or an application.
   There are no constructors, no primitives, no `let` and no `match`.
   Everything else will be *encoded* using functions.
3. **Use the traditional notation.** We write $\lambda x.a$ for `fun x -> a`,
   and $\lambda x\,y.a$ for `fun x y -> a`.

Application associates to the left: $f\,x\,y$ means $(f\,x)\,y$. A function body
extends as far to the right as possible, so $\lambda x.f\,x$ means
$\lambda x.(f\,x)$. In $\lambda x.a$ the variable $x$ is **bound** in $a$; a
variable that no enclosing $\lambda$ binds is **free**. A term without free
variables is **closed**.

#### Three Equations

Three equations say when two terms should be considered the same.

- **Alpha.** The name of a bound variable does not matter:
  $\lambda x.x = \lambda y.y$. Renaming must be consistent and must not put a
  free variable under a binder of the same name.
- **Beta.** Applying a function substitutes the argument for the parameter:
  $(\lambda x.a_1)\,a_2 = a_1[x:=a_2]$.
- **Eta.** A function that only passes its argument on to $f$ is $f$:
  $\lambda x.f\,x = f$ when $x$ is not free in $f$.

Substitution has to be **capture-avoiding**. Naively replacing $x$ by $y$ in
$\lambda y.x$ would produce $\lambda y.y$, where the free $y$ we substituted has
been *captured* by the binder. The intended result is $\lambda z.y$: rename the
bound variable first (alpha), then substitute.

Read from left to right, the beta equation is the reduction rule

$$(\lambda x.a_1)\,a_2 \rightsquigarrow a_1[x:=a_2].$$

A subterm of the form $(\lambda x.a_1)\,a_2$ is a **redex**, and a term without
redexes is in **normal form**. We write $\rightsquigarrow^*$ for zero or more
steps and $=_\beta$ for the equality generated by beta steps in either
direction.

This rule is more general than Chapter 3's function application in two ways.
The argument $a_2$ can be any term, not only a value. And the rule may be used
on any redex anywhere in a term, including inside a function body. Why would we
want that? Consider

$$(\lambda x.x)\,((\lambda y.y)\,z).$$

This is an *open* term: $z$ is free. Chapter 3's rules must first turn the
argument into a value, reach the application of $\lambda y.y$ to the variable
$z$, and stop, because a variable is not a value. With beta we can reduce
either redex, and both ways arrive at $z$. The lambda calculus reasons about
pieces of programs, with free variables standing for the unknown rest.

#### From Equations to Evaluation

The equations say which terms are equal. They do not say which redex to reduce
next, and a machine has to choose. A rule for choosing is an **evaluation
strategy**. We will use two.

- **Normal order** reduces the leftmost, outermost redex, and keeps going inside
  function bodies until no redex is left. Arguments are substituted
  unevaluated.
- **Weak call-by-value** reduces an application only when its argument is
  already a value, and never reduces inside the body of a function that has
  not been applied. This is the strategy of Chapter 3 and of OCaml.

The two can disagree about termination. Let

$$I=\lambda x.x, \qquad \Omega=(\lambda x.x\,x)\,(\lambda x.x\,x).$$

The only redex in $\Omega$ is $\Omega$ itself, and reducing it gives $\Omega$
again: $\Omega \rightsquigarrow \Omega \rightsquigarrow \cdots$. Now take
$(\lambda u.I)\,\Omega$, which ignores its argument. This term has two
redexes: the whole term, and the argument. Normal order reduces the outer one
and finishes with $I$ in one step. Call-by-value insists on evaluating the
argument first, arrives at the same term again, and never finishes.

![One term with two redexes. Normal order reduces the outer redex and finishes with the identity. Call-by-value reduces the argument first, which gives back the same term.](ch5-two-redexes.svg){.technical-figure}

Two facts about the pure calculus, which we use without proof, make normal
order the reference strategy for *calculating*. A term has at most one normal
form (up to alpha), whichever redexes we choose; and if it has one, normal
order finds it. So to check that two terms are beta-equal it is enough to
compute both normal forms and compare.

Eta needs a warning. It is an equation of the pure calculus, where the only
thing a term can do is be applied. Under call-by-value, $\lambda x.f\,x$ is a
value even when computing $f$ would loop, so replacing one by the other can
change whether a program terminates. Section 5.8 depends on exactly this
difference.

### 5.3 An Interpreter for Experiments

To run lambda terms, including terms that no type checker would accept, and to
choose the strategy ourselves, we represent terms as data and write the
reduction rules as OCaml functions. The interpreter lives in
`projects/expressions/lambda.ml`. The helpers we build on it in this section,
and the encodings of the sections that follow, are the modules
`Lambda_terms` and `Lambda_encodings` in `projects/lambda`. The code shown
below is copied from those files, and every experiment in the chapter runs on
the compiled modules, which have their own tests.

#### Names Without Accidental Capture

An interpreter must implement capture-avoiding substitution, and choosing fresh
names is the fiddly part. We can avoid choosing names at all. A **de Bruijn
index** replaces a bound variable by a number: how many binders lie between the
occurrence and its own binder. `Bound 0` refers to the nearest enclosing
lambda, `Bound 1` to the next one out. Free variables keep their names.

So $\lambda x.x$ is `Lam (Bound 0)`, and $\lambda x.\lambda y.x$ is
`Lam (Lam (Bound 1))`. So is $\lambda a.\lambda b.a$: alpha-equivalent terms
have the same representation, and comparing terms up to renaming is plain
structural equality.

Draw an arrow from each variable to its binder; the index is the number of
lambdas the arrow jumps over. In $\lambda x.\lambda y.\,x\,y\,x$ both
occurrences of $x$ jump over $\lambda y$ and get index 1, while $y$ gets
index 0. In $\lambda x.\,x\,(\lambda y.x)$ the first $x$ has index 0 and the
second, which sits under one more lambda, has index 1.

![Each arrow leads from a variable to its binder, and the index counts the lambdas the arrow jumps over. One variable can have different indices at different depths, and the bound names do not appear in the result.](ch5-de-bruijn-indices.svg){.technical-figure}

<!-- $MDX file=../projects/expressions/lambda.ml,part=terms -->
```ocaml
type t = Bound of int | Free of string | Lam of t | App of t * t

let rec shift amount cutoff = function
  | Bound k -> Bound (if k >= cutoff then k + amount else k)
  | Free _ as x -> x
  | Lam body -> Lam (shift amount (cutoff + 1) body)
  | App (f, x) ->
    App (shift amount cutoff f, shift amount cutoff x)

let rec substitute index value = function
  | Bound k as x -> if k = index then value else x
  | Free _ as x -> x
  | Lam body -> Lam (substitute (index + 1) (shift 1 0 value) body)
  | App (f, x) ->
    App (substitute index value f, substitute index value x)

let beta body argument =
  shift (-1) 0 (substitute 0 (shift 1 0 argument) body)
```

The price of indices is that the same variable has different numbers at
different depths, so moving a term under a binder means renumbering it.
`shift amount cutoff` adds `amount` to every index that points outside the
term, that is, to indices of at least `cutoff`; indices below the cutoff refer
to binders inside the term and stay as they are. Entering a lambda raises the
cutoff by one.

`substitute index value` replaces the variable numbered `index`. Under a
lambda that variable is numbered one higher, and the replacement, now sitting
under one more binder, is shifted up by one.

`beta body argument` reduces the redex `App (Lam body, argument)`. The parameter
is `Bound 0` in `body`. The lambda is about to disappear, so every other
variable that pointed past it must come down by one; the argument is first
shifted up so that this final shift leaves it unchanged.

Follow `beta (Lam (Bound 1)) (Free "y")`. This is the redex
$(\lambda x.\lambda y.x)\,y$ with a free $y$ as the argument, the case where
naive substitution went wrong. Under the inner lambda the parameter is
`Bound 1`, and it is replaced by `Free "y"`.
The answer is `Lam (Free "y")`, not `Lam (Bound 0)`: a free variable never
turns into a bound one. Chapter 7 meets the same obligation with named
variables and fresh names.

An index must be nonnegative and smaller than the number of enclosing binders.
`well_scoped` in the source file checks this.

#### Two Reduction Strategies

Each strategy is a function that performs one step, or returns `None` when it
finds nothing to do.

<!-- $MDX file=../projects/expressions/lambda.ml,part=strategies -->
```ocaml
let rec normal_step = function
  | App (Lam body, argument) -> Some (beta body argument)
  | App (f, x) ->
    (match normal_step f with
     | Some f' -> Some (App (f', x))
     | None -> Option.map (fun x' -> App (f, x')) (normal_step x))
  | Lam body ->
    Option.map (fun body -> Lam body) (normal_step body)
  | Bound _ | Free _ -> None

let rec value_step = function
  | App (Lam body, (Lam _ as argument)) ->
    Some (beta body argument)
  | App ((Lam _ as f), x) ->
    Option.map (fun x -> App (f, x)) (value_step x)
  | App (f, x) -> Option.map (fun f -> App (f, x)) (value_step f)
  | Bound _ | Free _ | Lam _ -> None

type result = Done of t | Limit of t
let reduce ~fuel step term =
  if fuel < 0 then invalid_arg "negative reduction fuel";
  let rec loop fuel term =
    match step term with
    | None -> Done term
    | Some _ when fuel = 0 -> Limit term
    | Some term -> loop (fuel - 1) term in
  loop fuel term
```

`normal_step` tries the outermost redex first. Otherwise it looks in the
function part, then in the argument, and it does look under `Lam`.

`value_step` fires a redex only when the argument is a lambda, the only kind of
value in this language. Otherwise it evaluates the function part and then the
argument. A bare `Lam` is finished: the last clause never looks inside a
function body. (OCaml leaves the order of evaluating a function and its
argument unspecified. For terms without effects the order does not change the
result, and the interpreter fixes one so that its traces are reproducible.)

`reduce` repeats a step function. Since some terms reduce forever, it takes a
budget of steps, the *fuel*. `Done t` means that no step applies to `t`.
`Limit t` means that the budget ran out with work remaining; this does not
tell us whether the term diverges or merely needed more fuel. For call-by-value
on an open term, `Done` can also mean stuck on a free variable, so we evaluate
only closed terms by value.

Here is the example of Section 5.2, with $\Omega$ stored safely as a finite
piece of syntax:

<!-- $MDX file=../projects/lambda/lambda_terms.ml,part=first_terms -->
```ocaml
let identity = Lam (Bound 0)
let self = Lam (App (Bound 0, Bound 0))
let omega = App (self, self)
let discarded = App (Lam identity, omega)
```

We open the interpreter and the module that holds these definitions, and run
both strategies:

```ocaml env=lambda
open Expressions.Lambda
open Lambda_terms
let () =
  assert (reduce ~fuel:20 normal_step discarded = Done identity);
  assert (match reduce ~fuel:20 value_step discarded with
    | Limit _ -> true | Done _ -> false);
  assert (beta (Lam (Bound 1)) (Free "y") = Lam (Free "y"))
```

#### Writing and Reading Terms

Counting binders by hand is error-prone for anything larger than `omega`. We
let OCaml count. `lam (fun x -> body)` builds $\lambda x.\mathit{body}$: while
the body is being built, the OCaml variable `x` stands for the bound variable,
and OCaml's own scoping rules make sure every variable has a binder.

<!-- $MDX file=../projects/lambda/lambda_terms.ml,part=notation -->
```ocaml
(* The deepest nesting of lambdas. *)
let rec height = function
  | Lam body -> 1 + height body
  | App (f, x) -> max (height f) (height x)
  | Bound _ | Free _ -> 0

(* Turn a free name into an index. *)
let rec bind name depth = function
  | Free x when x = name -> Bound depth
  | (Free _ | Bound _) as term -> term
  | Lam body -> Lam (bind name (depth + 1) body)
  | App (f, x) -> App (bind name depth f, bind name depth x)

let lam f =
  let name = "#" ^ string_of_int (height (f (Free "#"))) in
  Lam (bind name 0 (f (Free name)))
let lam2 f = lam (fun x -> lam (fun y -> f x y))
let lam3 f = lam (fun x -> lam2 (f x))
let lam4 f = lam (fun x -> lam3 (f x))

(* Application. It associates to the left and binds as loosely
   as [=]. *)
let ( $ ) f x = App (f, x)
```

`lam` gives the body a temporarily free variable and then has `bind` turn that
name into the index of the new binder: `0` at the top of the body and one more
under each lambda crossed. The temporary name must differ from the names used
by the lambdas built inside the body. Numbering it by the body's `height` does
that: a lambda inside the body is at most as high as the body, so its own body
is strictly lower. (The first call, `f (Free "#")`, only measures the height.)

Read `lam2 (fun x y -> ...)` as $\lambda x\,y.\ldots$ and `f $ a $ b` as the
application $f\,a\,b$. Terms built this way are the same data as terms written
with constructors:

```ocaml env=lambda
let () =
  assert (lam (fun x -> x) = identity);
  assert (lam (fun x -> x $ x) = self);
  assert (lam2 (fun x _y -> x) = Lam (Lam (Bound 1)));
  assert (lam2 (fun x y -> x $ y $ x)
          = Lam (Lam (App (App (Bound 1, Bound 0), Bound 1))));
  assert (lam (fun x -> x $ lam (fun _y -> x))
          = Lam (App (Bound 0, Lam (Bound 1))))
```

To read results we print terms back in OCaml's `fun` syntax. The names chosen
when the term was written are gone, so the printer invents some: `a` for the
outermost binder, `b` for the next, skipping names that occur free. After `z`
come `a1`, `b1` and so on. An index that points past all enclosing binders,
which a well-scoped term does not contain, is printed with a `#`.

<!-- $MDX file=../projects/lambda/lambda_terms.ml,part=show -->
```ocaml
let rec free_names = function
  | Free x -> [x]
  | Bound _ -> []
  | Lam body -> free_names body
  | App (f, x) -> free_names f @ free_names x

let show term =
  let taken = free_names term in
  (* a, b, ..., z, a1, b1, ... *)
  let letter i =
    String.make 1 (Char.chr (97 + i mod 26))
    ^ (if i < 26 then "" else string_of_int (i / 26)) in
  (* the name of binder number k: the k-th letter not taken *)
  let rec name k i =
    if List.mem (letter i) taken then name k (i + 1)
    else if k = 0 then letter i
    else name (k - 1) (i + 1) in
  let paren wrap s = if wrap then "(" ^ s ^ ")" else s in
  (* level 0: no parentheses; 1: function part; 2: argument *)
  let rec go depth level = function
    | Bound k when k >= depth -> "#" ^ string_of_int (k - depth)
    | Bound k -> name (depth - k - 1) 0
    | Free x -> x
    | App (f, x) ->
      paren (level > 1) (go depth 1 f ^ " " ^ go depth 2 x)
    | Lam _ as term ->
      paren (level > 0) ("fun" ^ binders depth term)
  and binders depth = function
    | Lam body -> " " ^ name depth 0 ^ binders (depth + 1) body
    | body -> " -> " ^ go depth 0 body in
  go 0 0 term
```

`Lambda_terms` also has the inverse of `show`. The function `read` parses a
string in this syntax and computes the indices, so a term can be typed as
text. Its source is in the module. It is a recursive descent parser, and
Chapter 7, when it parses the expression language of Chapter 3, explains
how such a parser is written. Names bound by a `fun` in the text
become indices, and all other names are free variables:

```ocaml env=lambda
# read "fun x y -> x (y x)";;
- : t = Lam (Lam (App (Bound 1, App (Bound 0, Bound 1))))
# show (read "fun x y -> x (y x)");;
- : string = "fun a b -> a (b a)"
# read "fun x -> x y";;
- : t = Lam (App (Bound 0, Free "y"))
```

We now have three ways to write a term and one piece of data behind them.
`lam` and `read` both compute indices, from OCaml binders and from text.
`show` goes back to text and has to invent names. Reading what `show` printed
returns the term we started from:

```ocaml env=lambda
let () =
  let term = Lam (Lam (App (Bound 1, App (Bound 0, Bound 1)))) in
  assert (lam2 (fun x y -> x $ (y $ x)) = term);
  assert (read "fun x y -> x (y x)" = term);
  assert (show term = "fun a b -> a (b a)");
  assert (read (show term) = term);
  assert (read (show omega) = omega)
```

![Three notations for one term. `lam2` and `read` compute the indices; `show` prints the term with names of its own choosing, and reading that text gives the same term back.](ch5-term-notations.svg){.technical-figure}

The tests of the module check `read (show t) = t` for every well-scoped term
up to a size bound, more than ten thousand of them, and check that `show`
never prints two different terms alike.

Three more helpers complete the workbench. `normal` computes a normal form and
fails if a generous budget runs out. `by_value` evaluates by value and reports
exhaustion as `None`. `trace` prints the first steps of a reduction.

<!-- $MDX file=../projects/lambda/lambda_terms.ml,part=run -->
```ocaml
let normal term =
  match reduce ~fuel:100_000 normal_step term with
  | Done result -> result
  | Limit _ -> failwith "normal: out of fuel"

let by_value term =
  match reduce ~fuel:10_000 value_step term with
  | Done value -> Some value
  | Limit _ -> None

let trace ~fuel step term =
  let rec loop fuel term =
    print_endline (show term);
    if fuel > 0 then Option.iter (loop (fuel - 1)) (step term) in
  loop fuel term
```

Here are the two strategies on $(\lambda x.x\,x)\,(I\,I)$, a term on which both
finish:

```ocaml env=lambda
let twice_used = lam (fun x -> x $ x) $ (identity $ identity)
```

```ocaml env=lambda
# trace ~fuel:10 normal_step twice_used;;
(fun a -> a a) ((fun a -> a) (fun a -> a))
(fun a -> a) (fun a -> a) ((fun a -> a) (fun a -> a))
(fun a -> a) ((fun a -> a) (fun a -> a))
(fun a -> a) (fun a -> a)
fun a -> a
- : unit = ()
# trace ~fuel:10 value_step twice_used;;
(fun a -> a a) ((fun a -> a) (fun a -> a))
(fun a -> a a) (fun a -> a)
(fun a -> a) (fun a -> a)
fun a -> a
- : unit = ()
```

Normal order copied the unevaluated argument and then had to reduce it twice.
Call-by-value reduced it once, before copying. Section 5.12 returns to this
difference.

### 5.4 Booleans

Now we program. The plan for the rest of the chapter is to rebuild, from
functions alone, the data and control that Chapters 1–3 took from OCaml.
There are several ways to encode each kind of data. We begin with the oldest,
due to Church.

What does a boolean do? It chooses between two alternatives. The **Church
encoding** takes this literally and represents a truth value as a *selector*:

- true selects the first of two arguments: $\mathtt{c\_true} = \lambda x\,y.x$;
- false selects the second: $\mathtt{c\_false} = \lambda x\,y.y$.

<!-- $MDX file=../projects/lambda/lambda_encodings.ml,part=booleans -->
```ocaml
let c_true = lam2 (fun x _y -> x)   (* select the first argument *)
let c_false = lam2 (fun _x y -> y)  (* select the second *)
```

From here on the definitions come from `Lambda_encodings`:

```ocaml env=lambda
open Lambda_encodings
```

With selectors, conjunction needs no truth table:

$$\mathtt{c\_and} = \lambda x\,y.\; x\;y\;\mathtt{c\_false}$$

Apply the selector $x$ to two candidates for the answer. If $x$ is true it
selects $y$, and the conjunction is true exactly when $y$ is. If $x$ is false
it selects `c_false`.

<!-- $MDX file=../projects/lambda/lambda_encodings.ml,part=conjunction -->
```ocaml
(* if x then y else false *)
let c_and = lam2 (fun x y -> x $ y $ c_false)
```

Let us reduce $\mathtt{c\_and}\;\mathtt{c\_true}\;\mathtt{c\_true}$ by hand:

$$
\begin{aligned}
(\lambda x\,y.\; x\;y\;\mathtt{c\_false})\;(\lambda x\,y.x)\;(\lambda x\,y.x)
  &\rightsquigarrow^* (\lambda x\,y.x)\;(\lambda x\,y.x)\;\mathtt{c\_false} \\
  &\rightsquigarrow^* \lambda x\,y.x
\end{aligned}
$$

The result is `c_true`. The interpreter shows every step. Remember that it has
renamed the variables, and that it prints nested functions with one `fun`:

```ocaml env=lambda
# trace ~fuel:10 normal_step (c_and $ c_true $ c_true);;
(fun a b -> a b (fun c d -> d)) (fun a b -> a) (fun a b -> a)
(fun a -> (fun b c -> b) a (fun b c -> c)) (fun a b -> a)
(fun a b -> a) (fun a b -> a) (fun a b -> b)
(fun a b c -> b) (fun a b -> b)
fun a b -> a
- : unit = ()
```

To test encodings we translate between OCaml's booleans and ours. Decoding
compares normal forms:

<!-- $MDX file=../projects/lambda/lambda_encodings.ml,part=bool_codec -->
```ocaml
let encode_bool b = if b then c_true else c_false
let decode_bool term =
  let result = normal term in
  if result = c_true then true
  else if result = c_false then false
  else invalid_arg "decode_bool: not a boolean"
```

```ocaml env=lambda
let () =
  List.iter (fun (x, y) ->
      let encoded = c_and $ encode_bool x $ encode_bool y in
      assert (decode_bool encoded = (x && y)))
    [true, true; true, false; false, true; false, false]
```

One property of `&&` is missing. In OCaml, `false && e` does not evaluate `e`.
Under call-by-value, `c_and` receives both arguments already evaluated: an
encoded boolean selects between values, not between computations. Section 5.10
shows what to do when that matters.

Before reading on, try to define `c_or` and `c_not` (Exercise 4). Think about
what `c_or` should return when its first argument is true, and when it is
false.

### 5.5 If-Then-Else and Pairs

We have been using a conditional without naming it. An encoded boolean applied
to two branches *is* the conditional:

<!-- $MDX file=../projects/lambda/lambda_encodings.ml,part=conditional -->
```ocaml
(* The boolean selects the branch. *)
let if_then_else = lam3 (fun b t e -> b $ t $ e)
```

```ocaml env=lambda
let () =
  let yes = Free "yes" and no = Free "no" in
  assert (normal (if_then_else $ c_true $ yes $ no) = yes);
  assert (normal (if_then_else $ c_false $ yes $ no) = no)
```

The branches in this test are free variables. Open terms are convenient
probes: whatever comes out, we can see which input it was.

Is `if_then_else` just the identity function? By eta, yes:
$\lambda b\,t\,e.\;b\;t\;e$ and $\lambda b.b$ are equal. They are different
normal forms, so beta alone does not identify them, but they behave alike on
every argument. For instance, `if_then_else $ c_true` reduces to `c_true`:

```ocaml env=lambda
# show (normal (if_then_else $ c_true));;
- : string = "fun a b -> a"
```

#### Pairs

A pair has to remember two values and hand them over on request. We make it a
function that waits for a selector and applies it to both components:

<!-- $MDX file=../projects/lambda/lambda_encodings.ml,part=pairs -->
```ocaml
(* We couple things by passing them together. *)
let c_pair = lam3 (fun m n x -> x $ m $ n)
let c_first = lam (fun p -> p $ c_true)
let c_second = lam (fun p -> p $ c_false)
```

To extract the first component we pass `c_true`, which selects the first of
two arguments; to extract the second we pass `c_false`. By hand:

$$
\mathtt{c\_first}\;(\mathtt{c\_pair}\;a\;b)
  \rightsquigarrow^* (\lambda x.\;x\;a\;b)\;\mathtt{c\_true}
  \rightsquigarrow \mathtt{c\_true}\;a\;b
  \rightsquigarrow^* a.
$$

```ocaml env=lambda
let () =
  let a = Free "a" and b = Free "b" in
  assert (normal (c_first $ (c_pair $ a $ b)) = a);
  assert (normal (c_second $ (c_pair $ a $ b)) = b)
```

Booleans and pairs follow one scheme. The encoded value does not expose
constructors to be matched on. It *is* its own elimination: it takes the
consumer of its contents as an argument. Larger tuples work in the same way,
for example $\mathtt{c\_triple} = \lambda l\,m\,n\,x.\;x\;l\;m\;n$.

### 5.6 Pair-Encoded Natural Numbers

Numbers are the real test of whether functions can represent data. Our first
encoding builds a number out of what we already have. Zero is the identity
function. The successor of $n$ is a pair of `c_false` and $n$. The number is the
depth of nesting:

<!-- $MDX file=../projects/lambda/lambda_encodings.ml,part=pair_numbers -->
```ocaml
(* Start with the identity. *)
let pn0 = lam (fun x -> x)
(* Stack another pair. *)
let pn_succ = lam (fun n -> c_pair $ c_false $ n)

(* Extract the nested number. *)
let pn_pred = lam (fun x -> x $ c_false)
(* Check for the base case. *)
let pn_is_zero = lam (fun x -> x $ c_true)
```

So one is `c_pair c_false pn0`, two is `c_pair c_false (c_pair c_false pn0)`,
and so on.

![The pair-encoded number three. Each pair holds `c_false` and the next smaller number, and zero is the identity. Applying a number to `c_true` or to `c_false` selects the answer of `pn_is_zero` or of `pn_pred`.](ch5-pair-numeral.svg){.technical-figure}

How do the two observers work? A number is applied to a selector.

- A successor is a pair, so it hands its two components to the selector.
  `c_false` selects the second component, the predecessor. `c_true` selects
  the first component, which is `c_false`: "no, I am not zero".
- Zero is the identity, so applying it to `c_true` returns `c_true`: "yes".

`pn_pred` is meaningful only for successors. Applied to zero it returns
`c_false`, which is not a number.

For testing we convert from and to OCaml integers. The decoder asks the encoded
number whether it is zero, and if not, counts one and continues with its
predecessor:

<!-- $MDX file=../projects/lambda/lambda_encodings.ml,part=pair_number_codec -->
```ocaml
let rec encode_pnat n =
  if n <= 0 then pn0 else pn_succ $ encode_pnat (n - 1)
let rec decode_pnat term =
  if decode_bool (pn_is_zero $ term) then 0
  else 1 + decode_pnat (pn_pred $ term)
```

```ocaml env=lambda
# decode_pnat (encode_pnat 5);;
- : int = 5
# print_endline (show (normal (encode_pnat 2)));;
fun a -> a (fun b c -> c) (fun b -> b (fun c d -> d) (fun c -> c))
- : unit = ()
```

The observers behave as described, on three and on zero:

```ocaml env=lambda
let () =
  let three = encode_pnat 3 in
  assert (not (decode_bool (pn_is_zero $ three)));
  assert (decode_bool (pn_is_zero $ pn0));
  assert (normal (pn_pred $ three) = normal (encode_pnat 2));
  assert (normal (pn_pred $ pn0) = c_false)
```

The recursion in `encode_pnat` and `decode_pnat` happens in OCaml, outside
the calculus. We cannot yet write a lambda term that adds two of these numbers,
because addition must repeat a step a varying number of times. Section 5.8
supplies recursion; first, a representation of numbers with repetition built
in.

### 5.7 Church Numerals

![A camel crosses a stream on identical stepping stones; a second camel, one stone behind, takes the same steps](Curious_OCaml-chapter_5-scene.jpg){.chapter-image width=100%}<!-- inline illustration -->

Recall `power f n` from Chapter 3, which composes a function with itself $n$
times. A **Church numeral** is that idea used as a representation: the number $n$ is
the function that takes $f$ and $x$ and applies $f$ to $x$ $n$ times,
$\lambda f\,x.\,f^n(x)$.

<!-- $MDX file=../projects/lambda/lambda_encodings.ml,part=church_numerals -->
```ocaml
let cn0 = lam2 (fun _f x -> x)   (* the same term as c_false *)
let cn1 = lam2 (fun f x -> f $ x)
let cn2 = lam2 (fun f x -> f $ (f $ x))
let cn3 = lam2 (fun f x -> f $ (f $ (f $ x)))
```

A numeral *is* the act of doing something $n$ times. Zero applications of $f$
return $x$, so `cn0` and `c_false` are one and the same term. In an untyped
language only our intentions tell a number from a boolean.

The successor of $n$ applies $f$ once more:

<!-- $MDX file=../projects/lambda/lambda_encodings.ml,part=church_successor -->
```ocaml
let cn_succ = lam3 (fun n f x -> f $ (n $ f $ x))
```

Numerals are easy to produce and to read back. `church n` writes the normal
form directly with indices, and `decode_cnat` counts the applications in a
normal form:

<!-- $MDX file=../projects/lambda/lambda_encodings.ml,part=church_codec -->
```ocaml
let church n =
  if n < 0 then invalid_arg "negative numeral";
  let rec times n =
    if n = 0 then Bound 0 else App (Bound 1, times (n - 1)) in
  Lam (Lam (times n))

let decode_cnat term =
  let rec count = function
    | Bound 0 -> 0
    | App (Bound 1, rest) -> 1 + count rest
    | _ -> invalid_arg "decode_cnat: not a numeral" in
  match normal term with
  | Lam (Lam body) -> count body
  | _ -> invalid_arg "decode_cnat: not a numeral"
```

```ocaml env=lambda
let () =
  assert (cn3 = church 3);
  assert (normal (cn_succ $ cn2) = cn3)
```

Now try it yourself: define addition, multiplication, a test for zero, and the
predecessor function. The first three are within reach. The predecessor is
hard. The story goes that even Church could not find it, and that his student
Stephen Kleene worked it out while at the dentist. Make an attempt before
reading on.

#### Addition and Multiplication

<!-- $MDX file=../projects/lambda/lambda_encodings.ml,part=church_arithmetic -->
```ocaml
(* Put n more f in front. *)
let cn_add = lam4 (fun n m f x -> n $ f $ (m $ f $ x))
(* Repeat "m of f" n times. *)
let cn_mult = lam3 (fun n m f -> n $ (m $ f))
```

To add, apply $f$ to $x$ $m$ times, then $n$ more times. To multiply, observe
that `m f` is the function "apply $f$ $m$ times", and repeat *that* function
$n$ times.

![Addition runs the three applications of `cn3` and then two more. Multiplication repeats the whole block `cn3 f` twice.](ch5-church-arithmetic.svg){.technical-figure}

```ocaml env=lambda
# decode_cnat (cn_add $ cn2 $ cn3);;
- : int = 5
# decode_cnat (cn_mult $ cn2 $ cn3);;
- : int = 6
# show (normal (cn_mult $ cn2 $ cn3));;
- : string = "fun a b -> a (a (a (a (a (a b)))))"
```

For the zero test, here is a hint: what happens when a numeral iterates a
function that always returns `c_false`, starting from `c_true`? Section 5.8
gives the answer.

#### The Predecessor

A numeral only knows how to apply $f$ *more* times. There is no way to take an
application back, so the predecessor has to arrange, in advance, for one
application not to happen:

<!-- $MDX file=../projects/lambda/lambda_encodings.ml,part=church_predecessor -->
```ocaml
let cn_pred =
  lam3 (fun n f x ->
    n
      $ lam2 (fun g h -> h $ (g $ f))  (* s: one more link *)
      $ lam (fun _ -> x)               (* z: the start *)
      $ lam (fun u -> u))              (* finally, the identity *)
```

The numeral $n$ does not iterate $f$ here. It iterates the function called `s`
in the comment, starting from `z`, and builds the chain
$s\,(s \cdots (s\,z))$ with $n$ links. Each link is a function still waiting
for an argument $h$:

- $z\,h = x$, whatever $h$ is;
- $s\,g\,h = h\,(g\,f)$: run the inner chain $g$ with $f$, then apply $h$ to
  the result.

So a chain of $k$ links applied to $f$ computes $f^k(x)$: each link
contributes one $f$. The predecessor applies the complete chain to the
identity instead. The outermost link then contributes nothing, the links below
it still receive $f$, and $n-1$ applications remain.

![The chain `s (s (s z))` as nested links. Each link passes `f` inward and applies its own argument to what comes back. Only the outer link was given the identity, so two applications of `f` come out.](ch5-predecessor-chain.svg){.technical-figure}

#### Tracing `cn_pred cn3`

Abbreviate `fun g h -> h (g f)` as `s`, `fun _ -> x` as `z` and `fun u -> u`
as `id`, with `f` and `x` free. Each line below is beta-equal to the previous
one:

```text
cn_pred cn3 f x
  = cn3 s z id          definition of cn_pred
  = s (s (s z)) id      cn3 iterates s three times, starting from z
  = id (s (s z) f)      the outer link receives id
  = s (s z) f
  = f (s z f)           this link receives f
  = f (f (z f))         and so does this one
  = f (f x)             z ignores its argument
```

We do not have to trust the hand calculation. Every line is a term, and all of
them must have the same normal form:

```ocaml env=lambda
let () =
  let f = Free "f" and x = Free "x" in
  let s = lam2 (fun g h -> h $ (g $ f)) in
  let z = lam (fun _ -> x) and id = identity in
  let trace_lines = [
    cn_pred $ cn3 $ f $ x;
    cn3 $ s $ z $ id;
    s $ (s $ (s $ z)) $ id;
    id $ (s $ (s $ z) $ f);
    s $ (s $ z) $ f;
    f $ (s $ z $ f);
    f $ (f $ (z $ f));
    f $ (f $ x) ] in
  let two_steps = f $ (f $ x) in
  let agrees line = normal line = two_steps in
  assert (List.for_all agrees trace_lines);
  assert (decode_cnat (cn_pred $ cn3) = 2);
  assert (decode_cnat (cn_pred $ cn0) = 0)
```

The predecessor of zero is zero: with no links, `z` receives the identity and
returns `x`.

There is another route to the predecessor: iterate on a pair $(k, k+1)$,
starting from $(0, 0)$, and take the first component at the end (Exercise 4).
Both solutions carry extra state through the iteration, and both take a number
of steps proportional to $n$ to subtract one.

### 5.8 Recursion: Fixpoint Combinators

We can encode data. Can we encode recursive *computation*? The lambda calculus
has no `let rec` and no primitive `fix`; a function has no name by which to
call itself. Recursion comes from **fixpoint combinators**: closed terms that
compute a fixed point of any function given to them.

#### Turing's Combinator

$$\Theta = A\,A \qquad\text{where}\qquad A = \lambda x\,y.\;y\,(x\,x\,y)$$

Apply $\Theta$ to an arbitrary term $F$ and reduce:

$$
\Theta\,F = A\,A\,F
  \rightsquigarrow (\lambda y.\;y\,(A\,A\,y))\,F
  \rightsquigarrow F\,(A\,A\,F) = F\,(\Theta\,F).
$$

In two steps, $\Theta\,F \rightsquigarrow^* F\,(\Theta\,F)$. Writing $N$ for
$\Theta\,F$, we have $N =_\beta F\,N$: the term $N$ is a fixed point of $F$.

#### Curry's Combinator

$$\mathbf{Y} = \lambda f.\;(\lambda x.\;f\,(x\,x))\,(\lambda x.\;f\,(x\,x))$$

Write $W$ for $\lambda x.\;F\,(x\,x)$. Then

$$
\mathbf{Y}\,F \rightsquigarrow W\,W \rightsquigarrow F\,(W\,W)
\qquad\text{and}\qquad
F\,(\mathbf{Y}\,F) \rightsquigarrow F\,(W\,W).
$$

Both sides reduce to the same term, so $\mathbf{Y}\,F =_\beta F\,(\mathbf{Y}\,F)$.
Unlike $\Theta\,F$, the term $\mathbf{Y}\,F$ does not *reduce* to
$F\,(\mathbf{Y}\,F)$; the equation needs one step read backwards.

#### A Combinator for Call-by-Value

$$\mathtt{fix} = \lambda f'.\;(\lambda f\,x.\;f'\,(f\,f)\,x)\,(\lambda f\,x.\;f'\,(f\,f)\,x)$$

Write $V$ for $\lambda f\,x.\;F\,(f\,f)\,x$. Then

$$
\mathtt{fix}\,F \rightsquigarrow V\,V
  \rightsquigarrow \lambda x.\;F\,(V\,V)\,x
  =_\beta \lambda x.\;F\,(\mathtt{fix}\,F)\,x
  =_\eta F\,(\mathtt{fix}\,F).
$$

This time the fixed-point equation holds up to eta. The extra $\lambda x$ looks
like a blemish. Under call-by-value it is what makes the combinator work.

<!-- $MDX file=../projects/lambda/lambda_encodings.ml,part=fixpoints -->
```ocaml
let theta =
  let a = lam2 (fun x y -> y $ (x $ x $ y)) in
  a $ a
let y_comb =
  lam (fun f ->
    let w = lam (fun x -> f $ (x $ x)) in
    w $ w)
let fix =
  lam (fun f' ->
    let v = lam2 (fun f x -> f' $ (f $ f) $ x) in
    v $ v)
```

#### Unfolding Without End

The fixed-point equation can be used from left to right forever:

$$
\Theta\,F \rightsquigarrow^* F\,(\Theta\,F)
  \rightsquigarrow^* F\,(F\,(\Theta\,F))
  \rightsquigarrow^* F\,(F\,(F\,(\Theta\,F)))
  \rightsquigarrow^* \cdots
$$

The interpreter shows the same for $\mathbf{Y}$ with a free variable `F`, which
never consumes anything:

```ocaml env=lambda
# trace ~fuel:3 normal_step (y_comb $ Free "F");;
(fun a -> (fun b -> a (b b)) (fun b -> a (b b))) F
(fun a -> F (a a)) (fun a -> F (a a))
F ((fun a -> F (a a)) (fun a -> F (a a)))
F (F ((fun a -> F (a a)) (fun a -> F (a a))))
- : unit = ()
```

Every recursive definition made with a fixpoint combinator has such an
infinite reduction sequence: we can always choose to unfold the recursive call
next. The beta rule only says which terms are equal. An implementation that
picked redexes carelessly could loop on every recursive function, so the
strategy matters.

Normal order behaves well. It reduces $F\,(\Theta\,F)$ at the outside first, and
unfolds $\Theta\,F$ again only if the body of $F$ puts it where it is needed.
Call-by-value does not. Before applying $F$ it must turn the argument into a
value:

$$
\mathbf{Y}\,F \rightsquigarrow W\,W \rightsquigarrow F\,(W\,W)
  \rightsquigarrow F\,(F\,(W\,W)) \rightsquigarrow \cdots
$$

The argument $W\,W$ never becomes a value, and $F$ is never applied.

With `fix`, call-by-value stops after two steps:

$$
\mathtt{fix}\,F \rightsquigarrow V\,V \rightsquigarrow \lambda x.\;F\,(V\,V)\,x.
$$

The result is a function, and weak evaluation does not look inside it. The
recursive call $V\,V$ waits there until the function is applied, like the
partially applied `fix v` of Section 5.1. On an argument $v$:

$$
\begin{aligned}
\mathtt{fix}\,F\,v
  &\rightsquigarrow V\,V\,v \\
  &\rightsquigarrow (\lambda x.\;F\,(V\,V)\,x)\,v \\
  &\rightsquigarrow F\,(V\,V)\,v \\
  &\rightsquigarrow F\,(\lambda x.\;F\,(V\,V)\,x)\,v \\
  &\rightsquigarrow \text{the body of } F \text{ decides what happens next}
\end{aligned}
$$

This is why the eta-expanded form is needed. In the pure calculus
$\lambda x.\;F\,N\,x$ and $F\,N$ are equal, but only the first is a value.

![Under call-by-value, `Y F` keeps reducing an argument that never becomes a value. `fix F` stops at a function, and the recursive call waits inside it until an argument arrives.](ch5-fixpoint-by-value.svg){.technical-figure}

Let us check these claims on the simplest possible $F$: one that ignores the
recursive call and returns its argument.

```ocaml env=lambda
let ignore_self = lam2 (fun _self n -> n)
let finishes step combinator =
  let term = combinator $ ignore_self $ identity in
  match reduce ~fuel:1000 step term with
  | Done result -> result = identity
  | Limit _ -> false
let () =
  let all = [theta; y_comb; fix] in
  assert (List.for_all (finishes normal_step) all);
  assert (not (finishes value_step theta));
  assert (not (finishes value_step y_comb));
  assert (finishes value_step fix)
```

The budget of 1000 steps is not what tells us that $\Theta$ and $\mathbf{Y}$
loop under call-by-value; the derivation above is. We can also check the
derivation itself, step by step. `reduce ~fuel:k` returns `Limit t`, where `t`
is the term after `k` steps, as long as more steps remain:

```ocaml env=lambda
let () =
  let f = ignore_self and v0 = identity in
  let w = lam (fun x -> f $ (x $ x)) in
  let v = lam2 (fun g x -> f $ (g $ g) $ x) in
  let waiting = lam (fun x -> f $ (v $ v) $ x) in
  let after k term = reduce ~fuel:k value_step term in
  assert (after 1 (y_comb $ f) = Limit (w $ w));
  assert (after 2 (y_comb $ f) = Limit (f $ (w $ w)));
  assert (after 3 (y_comb $ f) = Limit (f $ (f $ (w $ w))));
  assert (after 1 (fix $ f) = Limit (v $ v));
  assert (after 9 (fix $ f) = Done waiting);
  assert (after 4 (fix $ f $ v0) = Limit (f $ waiting $ v0))
```

In OCaml we write `let rec`. Fixpoint combinators are not a replacement for it;
they show that recursion needs no primitive, and they make the role of the
evaluation strategy visible.

#### Why "Fixpoint"?

Our derivations established equations of the form $x = f(x)$. A value $x$ with
this property is a **fixpoint** of $f$. An arithmetic function can have several
fixpoints: $f(x) = x^2$ has $0$ and $1$. It can have none: $f(x) = x + 1$.

A recursive definition is an equation of the same kind, with the defined name
on both sides: `fact n = if n = 0 then 1 else n * fact (n - 1)`. To turn such a
specification into a definition, we solve it for the recurring name. Rewrite
the equation as $x = f(x)$ where $x$ is that name, and then $x = \mathtt{fix}\,f$.
In the lambda calculus, unlike in arithmetic, *every* $f$ has a fixpoint,
because the combinators accept any term.

#### Deriving Factorial

Let us go through the process for the factorial of a Church numeral. We drop
the prefix `cn_` and shorten `if_then_else` to `if_t_e`:

$$
\begin{aligned}
\mathtt{fact}\;n &= \mathtt{if\_t\_e}\;(\mathtt{is\_zero}\;n)\;\mathtt{cn1}\;
  (\mathtt{mult}\;n\;(\mathtt{fact}\;(\mathtt{pred}\;n))) \\
\mathtt{fact} &= \lambda n.\;\mathtt{if\_t\_e}\;(\mathtt{is\_zero}\;n)\;\mathtt{cn1}\;
  (\mathtt{mult}\;n\;(\mathtt{fact}\;(\mathtt{pred}\;n))) \\
\mathtt{fact} &= (\lambda f\,n.\;\mathtt{if\_t\_e}\;(\mathtt{is\_zero}\;n)\;\mathtt{cn1}\;
  (\mathtt{mult}\;n\;(f\;(\mathtt{pred}\;n))))\;\mathtt{fact} \\
\mathtt{fact} &= \mathtt{fix}\;(\lambda f\,n.\;\mathtt{if\_t\_e}\;(\mathtt{is\_zero}\;n)\;\mathtt{cn1}\;
  (\mathtt{mult}\;n\;(f\;(\mathtt{pred}\;n))))
\end{aligned}
$$

The first line is the specification. The second moves the parameter to the
right. The third abstracts the recursive occurrence as a parameter $f$, which
gives the shape $x = F\,x$. The last line is a definition: its right-hand side
is a closed term in which `fact` no longer occurs.

It needs the zero test, which follows the hint of Section 5.7:

<!-- $MDX file=../projects/lambda/lambda_encodings.ml,part=factorial -->
```ocaml
let cn_is_zero = lam (fun n -> n $ lam (fun _ -> c_false) $ c_true)

let fact =
  fix $ lam2 (fun f n ->
    if_then_else $ (cn_is_zero $ n)
      $ cn1
      $ (cn_mult $ n $ (f $ (cn_pred $ n))))
```

```ocaml env=lambda
# decode_cnat (fact $ cn3);;
- : int = 6
```

`decode_cnat` uses normal order, and under normal order this definition works
with any of the three combinators. Under call-by-value it loops even with
`fix`, for a reason that has nothing to do with the combinator. Section 5.10
finds the reason and repairs it.

### 5.9 Lists and Trees: Scott Encodings

With numbers and recursion available, we can encode the recursive datatypes of
Chapter 2. The scheme is the one behind booleans and pairs: a value takes one
argument per variant, and applies the argument for its own variant to its
fields.

A list is either empty or an element followed by another list. Two variants,
so two arguments:

- $\mathtt{cons}\;h\;t = \lambda x\,y.\;x\;h\;t$ applies the first argument to
  the head and the tail;
- $\mathtt{nil} = \lambda x\,y.\;y$ returns the second argument.

A function that adds up a list of Church numerals satisfies

$$\mathtt{addlist}\;l = l\;(\lambda h\,t.\;\mathtt{cn\_add}\;h\;(\mathtt{addlist}\;t))\;\mathtt{cn0},$$

and solving for the recurring name as in Section 5.8 gives a definition:

$$\mathtt{addlist} = \mathtt{fix}\;(\lambda f\,l.\;l\;(\lambda h\,t.\;\mathtt{cn\_add}\;h\;(f\;t))\;\mathtt{cn0}).$$

For trees, let us keep the elements in the leaves this time:

- $\mathtt{leaf}\;n = \lambda x\,y.\;x\;n$ applies the first argument to the
  element;
- $\mathtt{node}\;l\;r = \lambda x\,y.\;y\;l\;r$ applies the second argument to
  the two subtrees.

$$\mathtt{addtree} = \mathtt{fix}\;(\lambda f\,t.\;t\;(\lambda n.n)\;(\lambda l\,r.\;\mathtt{cn\_add}\;(f\;l)\;(f\;r)))$$

<!-- $MDX file=../projects/lambda/lambda_encodings.ml,part=lists_and_trees -->
```ocaml
let nil = lam2 (fun _x y -> y)
let cons = lam4 (fun h t x _y -> x $ h $ t)
let addlist =
  fix $ lam2 (fun f l ->
    l $ lam2 (fun h t -> cn_add $ h $ (f $ t)) $ cn0)

let leaf = lam3 (fun n x _y -> x $ n)
let node = lam4 (fun l r _x y -> y $ l $ r)
let addtree =
  fix $ lam2 (fun f t ->
    t $ lam (fun n -> n)
      $ lam2 (fun l r -> cn_add $ (f $ l) $ (f $ r)))
```

```ocaml env=lambda
let numbers = cons $ cn1 $ (cons $ cn2 $ (cons $ church 7 $ nil))
let subtree = node $ (leaf $ cn3) $ (leaf $ church 7)
let tree = node $ subtree $ (leaf $ cn1)
```

```ocaml env=lambda
# decode_cnat (addlist $ numbers);;
- : int = 10
# decode_cnat (addtree $ subtree);;
- : int = 10
# decode_cnat (addtree $ tree);;
- : int = 11
```

`addtree` hands the tree two branches, and the tree picks one. A leaf calls
the first branch with its number. A node calls the second with its two
subtrees, whose sums are then added: 10 for `subtree`, 11 for `tree`.

![The tree `node (node (leaf 3) (leaf 7)) (leaf 1)` and its encoding. A leaf calls the first branch with its number, and a node calls the second with its two subtrees. The sums 10 and 11 are what `addtree` returns at the two nodes.](ch5-scott-tree.svg){.technical-figure}

#### The General Pattern

Look back at the encodings of booleans, pairs, lists and trees. A variant type
with $n$ variants becomes functions of $n$ arguments. If the $k$-th variant
$C_k$ has $m_k$ fields, the term $c_k$ that encodes it is

$$C_k(v_1, \ldots, v_{m_k}) \;\sim\; c_k\;v_1 \ldots v_{m_k} = \lambda x_1 \ldots x_n.\;x_k\;v_1 \ldots v_{m_k}.$$

Using such a value is a one-level `match`: the $k$-th argument is the branch
for the $k$-th variant, and it receives the fields. A missing branch is
impossible, since the value takes all $n$ arguments. This is the **Scott
encoding** of a datatype.

Natural numbers are a datatype too, `type nat = Zero | Succ of nat`, and the
pattern applies to them:

$$\mathit{zero}=\lambda z\,s.\;z,\qquad \mathit{succ}=\lambda n.\;\lambda z\,s.\;s\;n.$$

<!-- $MDX file=../projects/lambda/lambda_encodings.ml,part=scott_numerals -->
```ocaml
let scott_zero = lam2 (fun z _s -> z)
let scott_succ = lam3 (fun n _z s -> s $ n)
let scott_pred = lam (fun n -> n $ scott_zero $ identity)
```

```ocaml env=lambda
let () =
  let one = scott_succ $ scott_zero in
  assert (scott_succ = Lam (Lam (Lam (App (Bound 0, Bound 2)))));
  assert (normal (scott_pred $ one) = scott_zero);
  assert (normal (scott_pred $ (scott_succ $ one)) = normal one);
  assert (normal (scott_pred $ scott_zero) = scott_zero)
```

The predecessor is a case analysis: zero maps to zero, and a successor hands
over the number it contains. It takes a constant number of steps. The
pair-encoded numbers of Section 5.6 are a variation on the same idea.

#### Church Versus Scott

The two families of encodings answer different questions.

- A **Scott**-encoded value performs *one step of case analysis*. It gives
  the immediate fields to the branch for its variant, and the fields are
  again encoded values. Processing a whole structure needs recursion, hence
  `fix` in `addlist`.
- A **Church**-encoded value performs the *whole recursion*: it is its own
  fold. A Church numeral iterates $f$; a Church list combines its elements with
  a function supplied by the caller. Summing needs no `fix`, but taking a
  structure apart one layer at a time, as in the predecessor, takes work.

For types without recursive fields, such as booleans and pairs, the two
encodings coincide. Here is the Church list for comparison:

<!-- $MDX file=../projects/lambda/lambda_encodings.ml,part=church_lists -->
```ocaml
let ch_nil = lam2 (fun _c n -> n)
let ch_cons = lam4 (fun h t c n -> c $ h $ (t $ c $ n))
let ch_sum = lam (fun l -> l $ cn_add $ cn0)    (* no fix needed *)
```

```ocaml env=lambda
let () =
  let ch_numbers = ch_cons $ cn1 $ (ch_cons $ cn2 $ ch_nil) in
  assert (decode_cnat (ch_sum $ ch_numbers) = 3)
```

Chapter 6 studies folds over ordinary OCaml lists and trees; a Church encoding
is what remains when the fold is all we keep.

### 5.10 Looping Recursion

Everything so far was checked with normal order. OCaml evaluates by value, and
there a correct definition can still loop. Let us define addition for the
pair-encoded numbers:

<!-- $MDX file=../projects/lambda/lambda_encodings.ml,part=pair_addition -->
```ocaml
let pn_add =
  fix $ lam3 (fun f m n ->
    if_then_else $ (pn_is_zero $ m)
      $ n
      $ (pn_succ $ (f $ (pn_pred $ m) $ n)))
```

```ocaml env=lambda
let pn3 = encode_pnat 3
```

Under normal order it computes $3 + 3$. By value, with the combinator made for
call-by-value, it runs out of fuel:

```ocaml env=lambda
# decode_pnat (pn_add $ pn3 $ pn3);;
- : int = 6
# by_value (pn_add $ pn3 $ pn3);;
- : t option = None
```

What went wrong? Nothing, as far as the equations are concerned. But
call-by-value computes arguments before calling a function, and the branches
of `if_then_else` are arguments. The "else" branch
`pn_succ (f (pn_pred m) n)` is evaluated whatever `pn_is_zero m` returns. When
`m` is zero it makes a recursive call, which evaluates its own "else" branch,
and so on forever.

Why did `addlist` and `addtree` not have this problem? Check that they run by
value:

```ocaml env=lambda
let () =
  let sum = by_value (addlist $ numbers) in
  let total = by_value (addtree $ tree) in
  match sum, total with
  | Some sum, Some total ->
    assert (decode_cnat sum = 10 && decode_cnat total = 11)
  | _ -> assert false
```

Look at where their recursive calls are. In
`fun h t -> cn_add h (f t)` the call `f t` is inside a function, and weak
evaluation does not enter a function until it is applied. The list decides
whether to apply it: `nil` never does. The recursive call is **guarded**.

To avoid looping recursion under call-by-value, guard every recursive call.
For a conditional, wrap each branch in a function of an unused argument, let
the boolean select one of these functions, and apply the selected one to a
dummy value:

<!-- $MDX file=../projects/lambda/lambda_encodings.ml,part=guarded_addition -->
```ocaml
let pn_add_guarded =
  fix $ lam3 (fun f m n ->
    if_then_else $ (pn_is_zero $ m)
      $ lam (fun _ -> n)
      $ lam (fun _ -> pn_succ $ (f $ (pn_pred $ m) $ n))
      $ identity)

let add_by_value m n =
  let term = pn_add_guarded $ encode_pnat m $ encode_pnat n in
  match by_value term with
  | Some value -> decode_pnat value
  | None -> failwith "out of fuel"
```

```ocaml env=lambda
# add_by_value 0 3;;
- : int = 3
# add_by_value 3 3;;
- : int = 6
# add_by_value 3 7;;
- : int = 10
```

When `m` is zero, the first function is selected and applied, and the
recursive call inside the second is never evaluated. The dummy argument is the
identity because the pure calculus has no unit value; any closed term would do.

![The conditional of `pn_add` when `m` is zero. Unguarded, the else-branch is evaluated before the boolean selects, and it calls `f` again. Guarded, both branches are functions, and only the selected one is applied.](ch5-guarded-branches.svg){.technical-figure}

The factorial is repaired in the same way:

<!-- $MDX file=../projects/lambda/lambda_encodings.ml,part=guarded_factorial -->
```ocaml
let fact_guarded =
  fix $ lam2 (fun f n ->
    if_then_else $ (cn_is_zero $ n)
      $ lam (fun _ -> cn1)
      $ lam (fun _ -> cn_mult $ n $ (f $ (cn_pred $ n)))
      $ identity)
```

```ocaml env=lambda
let () =
  assert (by_value (fact $ cn3) = None);
  match by_value (fact_guarded $ cn3) with
  | Some value -> assert (decode_cnat value = 6)
  | None -> assert false
```

The value computed here is a function, and weak evaluation leaves its body
unreduced. `decode_cnat` finishes the job with normal order before counting.

#### The Same Trap in OCaml

Nothing in this section is special to the interpreter. OCaml is strict, and an
encoded conditional written as an OCaml function receives both branches
already evaluated. In OCaml we guard with `fun () -> ...` and apply the
selected branch to `()`:

```ocaml env=typed
let c_true x _ = x
let c_false _ y = y
let rec sum_to n =
  (if n = 0 then c_true else c_false)
    (fun () -> 0)
    (fun () -> n + sum_to (n - 1))
    ()
let () = assert (sum_to 4 = 10)
```

Delete the two `fun () ->` and the final `()`, and `sum_to 4` never returns:
OCaml reports a stack overflow.

OCaml's own `if` and `match` need no such care. They are not functions, and
they evaluate only the selected branch. A recursive call in a branch of `match`
is guarded, provided that some branch makes no recursive call.

### 5.11 Typing the Encodings in OCaml

The last example wrote Church booleans directly as OCaml functions. How far
does that go? Booleans and pairs are accepted as they are:

```ocaml env=typed
let c_and x y = x y c_false
let decode_bool b = b true false
let c_pair m n = fun x -> x m n
let c_first p = p c_true
let c_second p = p c_false

let () =
  assert (decode_bool (c_and c_true c_true));
  assert (not (decode_bool (c_and c_true c_false)));
  assert (c_first (c_pair 1 "one") = 1);
  assert (c_second (c_pair 1 "one") = "one")
```

The inferred types are worth reading:

```ocaml env=typed
# c_true;;
- : 'a -> 'b -> 'a = <fun>
# c_and;;
- : ('a -> ('b -> 'c -> 'c) -> 'd) -> 'a -> 'd = <fun>
# c_pair;;
- : 'a -> 'b -> ('a -> 'b -> 'c) -> 'c = <fun>
```

There is no type of encoded booleans here. `c_and` accepts anything that can
be applied to `y` and to `c_false`. And a pair's type mentions `'c`, the
result type of whatever selector the pair will be given. That causes trouble
as soon as a pair is named. After `let p = c_pair 1 "one"`, the type of `p` is
not polymorphic, because `c_pair 1 "one"` is an application and the value
restriction of Chapter 4 applies. The first use, `c_first p`, fixes `'c` to
`int`, and `c_second p` is then rejected.

Church numerals written as plain functions have the same weakness. Each
definition type-checks, but a function that uses its numeral argument twice,
say to decode it and to decode its predecessor, is rejected: the parameter
would have to iterate over integers in one place and over the predecessor's
chain of functions in another, and a function parameter has a single type.
The honest type of a Church numeral says that it iterates at *every* type.
OCaml can express that with a polymorphic record field:

```ocaml env=typed
type church = { iter : 'a. ('a -> 'a) -> 'a -> 'a }

let zero = { iter = fun _ x -> x }
let succ n = { iter = fun f x -> f (n.iter f x) }
let mult n m = { iter = fun f -> n.iter (m.iter f) }
let pred n =
  { iter = fun f x ->
      n.iter (fun g h -> h (g f)) (fun _ -> x) (fun u -> u) }
let is_zero n = n.iter (fun _ -> false) true
let to_int n = n.iter (fun k -> k + 1) 0

let rec fact n =
  if is_zero n then succ zero else mult n (fact (pred n))
let () = assert (to_int (fact (succ (succ (succ zero)))) = 6)
```

This is Kleene's predecessor, unchanged, with a type.

Scott encodings need more: the type of a Scott list mentions itself. A record
type may be recursive, and that is enough:

```ocaml env=typed
type 'a scott_list =
  { case : 'r. ('a -> 'a scott_list -> 'r) -> 'r -> 'r }

let nil = { case = fun _ y -> y }
let cons h t = { case = fun x _ -> x h t }
let rec sum l = l.case (fun h t -> h + sum t) 0
let () = assert (sum (cons 1 (cons 2 (cons 7 nil))) = 10)
```

What about the fixpoint combinators? They rest on self-application, and
`fun x -> x x` is not typable: `x` would need a type `'a` that equals
`'a -> 'b`, and OCaml rejects such a cyclic type. Again a declared recursive
type makes the cycle explicit. A value of type `'a self` is a function that
accepts values of its own type:

```ocaml env=typed
type 'a self = Roll of ('a self -> 'a)
let unroll (Roll f) = f

let fix f =
  let v x a = f (unroll x x) a in    (* fun f x -> f' (f f) x *)
  v (Roll v)

let fact =
  fix (fun self n -> if n = 0 then 1 else n * self (n - 1))
let () = assert (fact 5 = 120)
```

This is the call-by-value `fix` of Section 5.8, and it defines a recursive
function without `let rec`. The self-application `x x` has become
`unroll x x`.

OCaml can also be told to accept cyclic types without a declaration, with the
compiler flag `-rectypes` or the toplevel directive `#rectypes`:

<!-- book-skip: #rectypes changes the type checker for the rest of the session -->
```ocaml skip
# #rectypes;;
# fun x -> x x;;
- : ('a -> 'b as 'a) -> 'b = <fun>
```

With the flag on, the fixpoint combinators and the Scott encodings are
accepted as plain OCaml functions. The flag is off by default for a reason:
programs that are plainly mistakes, such as applying a function to itself by
accident, become well-typed, and the error surfaces far from its cause. Use it
for experiments like these, not in programs you intend to keep.

A last resort would be `Obj.magic`, which converts a value to any type without
checking anything. It switches type safety off, and a wrong use crashes the
program or corrupts memory. We have not needed it. When a language is
untyped, the honest way to run it from OCaml is the one we took: represent its
terms as data and interpret them.

### 5.12 What a Step Costs

We have been counting beta steps. Section 5.3 showed that normal order can
take more of them than call-by-value, because it copies an unevaluated
argument and then evaluates each copy. The factorial makes the gap concrete:

<!-- $MDX file=../projects/lambda/lambda_terms.ml,part=count -->
```ocaml
let count step term =
  let rec loop n term =
    match step term with
    | None -> n
    | Some next -> loop (n + 1) next in
  loop 0 term
```

```ocaml env=lambda
# count normal_step twice_used, count value_step twice_used;;
- : int * int = (4, 3)
# count normal_step (fact $ cn3),
  count value_step (fact_guarded $ cn3);;
- : int * int = (710, 121)
# Option.map (count normal_step) (by_value (fact_guarded $ cn3));;
- : int option = Some 178
```

The 710 steps of normal order reach a normal form. The 121 steps by value stop
at a function whose body has not been reduced, and the last line shows that
finishing the job takes 178 more. That is 299 steps against 710, and the
difference is repeated work. Chapter 8 presents call-by-need, which passes
arguments unevaluated like normal order but evaluates each at most once.

A beta step is also not a unit of work. Substitution copies the argument into
every occurrence of the parameter and renumbers it on the way, and each call of
a step function searches the term for a redex from the root. A step on a large
term costs more than a step on a small one. Real implementations do not
substitute. Like the evaluators of Chapter 3, they keep an *environment* that maps
variables to values, and represent a function by a *closure*: its code together
with the environment in which it was created. Exercise 11 builds such an
evaluator for lambda terms.

### 5.13 Exercises

For every encoding you define, test it as the chapter does: encode some inputs,
apply your term, and decode or compare normal forms.

#### Exercise 1: Indices by Hand

**Practice.** Write $\lambda x.\lambda y.\;y\;x$ with de Bruijn indices. Then
write $\lambda x.\;x\;(\lambda y.\;x\;y)$, and check both answers against `lam`.

*Selected answer (first term).* `Lam (Lam (App (Bound 0, Bound 1)))`.

#### Exercise 2: Why Substitution Shifts

**Proof.** Explain why `substitute` shifts the replacement when it enters a
lambda. Give a well-scoped term whose reduction would capture a variable if
that shift were omitted.

#### Exercise 3: Two Strategies, One Term

**Experiment.** Evaluate the same term with `normal_step` and `value_step`.
Find one closed term on which the results differ only inside a function body,
and one with a discarded argument that loops. When `reduce` returns `Limit`,
report the run as inconclusive: running out of fuel is not a proof of
divergence.

#### Exercise 4: Core Encodings

**Practice.** Define and test terms for:

1. `c_or` and `c_not`;
2. exponentiation of Church numerals;
3. a predecessor for Church numerals that iterates on pairs: start from
   $(0, 0)$ and map $(j, k)$ to $(k, k+1)$;
4. a predicate that tells whether a Church numeral is even;
5. multiplication of pair-encoded natural numbers;
6. the factorial $n!$ of a pair-encoded natural number;
7. the length of a Scott-encoded list, as a Church numeral;
8. `cn_max`, the maximum of two Church numerals;
9. the depth of a tree, as a Church numeral.

State for each recursive definition whether it also runs under `value_step`,
and guard it if it does not.

#### Exercise 5: Hand-Reduce a Factorial

**Practice.** Compute `fact cn2` by hand, using the equations of Sections 5.7
and 5.8 as single steps: $\mathtt{fix}\,F\,v = F\,(\mathtt{fix}\,F)\,v$,
$\mathtt{is\_zero}\;\mathtt{cn0} = \mathtt{c\_true}$, and so on. Which strategy
did your calculation follow?

#### Exercise 6: A Fixpoint of the Successor

**Experiment.** What does `fix $ lam (fun x -> cn_succ $ x)` mean? Is there a
numeral $x$ with $x = \mathtt{cn\_succ}\;x$? Predict what `by_value` and
`normal` do with this term, then try it, and try applying it to two free
variables `f` and `x` with a small budget for `trace`.

*Selected answer.* No numeral is its own successor, but the term exists. By
value it stops at once, at a function. Applied to `f` and `x` it unfolds to
`f (f (f ...))` without end, so it has no normal form.

#### Exercise 7: Numeral-Like Terms

**Proof.** Construct lambda terms $m_0, m_1, \ldots$ such that for all $n$

$$
\begin{aligned}
m_0 &=_\beta x \\
m_{n+1} &=_\beta m_{n+2}\;m_n.
\end{aligned}
$$

#### Exercise 8: Scott Numerals

**Practice.** Write the Scott numerals zero to three and check `scott_pred` on
zero and on three. Define addition for Scott numerals with `fix`. Does your
definition run under `value_step`? Using `count`, compare the number of steps
the predecessor takes on Scott and on Church numerals of a few sizes. How do
the two counts grow?

#### Exercise 9: Encodings with Types

**Practice.** In the style of Section 5.11, give `add` and exponentiation for
the record type `church`. Then define a Scott-encoded binary tree with elements
in the leaves as a recursive record type, and a function that sums its leaves.

#### Exercise 10: State-Passing Loops

**Practice.** Imperative loops can be expressed as functions that pass the
state along explicitly. Write higher-order functions that represent:

1. `for`...`to`...
2. `for`...`downto`...
3. `while`...`do`...
4. `do`...`while`...
5. `repeat`...`until`...

Do not build lambda terms for this exercise. Write ordinary OCaml with the
built-in `int` and `bool`, use `let rec` instead of `fix`, and do not use
OCaml's imperative features.

- For (1), write `let rec for_to f beg_i end_i s = ...`, where `f` takes the
  index `i`, ranging from `beg_i` to `end_i`, and the state `s` at that step,
  and returns the state at the next step. `for_to` returns the state after the
  last step.
- For (3), write `let rec while_do p f s = ...`, where both `p` and `f` take
  the state `s` at a given step. If `p s` is true, `f s` computes the state at
  the next step. `while_do` returns the state after the last step.

A version written with OCaml's imperative features states precisely what
each of your functions must compute. It uses the references of Chapter 3's
section on exceptions and mutable state (`ref v` makes a cell, `!r` reads it,
`r := v` replaces its content), together with OCaml's `for` and `while` loops:

```ocaml env=loops
(* (1) *)
let for_to f beg_i end_i s =
  let s = ref s in
  for i = beg_i to end_i do
    s := f i !s
  done;
  !s

(* (2) *)
let for_downto f beg_i end_i s =
  let s = ref s in
  for i = beg_i downto end_i do
    s := f i !s
  done;
  !s

(* (3) *)
let while_do p f s =
  let s = ref s in
  while p !s do
    s := f !s
  done;
  !s

(* (4) *)
let do_while p f s =
  let s = ref (f s) in
  while p !s do
    s := f !s
  done;
  !s

(* (5) *)
let repeat_until p f s =
  let s = ref (f s) in
  while not (p !s) do
    s := f !s
  done;
  !s

let () =
  assert (for_to (fun i s -> s + i) 1 4 0 = 10);
  assert (for_downto (fun i s -> i :: s) 3 1 [] = [1; 2; 3]);
  assert (while_do (fun s -> s < 100) (fun s -> 2 * s) 1 = 128);
  assert (do_while (fun s -> s < 0) (fun s -> s + 1) 0 = 1);
  assert (repeat_until (fun s -> s > 2) (fun s -> s + 1) 0 = 3)
```

Your functions should pass the same assertions.

#### Exercise 11: An Environment Machine

**Project.** Build an environment-and-closure interpreter for closed lambda
terms. State its strategy. Compare its results with `value_step` on terminating
terms, after converting closures back to terms. Count how much syntax
`value_step` copies on a factorial and how many environment entries your
interpreter creates instead. Include a test in which an inner binder shadows an
outer one.
