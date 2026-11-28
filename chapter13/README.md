## Chapter 13: Categories, Constructions and Their Laws

![Chapter 13 illustration](Curious_OCaml-chapter_13.jpg){.chapter-image}

**Prerequisites:** Chapters 2, 3, 4, 6, 7 and 9, including Chapter 4's
GADTs; induction on finite data and equality of functions at every argument.
Chapters 8, 10 and 11 and the optional Chapter 5 are mentioned but not
required. **Route:** Part IV, the last chapter. Sections 13.14 and 13.15 are
further study; nothing else depends on them.

**In this chapter, you will:**

- Learn the definition of a category and recognize the categories this book
  has been using
- Use GADTs to make the endpoints of arrows visible to the type checker, and
  see what types cannot check
- Prove the functor laws for lists and the uniqueness of a fold, and use
  uniqueness to justify fusion
- Read the monad laws of Chapter 9 as the laws of a category
- Derive the currying adjunction, meet Galois connections, and apply them to
  formal concepts and to a small program analysis
- Prove the Yoneda lemma and see continuation-passing style as an instance
- Revisit the expression problem and the Curry--Howard correspondence
- Optionally study lenses, prisms, difference lists and codensity

Type isomorphisms (Chapter 2), composition (Chapter 3), `map` and `fold`
(Chapter 6), the monad laws (Chapter 9) and the expression problem (Chapter 7)
share a vocabulary, which we have used without naming it. This chapter names
it. For each claim we say what the objects and arrows are, when two arrows are
equal, and which hypotheses the claim needs. Then we prove a few constructions
in full and carry the results back to the programs of the earlier chapters.

The vocabulary is in the name of the language. "Caml" stands for *Categorical
Abstract Machine Language*: the first Caml implementation (Cousineau, Curien
and Mauny, 1987) compiled lambda terms into sequences of categorical
combinators, *curry*, *apply*, *pair*, *fst*, *snd*, taken from the structure
that Section 13.12 calls cartesian closed. The machine created too many
closures and was soon replaced by the ZINC machine (Leroy, 1990), an
environment-based design; today's native compiler keeps no trace of it. The "O"
came later, with the object system. The name stayed.

### 13.1 What Is a Category?

We have composed three kinds of things in this book. Functions compose when the
result type of one is the argument type of the next (Chapter 3). Inequalities
compose: from $a \le b$ and $b \le c$ we get $a \le c$. Strings compose by
concatenation. In each case composition is associative and something acts as a
neutral element, and in the first two cases composition is allowed only when the
endpoints match. A category is the definition that covers all three.

A **category** $\mathcal{C}$ consists of:

1. a collection of **objects**;
2. for every pair of objects $A, B$, a collection $\mathrm{Hom}(A, B)$ of
   **arrows** (also called morphisms) from $A$ to $B$;
3. for every object $A$, an **identity** arrow
   $\mathrm{id}_A \in \mathrm{Hom}(A, A)$;
4. for arrows $f \in \mathrm{Hom}(A, B)$ and $g \in \mathrm{Hom}(B, C)$ whose
   endpoints match, a **composite** $g \circ f \in \mathrm{Hom}(A, C)$;

subject to three laws:

- **Left identity**: $\mathrm{id}_B \circ f = f$ for all $f : A \to B$.
- **Right identity**: $f \circ \mathrm{id}_A = f$ for all $f : A \to B$.
- **Associativity**: $h \circ (g \circ f) = (h \circ g) \circ f$.

The laws are equations between arrows, so a category also has to say when two
arrows are **equal**. That choice is part of the definition, and it differs from
example to example.

#### Sets and Functions

In the category **Set**, objects are sets, arrows are total functions, and two
arrows are equal when they agree at every input (*extensional* equality). The
laws hold by calculation: for $f : A \to B$, $g : B \to C$ and $h : C \to D$,
both bracketings of the composite send $a$ to $h(g(f(a)))$, and composing with
an identity on either side sends $a$ to $f(a)$.

OCaml types and functions illustrate **Set** as long as the functions are pure
and terminate on every argument. That is the setting of this chapter: finite
data, total pure functions, extensional equality. A function that may diverge,
raise an exception or mutate state is not an arrow of **Set**; to treat a
possibly missing result as an arrow, return an `option` or a `result`.

Extensional equality cannot be tested by `=`, which raises an exception on
function values. So throughout the chapter we test an equation at selected
arguments and prove the general statement separately.

```ocaml env=cat
let id x = x
let compose g f x = g (f x)

let () =
  let f x = x + 1 and g x = x * 2 and h x = x - 3 in
  List.iter (fun x ->
    assert (compose id f x = f x);           (* left identity *)
    assert (compose f id x = f x);           (* right identity *)
    assert (compose h (compose g f) x        (* associativity *)
            = compose (compose h g) f x))
    [-1; 0; 7]
```

#### A Poset as a Category

Any partially ordered set $(S, \le)$ is a category: the objects are the
elements of $S$, and there is exactly one arrow $a \to b$ when $a \le b$ and
none otherwise. Reflexivity supplies the identities and transitivity supplies
composition. Because two arrows with the same endpoints are always equal, the
three laws hold automatically. Such a category is called *thin*.

With a GADT (Chapter 4) we can write the arrows of the poset
$(\mathbb{N}, \le)$ as OCaml values. The natural numbers appear at the type
level, and a value of type `(n, m) leq` is a witness that $n \le m$:

```ocaml env=cat
type zero = Zero
type 'n succ = Succ

type (_, _) leq =
  | Le_refl : ('n, 'n) leq                       (* n <= n *)
  | Le_step : ('n, 'm) leq -> ('n, 'm succ) leq  (* so n <= m+1 *)

(* Composition is transitivity: a <= b and b <= c give a <= c. *)
let rec leq_trans :
  type a b c. (a, b) leq -> (b, c) leq -> (a, c) leq =
  fun p q ->
    match q with
    | Le_refl -> p
    | Le_step q' -> Le_step (leq_trans p q')

let zero_le_two : (zero, zero succ succ) leq =
  Le_step (Le_step Le_refl)
let two_le_three : (zero succ succ, zero succ succ succ) leq =
  Le_step Le_refl
let () =
  assert (leq_trans zero_le_two two_le_three
          = Le_step (Le_step (Le_step Le_refl)))
```

A witness of $n \le m$ is $m - n$ steps followed by `Le_refl`, so it is unique,
as a thin category requires.

#### A Monoid as a Category

A monoid $(M, \cdot, e)$ is a category with a single object $\star$. The arrows
$\star \to \star$ are the elements of $M$, composition is the monoid operation
and the identity is $e$. Here two arrows are equal when they are equal elements
of $M$, and there may be many of them. Written out, the three category laws are
the three monoid laws.

```ocaml env=cat
module type MONOID = sig
  type t
  val empty : t                (* the identity arrow *)
  val append : t -> t -> t     (* composition *)
end

module StringMonoid : MONOID with type t = string = struct
  type t = string
  let empty = ""
  let append = ( ^ )
end

module ListMonoid (A : sig type t end) :
  MONOID with type t = A.t list =
struct
  type t = A.t list
  let empty = []
  let append = ( @ )
end

let () =
  assert (StringMonoid.append "ab" "c" = "abc");
  assert (StringMonoid.append StringMonoid.empty "ab" = "ab")
```

The three examples differ in what an arrow is. Between `int` and `string`
there are many functions; between two numbers there is at most one witness of
`<=`; and the strings `"ab"` and `"c"` are two arrows on the same object, whose
composite is `"abc"`.

![Three categories. In the first the arrows are functions, in the second an arrow says that one number is at most another, in the third the arrows are strings on a single object. In each, two arrows that meet have a composite.](ch13-three-categories.svg){.technical-figure}

#### The Category Signature

The definition translates into a module signature. The two type parameters of
`hom` are the source and the target of an arrow, and the type of `compose`
accepts two arrows only when the endpoints in the middle agree:

```ocaml env=cat
module type CATEGORY = sig
  type ('a, 'b) hom           (* arrows from 'a to 'b *)
  val id : ('a, 'a) hom
  val compose : ('b, 'c) hom -> ('a, 'b) hom -> ('a, 'c) hom
end

module Functions :
  CATEGORY with type ('a, 'b) hom = 'a -> 'b = struct
  type ('a, 'b) hom = 'a -> 'b
  let id x = x
  let compose g f x = g (f x)
end

(* A monoid as a category: the endpoints carry no information. *)
module OneObject (M : MONOID) :
  CATEGORY with type ('a, 'b) hom = M.t =
struct
  type ('a, 'b) hom = M.t
  let id = M.empty
  let compose g f = M.append g f
end
```

The signature checks endpoints. It does not check the laws. The following
module has the same signature as `OneObject` applied to integers under
addition, and its identity is not a unit:

```ocaml env=cat
module Broken : CATEGORY with type ('a, 'b) hom = int = struct
  type ('a, 'b) hom = int
  let id = 1
  let compose g f = g + f
end
let () = assert (Broken.compose Broken.id 5 <> 5)
```

This division of labour recurs in every section: types rule out mismatched
endpoints, and the laws need a proof.

### 13.2 The Book Through a Categorical Lens

The table lists, in reading order, what the earlier chapters did and the name
each construction has in this chapter. Each row is a claim that a later
section states with its hypotheses; the last column says where.

| Chapter | What we did | Categorical name | Section |
|---|---|---|---|
| 1 | Propositions as types | Objects; Curry--Howard--Lambek | 13.12 |
| 2 | Type isomorphisms | Isomorphisms in **Set** | 13.2, 13.12 |
| 2 | Type derivatives | One-hole contexts of polynomial functors | 13.14 |
| 3 | Function composition | Composition of arrows | 13.1 |
| 3 | Continuation-passing style | Yoneda for the identity functor | 13.10 |
| 4 | Most general unifiers | A universal property | 13.12 |
| 4 | GADTs | Arrows with typed endpoints | 13.3 |
| 4 | Specifications and homomorphisms | Algebras and their morphisms | 13.6 |
| 4 | Module functors such as `Map.Make` | A shared name, not yet a functor | 13.4 |
| 5 (optional) | Church encodings | A datum represented by its own fold | 13.6 |
| 6 | `List.map`, `Option.map` | Functors on **Set** | 13.4 |
| 6 | `fold_right`, the expression fold | The unique arrow out of an initial algebra | 13.6 |
| 6 | Forward mode with dual numbers | Another algebra for the expression functor | 13.6 |
| 7 | The expression problem | Extension consistency | 13.11 |
| 8 | Streams | The mirror image of a fold | 13.6 |
| 9 | `return`, `bind`, the monad laws | A monad; its Kleisli category | 13.7 |
| 9 | The state monad, Chapter 3's store made explicit | The monad of the currying adjunction | 13.8 |
| 9, 10 | One program, several interpreters | Maps out of a free structure | 13.8 |
| 11 | Zippers | A focus paired with its one-hole context | 13.14 |
| 11 | Datalog saturation, a least fixpoint | A closure operator | 13.9 |

The row on type isomorphisms we can settle immediately. In Chapter 2 we called
two types isomorphic when there are functions in both directions whose
composites are identities. That is the definition of an **isomorphism** in any category:
arrows $f : A \to B$ and $g : B \to A$ with $g \circ f = \mathrm{id}_A$ and
$f \circ g = \mathrm{id}_B$. The isomorphisms of Chapter 2 are isomorphisms in
**Set**, tested pointwise as always:

```ocaml env=cat
(* The sum type of Chapter 2. *)
type ('a, 'b) choice = Left of 'a | Right of 'b

let swap_pair (a, b) = (b, a)
let () = assert (swap_pair (swap_pair (1, "hello")) = (1, "hello"))

(* Distributivity: a * (b + c) is isomorphic to a * b + a * c. *)
let dist : 'a * ('b, 'c) choice -> ('a * 'b, 'a * 'c) choice =
  function
  | (a, Left b) -> Left (a, b)
  | (a, Right c) -> Right (a, c)
let undist : ('a * 'b, 'a * 'c) choice -> 'a * ('b, 'c) choice =
  function
  | Left (a, b) -> (a, Left b)
  | Right (a, c) -> (a, Right c)

let () =
  assert (undist (dist (1, Left "yes")) = (1, Left "yes"));
  assert (undist (dist (1, Right 2.0)) = (1, Right 2.0));
  assert (dist (undist (Left (1, "yes"))) = Left (1, "yes"));
  assert (dist (undist (Right (1, 2.0))) = Right (1, 2.0))
```

Section 13.12 explains why distributivity had to hold.

### 13.3 Typed Arrows with GADTs

Chapter 4's GADT `exp` recorded in its type parameter what an expression
evaluates to. The `leq` type above used two parameters to record the two
endpoints of an arrow. The same technique builds a category out of
any collection of typed building blocks.

Suppose a text-processing program is assembled from four stages, each with an
input type and an output type. The stages are the edges of a **typed graph**
whose nodes are types:

```ocaml env=cat
type ('a, 'b) stage =
  | Parse   : (string, string list) stage
  | Filter  : (string list, string list) stage
  | Count   : (string list, int) stage
  | Show    : (int, string) stage
```

A pipeline is a sequence of stages in which each stage's output type is the
next stage's input type, that is, a path through the graph:

```ocaml env=cat
type ('a, 'b) path =
  | Nil  : ('a, 'a) path
  | Cons : ('a, 'b) stage * ('b, 'c) path -> ('a, 'c) path

(* string -> string list -> int -> string *)
let my_pipeline : (string, string) path =
  Cons (Parse, Cons (Count, Cons (Show, Nil)))
```

The type of `Cons` makes the type checker reject a pipeline whose stages do not
fit, because `Parse` produces a `string list` and `Show` consumes an `int`:

<!-- book-skip: intentionally ill-typed; the error text depends on the compiler version -->
```ocaml skip
let bad = Cons (Parse, Cons (Show, Nil))
```

With an ordinary variant `stage` and a `stage list`, this pipeline would
compile and fail when run.

#### Paths Form a Category

Paths compose by concatenation, defined by recursion on the first path:

```ocaml env=cat
let rec concat :
  type a b c. (a, b) path -> (b, c) path -> (a, c) path =
  fun p q ->
    match p with
    | Nil -> q
    | Cons (edge, rest) -> Cons (edge, concat rest q)
```

The objects are types, the arrows from `'a` to `'b` are the paths of type
`('a, 'b) path`, the identity is `Nil`, and two arrows are equal when they are
the same sequence of stages. The laws now need proofs, by induction on the
first path, exactly as for list append:

- `concat Nil q = q` is the first defining equation.
- `concat p Nil = p`: for `Nil` by definition; for `Cons (e, r)` the result is
  `Cons (e, concat r Nil)`, which is `Cons (e, r)` by the induction hypothesis.
- `concat (concat p q) r = concat p (concat q r)`: for `p = Nil` both sides are
  `concat q r`; for `Cons (e, p')` both sides are `Cons (e, ...)` and the tails
  agree by the induction hypothesis.

This category is called the **free category** on the graph: its arrows are
built from the edges using nothing but identity and composition, and no
equations hold except the three laws.

#### Interpreting Paths

A path is syntax. To run it, we give each stage a meaning as a function and
extend the assignment to paths:

```ocaml env=cat
let interpret_stage : type a b. (a, b) stage -> a -> b = function
  | Parse  -> String.split_on_char ' '
  | Filter -> List.filter (fun s -> String.length s > 3)
  | Count  -> List.length
  | Show   -> string_of_int

let rec interpret : type a b. (a, b) path -> a -> b = function
  | Nil -> Fun.id
  | Cons (stage, rest) ->
    fun x -> interpret rest (interpret_stage stage x)

let () =
  let text = "the quick brown fox" in
  assert (interpret (Cons (Parse, Nil)) text
          = ["the"; "quick"; "brown"; "fox"]);
  assert (interpret (Cons (Parse, Cons (Count, Nil))) text = 4);
  assert (interpret my_pipeline text = "4")
```

The sentence is split into four words, the words are counted, and the count is
printed: the value travels along the same three edges as the path.

![The typed graph and the path `my_pipeline`: Parse, then Count, then Show. A path may only follow edges that meet at a type, which is why Parse cannot be followed by Show. Below, the same path applied to a sentence.](ch13-pipeline-graph.svg){.technical-figure}

By induction on `p`, `interpret` turns concatenation into function composition
and `Nil` into the identity:

```ocaml env=cat
let () =
  let p = Cons (Parse, Cons (Filter, Nil)) in
  let q = Cons (Count, Nil) in
  let text = "the quick brown fox" in
  assert (interpret (concat p q) text
          = interpret q (interpret p text));
  assert (interpret (concat p q) text = 2);
  assert (concat (concat p q) (Cons (Show, Nil))
          = concat p (concat q (Cons (Show, Nil))))
```

A map between categories that preserves identities and composition is a
functor, the subject of the next section. `interpret` is the only functor from
paths to functions that agrees with `interpret_stage` on single edges: its two
defining equations are forced by the requirement to preserve `Nil` and
`concat`. Choosing the meaning of each edge determines the meaning of every
path, which is why "free" is the right word.

#### Type Witnesses

A GADT can also describe types themselves. A value of type `'a ty` is a
description of the type `'a` that a program can inspect:

```ocaml env=cat
type _ ty =
  | Int    : int ty
  | String : string ty
  | Bool   : bool ty
  | List   : 'a ty -> 'a list ty
  | Pair   : 'a ty * 'b ty -> ('a * 'b) ty

let rec show_ty : type a. a ty -> string = function
  | Int -> "int"
  | String -> "string"
  | Bool -> "bool"
  | List t -> show_ty t ^ " list"
  | Pair (a, b) -> "(" ^ show_ty a ^ " * " ^ show_ty b ^ ")"

let () =
  assert (show_ty (List (Pair (Int, Bool))) = "(int * bool) list")
```

These witnesses name the objects of a chosen universe of types, so that a
function can compute by cases on an object. Chapter 4's `check` used a
two-case `ty` of this kind to describe the hidden index of a typed
expression. A witness records how a type is
written. Section 13.10 represents an object in a different way, by the arrows
that leave it.

### 13.4 Functors

Chapter 6 introduced `List.map f` as "apply `f` to every element". Seen from
this chapter, `List.map` takes an arrow `f : 'a -> 'b` and returns an arrow
`'a list -> 'b list`, and it respects composition: mapping `f` and then `g` is
mapping their composite. A map between categories with this property is a
functor.

A **functor** $F : \mathcal{C} \to \mathcal{D}$ sends each object $A$ of
$\mathcal{C}$ to an object $F(A)$ of $\mathcal{D}$ and each arrow $f : A \to B$
to an arrow $F(f) : F(A) \to F(B)$, such that

$$F(\mathrm{id}_A) = \mathrm{id}_{F(A)}, \qquad
F(g \circ f) = F(g) \circ F(f).$$

The word "functor" has three uses in OCaml, and only two of them are this one.

#### View 1: Module Functors

A functor of the module system (Chapter 4) is a function from modules to
modules:

```ocaml env=cat
module StringMap = Map.Make (String)
let ages = StringMap.(empty |> add "ada" 36 |> add "alan" 41)
let () = assert (StringMap.find_opt "alan" ages = Some 41)
```

`Map.Make` takes a module with a type `t` and a `compare` function and returns
a module of map operations. The name was borrowed from category theory, but a
module functor is a parameterized module. To call one a functor in the sense
above, we would first have to say what the arrows between modules are and how
the functor acts on them, and then check the two laws. `OneObject` and
`Kleisli` (Section 13.7) are module functors that build categories; they are
not themselves functors between categories.

#### View 2: A Type Constructor with `map`

A functor from **Set** to **Set** sends a set to a set and a function to a
function. In OCaml the action on objects is a type constructor and the action
on arrows is a `map` function:

```ocaml env=cat
module type FUNCTOR = sig
  type 'a t
  val map : ('a -> 'b) -> 'a t -> 'b t
  (* Laws, which the compiler does not check:   *)
  (*   map id = id                              *)
  (*   map (compose g f) = compose (map g) (map f) *)
end

module ListFunctor : FUNCTOR with type 'a t = 'a list = struct
  type 'a t = 'a list
  let map = List.map
end

module OptionFunctor : FUNCTOR with type 'a t = 'a option = struct
  type 'a t = 'a option
  let map = Option.map
end

(* Functions out of a fixed type R: mapping is composition. *)
module ReaderFunctor (R : sig type t end) :
  FUNCTOR with type 'a t = R.t -> 'a = struct
  type 'a t = R.t -> 'a
  let map f g r = f (g r)
end
```

For lists the laws are theorems about **finite** lists and total pure `f` and
`g`, proved by induction.

*Identity.* `List.map id [] = []` by definition. For `x :: xs`, the result is
`id x :: List.map id xs`, which is `x :: xs` by the induction hypothesis.

*Composition.* On `[]` both sides are `[]`. On `x :: xs`, the left side is
`g (f x) :: List.map (compose g f) xs` and the right side is
`g (f x) :: List.map g (List.map f xs)`; the heads are the same and the tails
agree by the induction hypothesis.

If `f` and `g` print or raise, the two sides of the composition law perform
their effects in different orders, so purity is a real hypothesis. A test
checks a few instances:

```ocaml env=cat
module FunctorLaws (F : FUNCTOR) = struct
  let check (xs : int F.t) =
    let f x = x + 1 and g x = 2 * x in
    F.map Fun.id xs = xs
    && F.map (fun x -> g (f x)) xs = F.map g (F.map f xs)
end

module ListLaws = FunctorLaws (ListFunctor)
module OptionLaws = FunctorLaws (OptionFunctor)
let () =
  assert (List.for_all ListLaws.check [[]; [1]; [1; 2; 3]]);
  assert (List.for_all OptionLaws.check [None; Some 4])
```

The signature `FUNCTOR` does not enforce the laws any more than `CATEGORY`
did. A `map` that also reverses the list has the right type and breaks both:

```ocaml env=cat
module Reversing : FUNCTOR with type 'a t = 'a list = struct
  type 'a t = 'a list
  let map f xs = List.rev (List.map f xs)
end
module ReversingLaws = FunctorLaws (Reversing)
let () = assert (not (ReversingLaws.check [1; 2; 3]))
```

A functor's `map` changes the elements and keeps the shape. The simplifier of
Chapter 6, which replaces `Binary` nodes by numbers, is therefore a fold into
syntax and not a `map`.

#### View 3: Functors Between Categories Given as Modules

`FUNCTOR` fixes both categories to be types and functions. With the `CATEGORY`
signature we can state the general notion, a map from the arrows of one
category to the arrows of another:

```ocaml env=cat
module type TYPED_FUNCTOR = sig
  module Source : CATEGORY
  module Target : CATEGORY
  type 'a obj                  (* the action on objects *)
  val map_hom : ('a, 'b) Source.hom -> ('a obj, 'b obj) Target.hom
  (* Laws:                                                   *)
  (*   map_hom Source.id = Target.id                         *)
  (*   map_hom (Source.compose g f)                          *)
  (*     = Target.compose (map_hom g) (map_hom f)            *)
end

(* The list functor again: 'a goes to 'a list, f to List.map f. *)
module ListTypedFunctor : TYPED_FUNCTOR
  with module Source = Functions
   and module Target = Functions
   and type 'a obj = 'a list = struct
  module Source = Functions
  module Target = Functions
  type 'a obj = 'a list
  let map_hom f = List.map f
end

let () =
  let f x = x + 1 and g x = x * 2 and xs = [1; 2; 3] in
  assert (ListTypedFunctor.map_hom Functions.id xs
          = Functions.id xs);
  assert (ListTypedFunctor.map_hom (Functions.compose g f) xs
          = Functions.compose (ListTypedFunctor.map_hom g)
              (ListTypedFunctor.map_hom f) xs)
```

`ListTypedFunctor.map_hom` is the same operation as `ListFunctor.map`,
described as a map of arrows between two named categories. The general
signature also covers a functor that `FUNCTOR` cannot express, the `interpret`
function of Section 13.3, whose source category is the paths:

```ocaml env=cat
module Paths :
  CATEGORY with type ('a, 'b) hom = ('a, 'b) path = struct
  type ('a, 'b) hom = ('a, 'b) path
  let id = Nil
  let compose q p = concat p q        (* first p, then q *)
end

module Interpret : TYPED_FUNCTOR
  with module Source = Paths
   and module Target = Functions
   and type 'a obj = 'a = struct
  module Source = Paths
  module Target = Functions
  type 'a obj = 'a
  let map_hom = interpret
end
```

Views 2 and 3 are the categorical notion; View 1 shares only the name. View 2
is the one we meet in everyday programs.

### 13.5 Natural Transformations

Taking the first element of a list, if there is one, does not depend on what
the elements are. If we first rename the elements with some `f` and then take
the head, or take the head and then rename it, we get the same answer. A
function between two functors with this property is a natural transformation.

Let $F, G : \mathcal{C} \to \mathcal{D}$ be functors. A **natural
transformation** $\alpha : F \Rightarrow G$ is a family of arrows
$\alpha_A : F(A) \to G(A)$, one for each object $A$, such that for every arrow
$f : A \to B$ the *naturality square* commutes:

$$\begin{array}{ccc}
F(A) & \xrightarrow{\ \alpha_A\ } & G(A) \\
{\scriptstyle F(f)}\downarrow & & \downarrow{\scriptstyle G(f)} \\
F(B) & \xrightarrow{\ \alpha_B\ } & G(B)
\end{array}
\qquad\qquad G(f) \circ \alpha_A = \alpha_B \circ F(f).$$

Between functors given by `map` functions, a family of arrows is a polymorphic
function, and the square says that it commutes with `map`:

```ocaml env=cat
let head_opt : 'a list -> 'a option = function
  | [] -> None
  | x :: _ -> Some x

let option_to_list : 'a option -> 'a list = function
  | None -> []
  | Some x -> [x]

let () =
  let f x = x * 2 in
  assert (head_opt [1; 2; 3] = Some 1);
  assert (List.map f [1; 2; 3] = [2; 4; 6]);
  assert (head_opt [2; 4; 6] = Some 2);
  assert (Option.map f (Some 1) = Some 2);
  List.iter (fun xs ->
    assert (head_opt (List.map f xs) = Option.map f (head_opt xs)))
    [[]; [1]; [1; 2; 3]];
  List.iter (fun o ->
    assert (option_to_list (Option.map f o)
            = List.map f (option_to_list o)))
    [None; Some 5]
```

The proof for `head_opt` has two cases. On `[]` both sides are `None`. On
`x :: xs` the left side is `head_opt (f x :: List.map f xs) = Some (f x)` and
the right side is `Option.map f (Some x) = Some (f x)`.

More examples, each with its square:

```ocaml env=cat
let () =
  let f x = x * 2 in
  let xs = [1; 2; 3] in
  (* length : 'a list -> int, from List to the constant functor *)
  (* at int, whose map does nothing.                            *)
  assert (List.length (List.map f xs) = List.length xs);
  (* rev : 'a list -> 'a list, from List to List. *)
  assert (List.map f (List.rev xs) = List.rev (List.map f xs));
  (* concat : 'a list list -> 'a list, from List of List to List *)
  assert (List.concat (List.map (List.map f) [[1; 2]; [3]])
          = List.map f (List.concat [[1; 2]; [3]]))
```

#### What the Type Guarantees, and What It Does Not

None of these functions looks at the elements. In a language where a
polymorphic function *cannot* look at them, every function of type
`'a F.t -> 'a G.t` is natural; that is one of the "free theorems" of Wadler
(1989), and it requires a total language with no way to inspect a value of
unknown type.

OCaml is not such a language. Polymorphic comparison inspects any value, so a
polymorphic type does not imply naturality:

```ocaml env=cat
(* dedup : 'a list -> 'a list *)
let dedup xs = List.sort_uniq compare xs

let () =
  let constant _ = 0 in
  assert (dedup [1; 2] = [1; 2]);
  assert (List.map constant (dedup [1; 2]) = [0; 0]);
  assert (dedup (List.map constant [1; 2]) = [0])
```

Removing duplicates before the map finds none; after the map the two elements
have become equal and one of them is removed.

![Two naturality squares on concrete lists. For `head_opt` both paths from `[1; 2; 3]` end at `Some 2`. For `dedup` the path that maps first ends at `[0]` and the path that deduplicates first ends at `[0; 0]`, so `dedup` is not natural.](ch13-naturality-squares.svg){.technical-figure}

So for OCaml functions we establish naturality the way we did for `head_opt`,
from the definition. A function that only matches on constructors and moves
elements around is natural; one that calls `compare`, `=` or `Hashtbl.hash` on
its elements has to be examined.

#### Composing Natural Transformations

If $\alpha : F \Rightarrow G$ and $\beta : G \Rightarrow H$ are natural, so is
the family $\beta_A \circ \alpha_A$: paste the two squares side by side. For
instance `compose option_to_list head_opt` is a natural transformation from
lists to lists, which keeps at most the first element. With this composition,
the functors from $\mathcal{C}$ to $\mathcal{D}$ are the objects of a category
whose arrows are natural transformations.

### 13.6 Algebras and Folds

Chapter 6 wrote one list function after another as a fold, and the pattern
kept fitting. Two questions were left open. Why is it legitimate to *define* a
function on lists by saying what it does on `[]` and on `x :: xs`? And when two
functions satisfy the same two equations, are they the same function? One
property of lists answers both.

```ocaml env=cat
let rec fold c z = function
  | [] -> z
  | x :: xs -> c x (fold c z xs)

let len xs = fold (fun _ n -> n + 1) 0 xs
let sum xs = fold ( + ) 0 xs
let map_via_fold f xs = fold (fun x ys -> f x :: ys) [] xs

let () =
  assert (len [10; 20; 30] = 3);
  assert (sum [1; 2; 3; 4] = 10);
  assert (sum [2; 3; 4] = 9 && sum [] = 0);
  assert (map_via_fold (fun x -> x * 10) [1; 2; 3] = [10; 20; 30])
```

This `fold c z xs` is `List.fold_right c xs z` with the arguments reordered:
it replaces every `(::)` in the list by `c` and the final `[]` by `z`.

#### Algebras of a Functor

Fix a set $A$ of elements. The pair `(c, z)` that a fold consumes has a name.
Consider the functor $F(X) = 1 + A \times X$ on **Set**; on a function
$h : X \to Y$ it applies $h$ to the $X$ component and leaves the rest alone. An
**$F$-algebra** is a set $X$, the *carrier*, together with a function
$F(X) \to X$. A function out of the sum $1 + A \times X$ is a pair of an element
$z \in X$ and a function $c : A \times X \to X$, so an algebra is a triple
$(X, z, c)$. Three algebras appeared in the code above: the integers with
$0$ and $(\_, n) \mapsto n + 1$, the integers with $0$ and $+$, and finite
lists themselves,
$(\mathrm{List}(A), [\,], (::))$.

An **algebra morphism** $h : (X, z, c) \to (Y, z', c')$ is a function
$h : X \to Y$ that preserves the operations:

$$h(z) = z', \qquad h(c(a, x)) = c'(a, h(x)).$$

This is a homomorphism in the sense of Chapter 4. Identities are algebra
morphisms and so are composites of algebra morphisms, so the $F$-algebras form
a category.

#### Lists Are the Initial Algebra

**Theorem.** For every algebra $(X, z, c)$ there is exactly one algebra
morphism from finite lists $(\mathrm{List}(A), [\,], (::))$ to it, namely
`fold c z`.

An object with exactly one arrow to every object is called **initial**, so the
theorem says that finite lists are the initial $F$-algebra.

*Existence.* The morphism equations for `fold c z` read `fold c z [] = z` and
`fold c z (x :: xs) = c x (fold c z xs)`. These are its defining equations, and
the recursion terminates because the list is finite.

*Uniqueness.* Let `h` be any function satisfying `h [] = z` and
`h (x :: xs) = c x (h xs)`. We show `h xs = fold c z xs` by induction on `xs`.
For `[]`, both are `z`. For `x :: xs`,

$$h(x :: xs) = c(x, h(xs)) = c(x, \mathrm{fold}\ c\ z\ xs)
= \mathrm{fold}\ c\ z\ (x :: xs),$$

where the middle step is the induction hypothesis.

For `sum` and the list `1 :: [2; 3; 4]`, the second morphism equation reads
`sum (1 :: [2; 3; 4]) = 1 + sum [2; 3; 4]`: both sides are `10`. Drawn as a
square, it says that applying the constructor and then the fold is the same as
folding the tail and then applying the operation of the algebra.

![The morphism equation for `sum = fold ( + ) 0` as a square. Building the list with `(::)` and then summing gives the same result as summing the tail and then applying the operation `( + )` of the algebra. Together with the equation for `[]`, this determines `sum`.](ch13-fold-square.svg){.technical-figure}

The theorem answers both questions. Two equations define a function on lists
because lists are initial, and two functions satisfying the same equations are
equal because the morphism is unique. A test of a recursive implementation on
a few lists could not establish the second fact.

One immediate consequence: the identity function is an algebra morphism from
lists to lists, so by uniqueness `fold (::) [] = id`. This is why the Church
encoding (optional Chapter 5) can represent a list by its own fold,
`fun c z -> fold c z xs`, without losing information: instantiating `c` and `z`
with the constructors gives the list back.

```ocaml env=cat
let () = assert (fold List.cons [] [1; 2; 3] = [1; 2; 3])
```

The streams of Chapter 8 are the mirror image. A list is consumed by saying
what to do with each constructor; a stream such as Chapter 8's `s_from n` is
produced by saying, for a seed, what the next element and the next seed are.
The function that unfolds a seed into its stream is the unique morphism *into*
streams, as a fold is the unique morphism *out of* lists. We do not develop
that side here.

#### The Expression Fold Has the Same Proof

Chapter 6 defined a fold for the expression language `Expr.t`, with an algebra
record of four fields. The functor behind it has one summand per constructor.
Fix sets $K$ of numeric constants, $N$ of names and $O$ of operators:

$$E(X) = K + N + (O \times X \times X) + (N \times X \times X).$$

The summands are `Number`, `Variable`, `Binary` and `Let`. On a function $h$,
$E(h)$ applies $h$ to each recursive child and leaves the labels alone. An
$E$-algebra is a carrier with four functions, which is the record
`'a Expr.algebra`, and finite expression trees are the initial $E$-algebra.
Existence of the morphism is the four defining equations of `Expr.fold`;
uniqueness is an induction with two base cases and two cases that use the
hypothesis for both children.

Names are plain labels in this statement. Two expressions that differ by
renaming a bound variable are different elements of the initial algebra, so a
fold may distinguish them; whether it respects renaming is a separate property
of the algebra (Chapter 7).

Uniqueness is useful as soon as two programs claim to compute the same thing.
Chapter 6 compared two evaluators: `Expr.eval`, written by direct recursion in
Chapter 3, and `Expr.eval_fold`, a fold whose carrier is the set of functions
from environments to numbers. `fun e -> fun env -> Expr.eval env e` satisfies the
four morphism equations for that algebra, so it is equal to `Expr.eval_fold`.
To read this in **Set**, where every arrow is total, take the result of
evaluation to include the outcome "unbound variable `x`" as a value; both
evaluators inspect the operands in the same order and report the same outcome.

```ocaml env=cat
open Expressions

let example =
  Expr.(Let ("x", Binary (Add, Number 2., Number 3.),
             Binary (Mul, Variable "x", Variable "x")))

let () =
  assert (Expr.size example = 7);
  assert (Expr.eval [] example = 25.);
  assert (Expr.eval_fold example [] = Expr.eval [] example)
```

Chapter 6's forward-mode differentiation is one more algebra for the same
functor. The carrier of `Autodiff.forward` is the functions from environments
to dual numbers, each a value paired with its tangent, and uniqueness makes
`fold forward` the only function that satisfies its four equations.

#### Fusion Needs a Premise

Suppose we compute a fold and then apply a function `h` to the result. When can
the two passes be fused into one fold?

**Fusion.** If $h : (X, z, c) \to (Y, z', c')$ is an algebra morphism, then
`h (fold c z xs) = fold c' z' xs` for every finite list `xs`.

The proof is one line: `compose h (fold c z)` is a composite of algebra
morphisms, hence an algebra morphism from lists to $(Y, z', c')$, and there is
only one. The same statement and proof hold for `Expr.fold`.

For example, `String.length` is a morphism from strings with concatenation to
integers with addition, because `String.length "" = 0` and
`String.length (x ^ s) = String.length x + String.length s`. So the length of a
concatenation is the sum of the lengths:

```ocaml env=cat
let () =
  let join xs = fold ( ^ ) "" xs in
  let total_length xs =
    fold (fun x n -> String.length x + n) 0 xs in
  List.iter (fun xs ->
    assert (String.length (join xs) = total_length xs))
    [[]; ["a"; "bc"]; [""; "hello"]]
```

For expressions, "is the size odd?" is a morphism from the size algebra to an
algebra on Booleans, since $1 + a + b$ is odd exactly when $a$ and $b$ have the
same parity. Fusion gives a fold that computes the parity without computing
the size:

```ocaml env=cat
let odd_size = Expr.fold Expr.{
  number = (fun _ -> true); variable = (fun _ -> true);
  binary = (fun _ a b -> a = b);
  binding = (fun _ value body -> value = body);
}
let () = assert (odd_size example = (Expr.size example mod 2 = 1))
```

The premise matters. Squaring is not a morphism out of $(\mathbb{Z}, 0, +)$ to
any algebra on the integers: a target operation $c'$ would have to satisfy
$(x + n)^2 = c'(x, n^2)$, and $n = 1$ and $n = -1$ have the same square but
give different left sides. So the square of a sum is not a fold over the
squares of partial sums, and the natural guess is wrong:

```ocaml env=cat
let () =
  let square n = n * n in
  assert (square (sum [1; 2]) = 9);
  assert (fold (fun x n -> square x + n) 0 [1; 2] = 5)
```

### 13.7 Monads and the Kleisli Category

Chapter 9 required three laws of `return` and `bind` and motivated them by
examples. Here is where they come from. A function `'a -> 'b M.t` is a function
from `'a` to `'b` with an effect described by `M`: several results for lists, a
possible failure for options, a state change for the state monad. We would like
to compose such functions the way we compose ordinary ones.

Given `f : 'a -> 'b M.t` and `g : 'b -> 'c M.t`, the only sensible composite
runs `f` and feeds its result to `g` with `bind`. The identity that does
nothing but return its argument is `return`. This is a candidate category,
named after Heinrich Kleisli:

```ocaml env=cat
module Kleisli (M : MONAD) :
  CATEGORY with type ('a, 'b) hom = 'a -> 'b M.t =
struct
  type ('a, 'b) hom = 'a -> 'b M.t
  let id = M.return
  let compose g f x = M.bind (f x) g
end
```

Write out the category laws for this `compose`, at an argument `x`, with
`m = f x`:

- `compose f id = f` unfolds to `bind (return x) f = f x`, the *left identity*
  law of Chapter 9;
- `compose id f = f` unfolds to `bind m return = m`, the *right identity* law;
- `compose h (compose g f) = compose (compose h g) f` unfolds to
  `bind (bind m g) h = bind m (fun y -> bind (g y) h)`, *associativity*.

So the monad laws are the category laws of `Kleisli (M)`, no more and no less:
they say that effectful functions compose as well as pure ones do. (The words
"left" and "right" swap between the two readings because `bind` takes its
arguments in the order of execution and `compose` in the opposite order.)

For the list monad, a Kleisli arrow is a function with several results:

```ocaml env=cat
module ListMonad = struct
  type 'a t = 'a list
  let return x = [x]
  let bind xs f = List.concat_map f xs
end
module K = Kleisli (ListMonad)

let () =
  let around n = [n - 1; n + 1] in
  let divisors n =
    List.filter (fun d -> n mod d = 0) [1; 2; 3; 4; 5; 6] in
  let digits n = [n / 10; n mod 10] in
  assert (around 5 = [4; 6]);
  assert (divisors 4 = [1; 2; 4] && divisors 6 = [1; 2; 3; 6]);
  assert (K.compose divisors around 5 = [1; 2; 4; 1; 2; 3; 6]);
  List.iter (fun x ->
    assert (K.compose K.id around x = around x);
    assert (K.compose around K.id x = around x);
    assert (K.compose digits (K.compose divisors around) x
            = K.compose (K.compose digits divisors) around x))
    [1; 6; 12]
```

The composite at `5` first produces the two neighbours `4` and `6`, then the
divisors of each, and `bind` concatenates the two lists in order.

![Kleisli composition for the list monad: `around` gives two results, `divisors` is applied to each, and `bind` concatenates what comes back.](ch13-kleisli-compose.svg){.technical-figure}

#### The Same Structure with `join`

Category theory usually presents a monad on a category $\mathcal{C}$ as a
functor $T : \mathcal{C} \to \mathcal{C}$ with two natural transformations, a
*unit* $\eta_A : A \to T(A)$ and a *multiplication* $\mu_A : T(T(A)) \to T(A)$,
satisfying

$$\mu_A \circ T(\mu_A) = \mu_A \circ \mu_{T(A)}, \qquad
\mu_A \circ \eta_{T(A)} = \mathrm{id}_{T(A)} = \mu_A \circ T(\eta_A).$$

In OCaml $\eta$ is `return`, $\mu$ is `join`, and the action of $T$ on
functions is the `map` that Chapter 9 called `lift`. The two presentations
determine each other: `join mm = bind mm id` and
`map f m = bind m (fun x -> return (f x))` in one direction,
`bind m f = join (map f m)` in the other. For lists, `map` is `List.map` and
`join` is `List.concat`, whose naturality square we tested in Section 13.5.
The three equations say that flattening a list of lists of lists inner-first or
outer-first gives the same list, and that wrapping and then flattening does
nothing:

```ocaml env=cat
let () =
  let join = List.concat and return = ListMonad.return in
  let xsss = [[[1]; [2; 3]]; [[]; [4]]] in
  assert (join (List.map join xsss) = join (join xsss));
  assert (join (return [1; 2]) = [1; 2]);
  assert (join (List.map return [1; 2]) = [1; 2])
```

### 13.8 Adjunctions

Currying says that a function of a pair and a function returning a function
carry the same information. Many constructions in this book have that form: a
description of the arrows *out of* one construction as the arrows *into*
another. An adjunction is the general statement.

Functors $L : \mathcal{C} \to \mathcal{D}$ and $R : \mathcal{D} \to \mathcal{C}$
form an **adjunction**, written $L \dashv R$, when there is a bijection

$$\mathrm{Hom}_{\mathcal{D}}(L(A), C) \cong \mathrm{Hom}_{\mathcal{C}}(A, R(C))$$

for all objects $A$ and $C$, *natural* in both: the bijections commute with
composing arrows before or after. $L$ is the **left adjoint** and $R$ the
**right adjoint**.

#### Currying, Derived in Full

Fix a set $B$. Define $L(A) = A \times B$ and $R(C) = C^B$, the set of functions
from $B$ to $C$. On arrows, $L(u)(a, b) = (u(a), b)$ and $R(v)(k) = v \circ k$.
Both preserve identities and composition, as substitution shows, so they are
functors from **Set** to **Set**. The claim $L \dashv R$ is a natural family of
bijections

$$\mathrm{Set}(A \times B, C) \cong \mathrm{Set}(A, C^B).$$

```ocaml env=cat
let curry f a b = f (a, b)
let uncurry g (a, b) = g a b
```

*The two maps are inverse.* Pointwise,
`uncurry (curry f) (a, b) = curry f a b = f (a, b)` and
`curry (uncurry g) a b = uncurry g (a, b) = g a b`. Both equations are
extensional; no functions are compared.

*The bijection is natural.* Take $u : A' \to A$ and $v : C \to C'$ and start
from $f : A \times B \to C$. We can transform $f$ first, to
$(a', b) \mapsto v(f(u(a'), b))$, and then curry; or curry first and then
compose with $u$ in front and with $v$ after the second argument. Evaluated at
$a'$ and $b$, both give $v(f(u(a'), b))$.

```ocaml env=cat
let () =
  let f (a, b) = a + b and u a = 2 * a and v c = string_of_int c in
  List.iter (fun a -> List.iter (fun b ->
    assert (uncurry (curry f) (a, b) = f (a, b));
    assert (curry (fun (a, b) -> v (f (u a, b))) a b
            = v (curry f (u a) b)))
    [0; 1; 2]) [0; 1; 2]
```

A bijection between hom-sets without naturality would not be an adjunction:
any two sets of the same size are in bijection, and that says nothing about
the functors.

#### Free Constructions: Lists and Monoids

A second family of adjunctions describes "free" structures. Let **Mon** be the
category of monoids and monoid homomorphisms, functions $h$ with
$h(e) = e'$ and $h(x \cdot y) = h(x) \cdot' h(y)$. The functor
$U : \mathbf{Mon} \to \mathbf{Set}$ forgets the operations and keeps the
carrier. In the other direction, $\mathrm{List}(A)$ with `@` and `[]` is a
monoid, the **free monoid** on $A$. The adjunction $\mathrm{List} \dashv U$ is
the bijection

$$\mathbf{Mon}(\mathrm{List}(A), M) \cong \mathbf{Set}(A, U(M)).$$

It says that a homomorphism out of lists is determined by what it does to
single elements, and that any function on elements extends to a homomorphism.
From left to right, restrict $h$ to singleton lists. From right to left, fold:

```ocaml env=cat
let extend (type m) (module M : MONOID with type t = m)
    (f : 'a -> m) (xs : 'a list) : m =
  fold (fun x acc -> M.append (f x) acc) M.empty xs

module IntSum : MONOID with type t = int = struct
  type t = int
  let empty = 0
  let append = ( + )
end

let total = extend (module IntSum) Fun.id
let show_all = extend (module StringMonoid) string_of_int

let () =
  assert (total [1; 2; 3; 4] = 10);
  assert (show_all [1; 2; 3] = "123");
  assert (show_all [7] = string_of_int 7);     (* extends f *)
  List.iter (fun (xs, ys) ->                   (* a homomorphism *)
    assert (show_all (xs @ ys) = show_all xs ^ show_all ys))
    [([], [1]); ([1; 2], [3]); ([4], [])]
```

The proof reuses Section 13.6. Assume $M$ satisfies the monoid laws.
`extend f` sends `[x]` to $f(x) \cdot e = f(x)$, and it is a homomorphism by
induction on the first list, using the unit law and associativity. Conversely,
a homomorphism $h$ with $h([x]) = f(x)$ satisfies $h([\,]) = e$ and
$h(x :: xs) = h([x]\ @\ xs) = f(x) \cdot h(xs)$. These are the fold equations
for the algebra $(M, e, (x, m) \mapsto f(x) \cdot m)$, and the fold is unique,
so $h$ is `extend f`.

The interpreters of Chapter 9's search language and the handlers of Chapter 10
follow the same pattern. A program written against a signature of operations
is a term of a free structure, and an interpreter is determined by the meaning
it gives to each operation, as `extend f` is determined by `f`. The precise
statement involves the free monad on a signature functor, which we do not
construct here.

#### Every Adjunction Gives a Monad

For an adjunction $L \dashv R$, the composite $T = R \circ L$ is always a
monad. Its unit $\eta_A : A \to R(L(A))$ corresponds to the identity on $L(A)$
under the bijection, and its multiplication is $R(\varepsilon_{L(A)})$, where
the *counit* $\varepsilon_C : L(R(C)) \to C$ corresponds to the identity on
$R(C)$. (For the proof of the monad laws see Riehl, Section 4.1.)

For currying, $R(L(A)) = (A \times B)^B$ is the type `'b -> 'a * 'b`: a
function from a state to a result and a new state. The unit is
`curry Fun.id` and the counit is `uncurry Fun.id`, function application. We can
build the monad from these two alone:

```ocaml env=cat
let eta a = fun b -> (a, b)             (* curry Fun.id *)
let epsilon (k, b) = k b                (* uncurry Fun.id *)

let state_return = eta
let state_map f m = fun b -> let (a, b') = m b in (f a, b')
let state_join mm = fun b -> epsilon (mm b)
let state_bind m f = state_join (state_map f m)

let () =
  let tick = fun n -> (n, n + 1) in
  let two_ticks =
    state_bind tick (fun a ->
      state_bind tick (fun b -> state_return (a, b))) in
  assert (two_ticks 0 = ((0, 1), 2));
  assert (eta 1 "s" = curry Fun.id 1 "s");
  assert (epsilon (String.length, "abc")
          = uncurry Fun.id (String.length, "abc"))
```

This is the state monad of Chapter 9. Its `bind` threads the state because
`epsilon` applies the function produced by the first computation to the state
it left behind. With a table of cells as the state, it passes on explicitly the
store that Chapter 3's reduction rules kept beside the expression.

### 13.9 Galois Connections

![A camel on a pier lifts a floating lantern onto the nearest step above the waterline](Curious_OCaml-chapter_13-scene.jpg){.chapter-image width=100%}<!-- inline illustration -->

An adjunction between two posets, seen as thin categories, is called a **Galois
connection**. A functor between posets is a monotone function, and a hom-set
has at most one element, so the natural bijection reduces to an equivalence of
two inequalities. Monotone functions $f : A \to B$ and $g : B \to A$ form a
Galois connection when

$$f(a) \le b \iff a \le g(b) \qquad \text{for all } a \in A,\ b \in B.$$

#### Rounding

Take the real numbers and the integers, both ordered by $\le$, and let
$i : \mathbb{Z} \to \mathbb{R}$ be the inclusion. Which way of rounding is
adjoint to $i$? Try to predict the answer before reading on.

The ceiling function is the left adjoint:

$$\lceil x \rceil \le n \iff x \le i(n).$$

If $\lceil x \rceil \le n$ then $x \le \lceil x \rceil \le n$. Conversely, if
$x \le n$ then $n$ is an integer above $x$, and $\lceil x \rceil$ is the least
such integer. The floor function is on the other side, a right adjoint of the
inclusion: $i(n) \le x \iff n \le \lfloor x \rfloor$. Exchanging the two fails
at a boundary: $\lfloor 3.7 \rfloor \le 3$ holds but $3.7 \le 3$ does not.

```ocaml env=galois
let ceiling x = int_of_float (Float.ceil x)
let floor_int x = int_of_float (Float.floor x)
let embed n = float_of_int n

let () = assert (ceiling 3.7 = 4 && floor_int 3.7 = 3)

let () =
  List.iter (fun x -> List.iter (fun n ->
    assert ((ceiling x <= n) = (x <= embed n));
    assert ((embed n <= x) = (n <= floor_int x)))
    [-4; -3; 0; 3; 4]) [-3.7; 0.; 3.7; 4.]

(* Floor is not left adjoint to the embedding: *)
let () = assert ((floor_int 3.7 <= 3) <> (3.7 <= embed 3))
```

![The reals above, the integers below, and the embedding between them. Ceiling sends 3.7 to the right, floor sends it to the left; each satisfies its own equivalence of inequalities at n = 3 and n = 4, and exchanging them fails at n = 3.](ch13-rounding-adjoints.svg){.technical-figure}

The statement is about mathematical reals and integers. The test uses a few
floats and small integers that are represented exactly; conversion of NaN or of
a float outside the range of `int` is outside its scope.

#### Closure Operators

In any Galois connection, taking $b = f(a)$ in the definition gives
$a \le g(f(a))$, and taking $a = g(b)$ gives $f(g(b)) \le b$. Applying $f$ to
the first and using the second at $b = f(a)$ gives $f(g(f(a))) = f(a)$. Hence
$g \circ f$ is a **closure operator**: it is monotone, it moves each element up,
and applying it twice is the same as applying it once. Its fixed points are the
*closed* elements. For rounding, $i \circ \lceil\cdot\rceil$ rounds a real up,
and the closed elements are the integers. Chapter 11's Datalog saturation is
another closure operator, on sets of facts: it sends the given facts to the
least fixpoint of the monotone step function that contains them, and its
closed sets are the databases that the rules cannot extend.

If $A$ is a complete lattice, meaning every subset has a least upper bound and
a greatest lower bound, then the closed elements again form a complete lattice.
Without that hypothesis the closed elements are only a poset.

#### Formal Concept Analysis

Formal concept analysis (Wille, 1982) starts from a table: a set of objects,
a set of attributes, and a relation $R$ saying which object has which
attribute.

```ocaml env=galois
let animals = [| "dog"; "cat"; "salmon"; "eagle" |]
let attributes = [| "legs"; "flies"; "swims"; "fur" |]

let has = [|
  (*  legs   flies  swims  fur *)
  [| true;  false; false; true  |];  (* dog *)
  [| true;  false; false; true  |];  (* cat *)
  [| false; false; true;  false |];  (* salmon *)
  [| true;  true;  false; false |];  (* eagle *)
|]
```

From the table we get two functions between sets of objects and sets of
attributes:

- $f(S) = \{ b \mid a \mathrel{R} b \text{ for all } a \in S \}$, the
  attributes common to all objects in $S$;
- $g(T) = \{ a \mid a \mathrel{R} b \text{ for all } b \in T \}$, the objects
  that have all attributes in $T$.

We represent a set by a sorted list of indices:

```ocaml env=galois
let indices a = List.init (Array.length a) Fun.id
let all_objects = indices animals
let all_attributes = indices attributes

let common_attributes objs =                               (* f *)
  List.filter (fun j -> List.for_all (fun i -> has.(i).(j)) objs)
    all_attributes

let shared_objects atts =                                  (* g *)
  List.filter (fun i -> List.for_all (fun j -> has.(i).(j)) atts)
    all_objects

let closure objs = shared_objects (common_attributes objs)

let () =
  assert (common_attributes [0] = [0; 3]); (* a dog: legs, fur *)
  assert (closure [0] = [0; 1]);           (* so has the cat *)
  assert (closure [2] = [2])               (* {salmon} is closed *)
```

Both functions *reverse* inclusion: a larger set of objects has fewer common
attributes. And $T \subseteq f(S)$ holds exactly when $S \subseteq g(T)$, since
each says that every object of $S$ has every attribute of $T$. To match the
definition of a Galois connection, where both functions are monotone, order the
sets of objects by $\subseteq$ and the sets of attributes by $\supseteq$. Then
$f$ is the left adjoint: $f(S) \supseteq T \iff S \subseteq g(T)$. The context
is small enough to check all $16 \times 16$ pairs:

```ocaml env=galois
let rec subsets = function
  | [] -> [[]]
  | x :: xs ->
    let rest = subsets xs in
    List.map (fun s -> x :: s) rest @ rest
let subset s t = List.for_all (fun x -> List.mem x t) s

let () =
  List.iter (fun s -> List.iter (fun t ->
    assert (subset t (common_attributes s)
            = subset s (shared_objects t)))
    (subsets all_attributes)) (subsets all_objects)
```

A **formal concept** is a pair $(S, T)$ with $T = f(S)$ and $S = g(T)$: a set
of objects and a set of attributes that determine each other. The sets $S$ that
occur are the closed sets of $g \circ f$, so we find all concepts by closing
every set of objects:

```ocaml env=galois
let extents =
  List.sort_uniq compare (List.map closure (subsets all_objects))
let concepts = List.map (fun s -> (s, common_attributes s)) extents

let show_set names s =
  "{" ^ String.concat ", " (List.map (Array.get names) s) ^ "}"
let print_concept (s, t) =
  print_endline (show_set animals s ^ " " ^ show_set attributes t)
```

```ocaml env=galois
# List.iter print_concept concepts;;
{} {legs, flies, swims, fur}
{dog, cat} {legs, fur}
{dog, cat, salmon, eagle} {}
{dog, cat, eagle} {legs}
{salmon} {swims}
{eagle} {legs, flies}
- : unit = ()
```

There are six concepts. "Animals with legs" contains "furry animals" and
"flying animals"; the salmon stands apart. Ordered by inclusion of their object
sets, the concepts form a complete lattice, by the result on closure operators,
since a powerset is a complete lattice. Its top is all four animals with no
common attribute, and its bottom is the empty set of animals with every
attribute.

![The six concepts ordered by inclusion of their sets of animals. Going up, the set of animals grows and the set of shared attributes shrinks. Every two concepts have a least concept above both and a greatest concept below both.](ch13-concept-lattice.svg){.technical-figure}

#### Abstract Interpretation

Program analysis uses Galois connections to relate what a program computes to a
coarser description of it. As the concrete side take sets of integers, ordered
by inclusion. As the abstract side take five signs, where `Bot` describes the
empty set and `Top` describes any set:

```ocaml env=galois
type sign = Bot | Neg | Zero | Pos | Top

let leq_sign a b = a = b || a = Bot || b = Top
let sign_of n = if n < 0 then Neg else if n = 0 then Zero else Pos
let join a b =
  if leq_sign a b then b else if leq_sign b a then a else Top

(* alpha: the least sign describing each element of a finite set *)
let alpha xs =
  List.fold_left (fun a n -> join a (sign_of n)) Bot xs
(* gamma a is an infinite set, represented by a membership test *)
let in_gamma a n = leq_sign (sign_of n) a
```

The abstraction $\alpha$ and the concretization $\gamma$ form a Galois
connection, $\alpha(X) \le a \iff X \subseteq \gamma(a)$, because $\alpha(X)$
is the least upper bound of the signs of the elements:

```ocaml env=galois
let signs = [Bot; Neg; Zero; Pos; Top]
let samples = [[]; [0]; [-2]; [3]; [1; 5]; [-1; 0]; [-4; 2]]
let () =
  List.iter (fun xs -> List.iter (fun a ->
    assert (leq_sign (alpha xs) a = List.for_all (in_gamma a) xs))
    signs) samples
```

The connection relates the two domains. It does not yet say anything about an
analyzer, which also needs abstract versions of the program's operations. An
abstract operation $c^\sharp$ is **sound** for a concrete operation $c$ when it
overapproximates: $\alpha(c(X, Y)) \le c^\sharp(\alpha(X), \alpha(Y))$. Here is
the rule of signs for multiplication, and a soundness check on the samples:

```ocaml env=galois
let products xs ys =
  List.concat_map (fun x -> List.map (fun y -> x * y) ys) xs
let sums xs ys =
  List.concat_map (fun x -> List.map (fun y -> x + y) ys) xs

let mul_sign a b =
  match a, b with
  | Bot, _ | _, Bot -> Bot
  | Zero, _ | _, Zero -> Zero
  | Top, _ | _, Top -> Top
  | Pos, Pos | Neg, Neg -> Pos
  | Pos, Neg | Neg, Pos -> Neg

let sound_on_samples concrete abstract =
  List.for_all (fun xs -> List.for_all (fun ys ->
    leq_sign (alpha (concrete xs ys))
      (abstract (alpha xs) (alpha ys)))
    samples) samples

let () = assert (sound_on_samples products mul_sign)
```

Soundness is a property of each operation, to be proved by going through its
table; the samples can only refute it. They do refute this version of
addition, which forgets that a positive and a negative number may sum to
anything:

```ocaml env=galois
let hasty_add a b =
  match a, b with
  | Bot, _ | _, Bot -> Bot
  | Zero, c | c, Zero -> c
  | Pos, Pos -> Pos
  | Neg, Neg -> Neg
  | Pos, Neg | Neg, Pos -> Zero         (* wrong: 3 + (-2) = 1 *)
  | Top, _ | _, Top -> Top

let () = assert (not (sound_on_samples sums hasty_add))
```

The domains and their Galois connection are the same in both checks. Replacing
`Zero` by `Top` in the marked line makes addition sound.

### 13.10 The Yoneda Lemma

In the continuation-passing style of Chapter 3, a function does not return its
result; it passes the result to a continuation. A plain value can be treated
the same way: instead of holding `42`, we hold `fun k -> k 42`. Nothing is
lost, because applying that function to the identity, Chapter 3's initial
continuation, gives `42` back. The Yoneda lemma is the general form of this
observation: a datum can be replaced by the function that says what every
possible consumer would do with it. We first see it for lists.

A list `xs : 'a list` determines a family of functions, one for each result
type `'b`: given `f : 'a -> 'b`, return `List.map f xs`. Conversely, from such
a family we can get a list back by choosing `f` to be the identity. The lemma
says when these two passages are inverse.

#### Statement and Proof

Let $F : \mathbf{Set} \to \mathbf{Set}$ be a functor and fix a set $A$. The
functor $H_A(B) = \mathbf{Set}(A, B)$ sends a set $B$ to the set of functions
from $A$ to $B$, and acts on $g : B \to C$ by composing after:
$H_A(g)(f) = g \circ f$. A natural transformation $\eta : H_A \Rightarrow F$
has a component $\eta_B : (A \to B) \to F(B)$ for every $B$, and naturality
says

$$F(g)(\eta_B(f)) = \eta_C(g \circ f) \qquad
\text{for all } f : A \to B,\ g : B \to C.$$

**Yoneda lemma.** The natural transformations $H_A \Rightarrow F$ are in
bijection with the elements of $F(A)$:

$$\mathrm{Nat}(H_A, F) \cong F(A).$$

The two maps are:

- from $x \in F(A)$, define $\eta^x_B(f) = F(f)(x)$. It is natural because
  $F(g)(F(f)(x)) = F(g \circ f)(x)$, the composition law of $F$;
- from a natural $\eta$, take the element $\eta_A(\mathrm{id}_A)$.

*First round trip.* Starting from $x$, we get
$\eta^x_A(\mathrm{id}_A) = F(\mathrm{id}_A)(x) = x$, by the identity law of
$F$.

*Second round trip.* Starting from $\eta$, let $x = \eta_A(\mathrm{id}_A)$. For
any $f : A \to B$, naturality with $\mathrm{id}_A$ in the role of $f$ and $f$
in the role of $g$ gives

$$\eta^x_B(f) = F(f)(\eta_A(\mathrm{id}_A)) = \eta_B(f \circ \mathrm{id}_A)
= \eta_B(f).$$

So $\eta^x$ and $\eta$ agree at every component and every argument, which is
what equality of natural transformations means. The first round trip used a
functor law and the second used naturality. For the statement in an arbitrary
locally small category, see Riehl,
[*Category Theory in Context*, Theorem 2.2.4](https://emilyriehl.github.io/files/context.pdf).

One consequence shows how much the functors $H_A$ know. Applying the lemma
with $F = H_{A'}$ shows that natural transformations $H_A \Rightarrow H_{A'}$
correspond to functions $A' \to A$, and from there that $H_A$ and $H_{A'}$ are
naturally isomorphic exactly when $A$ and $A'$ are isomorphic. An object is
determined, up to isomorphism, by the arrows that leave it.

#### The Universal Quantifier Must Be Real

In the lemma, $\eta$ has a component for *every* $B$. In OCaml the varying
result type needs a polymorphic record field, written `'b.` below; an ordinary
function argument would be fixed to one result type.

```ocaml env=yoneda
type 'a yoneda = { run : 'b. ('a -> 'b) -> 'b list }

let to_yoneda xs = { run = fun f -> List.map f xs }
let from_yoneda phi = phi.run Fun.id

let () =
  let phi = to_yoneda [1; 2; 3] in
  assert (from_yoneda phi = [1; 2; 3]);
  assert (phi.run string_of_int = ["1"; "2"; "3"]);
  assert (phi.run (fun x -> x mod 2 = 0) = [false; true; false]);
  let phi' = to_yoneda (from_yoneda phi) in
  assert (phi'.run succ = phi.run succ)
```

The same `phi` is applied to a function returning strings and to one returning
Booleans. The last assertion is an instance of the second round trip.

The second round trip needed naturality, and an OCaml value of type
`'a yoneda` need not be natural. Polymorphic comparison again supplies the
counterexample:

```ocaml env=yoneda
let unnatural =
  { run = fun f -> List.sort compare (List.map f [1; 2]) }

let () =
  let negate x = -x in
  let recovered = to_yoneda (from_yoneda unnatural) in
  assert (unnatural.run negate = [-2; -1]);
  assert (recovered.run negate = [-1; -2])
```

`unnatural` sorts *after* mapping, so it is not determined by the list
`[1; 2]` that it yields at the identity. The bijection of the lemma is between
lists and the *natural* families, such as those built by `to_yoneda`. It does
not extend to all OCaml values of the record type.

#### Continuation-Passing Style

Take $F$ to be the identity functor. The lemma becomes
$\mathrm{Nat}(H_A, \mathrm{Id}) \cong A$: a value of type `'a` corresponds to a
natural family of type `('a -> 'b) -> 'b`, one for every answer type `'b`. This
is the value in continuation-passing style from the beginning of the section:

```ocaml env=yoneda
type 'a cps = { run_cps : 'b. ('a -> 'b) -> 'b }

let to_cps x = { run_cps = fun k -> k x }
let from_cps p = p.run_cps Fun.id

let () =
  assert (from_cps (to_cps 42) = 42);
  assert ((to_cps 42).run_cps string_of_int = "42")
```

The quantifier matters here as well. A function of type `('a -> r) -> r` for
one fixed answer type `r` is a different thing: it cannot be applied to the
identity unless `r` is `'a`, and there are functions of that type that do not
come from any value, such as `fun _ -> 0` at `r = int`.

### 13.11 The Expression Problem, Categorically

Chapter 7 asked how to add both new cases and new operations to a datatype
without editing or rechecking existing code. Two parts of that discussion can
be made exact with the tools of this chapter, and the rest is analogy. We keep
the two apart.

#### What Is a Theorem: Extension Consistency

When a language is extended, the old programs should keep their meaning. Let
$i : E \to E^+$ embed the base expressions in the extended language, and let
both evaluators return values in $V$. **Extension consistency** is the equation

$$\mathrm{eval}_+ \circ i = \mathrm{eval}.$$

It is an equation between two functions, a commuting triangle in **Set**. We
can state and check it for the open-recursion example of Chapter 7: numbers
and addition as the base language, with negation as the extension. `eval_base`
and `eval` are that chapter's definitions; we add a printer, the evaluator
`eval_old` that closes the recursion over the base cases alone, and names for
the two types.

```ocaml env=expr
type base = [ `Number of float | `Add of base * base ]
type ext = [ `Number of float | `Add of ext * ext | `Neg of ext ]

(* The base cases, with the recursive call left open. *)
let eval_base recur = function
  | `Number n -> n
  | `Add (a, b) -> let x = recur a in let y = recur b in x +. y
let show_base recur = function
  | `Number n -> string_of_float n
  | `Add (a, b) -> "(" ^ recur a ^ " + " ^ recur b ^ ")"

(* The base language: recursion closed over the base cases. *)
let rec eval_old (e : base) : float = eval_base eval_old e
let rec show_old (e : base) : string = show_base show_old e

(* The extension reuses the base cases and closes the recursion. *)
let rec eval (e : ext) : float =
  match e with
  | (`Number _ | `Add _) as e -> eval_base eval e
  | `Neg e -> -. eval e
let rec show (e : ext) : string =
  match e with
  | (`Number _ | `Add _) as e -> show_base show e
  | `Neg e -> "-" ^ show e

let embed (e : base) : ext = (e :> ext)

let () =
  List.iter (fun e ->
    assert (eval (embed e) = eval_old e);
    assert (show (embed e) = show_old e))
    [`Number 5.; `Add (`Number 2., `Number 3.);
     `Add (`Add (`Number 1., `Number 2.), `Number 4.)];
  assert (eval (`Add (`Number 2., `Neg (`Number 3.))) = -1.)
```

The proof is an application of Section 13.6. Base expressions are the initial
algebra of $B(X) = K + X \times X$, with $K$ the set of numeric constants, and
`eval_old` is the fold of the algebra "a number is itself, addition adds". The
function `fun e -> eval (embed e)` satisfies the same two equations, because
`eval` runs `eval_base` on embedded base expressions. By uniqueness it equals
`eval_old`. The same argument works for `show`. The plugin project of
Chapter 7 tests the same triangle for the full expression language: its
`of_closed` translates a core expression into the extensible syntax, and
evaluating the translation gives the value of the original.

The triangle is not a naturality square. To call it one we would have to name
two functors and a family of such embeddings, and polymorphic variants do not
supply them.

#### What Is an Analogy: The Two Directions of Extension

An ordinary variant type is an initial algebra, and that explains its half of
the trade-off precisely. A new operation is a new algebra for the same functor,
and Section 13.6 produces its fold without touching anything. A new constructor
changes the functor, so every existing algebra is an algebra for the wrong
functor and must be extended.

The other half, that objects make new cases easy and new operations hard, is
often described as "dual": a class is given by its responses to a fixed set of
observations, as a variant is given by a fixed set of constructors. This is a
helpful way to remember the table of Chapter 7. It is not a theorem about
OCaml's objects, whose subtyping and open recursion go beyond that picture.

Likewise, combining two rows of polymorphic variants resembles a sum of
functors, but it is not one in general: tags shared by the two rows are
identified, where a sum would keep them apart. And an evaluator over an
extensible variant that lacks a case for some constructor is an incomplete
function; closed variants turn that omission into a compiler warning, and
extensible designs need an explicit policy for it.

### 13.12 Curry--Howard--Lambek

The book began with the Curry--Howard correspondence: propositions are types
and proofs are programs. Joachim Lambek added a third column. The types and
programs of the simply typed lambda calculus, and the propositions and proofs
of intuitionistic logic, are the objects and arrows of a kind of category
defined entirely by universal properties.

#### Products, Sums and Exponentials

Each type former of Chapter 2 is characterized by the arrows into it or out of
it, in the style of Section 13.8.

A **product** of $A$ and $B$ is an object $A \times B$ with projections such
that arrows *into* it are pairs of arrows: for every $f : X \to A$ and
$g : X \to B$ there is exactly one $h : X \to A \times B$ with
$\mathrm{fst} \circ h = f$ and $\mathrm{snd} \circ h = g$. A **sum** (or
coproduct) $A + B$ is the mirror image: arrows *out of* it are pairs of arrows,
one for each injection. An **exponential** $C^B$ is the object for which arrows
$A \to C^B$ are the arrows $A \times B \to C$, which is the currying adjunction.
A **terminal** object $1$ has exactly one arrow from every object, and an
**initial** object $0$ exactly one arrow to every object.

In **Set**, and for OCaml's total pure functions, these are the pair type, the
variant type, the function type, `unit` and the empty type:

```ocaml env=chl
type ('a, 'b) choice = Left of 'a | Right of 'b
type void = |

let pair f g x = (f x, g x)          (* the arrow into a product *)
let case f g = function              (* the arrow out of a sum *)
  | Left a -> f a
  | Right b -> g b
let curry f a b = f (a, b)           (* an arrow into a function *)
let apply (k, b) = k b               (* evaluation *)
let to_unit _ = ()                   (* into the terminal object *)
let absurd : void -> 'a = function _ -> .  (* out of the initial *)

let () =
  let f x = x + 1 and g x = string_of_int x in
  assert (fst (pair f g 3) = f 3 && snd (pair f g 3) = g 3);
  assert (case f String.length (Left 3) = 4);
  assert (case f String.length (Right "abc") = 3);
  assert (apply (curry fst 1, "b") = fst (1, "b"))
```

Uniqueness is what the definitions add to the code. If `h` satisfies
`fst (h x) = f x` and `snd (h x) = g x`, then `h x = (f x, g x)`, since a pair
is determined by its components; so `h` is `pair f g`. Chapter 4's most
general unifier has a property of the same shape, since every other unifier of
the equations is an instance $\rho \circ \sigma$ of it; with substitutions as
arrows this becomes the universal property of a coequalizer (Rydeheard and
Burstall, *Computational Category Theory*), which we do not develop here.

A category with products, a terminal object and exponentials is called
**cartesian closed**. The type algebra of Chapter 2 holds in any cartesian
closed category that also has sums, and the universal properties prove it. The
laws of exponents are restatements: $C^{A \times B} \cong (C^B)^A$ is currying,
and $C^{A + B} \cong C^A \times C^B$ says that an arrow out of a sum is a pair
of arrows.

```ocaml env=chl
(* c^(a+b) is isomorphic to c^a * c^b *)
let split h = ((fun a -> h (Left a)), (fun b -> h (Right b)))
let unsplit (f, g) = case f g

let () =
  let h = function Left n -> n + 1 | Right s -> String.length s in
  let f, g = split h in
  assert (f 3 = 4 && g "abc" = 3);
  assert (unsplit (split h) (Left 3) = h (Left 3));
  assert (unsplit (split h) (Right "abc") = h (Right "abc"))
```

Distributivity, $A \times (B + C) \cong A \times B + A \times C$, is less
obvious, and Section 13.2 only exhibited `dist` and `undist`. The reason it
holds is that the functor $A \times -$ is a left adjoint, by currying, and
every left adjoint preserves sums (Riehl, Section 5.5). The proof is a chain
of the bijections we already have, for an arbitrary $X$:

$$\begin{aligned}
\mathrm{Hom}(A \times (B + C), X)
&\cong \mathrm{Hom}(B + C, X^A) \\
&\cong \mathrm{Hom}(B, X^A) \times \mathrm{Hom}(C, X^A) \\
&\cong \mathrm{Hom}(A \times B, X) \times \mathrm{Hom}(A \times C, X) \\
&\cong \mathrm{Hom}(A \times B + A \times C, X).
\end{aligned}$$

Every step is natural in $X$, and two objects with naturally the same arrows
out of them are isomorphic, by the consequence of the Yoneda lemma in Section
13.10.

#### The Three Columns

| Logic | Types | Categories |
|---|---|---|
| Proposition | Type | Object |
| Proof | Program (term) | Arrow |
| Implication $A \Rightarrow B$ | Function type `a -> b` | Exponential $B^A$ |
| Conjunction $A \wedge B$ | Product type `a * b` | Product $A \times B$ |
| Disjunction $A \vee B$ | Variant type | Sum $A + B$ |
| Truth $\top$ | `unit` | Terminal object $1$ |
| Falsehood $\bot$ | `void` | Initial object $0$ |
| Modus ponens | Function application | Evaluation $B^A \times A \to B$ |
| Hypothesis | Variable | Identity or projection |
| Cut | Substitution | Composition |

The correspondence is exact for a fragment: the pure, terminating calculus of
functions, pairs, variants, `unit` and `void`. A program in that fragment is at
once a proof of the proposition its type states and an arrow in a cartesian
closed category with sums. General recursion, exceptions and mutation lie
outside the correspondence. With them every type is inhabited, by a loop or an
exception, and the logic would prove everything (Chapter 1).

```ocaml env=chl
(* A and B implies B and A: conjunction is commutative. *)
let comm : 'a * 'b -> 'b * 'a = fun (x, y) -> (y, x)

(* A implies (B implies A): weakening. *)
let weaken : 'a -> 'b -> 'a = fun a _ -> a

(* (A implies (B implies C)) implies ((A and B) implies C). *)
let uncurry : ('a -> 'b -> 'c) -> 'a * 'b -> 'c =
  fun f (a, b) -> f a b

(* (A implies B) implies ((B implies C) implies (A implies C)). *)
let trans : ('a -> 'b) -> ('b -> 'c) -> 'a -> 'c =
  fun ab bc a -> bc (ab a)

let () =
  let f x = x + 1 and g x = x * 2 in
  assert (trans f g 3 = g (f 3))    (* transitivity: composition *)
```

Each definition is a proof, a program, and an arrow: `comm` is
`pair snd fst`, and `trans` is composition with its arguments in diagrammatic
order.

#### Negation and Continuations

In this reading the negation $\neg A$ is $A \Rightarrow \bot$, the type
`'a -> void`. Double negation *introduction* is a program:

```ocaml env=chl
let not_not : 'a -> ('a -> void) -> void = fun a k -> k a
```

Double negation *elimination*, `(('a -> void) -> void) -> 'a`, has no pure
total program, and correspondingly $\neg\neg A \Rightarrow A$ is not provable
in intuitionistic logic. The CPS isomorphism of Section 13.10 does not
contradict this. There the answer type is universally quantified, and we
recover the value by choosing the answer type to be `'a`. A function of type
`('a -> void) -> void` has its answer type fixed to `void` and offers no such
choice.

Classical logic does have computational readings, through calculi with control
operators that capture the current continuation, and linear logic has readings
in calculi that track how often a value is used. Each such correspondence comes
with its own typing rules and its own notion of program equality. The
continuations of Chapter 10 hint at the first, and we leave both to the
literature.

### 13.13 What Carries Back to the Programs

Every result of this chapter had the same form: a named category, a
construction, and laws that hold under stated hypotheses. Collected in one
place:

| Result | Category and equality | Hypotheses | What it justifies |
|---|---|---|---|
| Functor laws for `List.map` | **Set**, extensional | finite lists, total pure functions | fusing two maps into one |
| Uniqueness of `fold` | algebras of $1 + A \times X$ | finite lists | defining by cases; equating two implementations |
| Uniqueness of `Expr.fold` | algebras of $E$ | finite syntax, names as labels | `eval` = `eval_fold`; extension consistency |
| Fusion | the same | `h` is an algebra morphism | replacing two passes by one |
| Monad laws | the Kleisli category | the three laws of Chapter 9 | regrouping `let*` chains |
| Currying | **Set** | total functions | the state monad; distributivity |
| Ceiling, floor | $(\mathbb{R}, \le)$ and $(\mathbb{Z}, \le)$ | mathematical numbers | rounding in the safe direction |
| Concepts, signs | powersets, a five-point lattice | complete lattices; per-operation soundness | closed sets; sound analyses |
| Yoneda, CPS | functors on **Set** | functor laws, naturality | replacing a value by its consumers |

In each row the hypotheses are part of the result. A polymorphic type did not
give naturality, a signature did not give laws, and a Galois connection did not
give a sound analyzer; in each case a short proof or a counterexample settled
the matter.

The sections also share a question: what survives a change of representation?
A fold moves from syntax to a carrier and preserves the operations. A Galois
connection moves between two orders, and the closed elements are what both
sides can see. The Yoneda lemma moves from a datum to its consumers and loses
nothing, provided the consumers are natural. Curry--Howard--Lambek moves between
proofs, programs and arrows, on the fragment where all three are defined.

Not every pair of translations is an adjunction, and not every round trip is a
closure operator. Representing a program as data and interpreting the data
(Chapters 7, 9 and 10) has this shape, and it is tempting to say more; to do
so, one names the two orders or categories, the two maps and the law relating
them, and proves it for the construction at hand. That is the method of this
chapter, and it applies to the programs you write next: identify the representation, state its
laws, and know which changes those laws justify.

### 13.14 Further Study: Lenses and Optics

*This section is optional. It uses Sections 13.1 and 13.4 and connects the type
derivatives of Chapter 2 and the zippers of Chapter 11 to a third way of
pointing at a part of a structure.*

#### Recall: Derivatives and Zippers

In Chapter 2, differentiating a type with respect to its element type gave the
type of contexts with one **element** missing. For lists, $L = 1 + aL$ and
$L' \cong L \times L$: the elements before the hole and the elements after
it. For
`type 'a tree = Leaf | Node of 'a tree * 'a * 'a tree`, write $T = 1 + aT^2$.
Then

$$T' = T^2 + 2aTT' \quad\cong\quad T^2 \times \mathrm{List}(2aT).$$

The factor $T^2$ holds the two children of the node whose element was removed.
The list is the path to that node: each ancestor contributes a direction, its
element and its other subtree. A context with a **subtree** missing is the path
alone, $C = \mathrm{List}(2aT)$. The zipper of Chapter 11 pairs a focused
subtree with such a context, so its type is $T \times C$; a zipper focused on
an element has type $a \times T'$. These calculations are theorems for finite
polynomial containers (Abbott, Altenkirch, Ghani and McBride,
[*Derivatives of Containers*](https://people.cs.nott.ac.uk/psztxa/publ/tlca03.pdf)).

A zipper is a concrete data structure built for one type. A lens keeps only
the interface.

#### Lenses

A **lens** packages a way to read a part of a whole and a way to replace it:

```ocaml env=lens
type ('s, 'a) lens = {
  get : 's -> 'a;
  set : 'a -> 's -> 's;
}
```

Here `'s` is the type of the whole and `'a` the type of the part. A lens is
expected to satisfy three laws:

1. **Get-Set**: `set (get s) s = s`. Putting back what was there changes
   nothing.
2. **Set-Get**: `get (set a s) = a`. We read what we wrote.
3. **Set-Set**: `set a' (set a s) = set a' s`. The second write wins.

```ocaml env=lens
type person = { name : string; age : int }

let name_lens : (person, string) lens = {
  get = (fun p -> p.name);
  set = (fun n p -> { p with name = n });
}

let age_lens : (person, int) lens = {
  get = (fun p -> p.age);
  set = (fun a p -> { p with age = a });
}

let alice = { name = "Alice"; age = 30 }

let () =
  let { get; set } = name_lens in
  assert (set (get alice) alice = alice);             (* Get-Set *)
  assert (get (set "Bob" alice) = "Bob");             (* Set-Get *)
  assert (set "Carol" (set "Bob" alice)               (* Set-Set *)
          = set "Carol" alice)
```

#### A Lens Is a Decomposition into Focus and Context

Where do lawful lenses come from? Whenever a whole can be taken apart into the
part we care about and "everything else", and put back together, we get one:

```ocaml env=lens
let lens_of_iso (split : 's -> 'a * 'c) (join : 'a * 'c -> 's)
  : ('s, 'a) lens = {
  get = (fun s -> fst (split s));
  set = (fun a s -> join (a, snd (split s)));
}
```

If `split` and `join` are inverse, the three laws follow. Write
`split s = (a0, c)`. Get-Set: `set a0 s = join (a0, c) = s`. Set-Get:
`get (set a s) = fst (split (join (a, c))) = a`. Set-Set: both sides are
`join (a', c)`, because `split (join (a, c)) = (a, c)`.

An element of a list together with its position decomposes in this way, and
the "everything else" is the derivative $L \times L$ from above:

```ocaml env=lens
type 'a located = { before : 'a list; focus : 'a; after : 'a list }

let () =
  let focus_lens =
    lens_of_iso
      (fun z -> (z.focus, (z.before, z.after)))
      (fun (a, (before, after)) -> { before; focus = a; after }) in
  let z = { before = [2; 1]; focus = 3; after = [4; 5] } in
  assert (focus_lens.get z = 3);
  assert (focus_lens.set 30 z = { z with focus = 30 });
  assert (focus_lens.set (focus_lens.get z) z = z)
```

![The located element `z` split into its focus and its context. `get` reads the focus; `set` joins a new focus with the unchanged context.](ch13-lens-focus-context.svg){.technical-figure}

This is the relation between the three notions. The derivative is the type of
the context, a zipper is a focus paired with a context in a representation that
makes moving cheap, and a lens is what remains when the context is hidden. In
**Set** the converse also holds: every lens satisfying the three laws arises
from some decomposition $S \cong A \times C$ (Exercise 16).

#### Lens Composition

A lens from a company to its chief executive and a lens from a person to their
name compose into a lens from the company to the executive's name:

```ocaml env=lens
let compose_lens (outer : ('s, 'a) lens) (inner : ('a, 'b) lens)
  : ('s, 'b) lens = {
  get = (fun s -> inner.get (outer.get s));
  set = (fun b s -> outer.set (inner.set b (outer.get s)) s);
}

type company = { ceo : person; founded : int }

let ceo_lens : (company, person) lens = {
  get = (fun c -> c.ceo);
  set = (fun p c -> { c with ceo = p });
}

let ceo_name : (company, string) lens =
  compose_lens ceo_lens name_lens

let acme = { ceo = alice; founded = 2000 }
let () =
  assert (ceo_name.get acme = "Alice");
  assert ((ceo_name.set "Bob" acme).ceo.name = "Bob");
  assert ((ceo_name.set "Bob" acme).founded = 2000)
```

The composite of two lawful lenses is lawful. For Set-Get:

```text
get (set b s)
  = inner.get (outer.get (outer.set (inner.set b (outer.get s)) s))
  = inner.get (inner.set b (outer.get s))      (Set-Get for outer)
  = b                                          (Set-Get for inner)
```

The other two laws are Exercise 16. Composition is associative, and the lens
that focuses on the whole is its identity:

```ocaml env=lens
let id_lens = { get = (fun s -> s); set = (fun a _ -> a) }

let () =
  let l = compose_lens id_lens (compose_lens ceo_name id_lens) in
  assert (l.get acme = ceo_name.get acme);
  assert (l.set "Bob" acme = ceo_name.set "Bob" acme)
```

So types and lawful lenses form a category in the sense of Section 13.1, with
two lenses equal when their `get` and `set` are extensionally equal.

#### Lenses Where No Zipper Is at Hand

Derivatives are defined for polynomial types, built from sums and products of
finite data. The tail of a stream is a function, as in Chapter 8's `SCons`, and
the stream may never end; the calculation above does not apply to it. A lens
only needs the two functions. Here is a stream without an end case, written as
a record:

```ocaml env=lens
type 'a stream = { head : 'a; tail : unit -> 'a stream }

let stream_head_lens = {
  get = (fun s -> s.head);
  set = (fun a s -> { s with head = a });
}

let () =
  let rec from n = { head = n; tail = (fun () -> from (n + 1)) } in
  let s = stream_head_lens.set 100 (from 0) in
  assert (stream_head_lens.get s = 100);
  assert ((s.tail ()).head = 1)
```

Set-Get can be tested as above. Get-Set holds too, but two streams cannot be
compared with `=`; the law is an equation between records whose `tail` fields
are the same function.

#### Prisms

A lens focuses on a component that is always there, a field of a product. A
**prism** focuses on one case of a sum, which may or may not be the case at
hand. It offers an attempt to extract and a way to build:

```ocaml env=lens
type ('s, 'a) prism = {
  preview : 's -> 'a option;     (* try to extract *)
  review  : 'a -> 's;            (* inject *)
}

let some_prism : ('a option, 'a) prism = {
  preview = Fun.id;
  review = Option.some;
}

let ok_prism : (('a, 'e) result, 'a) prism = {
  preview = Result.to_option;
  review = Result.ok;
}

let () =
  assert (some_prism.preview (Some 42) = Some 42);
  assert (some_prism.preview None = None);
  assert (some_prism.review 42 = Some 42);
  assert (ok_prism.preview (Error "no") = None);
  assert (ok_prism.preview (ok_prism.review 7) = Some 7)
```

The prism laws are `preview (review a) = Some a` and, whenever
`preview s = Some a`, `review a = s`. As a lens corresponds to a decomposition
$S \cong A \times C$, a lawful prism corresponds to a decomposition
$S \cong A + C$: the case in focus, or one of the others.

The pair of notions resembles the two directions of extension in Chapter 7,
with lenses on the side of products and operations and prisms on the side of
sums and cases. This is a resemblance of shapes, in the spirit of Section
13.11; neither interface solves the expression problem.

#### The van Laarhoven Encoding

Twan van Laarhoven observed that `get` and `set` can be merged into one
polymorphic function:

$$\mathrm{Lens}(S, A) = \forall F.\ \mathrm{Functor}(F) \Rightarrow
(A \to F(A)) \to S \to F(S).$$

A lens in this form takes a way of updating the part with an effect described
by a functor $F$ and returns a way of updating the whole with the same effect.
Choosing $F$ recovers the two operations: the identity functor gives `set`, and
a constant functor, which ignores the updated value and remembers the old one,
gives `get`. In Haskell the type is written directly:

```text
type Lens s a = forall f. Functor f => (a -> f a) -> s -> f s

_fst :: Lens (a, b) a
_fst f (x, y) = fmap (\x' -> (x', y)) (f x)
```

OCaml's polymorphic record fields quantify over types, as in Section 13.10.
This definition quantifies over a type *constructor* `f`, which a type variable
cannot stand for. A module functor can: we write the lens once, inside a module
parameterized by `F`.

```ocaml env=lens
module type VL_FUNCTOR = sig
  type 'a t
  val fmap : ('a -> 'b) -> 'a t -> 'b t
end

(* One definition of each lens, for every functor F. *)
module Pair_lenses (F : VL_FUNCTOR) = struct
  let _fst (f : 'a -> 'a F.t) (x, y) : ('a * 'b) F.t =
    F.fmap (fun x' -> (x', y)) (f x)
  let _snd (f : 'b -> 'b F.t) (x, y) : ('a * 'b) F.t =
    F.fmap (fun y' -> (x, y')) (f y)
end

(* The identity functor gives "set". *)
module IdF : VL_FUNCTOR with type 'a t = 'a = struct
  type 'a t = 'a
  let fmap f x = f x
end

(* A constant functor gives "get". *)
module ConstF (T : sig type t end) :
  VL_FUNCTOR with type 'a t = T.t =
struct
  type 'a t = T.t
  let fmap _ x = x
end

module Setting = Pair_lenses (IdF)
module Getting = Pair_lenses (ConstF (struct type t = int end))

let () =
  assert (Setting._fst (fun _ -> 10) (1, "hello") = (10, "hello"));
  assert (Getting._fst (fun a -> a) (42, "world") = 42)
```

In this form lenses compose by ordinary function composition, with no
`compose_lens`: `fun k -> _snd (_fst k)` focuses on the first component of the
second component.

```ocaml env=lens
let () =
  let nested = ("a", (1, 2)) in
  assert (Setting.(_snd (_fst (fun _ -> 10))) nested
          = ("a", (10, 2)));
  assert (Getting.(_snd (_fst (fun a -> a))) nested = 1)
```

The `Setting` instance is polymorphic in the types of the pair. The `Getting` instance
had to fix the type of the focus, `int`, when `ConstF` was applied; Haskell's
quantifier chooses it at each use. That get/set lenses and van Laarhoven lenses
are the same thing is a theorem, proved by a Yoneda-style argument. Like the
lemma of Section 13.10 it needs naturality, here in the functor $F$, and the
two instances above do not establish it.

### 13.15 Further Study: Deferred Composition

*This section is optional. It uses Sections 13.1, 13.7 and 13.10. Its two
constructions represent a value by a function that says how the value will be
combined with what comes next, and thereby change the cost of combining.*

#### Difference Lists

Appending lists costs time proportional to the first list, so a left-nested
chain `((xs1 @ xs2) @ xs3) @ ...` copies its early elements again and again. A
**difference list** represents `xs` by the function "prepend `xs`":

```ocaml env=defer
type 'a dlist = 'a list -> 'a list

let rep (xs : 'a list) : 'a dlist = fun rest -> xs @ rest
let dlist_empty : 'a dlist = Fun.id
let dlist_singleton (x : 'a) : 'a dlist = fun rest -> x :: rest
let dlist_append (f : 'a dlist) (g : 'a dlist) : 'a dlist =
  fun rest -> f (g rest)                 (* constant time *)
let dlist_to_list (f : 'a dlist) : 'a list = f []

let () =
  let d =
    dlist_append
      (dlist_append (dlist_singleton 1) (dlist_singleton 2))
      (dlist_singleton 3) in
  assert (dlist_to_list d = [1; 2; 3])
```

Appending two difference lists is function composition and costs constant
time. The work is done later, in `dlist_to_list`, where the composed function
performs every `::` once, whichever way the appends were nested.

Section 13.1 has the vocabulary for what happened. Lists under `@` are a
monoid, a one-object category. So are the functions `'a list -> 'a list` under
composition. `rep` is a homomorphism from the first to the second, and
`dlist_to_list` undoes it:

```ocaml env=defer
let () =
  let xs = [1; 2] and ys = [3] and rest = [4; 5] in
  assert (rep (xs @ ys) rest
          = dlist_append (rep xs) (rep ys) rest);
  assert (rep [] rest = dlist_empty rest);
  assert (dlist_to_list (rep xs) = xs)
```

The first two equations are associativity and the unit law of `@`; the third is
the other unit law. Representing a monoid by its action on itself is Cayley's
theorem, and Cayley's theorem is the Yoneda lemma for a category with one
object (Riehl, Section 2.2). The naturality condition of the lemma appears here
as an invariant. A function `f` is a legitimate difference list when
`f rest = f [] @ rest` for every `rest`. The exported operations preserve the
invariant, and a function such as `List.rev` has the type `'a dlist` without
satisfying it.

#### The Codensity Monad

The same idea applies to `bind`. A left-nested chain
`bind (bind (bind m f) g) h` can be expensive when the cost of `bind` grows with its first argument, as
the cost of `@` does. The **codensity** construction represents a computation
by the function that says how it will be continued:

```ocaml env=defer
module Codensity (M : MONAD) = struct
  type 'a t = { run : 'b. ('a -> 'b M.t) -> 'b M.t }
  let return x = { run = fun k -> k x }
  let bind m f = { run = fun k -> m.run (fun a -> (f a).run k) }
  let lift m = { run = fun k -> M.bind m k }
  let lower m = m.run M.return
end
```

The type is the CPS type of Section 13.10 with the answer type wrapped in `M`.
`return` and `bind` never call `M.bind`, and the monad laws for `Codensity (M)`
hold by unfolding the definitions, whatever `M` is. `lift` embeds a computation
of `M` and `lower` runs one with the trivial continuation;
`lower (lift m) = M.bind m M.return = m` by the right identity law of `M`.

For the list monad, `lift` turns a list into "for each element, continue":

```ocaml env=defer
module ListMonad = struct
  type 'a t = 'a list
  let return x = [x]
  let bind xs f = List.concat_map f xs
end
module CL = Codensity (ListMonad)

let pairs xs ys =
  CL.(lower (bind (lift xs) (fun x ->
             bind (lift ys) (fun y ->
             return (x, y)))))

let () =
  assert (pairs [1; 2] ["a"; "b"]
          = [(1, "a"); (1, "b"); (2, "a"); (2, "b")])
```

When does the construction save work? Running a codensity computation
re-associates every chain of binds to the right before `M.bind` is called. So
it helps when left-nested binds of `M` are costly, and we should measure before
claiming a gain. Wall-clock time is a poor instrument for a book; we count
steps instead. Here is a logging monad whose `bind` appends logs, with an
append instrumented to count the cells it copies:

```ocaml env=defer
let steps = ref 0
let rec counted_append xs ys =
  match xs with
  | [] -> ys
  | x :: rest -> incr steps; x :: counted_append rest ys

module Log = struct
  type 'a t = 'a * int list
  let return x = (x, [])
  let bind (x, log1) f =
    let (y, log2) = f x in
    (y, counted_append log1 log2)
end
let tell n : unit Log.t = ((), [n])
```

A loop that logs `1` to `n` by binding on the left appends a log of length
$k - 1$ at step $k$, for $n(n-1)/2$ copied cells in all. The same loop written
against `Codensity (Log)` appends a one-element log each time:

```ocaml env=defer
let rec count_up n =
  if n = 0 then Log.return ()
  else Log.bind (count_up (n - 1)) (fun () -> tell n)

module CLog = Codensity (Log)
let rec count_up_c n =
  if n = 0 then CLog.return ()
  else
    CLog.bind (count_up_c (n - 1)) (fun () -> CLog.lift (tell n))

let () =
  steps := 0;
  let (), log = count_up 100 in
  assert (!steps = 4950);
  steps := 0;
  let (), log' = CLog.lower (count_up_c 100) in
  assert (!steps = 100);
  assert (log = log' && List.length log = 100)
```

The counter is instrumentation and plays no part in the results. For the list
monad the picture is different: `List.concat_map` traverses each intermediate
list once whichever way the binds are nested, so codensity changes the order of
the work more than its amount (Exercise 19). The construction pays off for
monads like `Log`, and for the free monads mentioned in Section 13.8, where a
left-nested bind re-traverses a term that keeps growing.

### 13.16 Exercises

#### Exercise 1: Category Laws

**Practice.** Define by hand a `CATEGORY` instance with
`('a, 'b) hom = 'a -> 'b option`, the Kleisli category of the option monad.
Implement `id` and `compose`, and test the three category laws at several
arguments, including one where `f` fails. Then compare your module with
`Kleisli` of Section 13.7 applied to an option monad.

```ocaml env=ex1
module KleisliOption (* : CATEGORY with type ... *) = struct
  type ('a, 'b) hom = 'a -> 'b option
  let id x = failwith "todo"
  let compose g f x = failwith "todo"
end

(* Arrows to test with: *)
let f x = if x > 0 then Some (x + 1) else None
let g x = if x < 100 then Some (x * 2) else None
let h x = if x mod 2 = 0 then Some (x / 2) else None
```

#### Exercise 2: Free Category

**Practice.** Extend the pipeline example of Section 13.3 with two new stages,
`Uppercase : (string, string) stage` and `Length : (string, int) stage`. Build
three distinct paths through the graph and interpret each one. Test that
`interpret (concat (concat p q) r) x = interpret (concat p (concat q r)) x`,
and prove that `interpret (concat p q) x = interpret q (interpret p x)`.

```ocaml env=ex2
type ('a, 'b) stage =
  | Parse     : (string, string list) stage
  | Filter    : (string list, string list) stage
  | Count     : (string list, int) stage
  | Show      : (int, string) stage
  | Uppercase : (string, string) stage      (* new *)
  | Length    : (string, int) stage         (* new *)

(* Copy path, concat, interpret_stage and interpret from      *)
(* Section 13.3 and extend interpret_stage with the new cases. *)
```

#### Exercise 3: Functor Laws for Trees

**Practice.** Write `map_tree` for
`type 'a tree = Leaf | Node of 'a tree * 'a * 'a tree` and test both functor
laws on the two trees below. Then prove the identity law by induction.

```ocaml env=ex3
type 'a tree = Leaf | Node of 'a tree * 'a * 'a tree

let rec map_tree (f : 'a -> 'b) : 'a tree -> 'b tree = function
  | Leaf -> failwith "todo"
  | Node (l, v, r) -> failwith "todo"

let t1 = Node (Node (Leaf, 1, Leaf), 2, Node (Leaf, 3, Leaf))
let t2 = Node (Leaf, 10, Node (Node (Leaf, 20, Leaf), 30, Leaf))

(* Law 1: map_tree Fun.id t = t                               *)
(* Law 2: map_tree (fun x -> g (f x)) t                       *)
(*          = map_tree g (map_tree f t)                       *)
```

#### Exercise 4: Option Is a Functor

**Proof.** Prove that `Option.map` preserves identities and composition. Name
the objects and arrows of the two categories before writing the two
constructor cases.

#### Exercise 5: Naturality of Reversal and Sorting

**Experiment.** State the naturality square of `List.rev`, as a transformation
from the list functor to itself, and test it for three different functions `f`.
Then consider `List.sort compare`. Find an `f` for which its square fails and a
condition on `f` under which it holds.

#### Exercise 6: A Failed Naturality Square

**Experiment.** Use `unnatural` from Section 13.10 to exhibit a naturality
square that fails for integer negation.

*Selected answer.* Take $f = \mathrm{id}$ and $g$ negation in the naturality
equation. Mapping negation after `unnatural.run Fun.id`, which is `[1; 2]`,
gives `[-1; -2]`; `unnatural.run` applied to negation sorts after mapping and
gives `[-2; -1]`.

#### Exercise 7: Uniqueness of the Expression Fold

**Proof.** Complete the uniqueness proof for the four-constructor expression
fold of Section 13.6. Explain where the proof treats the name bound by `Let`
as a label, and why it therefore says nothing about renaming.

#### Exercise 8: Currying Round Trips

**Practice.** Test both currying round trips on a function that returns a
pair. Write the equalities pointwise; do not compare function values with `=`.

#### Exercise 9: Galois Connections

**Practice.** The functions `abs : int -> int` and `(~-) : int -> int` do not
form a Galois connection on the integers with the usual order. Explain why.
Then find a pair of monotone functions between $(\mathbb{Z}, \le)$ and
$(\mathbb{Z}, \ge)$ that does.

*Selected answer for the second part.* Negation in both directions:
$-a \ge b \iff a \le -b$.

#### Exercise 10: Concept Lattice

**Practice.** Extend the context of Section 13.9 with two more animals and two
more attributes. Compute all formal concepts with the functions of that
section and draw their order. Which concepts are the top and the bottom of the
lattice?

#### Exercise 11: Sound Addition of Signs

**Practice.** Correct `hasty_add` of Section 13.9 and check the result with
`sound_on_samples`. Then prove soundness of your addition for the case of two
positive arguments, directly from the definitions of `alpha` and `sums`.

#### Exercise 12: The Second Yoneda Round Trip

**Proof.** Reproduce the second round trip of the Yoneda lemma for the list
functor, naming the arrow at which you use naturality and the argument given
to the component at `A`.

#### Exercise 13: The Trinity in Action

**Practice.** For each type, state the corresponding proposition and check
that it is a tautology: (a) `'a * 'b -> 'b * 'a`, (b) `'a -> 'b -> 'a`,
(c) `('a -> 'b -> 'c) -> 'a * 'b -> 'c`,
(d) `('a -> 'b) -> ('b -> 'c) -> 'a -> 'c`. For (d), what is the categorical
reading? Then write (a) and (c) using only composition and `pair`, `fst`, `snd` and
`apply` from Section 13.12.

#### Exercise 14: The Expression Problem, Categorically

**Practice.** Take two of the representations of Chapter 7, for instance
ordinary variants and polymorphic variants. For each, explain which direction
of extension is easy and which is hard. Mark every sentence of your
explanation as a theorem of Section 13.6 or as an analogy in the sense of
Section 13.11.

#### Exercise 15: Lens Composition

**Practice.** Define lenses `street_lens` and `addr_lens` for the types below
and compose them. Test all three lens laws for the composed lens.

```ocaml env=lens
type address = { street : string; city : string }
type employee = { name : string; addr : address }

let street_lens : (address, string) lens = {
  get = (fun a -> failwith "todo");
  set = (fun s a -> failwith "todo");
}

let addr_lens : (employee, address) lens = {
  get = (fun e -> failwith "todo");
  set = (fun a e -> failwith "todo");
}

let employee_street = compose_lens addr_lens street_lens

let emp = { name = "Alice";
            addr = { street = "123 Main"; city = "NYC" } }
```

#### Exercise 16: Lawful Lenses Are Decompositions

**Project.** (a) Prove Get-Set and Set-Set for `compose_lens outer inner`,
assuming the three laws for `outer` and `inner`. (b) Prove the converse stated
in Section 13.14: given a lawful lens from $S$ to $A$, let $C$ be the set of
functions of the form `fun a -> set a s`. Show that
`fun s -> (get s, fun a -> set a s)` and `fun (a, c) -> c a` are inverse
bijections between $S$ and $A \times C$, and say which law each step uses.

#### Exercise 17: Prism Round Trips

**Practice.** For `type shape = Circle of float | Rect of float * float`,
write a prism for `Circle` and a prism for `Rect`. Test both prism laws. What
does `preview` return on a value built with the other constructor?

#### Exercise 18: Difference Lists

**Experiment.** Implement a module of difference lists with `empty`,
`singleton`, `append`, `cons`, `snoc` and `to_list`. Build a list of $n$
elements by repeated `snoc`, once with ordinary lists and `@` and once with
difference lists. Check that the results agree, and count the cells copied in
each version with an instrumented append like the one in Section 13.15.

#### Exercise 19: Codensity for Lists

**Experiment.** Write the left-nested computation
`bind (bind (bind (return 1) f) g) h` with the list monad and with
`Codensity (ListMonad)`, for functions `f`, `g`, `h` of your choice that
return several results, and check that the two agree. Then instrument
`List.concat_map` to count the elements it visits. Does codensity reduce the
count? Explain the difference from the `Log` monad.
