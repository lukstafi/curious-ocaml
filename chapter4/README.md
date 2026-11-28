## Chapter 4: Polymorphism and Abstract Data Types

![Chapter 4 illustration](Curious_OCaml-chapter_4.jpg){.chapter-image}

*How OCaml finds types, and what types leave unsaid*

**Prerequisites:** Chapters 1–3: functions, lists, patterns and lexical scope,
and Chapter 3's exceptions, references and `result` type.
**Route:** this chapter ends the main route of Part I. Sections 4.1–4.5 explain
type inference and polymorphism; Sections 4.6–4.14 specify maps and implement
them several times. The formal rules (4.3), polymorphic recursion (4.4),
generalized algebraic data types (4.5) and red-black trees (4.13–4.14) can wait
for a second reading; Section 4.5 is needed before Chapters 7 and 10. Continue
with the optional Chapter 5 (lambda calculus), which closes Part I, or go
straight on to Chapter 6 (folds).

**In this chapter, you will:**

- Tell *unknowns* from *parameters* in inferred types, and see why the value restriction exists
- Derive the type of an expression by writing down equations and solving them, by hand and with a program that follows the same rules
- Use parametric types, and polymorphic recursion over non-uniform types
- Let constructors choose a type index (GADTs), and see what a pattern match then teaches the type checker
- Specify a data structure by equations, independently of its representation
- Implement maps as operation logs, association lists and binary search trees, and check every implementation against one suite of laws
- Keep search trees balanced with red-black coloring, under insertion and under deletion, and check the balance invariants

The chapter has two halves that answer two questions. The first: how does OCaml find the type of a program that carries no type annotations? The answer is an equation solver, and following it explains where polymorphic types such as `'a list -> 'a` come from. The second question starts where the first one ends. A type says what may be passed to a function and what comes back, and nothing about *which* function it is. To say that `remove` really removes a key we need equations between programs. We will write such equations for maps, hide representations behind a module signature, and run the same equations as tests against every implementation.

### 4.1 Type Inference

In Chapter 1 we assigned types to expressions with inference rules, and in Chapter 2 we filled in derivations by hand, writing $[?]$ for the parts not known yet. OCaml does the same work mechanically. How does it guess which types to use, and how does it find out that no correct types exist? It solves equations. The type checker reads the program, writes down the equations between types that must hold for the program to be well-typed, and solves them.

Before the method, a prediction. What type should this function have?

```ocaml env=infer
let twice f x = f (f x)
```

The result of `f` is passed to `f` again, so `f` must return the type it accepts, and `x` must be something `f` accepts. Nothing else is required:

```ocaml env=infer
# twice;;
- : ('a -> 'a) -> 'a -> 'a = <fun>
```

The same definition serves at more than one type. Below, `'a` is `int` in the first use and `bool list` in the second:

```ocaml env=infer
let () =
  assert (twice ((+) 1) 3 = 5);
  assert (twice List.rev [true; false] = [true; false])
```

#### Variables: Unknowns and Parameters

Type variables play two roles during inference. A type variable is either an *unknown*, standing for one particular type that has not been determined yet, or a *parameter*, standing for any type whatsoever.

```ocaml env=infer
# let f = List.hd;;
val f : 'a list -> 'a = <fun>
```

`List.hd` returns the first element of a list. Here `'a` is a parameter: it can become any type. When we use `f` with a list of integers, `'a` becomes `int`; with a list of strings, `'a` becomes `string`. Mathematically we write $f : \forall \alpha . \alpha \ \text{list} \rightarrow \alpha$. A type with its quantified parameters is called a *type scheme*, and $\forall$ says that the type is valid for all choices of $\alpha$.

An unknown is what Chapter 2 wrote as $[?\alpha]$: "not known yet, but the same type wherever $[?\alpha]$ appears". It stands for a particular type, perhaps `float` or `int -> int`, which the equations will determine. While the checker works inside a definition, all its variables are unknowns. Parameters appear at the end, when a definition is complete and some unknowns turned out to be unconstrained. That is what happened to the `'a` of `twice`, and we will now follow it step by step.

#### Type Environments

The checker has to remember which names are available at each point of the program. A *type environment*, written $\Gamma$, lists the names that an expression may use because they were introduced above it (function parameters and earlier definitions), each with its type or type scheme. It is the typing counterpart of the environment in Chapter 3's evaluator: that one recorded the value of each variable in scope, this one records its type. Entering the body of `fun x -> ...` adds an entry for `x`.

#### Solving Type Equations

The checker asks one question again and again: what has to hold so that $e : \tau$ in environment $\Gamma$? Each answer is a set of equations between types, possibly with further questions about the parts of $e$.

Let us ask it for `twice`, which is `fun f -> fun x -> f (f x)`. We know nothing about its type, so we give it a fresh unknown $\beta_0$ and ask for $\texttt{fun f -> fun x -> f (f x)} : \beta_0$ in the empty environment.

1. The expression is a function, so its type is an arrow. With fresh unknowns $\beta_1$ for the parameter and $\gamma_1$ for the body: $\beta_0 = \beta_1 \rightarrow \gamma_1$. We go on to ask for $\texttt{fun x -> f (f x)} : \gamma_1$ in the environment $\{f : \beta_1\}$.
2. A function again: $\gamma_1 = \beta_2 \rightarrow \gamma_2$, and we ask for $\texttt{f (f x)} : \gamma_2$ in $\{x : \beta_2;\ f : \beta_1\}$.
3. An application. Let $\gamma_3$ be the unknown type of the argument `f x`. The function part must then take $\gamma_3$ to $\gamma_2$: we ask for $\texttt{f} : \gamma_3 \rightarrow \gamma_2$ and for $\texttt{f x} : \gamma_3$.
4. The environment says $f : \beta_1$, so $\beta_1 = \gamma_3 \rightarrow \gamma_2$.
5. `f x` is another application, with a fresh $\gamma_4$ for its argument: we ask for $\texttt{f} : \gamma_4 \rightarrow \gamma_3$ and $\texttt{x} : \gamma_4$. The environment turns these into $\beta_1 = \gamma_4 \rightarrow \gamma_3$ and $\beta_2 = \gamma_4$.

We have collected five equations, one at each of the two functions and one at each of the three variable occurrences in the syntax tree:

$$
\begin{aligned}
\beta_0 &= \beta_1 \rightarrow \gamma_1 & \gamma_1 &= \beta_2 \rightarrow \gamma_2 & \beta_2 &= \gamma_4 \\
\beta_1 &= \gamma_3 \rightarrow \gamma_2 & \beta_1 &= \gamma_4 \rightarrow \gamma_3
\end{aligned}
$$

![The syntax tree of twice, with the type asked of each node. The amber equations are the five collected in the text; solving them leaves a single unknown.](ch4-twice-inference.svg){.technical-figure}

The two equations for $\beta_1$ give $\gamma_3 \rightarrow \gamma_2 = \gamma_4 \rightarrow \gamma_3$. Two arrow types are equal exactly when their argument types are equal and their result types are equal, so $\gamma_3 = \gamma_4$ and $\gamma_2 = \gamma_3$. The unknowns $\gamma_2, \gamma_3, \gamma_4, \beta_2$ are all the same; call it $\alpha$. Substituting back, $\beta_1 = \alpha \rightarrow \alpha$, then $\gamma_1 = \alpha \rightarrow \alpha$, and finally

$$\beta_0 = (\alpha \rightarrow \alpha) \rightarrow \alpha \rightarrow \alpha .$$

No equation says what $\alpha$ is. That is the `'a` in the type OCaml printed.

The steps we took are instances of a few general rules:

- To find a type for $e$ in environment $\Gamma$, we pick a fresh unknown $\beta$ and ask for $e : \beta$ in $\Gamma$.

- For a name with an ordinary type in the environment, $x : \tau_x \in \Gamma$, asking for $x : \tau$ introduces the equation $\tau_x = \tau$. For a name with a type scheme, each use gets its own copy with fresh unknowns in place of the parameters: if $f : \forall \alpha . \alpha \ \text{list} \rightarrow \alpha \in \Gamma$, then for $f : \tau$ we introduce $\gamma \ \text{list} \rightarrow \gamma = \tau$ for some fresh unknown $\gamma$.

- For function application $e_1 \ e_2 : \tau$, we introduce $\beta = \tau$ and ask for $e_1 : \gamma \rightarrow \beta$ and $e_2 : \gamma$, for some fresh unknowns $\beta, \gamma$.

- For a function $\text{fun} \ x \rightarrow e : \tau$, we introduce $\beta \rightarrow \gamma = \tau$ and ask for $e : \gamma$ in environment $\{x : \beta\} \cup \Gamma$, for some fresh unknowns $\beta, \gamma$.

- Whenever we establish a solution $\beta = \tau_\beta$ for an unknown $\beta$, it takes effect everywhere: every other equation mentioning $\beta$ now mentions $\tau_\beta$, which may in turn make further equations solvable.

Solving can fail in two ways, and both are reported as type errors. The equations may *clash*: `not 1` asks for $\texttt{bool} = \texttt{int}$, since `not : bool -> bool` and `1 : int`. Or an unknown may be required to contain itself. In `fun x -> x x`, let $x : \beta$. The application asks for $x : \gamma \rightarrow \delta$ and $x : \gamma$, that is, $\beta = \gamma \rightarrow \delta$ and $\beta = \gamma$, hence $\gamma = \gamma \rightarrow \delta$. No finite type is equal to an arrow type that has it as a part. Detecting this is called the *occurs check*, and OCaml's message says so: "the type variable `'a` occurs inside `'a -> 'b`".

#### Generalization: The `let` Case

One expression form is treated differently. Chapter 1 gave `let x = e1 in e2` the same typing rule as the function application `(fun x -> e2) e1`, and warned that its rules for definitions were simplified, with polymorphism left for later. Here is the difference. Compare a name introduced by `let` with a name introduced as a function parameter:

```ocaml env=infer
let pair =
  let id = fun x -> x in
  (id 1, id true)
let () = assert (pair = (1, true))
```

The variant `(fun id -> (id 1, id true)) (fun x -> x)` computes the same pair when run, and it is rejected. A function parameter $\texttt{id} : \beta$ is one unknown: `id 1` requires $\beta = \texttt{int} \rightarrow \gamma_1$, `id true` requires $\beta = \texttt{bool} \rightarrow \gamma_2$, and $\texttt{int} = \texttt{bool}$ is a clash. Inside the function body the checker cannot know which arguments the function will later receive, so it cannot assume the parameter is polymorphic.

With `let`, the definition is in plain sight, and the checker can finish with it before looking at its uses. For $\text{let} \ x = e_1 \ \text{in} \ e_2 : \tau$ we *first* solve the equations that we get by asking for $e_1 : \beta$, for some fresh unknown $\beta$. Say a solution $\beta = \tau_\beta$ has been found, $\alpha_1 \ldots \alpha_n \beta_1 \ldots \beta_m$ are the unknowns remaining in $\tau_\beta$, and $\alpha_1 \ldots \alpha_n$ are all of them that do not appear in $\Gamma$. Then we ask for $e_2 : \tau$ in environment $\{x : \forall \alpha_1 \ldots \alpha_n . \tau_\beta\} \cup \Gamma$. Turning leftover unknowns into parameters is called *generalization*.

In the example, solving for `fun x -> x` gives $\beta = \alpha \rightarrow \alpha$ with $\alpha$ left over, so $\texttt{id} : \forall \alpha . \alpha \rightarrow \alpha$. The two uses get separate copies, $\gamma_1 \rightarrow \gamma_1$ and $\gamma_2 \rightarrow \gamma_2$, and $\gamma_1 = \texttt{int}$ does not conflict with $\gamma_2 = \texttt{bool}$.

The condition "do not appear in $\Gamma$" protects unknowns that still belong to an enclosing function. In `fun x -> let y = x in y + 1`, the type of `y` is the unknown $\beta$ of `x`, which is listed in the environment. It must stay an unknown, because `y + 1` is about to determine it: $\beta = \texttt{int}$, for `x` as well.

A top-level definition `let x = e` behaves like a `let` whose body is the rest of the program. The unknowns left in its type become parameters, and the toplevel prints them as `'a`, `'b`, and so on.

#### Unknowns That Remain: Weak Type Variables

There is one situation where an unknown survives in the type of a top-level definition. It involves the references of Chapter 3: `ref v` makes a new cell containing `v`, `!r` reads the cell, and `r := w` replaces its content. Chapter 3 observed that a cell holds values of one type for as long as it exists. Type inference has to enforce that, and it does so by generalizing less.

<!-- book-skip: weak type variables are numbered differently across compiler versions and sessions -->
```ocaml skip
# let x = ref [];;
val x : '_weak1 list ref = {contents = []}
```

The variable `'_weak1` is an unknown, not a parameter (older versions of OCaml printed it as `'_a`). Read it as "this will become one specific type later". The first use decides which:

```ocaml env=infer
let cell = ref []
let () = cell := [1]
```

```ocaml env=infer
# cell;;
- : int list ref = {contents = [1]}
```

Why does OCaml refuse to generalize here? Suppose `x` had the scheme $\forall \alpha . \alpha \ \text{list ref}$. Each use would get its own copy of the type, while all uses share one cell:

<!-- book-skip: ill-typed on purpose; this is the program the value restriction rejects -->
```ocaml skip
let x = ref []             (* Suppose x : 'a. 'a list ref. *)
let () = x := [1]          (* At 'a = int: store an integer. *)
let s = List.hd !x ^ "!"   (* At 'a = string: read a string. *)
```

The last line would treat the integer `1` as a string. To exclude this, OCaml generalizes the unknowns of a `let` definition only when the defining expression is a *syntactic value*: a constant, a `fun`, or constructors applied to values. Evaluating a value computes nothing, so it cannot create a cell. This rule is the *value restriction*. `ref []` is an application, so its unknown stays an unknown.

The rule looks at the form of the expression, not at what it does, so it also affects harmless applications:

<!-- book-skip: weak type variables are numbered differently across compiler versions and sessions -->
```ocaml skip
# let f = List.append [];;
val f : '_weak2 list -> '_weak2 list = <fun>
```

When an unknown appears in an inferred type against our expectations, *$\eta$-expansion* helps: write `let f x = expr x` instead of `let f = expr`. The definition becomes a `fun`, which is a value:

```ocaml env=infer
# let f l = List.append [] l;;
val f : 'a list -> 'a list = <fun>
```

OCaml generalizes slightly more than the rule above says. When the unknown occurs in the type only where values are handed out, never where they are stored or accepted, generalizing is safe even for an application. The element type of an immutable list is such a position:

```ocaml env=infer
# let e = List.rev [];;
val e : 'a list = []
```

#### Polymorphism

Definitions whose inferred types contain parameters are called *polymorphic*, informally "working with different shapes of data". `List.hd` works on lists of any element type because it never inspects the elements.

This kind of polymorphism is called *parametric polymorphism*, since the types have parameters, and the same code runs at every instance. Object-oriented languages offer a different kind, *subtype polymorphism*, where the code that runs depends on the class of the object at run time. A third kind, *ad-hoc polymorphism* or overloading, lets one name stand for unrelated code at different types. OCaml has almost none of it, which is why, as Chapter 1 pointed out, integer addition is `+` and float addition is `+.`.

### 4.2 Parametric Types

Polymorphic functions are most useful together with polymorphic data types. Chapter 2 introduced type definitions with parameters, with two examples that we take up again: a list type of our own, and a type with two parameters whose values hold either an `'a` or a `'b`.

```ocaml env=infer
type 'a my_list = Empty | Cons of 'a * 'a my_list
type ('a, 'b) choice = Left of 'a | Right of 'b
```

There the parameter was a way to avoid writing the same definition once per element type. Now we can say what the type checker does with it. Functions on such lists can be polymorphic:

```ocaml env=infer
# let tail l =
    match l with
    | Empty -> invalid_arg "tail"
    | Cons (_, tl) -> tl;;
val tail : 'a my_list -> 'a my_list = <fun>
```

(`invalid_arg`, from Chapter 3, raises the exception `Invalid_argument` with the given message.) Nothing in the body of `tail` constrains the type of the elements, so the unknown standing for it is left over and becomes a parameter. The same `tail` works for lists of integers, of strings, or of lists.

A *parametric type* like `'a my_list` is not itself a data type. It is a *family* of data types: `bool my_list`, `int my_list` and so on are different types, and a single list cannot mix elements of different types. We say that the type `int my_list` *instantiates* the parametric type `'a my_list`. Mathematically we would write the two-parameter type as $\text{choice}(\alpha, \beta)$; Chapter 2 compared OCaml's way of writing it, parameters first, with F# and Haskell.

Functions on parametric types do not have to be polymorphic. The code may determine the parameters:

```ocaml env=infer
# let get_int c =
    match c with
    | Left i -> i
    | Right b -> if b then 1 else 0;;
val get_int : (int, bool) choice -> int = <fun>
```

The branch for `Right b` uses `b` as a condition, so `'b` is `bool`. It returns an integer, and both branches must have the same type, so `i` is an integer and `'a` is `int`.

### 4.3 Type Inference, Formally

This section restates the method of Section 4.1 as a definition that covers every expression form, including data constructors and pattern matching. The idea does not change; the notation is denser.

A statement that an expression has a type in an environment is called a *type judgement*. For environment $\Gamma = \{x : \forall \alpha_1 \ldots \alpha_n . \tau_x ; \ldots\}$, expression $e$ and type $\tau$ we write

$$\Gamma \vdash e : \tau$$

and read it "in environment $\Gamma$, expression $e$ has type $\tau$". In the derivations of Chapter 1, assumptions about variables were attached to the places where they were made; $\Gamma$ gathers them on the left of the *turnstile* $\vdash$.

In Section 4.1 we collected equations while walking through the expression, guided by informal rules. Now a function written $[\![ \cdot ]\!]$ translates the question "does $\Gamma \vdash e : \tau$ hold?" into a *constraint*, a formula that is solved afterwards. Constraints are built from three things:

- an equation between types, $\tau_1 \doteq \tau_2$ (the dot marks an equation to be solved, as opposed to a definition);
- a conjunction $C_1 \wedge C_2$: both must hold;
- an existential quantifier $\exists \alpha . C$: there is some type for the unknown $\alpha$ that makes $C$ hold. This is how fresh unknowns are introduced, with $C$ as their scope.

Some abbreviations. By $\overline{\alpha}$ or $\overline{\alpha_i}$ we denote a sequence of some length, $\alpha_1 \ldots \alpha_n$. By $\bigwedge_i \varphi_i$ we denote the conjunction $\varphi_1 \wedge \ldots \wedge \varphi_n$. $\text{FV}(\Gamma, \tau)$ is the set of type variables occurring free in $\Gamma$ or $\tau$, and $\overline{\alpha} \# \text{FV}(\Gamma, \tau)$ says that the variables $\overline{\alpha}$ are *fresh*: distinct from all of those. $\Gamma \{x : \tau\}$ is $\Gamma$ extended with an entry for $x$, replacing any earlier one. $C[\overline{\alpha} := \overline{\alpha'}]$ is $C$ with the variables $\overline{\alpha}$ renamed to $\overline{\alpha'}$.

The smallest example already shows the pattern. For the identity function and an unknown $\beta$:

$$[\![ \varnothing \vdash \texttt{fun x -> x} : \beta ]\!] = \exists \alpha_1 \alpha_2 . (\alpha_1 \doteq \alpha_2 \wedge \alpha_1 \rightarrow \alpha_2 \doteq \beta)$$

The body `x`, asked to have type $\alpha_2$ where $x : \alpha_1$, contributes $\alpha_1 \doteq \alpha_2$; the function itself contributes $\alpha_1 \rightarrow \alpha_2 \doteq \beta$. Solving gives $\beta = \alpha_1 \rightarrow \alpha_1$.

For local definitions we have to remember which constraints must hold each time the definition is used. Therefore the type schemes in the environment carry a constraint: $\Gamma = \{x : \forall \beta_1 \ldots \beta_m [\exists \alpha_1 \ldots \alpha_n . D] . \tau_x ; \ldots\}$, where $D$ is a conjunction of equations and $\alpha_1 \ldots \alpha_n$ are the variables introduced while deriving $D$. Such a scheme says: $x$ may be used at any instance of $\tau_x$ for which $D$ can be satisfied. The schemes of Section 4.1 are the special case with no constraint. A simpler shape is already sufficient, because $\tau_x$ can be moved into the equations: $\Gamma = \{x : \forall \beta [\exists \alpha_1 \ldots \alpha_n . D] . \beta ; \ldots\}$.

The rules follow, one per expression form.

**Variables.** Take a copy of the scheme with fresh variables, require the copied constraint, and equate the copied type with the requested one:

$$[\![ \Gamma \vdash x : \tau ]\!] = \exists \overline{\beta'} \overline{\alpha'} . (D[\overline{\beta} \overline{\alpha} := \overline{\beta'} \overline{\alpha'}] \wedge \tau_x[\overline{\beta} \overline{\alpha} := \overline{\beta'} \overline{\alpha'}] \doteq \tau)$$

where $\Gamma(x) = \forall \overline{\beta} [\exists \overline{\alpha} . D] . \tau_x$, $\overline{\beta'} \overline{\alpha'} \# \text{FV}(\Gamma, \tau)$. For a function parameter $x : \alpha_1$, which has no quantifier and no constraint, this is just $\alpha_1 \doteq \tau$.

**Functions.** The type is an arrow from the parameter's type to the body's type:

$$[\![ \Gamma \vdash \mathbf{fun} \ x \texttt{->} e : \tau ]\!] = \exists \alpha_1 \alpha_2 . ([\![ \Gamma \{x : \alpha_1\} \vdash e : \alpha_2 ]\!] \wedge \alpha_1 \rightarrow \alpha_2 \doteq \tau)$$

where $\alpha_1 \alpha_2 \# \text{FV}(\Gamma, \tau)$.

**Applications.** The function takes the argument's type to the requested type:

$$[\![ \Gamma \vdash e_1 \ e_2 : \tau ]\!] = \exists \alpha . ([\![ \Gamma \vdash e_1 : \alpha \rightarrow \tau ]\!] \wedge [\![ \Gamma \vdash e_2 : \alpha ]\!]), \alpha \# \text{FV}(\Gamma, \tau)$$

**Constructors.** Let $\Sigma$ be the collection of type definitions in scope. It gives each constructor a scheme $K : \forall \overline{\alpha} . \tau_1 \times \ldots \times \tau_n \rightarrow \varepsilon(\overline{\alpha})$, where $\varepsilon$ is the name of the data type; for instance the list constructor $(\texttt{::}) : \forall \alpha . \alpha \times \alpha \ \text{list} \rightarrow \alpha \ \text{list}$. A constructor application is typed like a use of a polymorphic function:

$$[\![ \Gamma \vdash K \ e_1 \ldots e_n : \tau ]\!] = \exists \overline{\alpha'} . (\bigwedge_i [\![ \Gamma \vdash e_i : \tau_i[\overline{\alpha} := \overline{\alpha'}] ]\!] \wedge \varepsilon(\overline{\alpha'}) \doteq \tau)$$

where $\overline{\alpha'} \# \text{FV}(\Gamma, \tau)$. Constants such as `1` are constructors without arguments: $[\![ \Gamma \vdash \texttt{1} : \tau ]\!] = (\texttt{int} \doteq \tau)$.

**Let-expressions.** The definition must be typeable at all, and the body is checked with $x$ bound to "any type $\beta$ that satisfies the definition's constraint":

$$[\![ \Gamma \vdash \mathbf{let} \ x = e_1 \ \mathbf{in} \ e_2 : \tau ]\!] = (\exists \beta . C) \wedge [\![ \Gamma \{x : \forall \beta [C] . \beta\} \vdash e_2 : \tau ]\!]$$

where $C = [\![ \Gamma \vdash e_1 : \beta ]\!]$. This is generalization without solving first: by the variable rule, each use of $x$ gets its own renamed copy of $C$, and so its own unknowns. For `let id = fun x -> x in id 1`, the constraint $C$ is the one displayed above for the identity function, and the use of `id`, applied to an integer and asked for a result of type $\tau$, contributes

$$\exists \beta' . (\underbrace{\exists \alpha_1 \alpha_2 . (\alpha_1 \doteq \alpha_2 \wedge \alpha_1 \rightarrow \alpha_2 \doteq \beta')}_{C[\beta := \beta']} \wedge \ \beta' \doteq \texttt{int} \rightarrow \tau),$$

which is solved by $\tau = \texttt{int}$. A second use, `id true`, would get a second copy and would not interfere.

**Recursive let-expressions.** The same, except that $x$ is also available inside its own definition, there with the single unknown type $\beta$:

$$[\![ \Gamma \vdash \mathbf{letrec} \ x = e_1 \ \mathbf{in} \ e_2 : \tau ]\!] = (\exists \beta . C) \wedge [\![ \Gamma \{x : \forall \beta [C] . \beta\} \vdash e_2 : \tau ]\!]$$

where $C = [\![ \Gamma \{x : \beta\} \vdash e_1 : \beta ]\!]$.

**Pattern matching.** The matched expression gets an unknown type $\alpha_v$, and each clause must take $\alpha_v$ to the requested type:

$$[\![ \Gamma \vdash \mathbf{match} \ e_v \ \mathbf{with} \ \overline{c} : \tau ]\!] = \exists \alpha_v . [\![ \Gamma \vdash e_v : \alpha_v ]\!] \bigwedge_i [\![ \Gamma, \Sigma \vdash p_i . e_i : \alpha_v \rightarrow \tau ]\!]$$

where $\overline{c} = p_1 . e_1 | \ldots | p_n . e_n$, $\alpha_v \# \text{FV}(\Gamma, \tau)$.

A pattern $p$ matched against a value of type $\tau_1$ contributes three things, which we write together as $[\![ \Sigma \vdash p \uparrow \tau_1 ]\!] = \exists \overline{\beta} [D] \Gamma'$: fresh unknowns $\overline{\beta}$ for the type parameters of its constructors, equations $D$ saying that $\tau_1$ is an instance of the constructors' result types, and an environment $\Gamma'$ with the types of the pattern's variables. For example,

$$[\![ \Sigma \vdash \texttt{x :: tl} \uparrow \tau_1 ]\!] = \exists \beta \, [\beta \ \text{list} \doteq \tau_1] \, \{x : \beta ; \ tl : \beta \ \text{list}\} .$$

A clause is then typed by checking its body in the extended environment, under the pattern's equations:

$$[\![ \Gamma, \Sigma \vdash p.e : \tau_1 \rightarrow \tau_2 ]\!] = \exists \overline{\beta} . (D \wedge [\![ \Gamma \Gamma' \vdash e : \tau_2 ]\!])$$

where $\exists \overline{\beta} [D] \Gamma'$ is $[\![ \Sigma \vdash p \uparrow \tau_1 ]\!]$, $\overline{\beta} \# \text{FV}(\Gamma, \tau_1, \tau_2)$.

The resulting constraint is solved by *unification*. Equations between two types built with the same type constructor are replaced by equations between their corresponding arguments, as we did with the two arrow types in Section 4.1. An equation between a variable and a type that does not contain it is a solution for that variable and is substituted everywhere. Two different type constructors are a clash, and a variable equated with a type that contains it fails the occurs check.

These rules describe the pure core of the language. They generalize every `let`; the value restriction of Section 4.1 is an additional condition that OCaml imposes because of mutable state.

#### The Rules as a Program

The rules above are precise enough to be run. The library `projects/inference` in the book's repository implements them for a small language, with tests (`dune runtest projects/inference`). The listings below are included from its source file `inference.ml`. We go through it in the order in which a typing question travels: types, unification, constraints, the translation $[\![ \cdot ]\!]$, and solving. Then we replay the derivations that we did by hand.

**Types and substitutions.** A type is either an unknown or a type constructor applied to types. Unknowns are numbered. The type constructors of the small language are `int` and `bool` without arguments, `list` with one, and the arrow and the pair with two:

<!-- $MDX file=../projects/inference/inference.ml,part=types -->
```ocaml
type typ =
  | TVar of int                  (* An unknown, alpha_n. *)
  | TCon of string * typ list    (* int, bool, list, ->, * *)

let int_t = TCon ("int", [])
let bool_t = TCon ("bool", [])
let ( @-> ) a b = TCon ("->", [a; b])  (* Right-associative. *)
let list_t a = TCon ("list", [a])
let pair_t a b = TCon ("*", [a; b])
```

A solved set of equations is a *substitution* $[\alpha_1 := \tau_1 ; \ldots]$, a list that gives types to some of the unknowns. `apply s t` carries the substitution out on the type `t`, and `occurs v t` tells whether the unknown `v` appears in `t`:

<!-- $MDX file=../projects/inference/inference.ml,part=substitution -->
```ocaml
type subst = (int * typ) list    (* [alpha_1 := tau_1; ...] *)

let rec apply s t =
  match t with
  | TVar v ->
      (match List.assoc_opt v s with Some u -> u | None -> t)
  | TCon (c, ts) -> TCon (c, List.map (apply s) ts)

let rec occurs v t =
  match t with
  | TVar w -> v = w
  | TCon (_, ts) -> List.exists (occurs v) ts

(* Extend an idempotent s with v := t, where t is already
   substituted and v not in it: the result stays idempotent. *)
let bind v t s =
  (v, t) :: List.map (fun (w, u) -> (w, apply [v, t] u)) s
```

(`List.exists p l` is true when `p` holds for some element of `l`.) `bind` is the last of the informal rules of Section 4.1: a new solution takes effect everywhere. It substitutes the new solution into the types of the older ones, so that the types on the right of `:=` never mention an unknown that stands on the left. A substitution with that property is called *idempotent*, because applying it twice gives the same result as applying it once.

**Unification.** `unify s t1 t2` extends the solution `s` so that it also solves $t_1 \doteq t_2$, or reports why that is impossible. Its result has the type `result` of Chapter 3: `Ok` with the extended solution, or `Error` with the reason.

<!-- $MDX file=../projects/inference/inference.ml,part=unify -->
```ocaml
type error =
  | Clash of typ * typ    (* Different type constructors. *)
  | Occurs of int * typ   (* The unknown occurs in the type. *)
  | Unbound of string     (* A name not in the environment. *)

let rec unify s t1 t2 =
  match apply s t1, apply s t2 with
  | TVar a, TVar b when a = b -> Ok s
  | t, TVar v | TVar v, t ->            (* A solution for v. *)
      if occurs v t then Error (Occurs (v, t))
      else Ok (bind v t s)
  | TCon (f, ts1), TCon (g, ts2) ->
      if f <> g || List.length ts1 <> List.length ts2
      then Error (Clash (TCon (f, ts1), TCon (g, ts2)))
      else unify_all s ts1 ts2        (* Argument-wise. *)

and unify_all s ts1 ts2 =
  match ts1, ts2 with
  | t1 :: r1, t2 :: r2 ->
      (match unify s t1 t2 with
       | Ok s -> unify_all s r1 r2
       | Error e -> Error e)
  | _ -> Ok s

(* A most general unifier of a list of equations. *)
let mgu eqs =
  List.fold_left
    (fun acc (t1, t2) ->
      match acc with Ok s -> unify s t1 t2 | e -> e)
    (Ok []) eqs
```

`unify` first applies the solution found so far, which removes the unknowns that are already solved. Three cases remain, and they are the three sentences of the paragraph on unification above. The same unknown on both sides needs nothing. An unknown against any other type is a solution for that unknown, unless it fails the occurs check. Two constructed types must have the same constructor, and then their arguments are unified one after another. `mgu` solves a list of equations by passing the growing solution from each equation to the next. `List.fold_left`, which does the passing, starts from its second argument and combines it with the elements of the list from left to right: `List.fold_left f init [x1; x2]` is `f (f init x1) x2`. Chapter 6 treats such *folds* in general.

In Section 4.1 the two equations for $\beta_1$ gave $\gamma_3 \rightarrow \gamma_2 = \gamma_4 \rightarrow \gamma_3$, and we concluded that the three unknowns are one. Predict the substitution, and what `bind` does to its first entry when the second one arrives:

```ocaml env=inference
open Inference

let () =
  let g2, g3, g4 = TVar 2, TVar 3, TVar 4 in
  (* The arguments: g3 = g4, solved by g4 := g3. *)
  assert (mgu [g3, g4] = Ok [4, g3]);
  (* Then the results: g2 = g3, solved by g3 := g2. *)
  assert (mgu [g3 @-> g2, g4 @-> g3] = Ok [(3, g2); (4, g2)]);
  (* The two ways to fail. *)
  assert (mgu [bool_t, int_t] = Error (Clash (bool_t, int_t)));
  let arrow = TVar 0 @-> TVar 1 in
  assert (mgu [TVar 0, arrow] = Error (Occurs (0, arrow)))
```

**Expressions.** The small language has variables, integer constants, functions, applications, constructors, a conditional, and the two forms of `let`:

<!-- $MDX file=../projects/inference/inference.ml,part=expr -->
```ocaml
type expr =
  | Var of string
  | Int of int
  | Fun of string * expr               (* fun x -> e *)
  | App of expr * expr                 (* e1 e2 *)
  | Ctor of string * expr list         (* K e1 ... en *)
  | If of expr * expr * expr
  | Let of string * expr * expr        (* let x = e1 in e2 *)
  | Letrec of string * expr * expr     (* let rec x = ... *)

(* Sigma: K : forall alphas. tau_1 * ... * tau_n -> result. *)
let sigma : (string * (int list * typ list * typ)) list = [
  "true", ([], [], bool_t);
  "false", ([], [], bool_t);
  "[]", ([-1], [], list_t (TVar (-1)));
  "::", ([-1], [TVar (-1); list_t (TVar (-1))],
         list_t (TVar (-1)));
  ",", ([-1; -2], [TVar (-1); TVar (-2)],
        pair_t (TVar (-1)) (TVar (-2)));
]

(* Primitives, with their parameters (negative numbers,
   never confused with fresh unknowns) and types. *)
let primitives : (string * (int list * typ)) list = [
  "+", ([], int_t @-> int_t @-> int_t);
  "=", ([], int_t @-> int_t @-> bool_t);
  "not", ([], bool_t @-> bool_t);
  "fst", ([-1; -2], pair_t (TVar (-1)) (TVar (-2)) @-> TVar (-1));
  "snd", ([-1; -2], pair_t (TVar (-1)) (TVar (-2)) @-> TVar (-2));
]
```

`sigma` is the $\Sigma$ of the constructor rule: for each constructor, its parameters $\overline{\alpha}$, its argument types and its result type. The parameters are negative numbers, so they never coincide with a fresh unknown. `primitives` plays the part of the initial environment $\Gamma$.

**Constraints and schemes.** The type of constraints has one constructor for each of the three forms, and `True` for a conjunction of nothing:

<!-- $MDX file=../projects/inference/inference.ml,part=constraints -->
```ocaml
type constr =
  | True                         (* The empty conjunction. *)
  | Eq of typ * typ              (* tau_1 =. tau_2 *)
  | And of constr * constr       (* C_1 /\ C_2 *)
  | Exists of int list * constr  (* exists alphas. C *)

let conj c1 c2 =
  match c1, c2 with True, c | c, True -> c | _ -> And (c1, c2)
let exists vs c = if vs = [] then c else Exists (vs, c)

(* forall betas [exists alphas. D]. tau_x, D only equations. *)
type scheme = {
  betas : int list;
  alphas : int list;
  d : constr;
  tau_x : typ;
}

(* A function parameter x : alpha has a plain type. *)
let mono a = { betas = []; alphas = []; d = True; tau_x = TVar a }

let rec subst_constr s c =
  match c with
  | True -> True
  | Eq (t1, t2) -> Eq (apply s t1, apply s t2)
  | And (c1, c2) -> And (subst_constr s c1, subst_constr s c2)
  | Exists (vs, c) -> Exists (vs, subst_constr s c)

(* exists alphas. D, D without quantifiers.  Moving every
   exists outwards is safe: all unknowns are distinct. *)
let rec prenex c =
  match c with
  | True | Eq _ -> [], c
  | And (c1, c2) ->
      let a1, d1 = prenex c1 in
      let a2, d2 = prenex c2 in
      a1 @ a2, conj d1 d2
  | Exists (vs, c) ->
      let a, d = prenex c in
      vs @ a, d
```

The record `scheme` is the constrained type scheme $\forall \overline{\beta} [\exists \overline{\alpha} . D] . \tau_x$ field by field. `prenex` moves the quantifiers of a constraint to the front, which gives the $\overline{\alpha}$ and the $D$ of a scheme.

**The translation.** `generate env e tau` is $[\![ \Gamma \vdash e : \tau ]\!]$. Read each clause next to its rule:

<!-- $MDX file=../projects/inference/inference.ml,part=generate -->
```ocaml
let initial_env =
  List.map
    (fun (x, (ps, t)) ->
      x, { betas = ps; alphas = []; d = True; tau_x = t })
    primitives

let lookup x env =
  match List.assoc_opt x env with
  | Some s -> s
  | None -> raise (Type_error (Unbound x))

let constructor k =
  match List.assoc_opt k sigma with
  | Some c -> c
  | None -> raise (Type_error (Unbound k))

(* Fresh copies vs' of vs, and the substitution vs := vs'. *)
let renaming vs =
  let vs' = List.map (fun _ -> fresh_var ()) vs in
  vs', List.map2 (fun v v' -> v, TVar v') vs vs'

(* [[ env |- e : tau ]]; with ~poly:false, let binds x to a
   plain unknown, as fun does. *)
let rec generate ?(poly = true) env e tau =
  let gen = generate ~poly in
  match e with
  | Var x ->                                  (* Variables. *)
      let sch = lookup x env in
      let vs', r = renaming (sch.betas @ sch.alphas) in
      exists vs'
        (conj (subst_constr r sch.d)
           (Eq (apply r sch.tau_x, tau)))
  | Fun (x, body) ->                          (* Functions. *)
      let a1 = fresh_var () in
      let a2 = fresh_var () in
      let c = gen ((x, mono a1) :: env) body (TVar a2) in
      exists [a1; a2] (conj c (Eq (TVar a1 @-> TVar a2, tau)))
  | App (e1, e2) ->                        (* Applications. *)
      let a = fresh_var () in
      let c1 = gen env e1 (TVar a @-> tau) in
      let c2 = gen env e2 (TVar a) in
      exists [a] (conj c1 c2)
  | Int _ -> Eq (int_t, tau)     (* Constants: K without args. *)
  | Ctor (k, args) ->                      (* Constructors. *)
      let ps, arg_ts, res = constructor k in
      let ps', r = renaming ps in
      let cs = List.map2 (fun e t -> gen env e (apply r t))
          args arg_ts in
      let eq = Eq (apply r res, tau) in
      exists ps' (List.fold_right conj cs eq)
  | If (e0, e1, e2) ->      (* Not in 4.3: both branches tau. *)
      let c0 = gen env e0 bool_t in
      let c1 = gen env e1 tau in
      let c2 = gen env e2 tau in
      conj c0 (conj c1 c2)
  | Let (x, e1, e2) ->                  (* Let-expressions. *)
      let b = fresh_var () in
      let c = gen env e1 (TVar b) in
      let_body ~poly env x b c e2 tau
  | Letrec (x, e1, e2) ->    (* Recursive let-expressions. *)
      let b = fresh_var () in
      let c = gen ((x, mono b) :: env) e1 (TVar b) in
      let_body ~poly env x b c e2 tau

(* (exists b. C) /\ [[ env{x : forall b [C]. b} |- e2 : tau ]] *)
and let_body ~poly env x b c e2 tau =
  if poly then
    let alphas, d = prenex c in
    let sch = { betas = [b]; alphas; d; tau_x = TVar b } in
    conj (exists [b] c) (generate ~poly ((x, sch) :: env) e2 tau)
  else
    exists [b]
      (conj c (generate ~poly ((x, mono b) :: env) e2 tau))
```

Three names in the listing come from parts of the file that are not shown. `fresh_var ()` returns a new number at each call, read from a counter cell like that of Chapter 3's `make_counter`, and `reset ()` sets the counter back to 0. `Type_error` is an exception declared with an argument, `exception Type_error of error`, as `Unknown` was in Chapter 3. `lookup` and `constructor` turn the `None` of `List.assoc_opt` into that exception, as the `lookup` of Chapter 3's evaluator does.

`renaming` makes the fresh copies $\overline{\beta'} \overline{\alpha'}$ of the variable rule and the $\overline{\alpha'}$ of the constructor rule. `List.map2 f l1 l2` is `List.map` over two lists of the same length: it applies `f` to the two elements at each position. `renaming` uses it to pair each variable with its copy, and the clause for constructors to generate the constraint of each argument from the argument and its type. `List.fold_right` is the mirror image of `List.fold_left`, combining from the right: `List.fold_right conj [c1; c2] eq` is `conj c1 (conj c2 eq)`. So `List.fold_right conj cs eq` is the conjunction $\bigwedge_i$ of these constraints with the final equation. `let_body` builds the scheme $\forall \beta [C] . \beta$ and the conjunction of the let rule, for `Let` and for `Letrec`; the two differ only in the environment in which $C$ was generated.

The program departs from the rules in two places. First, it has no pattern matching. Its conditional `If` stands in for the one `match` that the small language needs, the one on a Boolean: the `match` rule applied to the clauses `true -> e1` and `false -> e2` gives $\text{bool} \doteq \alpha_v$ for both patterns and asks both bodies for $\tau$. With $\text{bool}$ put in for $\alpha_v$, that is the constraint which the clause for `If` generates. Second, `generate` takes an optional argument. Written `?(poly = true)` in the definition, it may be left out of a call, and is then `true`; a call that passes it writes `~poly:false`. With `~poly:false` a `let` treats its variable as a function parameter. We will use that switch for one experiment.

**Solving.** Every unknown of a generated constraint is fresh, hence distinct from all others, so the quantifiers only mark scopes. The solver collects the equations and unifies them:

<!-- $MDX file=../projects/inference/inference.ml,part=solve -->
```ocaml
(* The equations of a constraint, left to right.  Every
   unknown is fresh, so exists only marks a scope. *)
let rec equations c acc =
  match c with
  | True -> acc
  | Eq (t1, t2) -> (t1, t2) :: acc
  | And (c1, c2) -> equations c1 (equations c2 acc)
  | Exists (_, c) -> equations c acc

let solve c = mgu (equations c [])
```

<!-- $MDX file=../projects/inference/inference.ml,part=infer -->
```ocaml
(* [[ initial_env |- e : beta ]] for a fresh beta. *)
let constraint_of ?(generalize = true) e =
  reset ();
  let beta = TVar (fresh_var ()) in
  beta, generate ~poly:generalize initial_env e beta

let infer ?(generalize = true) e =
  match constraint_of ~generalize e with
  | exception Type_error err -> Error (show_error err)
  | beta, c ->
      match solve c with
      | Ok s -> Ok (show_type (apply s beta))
      | Error err -> Error (show_error err)
```

`infer` asks for $e : \beta$ with a fresh $\beta$, solves, applies the solution to $\beta$, and prints the type with its unknowns named `'a`, `'b`, ... in order of appearance. The `exception` case of its `match`, a form from Chapter 3, turns a name that is not in the environment into an `Error` as well.

**The derivations, replayed.** The library has a parser for the small language, so that expressions can be written as text. Start with `twice`:

```ocaml env=inference
let twice = parse "fun f -> fun x -> f (f x)"

let () =
  assert (twice
          = Fun ("f", Fun ("x",
              App (Var "f", App (Var "f", Var "x")))));
  assert (infer twice = Ok "('a -> 'a) -> 'a -> 'a")
```

That is the type OCaml printed in Section 4.1. The program can also show its work. `show_constraint` prints the constraint, naming the unknowns `'a`, `'b`, ... in the order in which they were created:

```ocaml env=inference
let () =
  assert (show_constraint twice
          = Ok "exists 'b 'c. ((exists 'd 'e. ((exists 'f. \
                ('b = 'f -> 'e /\\ (exists 'g. \
                ('b = 'g -> 'f /\\ 'd = 'g)))) /\\ \
                'd -> 'e = 'c)) /\\ 'b -> 'c = 'a)")
```

Match the names with those of the hand derivation: `'a` is $\beta_0$, `'b` is $\beta_1$, `'c` is $\gamma_1$, `'d` is $\beta_2$, `'e` is $\gamma_2$, `'f` is $\gamma_3$ and `'g` is $\gamma_4$. The constraint contains five equations, and they are the five we collected:

| In the constraint | In Section 4.1 |
|-------------------|----------------|
| `'b -> 'c = 'a` | $\beta_0 = \beta_1 \rightarrow \gamma_1$ |
| `'d -> 'e = 'c` | $\gamma_1 = \beta_2 \rightarrow \gamma_2$ |
| `'b = 'f -> 'e` | $\beta_1 = \gamma_3 \rightarrow \gamma_2$ |
| `'b = 'g -> 'f` | $\beta_1 = \gamma_4 \rightarrow \gamma_3$ |
| `'d = 'g` | $\beta_2 = \gamma_4$ |

The solution agrees as well. By hand we found that $\gamma_2$, $\gamma_3$, $\gamma_4$ and $\beta_2$ are one unknown $\alpha$, that $\beta_1$ and $\gamma_1$ are $\alpha \rightarrow \alpha$, and that $\beta_0$ is $(\alpha \rightarrow \alpha) \rightarrow \alpha \rightarrow \alpha$. The program keeps `'d`, our $\beta_2$, as the name of that one unknown:

```ocaml env=inference
let () =
  assert (show_solution twice
          = Ok "'a := ('d -> 'd) -> 'd -> 'd; 'b := 'd -> 'd; \
                'c := 'd -> 'd; 'e := 'd; 'f := 'd; 'g := 'd")
```

The identity function was the first example of this section, with the constraint $\exists \alpha_1 \alpha_2 . (\alpha_1 \doteq \alpha_2 \wedge \alpha_1 \rightarrow \alpha_2 \doteq \beta)$. The use of `id` in `let id = fun x -> x in id 1` was the second: a renamed copy of that constraint, and an equation saying that the copy's type takes an integer to the requested type.

```ocaml env=inference
let () =
  let id = parse "fun x -> x" in
  assert (show_constraint id
          = Ok "exists 'b 'c. ('b = 'c /\\ 'b -> 'c = 'a)");
  let use = parse "let id = fun x -> x in id 1" in
  assert (show_constraint use
          = Ok "(exists 'b. exists 'c 'd. \
                ('c = 'd /\\ 'c -> 'd = 'b)) /\\ \
                (exists 'e. ((exists 'f 'g 'h. \
                ('g = 'h /\\ 'g -> 'h = 'f /\\ \
                'f = 'e -> 'a)) /\\ int = 'e))");
  assert (infer use = Ok "int")
```

The first conjunct is $\exists \beta . C$: the definition must be typeable. The second is the body `id 1`. In it `'f`, `'g`, `'h` are the copies $\beta'$, $\alpha_1'$, $\alpha_2'$, and `'g = 'h /\ 'g -> 'h = 'f` is the copy of $C$. The program writes the argument's type as an unknown `'e`, which `int = 'e` determines, where our display had put $\texttt{int}$ in directly.

Now the example that separates `let` from `fun`. Predict the three results; the second call switches generalization off.

```ocaml env=inference
let () =
  let clash = Error "type bool does not unify with int" in
  let pair = parse "let id = fun x -> x in (id 1, id true)" in
  assert (infer pair = Ok "int * bool");
  assert (infer ~generalize:false pair = clash);
  let applied =
    parse "(fun id -> (id 1, id true)) (fun x -> x)" in
  assert (infer applied = clash)
```

With generalization, each use of `id` gets its own copy of the constraint. Without it, and for the function parameter, both uses share one unknown, and that unknown would have to accept an `int` and a `bool`. The other failures of Section 4.1 come out as described there, the second one in the words of OCaml's own message:

```ocaml env=inference
let () =
  assert (infer (parse "not 1")
          = Error "type int does not unify with bool");
  let self = parse "fun x -> x x" in
  assert (show_constraint self
          = Ok "exists 'b 'c. ((exists 'd. \
                ('b = 'd -> 'c /\\ 'b = 'd)) /\\ \
                'b -> 'c = 'a)");
  assert (infer self
          = Error "the type variable 'a occurs inside 'a -> 'b")
```

In the constraint for `fun x -> x x`, the parameter has type `'b`, and the application asks for `'b = 'd -> 'c` and for `'b = 'd`: the $\beta = \gamma \rightarrow \delta$ and $\beta = \gamma$ of Section 4.1.

Two more checks, on the condition "do not appear in $\Gamma$" and on the rule for recursive definitions:

```ocaml env=inference
let () =
  (* The unknown of x belongs to the environment of y. *)
  assert (infer (parse "fun x -> let y = x in y + 1")
          = Ok "int -> int");
  assert (infer (parse "fun x -> let y = x in (y 1, y true)")
          = Error "type bool does not unify with int");
  (* Inside its own definition, f has one unknown type. *)
  assert (infer (parse "let rec f = fun x -> (f 1, f true) in f")
          = Error "type bool does not unify with int")
```

The constraint rule for `let` needs no side condition for the first of these. The constraint $C$ of `let y = x` is an equation between the type of `y` and the unknown of `x`. That unknown is free in $C$, so it is not among the variables that a copy renames, and every use of `y` shares it. The last assertion is the limitation that Section 4.4 starts from.

**The method of Section 4.1.** The library contains a second checker, `infer_direct`, which does what Section 4.1 described: it solves the definition of a `let` before looking at the body, and then turns the leftover unknowns that do not appear in the environment into parameters.

<!-- $MDX file=../projects/inference/inference.ml,part=generalize -->
```ocaml
type poly = Forall of int list * typ   (* forall alphas. tau *)

(* Each use gets fresh unknowns in place of the parameters. *)
let instantiate (Forall (ps, t)) =
  let _, r = renaming ps in
  apply r t

(* Leftover unknowns not in the environment become
   parameters. *)
let generalize env_vars t =
  let ps = List.filter (fun v -> not (List.mem v env_vars))
      (free_vars t) in
  Forall (ps, t)
```

`List.filter p l` keeps the elements of `l` for which `p` holds, and `List.mem v l` tells whether `v` is an element of `l`. The two methods give the same types and reject the same expressions, on these examples and on those of the library's tests:

```ocaml env=inference
let () =
  List.iter (fun source ->
    let e = parse source in
    assert (infer_direct e = infer e))
    ["fun f -> fun x -> f (f x)";
     "let id = fun x -> x in (id 1, id true)";
     "fun x -> let y = x in y + 1";
     "fun f -> fun g -> fun x -> f (g x)";
     "fun x -> fun tl -> x :: tl"];
  assert (Result.is_error (infer_direct (parse "fun x -> x x")))
```

Exercise 3 asks you to write a unifier of your own, for terms over any signature.

### 4.4 Polymorphic Recursion

The rule for recursive definitions has a limitation: inside $e_1$, the function $x$ has the single unknown type $\beta$. While the body of `let rec f = ...` is being checked, the final type of `f` is not known yet, so `f` cannot be used at two different types within its own definition.

OCaml lifts the limitation when we provide the type scheme of `f` up front:

```text
let rec f : 'a. 'a -> 'a list = ...
```

where `'a. 'a -> 'a list` stands for $\forall \alpha . \alpha \rightarrow \alpha \ \text{list}$. Nothing needs to be guessed any more: the body is checked against the given scheme, and recursive calls may instantiate it freely.

Using a recursively defined function at different types within its definition is called *polymorphic recursion*. It is needed for *irregular* (also *nested* or *non-uniform*) recursive data types, in which the recursive occurrence of the type has different arguments than the type being defined.

#### Example: A List Alternating Between Two Types of Elements

In this type the recursive occurrence swaps the two parameters, so the elements alternate between type `'x` and type `'o`:

```ocaml env=infer
type ('x, 'o) alternating =
  | Stop
  | One of 'x * ('o, 'x) alternating
```

Let us convert such a list to an ordinary list, given a function for each kind of element. What does OCaml infer without an annotation? The recursive call must swap the two functions, since the rest of the list starts with an `'o`:

```ocaml env=infer
# let rec to_list_mono x2a o2a = function
    | Stop -> []
    | One (x, rest) -> x2a x :: to_list_mono o2a x2a rest;;
val to_list_mono :
  ('a -> 'b) -> ('a -> 'b) -> ('a, 'a) alternating -> 'b list = <fun>
```

The definition is accepted, with a type that is of little use. Inside its body `to_list_mono` has one type, and the recursive call uses it with the two function arguments exchanged. The equations then force the two element types to be equal: the result only works on `('a, 'a) alternating`. With the scheme stated up front, the recursive call is an ordinary use of a polymorphic function, at the instance with `'x` and `'o` exchanged:

```ocaml env=infer
let rec to_list :
    'x 'o 'a. ('x -> 'a) -> ('o -> 'a) ->
              ('x, 'o) alternating -> 'a list =
  fun x2a o2a ->
    function
    | Stop -> []
    | One (x, rest) -> x2a x :: to_list o2a x2a rest

let to_choice_list alt =
  to_list (fun x -> Left x) (fun o -> Right o) alt
```

```ocaml env=infer
let () =
  let alt = One (1, One ("o", One (2, One ("oo", Stop)))) in
  assert (to_choice_list alt
          = [Left 1; Right "o"; Left 2; Right "oo"])
```

#### Example: Data-Structural Bootstrapping

Our second example is a sequence with random access in logarithmic time, where ordinary lists need linear time. It comes from the chapter on *data-structural bootstrapping* in Chris Okasaki's "Purely Functional Data Structures".

```ocaml env=infer
type 'a seq =
  | Nil
  | Zero of ('a * 'a) seq
  | One of 'a * ('a * 'a) seq
```

(From here on, `One` refers to this type and no longer to `alternating`.) The type is non-uniform: the recursive occurrences are `('a * 'a) seq`, not `'a seq`. One level down the elements are pairs, two levels down pairs of pairs, and so on. A sequence stores its elements in chunks of sizes 1, 2, 4, 8, ..., each chunk present (`One`) or absent (`Zero`):

```ocaml env=infer
let example =
  One (0, One ((1,2), Zero (
    One ((((3,4),(5,6)), ((7,8),(9,10))), Nil))))
```

This sequence holds eleven elements: chunks of sizes 1, 2 and 8, and no chunk of size 4. Read the constructors as binary digits, least significant first: `One`, `One`, `Zero`, `One` is $1 + 2 + 0 + 8 = 11$.

![The eleven-element sequence, one row per constructor. Read downwards, the constructors are the binary digits of the length, least significant first, and each chunk is a nest of pairs.](ch4-seq-binary.svg){.technical-figure}

Adding an element at the front works like adding one to a binary number. A `Zero` digit becomes `One`. A `One` digit becomes `Zero` with a carry: the new element and the old one form a pair, which is added to the sequence of pairs.

```ocaml env=infer
let rec cons : 'a. 'a -> 'a seq -> 'a seq =
  fun x -> function
  | Nil -> One (x, Nil)                       (* 1+0=1 *)
  | Zero ps -> One (x, ps)                    (* 1+...0=...1 *)
  | One (y, ps) -> Zero (cons (x,y) ps)       (* 1+...1=[...+1]0 *)

let rec lookup : 'a. int -> 'a seq -> 'a =
  fun i s -> match i, s with
  | _, Nil -> raise Not_found     (* Rather than returning None, *)
  | 0, One (x, _) -> x            (* we raise an exception. *)
  | i, One (_, ps) -> lookup (i-1) (Zero ps)
  | i, Zero ps ->                 (* Random-access lookup works *)
      let x, y = lookup (i / 2) ps in (* in logarithmic time, *)
      if i mod 2 = 0 then x else y    (* much faster than lists. *)
```

`Not_found` is the predefined exception that, as Chapter 3 noted, `List.assoc` raises when what was asked for is not there. Both functions need the annotation. In `cons`, the recursive call adds a pair to a sequence of pairs, so it uses `cons` at the instance `('a * 'a)`. In `lookup`, the element at index `i` of `Zero ps` is one half of the pair at index `i / 2` of `ps`, and the recursive call returns that pair. Each level halves the index, so a lookup visits at most two constructors per level.

```ocaml env=infer
# cons 0 (cons 1 (cons 2 Nil));;
- : int seq = One (0, One ((1, 2), Nil))
```

Building the eleven-element sequence by eleven `cons` operations gives exactly `example`, and every index finds its element. (The loop `for i = a to b do ... done` runs its body once for each `i` from `a` to `b`.)

```ocaml env=infer
let () =
  let rec build i s =
    if i < 0 then s else build (i - 1) (cons i s) in
  assert (build 10 Nil = example);
  for i = 0 to 10 do assert (lookup i example = i) done
```

### 4.5 Generalized Algebraic Data Types

In every data type so far, the parameter was chosen by whoever used a constructor. `Cons (1, Empty)` is an `int my_list` because we put an integer into it, and `Empty` alone fits `'a my_list` for every `'a`. In this section each constructor fixes the parameter of the type it builds. That one change lets a type tell well-formed data from ill-formed data. It also asks more of the type checker, which must learn a type equation in the middle of a pattern match. The section builds on polymorphic recursion and on the rules of Section 4.3.

#### Expressions That Should Not Exist

The little language of Chapter 3 had only numbers. Let us add a comparison and a conditional, so that some expressions produce numbers and others produce Booleans:

```ocaml env=gadt
type untyped =
  | UNumber of float
  | UAdd of untyped * untyped
  | ULess of untyped * untyped
  | UIf of untyped * untyped * untyped
```

`ULess (a, b)` stands for `a < b`, and `UIf (c, yes, no)` for `if c then yes else no`. (The prefix `U` keeps these names apart from the ones we define next.) An evaluator must return a number for some of these expressions and a Boolean for others. A function has one result type, so we need a type that holds either, and every use of a subexpression's value has to check which of the two it got:

```ocaml env=gadt
type value = Float of float | Bool of bool
exception Ill_typed

let rec eval_untyped = function
  | UNumber n -> Float n
  | UAdd (a, b) ->
      (match eval_untyped a, eval_untyped b with
       | Float x, Float y -> Float (x +. y)
       | _ -> raise Ill_typed)
  | ULess (a, b) ->
      (match eval_untyped a, eval_untyped b with
       | Float x, Float y -> Bool (x < y)
       | _ -> raise Ill_typed)
  | UIf (c, yes, no) ->
      (match eval_untyped c with
       | Bool b -> eval_untyped (if b then yes else no)
       | Float _ -> raise Ill_typed)
```

(`Ill_typed` is an exception of our own, declared as in Chapter 3, without an argument.) Before running anything, predict: is the expression `UAdd (ULess (UNumber 1., UNumber 2.), UNumber 3.)`, which adds a Boolean to a number, accepted by the type checker?

It is. Every constructor takes arguments of type `untyped` and returns an `untyped`, and the types say no more than that. The mistake shows when the expression is evaluated:

```ocaml env=gadt
let () =
  let test = ULess (UNumber 1., UNumber 2.) in
  let good = UIf (test, UNumber 3., UNumber 4.) in
  assert (eval_untyped good = Float 3.);
  let wrong = UAdd (test, UNumber 3.) in
  assert (try ignore (eval_untyped wrong); false
          with Ill_typed -> true)
```

The type `untyped` costs us three things. It has values, like `wrong`, that are not expressions of the language we had in mind. The evaluator's result is tagged: even where we know that an expression is numeric, we must match on `Float x` to get at the number. And the evaluator inspects tags at every node and carries failure branches that a well-formed expression never takes.

We would like the type of an expression to say which kind of value the expression produces: `float exp` for the numeric ones, `bool exp` for the Boolean ones. Then the constructor for addition could demand two arguments of type `float exp`. A parametric type as in Section 4.2 does not get us there. If we give `untyped` a parameter `'a`, then, like `Empty`, every constructor builds a value of type `'a exp` for whichever `'a` its context asks for, and `UNumber 1.` is a `bool exp` as readily as a `float exp`. The constructor itself has to choose.

#### Constructors That Choose the Parameter

A *generalized algebraic data type* (GADT) is declared by giving each constructor its full type, written like the type of a function:

```ocaml env=gadt
type _ exp =
  | Number : float -> float exp
  | Add : float exp * float exp -> float exp
  | Less : float exp * float exp -> bool exp
  | If : bool exp * 'a exp * 'a exp -> 'a exp
```

Before the arrow stand the constructor's arguments, as they would after `of`. After the arrow stands the type that the constructor builds. `Number` builds a `float exp` and nothing else. `Less` takes two numeric expressions and builds a `bool exp`. `If` is polymorphic: its two branches and its result have the same parameter, whichever it is. The parameter in the first line is written `_` because it needs no name there; each constructor names its own type variables.

A parameter that the constructors choose is called a *type index*. The element type of a list says what is stored in the list. An index classifies the values of the type instead, here by what an expression evaluates to.

The new form of declaration is the general one, and the ordinary data types are the special case in which every constructor returns the type applied to its declared parameters. The list type of Section 4.2 can be written in either form:

```ocaml env=gadt
type 'a my_list =
  | Empty : 'a my_list
  | Cons : 'a * 'a my_list -> 'a my_list
```

```ocaml env=gadt
# Cons (1, Empty);;
- : int my_list = Cons (1, Empty)
```

Now build some expressions, and predict their types before reading them:

```ocaml env=gadt
# let test = Less (Number 1., Number 2.);;
val test : bool exp = Less (Number 1., Number 2.)
```

```ocaml env=gadt
let choice : float exp =
  If (test, Add (Number 3., Number 4.), Number 5.)
let either : bool exp =
  If (test, test, Less (Number 2., Number 1.))
```

The annotations are checked by the compiler: an `If` with two numeric branches is a `float exp`, and an `If` with two Boolean branches is a `bool exp`. The expression that should not exist can no longer be written:

<!-- book-skip: ill-typed on purpose; Add does not accept a bool exp -->
```ocaml skip
let wrong = Add (test, Number 3.)
```

OCaml rejects it, reporting that `test` has type `bool exp` where a `float exp` was expected. No new typing rule is involved. Applying a constructor is typed like applying a function, and the equation $\text{bool exp} = \text{float exp}$ is a clash. `If (test, Number 1., test)` is rejected in the same way, because the two branches must have one index.

#### Type Refinement in a Pattern Match

What type should the evaluator of typed expressions have? A `float exp` should evaluate to a `float` and a `bool exp` to a `bool`. So for every `'a`, an `'a exp` evaluates to an `'a`, and the type `value` is not needed. Let us write the function without annotations and see what the method of Section 4.1 makes of it:

<!-- book-skip: ill-typed on purpose; without an annotation the clauses force one index -->
```ocaml skip
let rec eval_plain = function
  | Number n -> n
  | Add (e1, e2) -> eval_plain e1 +. eval_plain e2
  | Less (e1, e2) -> eval_plain e1 < eval_plain e2
  | If (condition, yes, no) ->
      if eval_plain condition then eval_plain yes
      else eval_plain no
```

OCaml rejects the third clause: the pattern `Less (e1, e2)` "matches values of type `bool exp` but a pattern was expected which matches values of type `float exp`". Follow the equations. The function gets a type $\beta \rightarrow \gamma$ with two unknowns. The clause `Number n -> n` asks for $\beta = \text{float exp}$, since that is the type `Number` builds, and for $\gamma = \text{float}$, the type of `n`. The clause for `Less` asks for $\beta = \text{bool exp}$. One unknown cannot be both.

Two separate things are missing, and the second one is new.

The first is polymorphic recursion. Evaluating `choice`, a `float exp`, calls the evaluator on `test`, a `bool exp`: the function is used at two instances inside its own definition. Section 4.4 has the remedy, which is to state the scheme up front:

<!-- book-skip: ill-typed on purpose; 'a. permits polymorphic recursion but no refinement -->
```ocaml skip
let rec eval_scheme : 'a. 'a exp -> 'a = function
  | Number n -> n
  | Add (e1, e2) -> eval_scheme e1 +. eval_scheme e2
  | Less (e1, e2) -> eval_scheme e1 < eval_scheme e2
  | If (condition, yes, no) ->
      if eval_scheme condition then eval_scheme yes
      else eval_scheme no
```

This is rejected with the same message. The annotation `'a.` allows the *recursive calls* to use the scheme at any instance. The body is still checked by solving equations, and in them `'a` is a variable that no equation may pin down. The first clause pins it down as `float`.

The second missing thing is that the equation $\alpha = \text{float}$ should not be solved for the whole function at all. It is true *in the first clause*: there the matched value was built by `Number`, and `Number` builds only values of type `float exp`. In the clause for `Less` it is false, and $\alpha = \text{bool}$ is true instead. A type equation that holds inside one clause, because of the constructor matched there, is called a *type refinement*. To permit it we introduce the type variable in a different way:

```ocaml env=gadt
let rec eval : type a. a exp -> a = function
  | Number n -> n                         (* here a = float *)
  | Add (e1, e2) -> eval e1 +. eval e2    (* here a = float *)
  | Less (e1, e2) -> eval e1 < eval e2    (* here a = bool *)
  | If (condition, yes, no) ->
      if eval condition then eval yes else eval no
```

The annotation `type a. a exp -> a` reads like `'a. 'a exp -> 'a`: for every type `a`, an `a exp` evaluates to an `a`. For the recursive calls it does what `'a.` does. In addition it makes `a` a *locally abstract type* inside the definition: a type name, written without the quote, that stands for one arbitrary type and is not an unknown. The checker never solves for `a`. What it may do is *assume* an equation about `a` while it checks one clause:

| Clause | Equation assumed | Type of the body | Required type `a` |
|--------|------------------|------------------|-------------------|
| `Number n -> n` | `a = float` | `float` | `float` |
| `Add (e1, e2) -> ...` | `a = float` | `float` | `float` |
| `Less (e1, e2) -> ...` | `a = bool` | `bool` | `bool` |
| `If (condition, yes, no) -> ...` | none | `a` | `a` |

In the first clause the body `n` has type `float`, the result must have type `a`, and under the assumption `a = float` the two agree. The `If` clause learns nothing about `a`, since `If` builds expressions of every index. Its recursive calls use the scheme at `bool` for the condition and at `a` for the branches.

Now predict the types and values of `eval test` and `eval choice`.

```ocaml env=gadt
# eval test;;
- : bool = true
# eval choice;;
- : float = 7.
```

The results are a plain `bool` and a plain `float`, so `eval choice +. 1.` needs no match. There is no `Ill_typed` in `eval` and no tag is inspected: an expression that would have failed cannot be passed in. One call of `eval` on `choice` visits nodes of both index types. The recursive call on the condition returns a `bool`; the calls on `Add` and on its two numbers return `float`s; `Number 5.` is never evaluated.

![The expression choice as a tree. Each node shows its type, the instance of a at which eval is called on it, and what that call returns. The index changes from float to bool and back along one path.](ch4-gadt-eval-tree.svg){.technical-figure}

```ocaml env=gadt
let () =
  assert (eval choice +. 1. = 8.);
  assert (eval (Add (Number 3., Number 4.)) = 7.);
  assert (eval either = true)
```

#### Cases a Type Index Rules Out

The index also tells the checker which constructors can *not* occur. Which constructors can build a `float exp`? `Number` and `Add` can, and so can `If` with numeric branches; `Less` cannot. A function whose argument is a `float exp` therefore needs three clauses, and a function on `bool exp` needs two:

```ocaml env=gadt
let rec eval_float : float exp -> float = function
  | Number n -> n
  | Add (e1, e2) -> eval_float e1 +. eval_float e2
  | If (condition, yes, no) ->
      if eval_bool condition then eval_float yes
      else eval_float no

and eval_bool : bool exp -> bool = function
  | Less (e1, e2) -> eval_float e1 < eval_float e2
  | If (condition, yes, no) ->
      if eval_bool condition then eval_bool yes
      else eval_bool no
```

(`let rec ... and ...` defines the two functions together, so that each can call the other.) Neither match draws a warning about a missing case. `eval_float` has no clause for `Less`, `eval_bool` has none for `Number` and `Add`, and the exhaustiveness check agrees that nothing is missing. It reasons with the same equations as the type checker: a `Less` node arriving in `eval_float` would need $\text{bool} = \text{float}$.

These are ordinary recursive functions. Neither needs `type a.`, because each is used at one type only and each clause's equation holds outright. Together they compute what `eval` computes:

```ocaml env=gadt
let () =
  assert (eval_float choice = eval choice);
  assert (eval_bool test = eval test);
  assert (eval_bool either = eval either)
```

The omitted clauses cannot even be written. Adding `| Less _ -> 0.` to `eval_float` is a type error, the one we met above: the pattern matches values of type `bool exp`.

To *state* that the remaining cases are impossible, OCaml has the refutation clause that Chapter 1 used for the empty type `void`. The clause `_ -> .` claims that no value reaches it, and the checker verifies the claim:

```ocaml env=gadt
let is_literal : float exp -> bool = function
  | Number _ -> true
  | Add _ | If _ -> false
  | _ -> .               (* Checked: no other float exp exists. *)

let () = assert (is_literal (Number 1.) && not (is_literal choice))
```

Here the refutation clause could be left out. It is required when an index leaves no constructor at all, since a `match` needs at least one clause; that was the situation of `void`, and Exercise 8 constructs it with an index.

#### Existential Types

So far every type variable of a constructor also appeared in the constructor's result type. Consider a constructor where one does not:

```ocaml env=gadt
type printable =
  | Printable : 'a * ('a -> string) -> printable
```

`Printable` takes a value of any type `'a` together with a function that turns an `'a` into a string. Its result type `printable` has no parameter, so the type of a packed value does not say which `'a` was used. Values of different types, once packed, have the same type and fit into one list:

```ocaml env=gadt
let examples = [
  Printable (42, string_of_int);
  Printable ("hello", fun s -> s);
  Printable ([1; 2; 3], fun l ->
    String.concat "; " (List.map string_of_int l));
]
```

(`String.concat sep l` joins the strings of `l`, with `sep` between them.) What can be done with a packed value? Predict which of these two functions is accepted:

```ocaml env=gadt
let to_string (Printable (value, print)) = print value
```

<!-- book-skip: ill-typed on purpose; the existential type would escape its scope -->
```ocaml skip
let unpack (Printable (value, _)) = value
```

The first one is. Inside the pattern, `value` and `print` refer to the same type, whichever it is, so the application is well typed, and its result is a `string` whatever that type was:

```ocaml env=gadt
let () =
  assert (List.map to_string examples
          = ["42"; "hello"; "1; 2; 3"])
```

The second one is rejected. Its result would have the type of `value`, and that type has no name outside the pattern. OCaml's message says that the type "would escape its scope", and calls it "an existential type bound by the constructor `Printable`".

The word comes from logic. The constructor has the type $\forall \alpha . \ \alpha \times (\alpha \rightarrow \text{string}) \rightarrow \text{printable}$: it accepts every $\alpha$. So a value of type `printable` holds a pair of type $\alpha \times (\alpha \rightarrow \text{string})$ for *some* $\alpha$, and that is all a consumer knows: $\exists \alpha . \ \alpha \times (\alpha \rightarrow \text{string})$. Whoever builds the value chooses $\alpha$. Whoever matches on it must write code that works for every $\alpha$. A type variable of a constructor that does not occur in the constructor's result type is called *existential*.

#### GADT Patterns in the Constraint Rules

Section 4.3 translated a typing question into a constraint built from equations, conjunctions and existential quantifiers. We now continue that section and ask what must change for `eval` to be accepted. One rule changes, the rule for a clause of a pattern match, and the language of constraints gains two forms.

**Constructor schemes.** In Section 4.3, $\Sigma$ gave each constructor a scheme $K : \forall \overline{\alpha} . \tau_1 \times \ldots \times \tau_n \rightarrow \varepsilon(\overline{\alpha})$, whose result type is $\varepsilon$ applied to the bare parameters. A GADT constructor may have any types $\overline{\sigma}$ there: $K : \forall \overline{\alpha} . \tau_1 \times \ldots \times \tau_n \rightarrow \varepsilon(\overline{\sigma})$. For `exp`:

$$
\begin{aligned}
\texttt{Number} &: \text{float} \rightarrow \text{float exp} \\
\texttt{Less} &: \text{float exp} \times \text{float exp} \rightarrow \text{bool exp} \\
\texttt{If} &: \forall \alpha . \ \text{bool exp} \times \alpha \ \text{exp} \times \alpha \ \text{exp} \rightarrow \alpha \ \text{exp}
\end{aligned}
$$

The rule for constructor *applications* is the old one, with $\varepsilon(\overline{\sigma}[\overline{\alpha} := \overline{\alpha'}]) \doteq \tau$ as its last equation. That is why `Add (test, Number 3.)` was rejected by plain unification. The judgement for a pattern does not change either: $[\![ \Sigma \vdash p \uparrow \tau_1 ]\!] = \exists \overline{\beta} [D] \Gamma'$, where $D$ says that $\tau_1$ is an instance of the constructor's result type. Two examples:

$$
\begin{aligned}
[\![ \Sigma \vdash \texttt{Number n} \uparrow \tau_1 ]\!] &= [\text{float exp} \doteq \tau_1] \, \{n : \text{float}\} \\
[\![ \Sigma \vdash \texttt{If (c, yes, no)} \uparrow \tau_1 ]\!] &= \exists \beta \, [\beta \ \text{exp} \doteq \tau_1] \, \{c : \text{bool exp} ; \ yes : \beta \ \text{exp} ; \ no : \beta \ \text{exp}\}
\end{aligned}
$$

**Parameters in constraints.** The annotation `type a. a exp -> a` supplies the scheme of `eval`, so nothing about it is inferred. The body $e$ of the definition is checked against the scheme, for an arbitrary type $a$:

$$\forall a . \ [\![ \Gamma \{\texttt{eval} : \forall a . \ a \ \text{exp} \rightarrow a\} \vdash e : a \ \text{exp} \rightarrow a ]\!]$$

The universal quantifier is the first new form of constraint: $\forall a . C$ holds when $C$ holds for every type $a$. It makes the difference between a parameter and an unknown precise. The constraint $\exists \alpha . (\alpha \doteq \text{float})$ holds, by choosing $\text{float}$ for $\alpha$. The constraint $\forall a . (a \doteq \text{float})$ does not hold: it fails for $a = \text{bool}$.

The body $e$ is a `function` with four clauses. The rules for functions and for `match` pass the requested type on, so each clause $p.e_i$ is asked for $a \ \text{exp} \rightarrow a$.

**The old clause rule.** Section 4.3 typed a clause by $\exists \overline{\beta} . (D \wedge [\![ \Gamma \Gamma' \vdash e : \tau_2 ]\!])$. In this rule the pattern's equations $D$ are *obligations*: unification must discharge them by choosing unknowns. For the clause `Number n -> n` asked for $a \ \text{exp} \rightarrow a$, the rule gives

$$\text{float exp} \doteq a \ \text{exp} \ \wedge \ [\![ \Gamma \{n : \text{float}\} \vdash n : a ]\!] \quad = \quad \text{float} \doteq a \ \wedge \ \text{float} \doteq a ,$$

and under $\forall a$ that is false. No choice of unknowns makes the parameter $a$ equal to $\text{float}$.

**The clause rule for a GADT.** But the equation $\text{float} \doteq a$ does not need solving. When the clause runs, the matched value *was* built by `Number`, so its type is an instance of $\text{float exp}$ and the equation holds. For a GADT the pattern's equations are *assumptions* under which the body is checked:

$$[\![ \Gamma, \Sigma \vdash p.e : \tau_1 \rightarrow \tau_2 ]\!] = \forall \overline{\beta} . (D \Rightarrow [\![ \Gamma \Gamma' \vdash e : \tau_2 ]\!])$$

where $\exists \overline{\beta} [D] \Gamma'$ is $[\![ \Sigma \vdash p \uparrow \tau_1 ]\!]$ and $\overline{\beta} \# \text{FV}(\Gamma, \tau_1, \tau_2)$, as before. Implication is the second new form of constraint: $D \Rightarrow C$ holds when $C$ holds for all types that satisfy $D$. Compared with the old rule, $\exists$ has become $\forall$ and $\wedge$ has become $\Rightarrow$.

Let us work the clause `Number n -> n` through the new rule. The pattern has no type variables of its own, so $\overline{\beta}$ is empty, and

$$[\![ \Gamma, \Sigma \vdash \texttt{Number n} . \texttt{n} : a \ \text{exp} \rightarrow a ]\!] = (\text{float exp} \doteq a \ \text{exp}) \Rightarrow [\![ \Gamma \{n : \text{float}\} \vdash n : a ]\!] .$$

The premise is an equation between two types built with $\text{exp}$, so it says the same as $\text{float} \doteq a$. The conclusion is the variable rule for $n : \text{float}$, which is $\text{float} \doteq a$. The whole constraint is

$$(\text{float} \doteq a) \Rightarrow (\text{float} \doteq a) ,$$

which holds for every $a$. The clause for `Less` goes the same way with $\text{bool}$. Its premise is $\text{bool} \doteq a$. In its body `eval e1 < eval e2`, the comparison returns a $\text{bool}$, which is to be an $a$: that is the premise again. The two uses of `eval` are instances of its scheme at fresh unknowns, both of which the arguments determine to be $\text{float}$, by ordinary unification. So unknowns and their solving stay as they were; some equations can now be justified by an assumption instead.

In the `If` clause the pattern does bring a variable: the constraint is $\forall \beta . (\beta \ \text{exp} \doteq a \ \text{exp} \Rightarrow \ldots)$, where $yes, no : \beta \ \text{exp}$. The call `eval yes` has type $\beta$, the clause must return an $a$, and the premise says that these are the same type.

**Existential types.** The quantifier $\forall \overline{\beta}$ accounts for them. The pattern `Printable (value, print)` gives $\exists \beta \, [\text{printable} \doteq \tau_1] \, \{value : \beta ; \ print : \beta \rightarrow \text{string}\}$, and its equation does not mention $\beta$. A body is checked for all $\beta$ with no assumption about it. For `print value : string` that succeeds, since the constraint is the same for every $\beta$. For the body `value` we would need $\beta \doteq \tau_2$ for all $\beta$, where $\tau_2$ is one type fixed outside the quantifier: false, and this is the "escape" of the error message.

**Ordinary constructors.** For them the new rule and the old rule agree whenever the type of the matched value is known. Matching `x :: tl` against $\tau \ \text{list}$ gives $D = (\beta \ \text{list} \doteq \tau \ \text{list})$, which only says $\beta \doteq \tau$. Both $\exists \beta . (\beta \doteq \tau \wedge C)$ and $\forall \beta . (\beta \doteq \tau \Rightarrow C)$ hold exactly when $C[\beta := \tau]$ does. An equation that merely names a part of the matched type can be read as an obligation or as an assumption. A GADT pattern's equations say more than that, and only the second reading accepts `eval`.

**Impossible clauses.** If `eval_float` had a clause for `Less`, its premise would be $\text{bool exp} \doteq \text{float exp}$. No types satisfy it, so the implication would hold whatever the body is: the body could never run. This is the reasoning by which the exhaustiveness check drops the clause, and OCaml reports such a pattern as an error instead of accepting dead code.

#### Why Refinement Needs Annotations

Section 4.1 never needed an annotation. The solver's answer for `twice` was a *principal type*: every other type that `twice` can be given, such as `(int -> int) -> int -> int`, is an instance of it. For a constraint made of equations, unification always finds such a most general solution when a solution exists. So the checker can commit to it without knowing how the definition will be used.

Implications break this. Here is a function that returns the number of a literal, and `None` for other expressions:

```ocaml env=gadt
let literal : type a. a exp -> a option = function
  | Number n -> Some n
  | _ -> None

let literal' : type a. a exp -> float option = function
  | Number n -> Some n
  | _ -> None
```

Both annotations are accepted for the same code. In the first clause the checker may assume `a = float`, and under that assumption `Some n` is an `a option` and equally a `float option`. Outside the clause the two types differ. Neither `'a exp -> 'a option` nor `'a exp -> float option` is an instance of the other, and the function has no type of which both are instances. It has no principal type. A checker that inferred one of the two would be guessing, and a different guess could make a later use of the function fail.

OCaml does not guess. It refines only types that cannot be unknowns, which are the locally abstract types and the existential types that a pattern brings in, and it expects the type of the matched value and the type of the result to be known when it reaches a `match` on a GADT. In practice: write the full `type a.` signature on every function that matches on a GADT. Without one, OCaml treats the pattern's equations as obligations, as the old rule does:

```ocaml env=gadt
# let literal_plain = function Number n -> Some n | _ -> None;;
val literal_plain : float exp -> float option = <fun>
```

#### Checking Once: From Untyped to Typed Expressions

Typed expressions cannot be ill-formed, but a program does not always get to build them itself. A parser reads text, and what it can produce is a tree like `untyped`. The step from `untyped` to `exp` is a function that checks the tree once, so that `eval` never has to.

What is its type? The index of the result depends on the input: `UNumber 1.` should become a `float exp` and `ULess (...)` a `bool exp`. No single `a` makes `untyped -> a exp` right. The function returns an expression of *some* index, which is an existential type. To make the hidden index usable again, we pack the expression together with a value that describes its index:

```ocaml env=gadt
type _ ty = Float_ty : float ty | Bool_ty : bool ty
type typed = Typed : 'a ty * 'a exp -> typed
```

The type `'a ty` has one value for each index: `Float_ty` is the only value of type `float ty`, and `Bool_ty` the only value of type `bool ty`. Matching on a `ty` therefore refines the index. In a clause for `Typed (Float_ty, e)`, the checker assumes that the hidden type is `float`, and `e` is a `float exp`:

```ocaml env=gadt
let rec check : untyped -> typed option = function
  | UNumber n -> Some (Typed (Float_ty, Number n))
  | UAdd (a, b) ->
      (match check a, check b with
       | Some (Typed (Float_ty, a)), Some (Typed (Float_ty, b)) ->
           Some (Typed (Float_ty, Add (a, b)))
       | _ -> None)
  | ULess (a, b) ->
      (match check a, check b with
       | Some (Typed (Float_ty, a)), Some (Typed (Float_ty, b)) ->
           Some (Typed (Bool_ty, Less (a, b)))
       | _ -> None)
  | UIf (c, yes, no) ->
      (match check c, check yes, check no with
       | Some (Typed (Bool_ty, c)),
         Some (Typed (Float_ty, yes)),
         Some (Typed (Float_ty, no)) ->
           Some (Typed (Float_ty, If (c, yes, no)))
       | Some (Typed (Bool_ty, c)),
         Some (Typed (Bool_ty, yes)),
         Some (Typed (Bool_ty, no)) ->
           Some (Typed (Bool_ty, If (c, yes, no)))
       | _ -> None)
```

`check` has the shape of `eval_untyped`: it inspects tags and has a failure branch at every node. The difference is in what it returns. `eval_untyped` returned a tagged value, and the next evaluation would check everything again. `check` returns evidence, an `exp`, that the checks need not be repeated.

The description of the index is also what lets us use the result of an evaluation. `show` takes a `ty` and a value of the type it describes:

```ocaml env=gadt
let show : type a. a ty -> a -> string = fun ty v ->
  match ty with
  | Float_ty -> string_of_float v      (* here a = float *)
  | Bool_ty -> string_of_bool v        (* here a = bool *)

let run u =
  match check u with
  | None -> "ill-typed"
  | Some (Typed (ty, e)) -> show ty (eval e)
```

In `run`, the pattern `Typed (ty, e)` binds $ty : \beta \ \text{ty}$ and $e : \beta \ \text{exp}$ for an existential $\beta$. The call `eval e` has type $\beta$, and `show ty` accepts exactly a $\beta$. The result is a `string`, so nothing escapes.

```ocaml env=gadt
let () =
  let test = ULess (UNumber 1., UNumber 2.) in
  let sum = UAdd (UNumber 3., UNumber 4.) in
  assert (run (UIf (test, sum, UNumber 5.)) = "7.");
  assert (run test = "true");
  assert (run (UAdd (test, UNumber 3.)) = "ill-typed");
  assert (run (UIf (test, sum, test)) = "ill-typed")
```

In the other direction no check is needed: every typed expression can be turned into an untyped one. Checking the result gives the original expression back, with a description of its index, and on such trees the two evaluators agree.

```ocaml env=gadt
let rec erase : type a. a exp -> untyped = function
  | Number n -> UNumber n
  | Add (e1, e2) -> UAdd (erase e1, erase e2)
  | Less (e1, e2) -> ULess (erase e1, erase e2)
  | If (c, yes, no) -> UIf (erase c, erase yes, erase no)

let () =
  assert (check (erase choice) = Some (Typed (Float_ty, choice)));
  assert (check (erase either) = Some (Typed (Bool_ty, either)));
  assert (eval_untyped (erase choice) = Float (eval choice));
  assert (eval_untyped (erase either) = Bool (eval either))
```

`erase` returns the same type in every clause and uses no refinement. It needs `type a.` all the same, like every function that matches on all the constructors of `exp`: without it, the first clause would fix the index of the argument to `float`.

GADTs come back twice in this book. Chapter 7 asks what typed expressions contribute when new constructors must be added to a type after the fact. Chapter 10 uses an index to give each effect operation the type of its result.

### 4.6 Algebraic Specification

We now turn to the second question of the chapter. The type of `twice`, `('a -> 'a) -> 'a -> 'a`, is also the type of `fun f x -> f x` and of `fun f x -> x`. A type narrows down what a function can be without determining it. For a data structure with several operations the gap is wider: the types of "add a key" and "remove a key" do not say that a removed key is gone. How do we describe what a data structure *is* and what it should *do*, without committing to one way of building it?

Mathematics introduces a data structure, like complex numbers or strings, by specifying an *algebraic structure*. An algebraic structure consists of a set (or several sets, for so-called *multisorted* algebras) and some functions, also called operations, over this set (or sets). Think of the integers with addition and multiplication, or of strings with concatenation and character access.

A *signature* is a rough description of an algebraic structure. It provides *sorts*, which are names for the sets, and names for the operations together with their arity (how many arguments, and of which sorts). A signature tells us which operations exist and not how they behave.

An *algebraic specification* adds axioms to a signature, typically equations between expressions built from the operations. It selects the structures of that signature in which the axioms hold. For total operations and plain equations, mathematics calls such a class of structures a *variety*. Our examples below go a little beyond that: they contain operations that can fail, and some inequalities, and we will say how to read them.

Here is the connection to programming: algebraic structures correspond to implementations, and signatures to interfaces. We say that an algebraic structure *implements* an algebraic specification when all axioms of the specification hold in the structure. A specification may be implemented by several essentially different structures, by essentially one, or by none at all if its axioms contradict each other. For maps we will deliberately leave room for several implementations with different costs behind the same interface.

We say that an algebraic structure has no *junk* when all its elements can be built using the operations of its signature. For example, we could represent natural numbers below 5 by OCaml integers, with all operations computed modulo 5. The operations only ever produce 0 to 4. The other values of type `int`, such as `-1` and `7`, are junk in this structure.

We allow parametric types as sorts. Strictly speaking, we then define a family of algebraic specifications, one for each instance of the parametric type.

#### Algebraic Specifications: Examples

A specification can use an earlier specification, so larger ones are built in layers. Failure has to be specified too. In the tables below, $\text{error}$ denotes a distinguished failed result, and an operation applied to a failed argument fails. OCaml can express such a result with the `option` type; an interface that raises an exception must instead name the exception and the condition that triggers it.

**Specification $\text{nat}_p$ (bounded natural numbers):**

For an integer bound $p \ge 2$, this specification describes natural numbers modulo $p$, like unsigned machine integers. Range conditions below refer to the canonical representatives $0,\ldots,p-1$:

| $\text{nat}_p$ |
|----------------|
| $0 : \text{nat}_p$ |
| $\text{succ} : \text{nat}_p \rightarrow \text{nat}_p$ |
| $+ : \text{nat}_p \rightarrow \text{nat}_p \rightarrow \text{nat}_p$ |
| $* : \text{nat}_p \rightarrow \text{nat}_p \rightarrow \text{nat}_p$ |
| Variables: $n, m : \text{nat}_p$ |
| Axioms: |
| $0 + n = n$, $n + 0 = n$ |
| $m + \text{succ}(n) = \text{succ}(m + n)$ |
| $0 * n = 0$, $n * 0 = 0$ |
| $m * \text{succ}(n) = m + (m * n)$ |
| $\underbrace{\text{succ}(\ldots\text{succ}(0))}_{k \text{ times},\ 1\le k<p} \neq 0$ |
| $\underbrace{\text{succ}(\ldots\text{succ}(0))}_{p \text{ times}} = 0$ |

The first four lines of axioms define addition and multiplication by recursion on the second argument. The last two make the numbers bounded: applying $\text{succ}$ between one and $p-1$ times never gives zero, and applying it exactly $p$ times wraps around to zero.

Axioms like these can be run. The structure sketched above, integers with operations modulo `p`, has only `p` elements that matter, so we can check every axiom on all of them. (`List.init n f` builds the list `[f 0; ...; f (n-1)]`, and `List.iter f xs` applies `f` to each element of `xs` for its effect.)

```ocaml env=nat_p
let p = 5
let succ_p n = (n + 1) mod p
let add_p m n = (m + n) mod p
let mul_p m n = (m * n) mod p

let rec iterate k f x =
  if k = 0 then x else iterate (k - 1) f (f x)
let elements = List.init p (fun n -> n)      (* [0; 1; ...; p-1] *)

let () =
  List.iter (fun n ->
    assert (add_p 0 n = n && add_p n 0 = n);
    assert (mul_p 0 n = 0 && mul_p n 0 = 0);
    List.iter (fun m ->
      assert (add_p m (succ_p n) = succ_p (add_p m n));
      assert (mul_p m (succ_p n) = add_p m (mul_p m n)))
      elements)
    elements;
  List.iter (fun k ->
    assert (iterate k succ_p 0 <> 0)) [1; 2; 3; 4];
  assert (iterate p succ_p 0 = 0)
```

**Specification $\text{string}_p$ (bounded strings):**

This specification describes strings of length strictly less than $p$. Its operations are partial: concatenation fails when the result would be too long, and indexing fails outside the string.

| $\text{string}_p$ |
|-------------------|
| uses $\text{char}$, $\text{nat}_p$ |
| `""` $: \text{string}_p$ |
| `"c"` $: \text{char} \rightarrow \text{string}_p$ |
| $\hat{\ } : \text{string}_p \rightarrow \text{string}_p \rightarrow \text{string}_p$ |
| $\cdot[\cdot] : \text{string}_p \rightarrow \text{nat}_p \rightarrow \text{char}$ |
| Variables: $s : \text{string}_p$, $c, c_1, \ldots, c_p : \text{char}$, $n : \text{nat}_p$ |
| Axioms: |
| `""` $\hat{\ } s = s$, $s \hat{\ }$ `""` $= s$ |
| $\underbrace{\text{``}c_1\text{''} \hat{\ } (\ldots \hat{\ } \text{``}c_p\text{''})}_{p \text{ times}} = \text{error}$ |
| $r \hat{\ } (s \hat{\ } t) = (r \hat{\ } s) \hat{\ } t$ |
| $(\text{``}c\text{''} \hat{\ } s)[0] = c$ |
| $(\text{``}c\text{''} \hat{\ } s)[\text{succ}(n)] = s[n]$ |
| `""`$[n] = \text{error}$ |

The axioms say that the empty string is an identity for concatenation, that concatenating $p$ characters exceeds the length limit, that concatenation is associative, and that indexing works by stripping characters from the front. The two indexing equations with a prefixed character apply when the concatenation succeeds. The successor-index equation additionally requires $n < p-1$, so that $\text{succ}(n)$ does not wrap around to zero.

The associativity axiom deserves a second look: it has to hold when some of the concatenations fail, too. To check that, we write the partial operations with `option` results, and a helper `and_then` that passes a successful result on and propagates a failure. With a small bound and a two-letter alphabet, all inputs can be enumerated. (`List.concat_map f xs` applies `f` to each element and concatenates the resulting lists.)

```ocaml env=bounded_strings
let bound = 4
let concat a b =
  if String.length a + String.length b >= bound then None
  else Some (a ^ b)
let index s i =
  if i < 0 || i >= String.length s then None else Some s.[i]
let and_then r f = match r with None -> None | Some x -> f x

(* All strings over the letters a, b of length at most n. *)
let rec strings n =
  if n = 0 then [""] else
  let shorter = strings (n - 1) in
  let extend c = List.map ((^) c) shorter in
  "" :: List.concat_map extend ["a"; "b"]

let () =
  let inputs = strings (bound - 1) in
  List.iter (fun a ->
    assert (concat "" a = Some a && concat a "" = Some a);
    List.iter (fun c ->         (* The two indexing equations. *)
      match concat c a with
      | None -> ()
      | Some ca ->
          assert (index ca 0 = Some c.[0]);
          for n = 0 to bound - 2 do
            assert (index ca (n + 1) = index a n)
          done) ["a"; "b"];
    List.iter (fun b ->         (* Associativity, with failure. *)
      List.iter (fun c ->
        assert (and_then (concat a b) (fun ab -> concat ab c)
                = and_then (concat b c) (fun bc -> concat a bc)))
        inputs)
      inputs)
    inputs;
  for n = 0 to bound - 1 do assert (index "" n = None) done;
  assert (concat "b" "ab" = Some "bab");
  let four_characters =
    and_then (concat "a" "b") (fun s ->
      and_then (concat "b" s) (fun s -> concat "a" s)) in
  assert (four_characters = None)
```

The last two assertions are the length axiom for $p = 4$: three characters fit, a fourth does not. Why does associativity survive failure? Exercise 15 asks for the argument.

### 4.7 Homomorphisms

When do two structures of the same signature "behave the same"? The mathematical answer uses *homomorphisms*, mappings between algebraic structures that preserve the operations.

An example first. The natural numbers $\mathbb{N}$ with $0$, $\text{succ}$, $+$ and $*$ form a structure with the signature of $\text{nat}_p$. (They satisfy every axiom except the last.) The numbers $\{0, \ldots, p-1\}$ with operations modulo $p$ form another. The remainder function $h(n) = n \bmod p$ maps the first to the second, and it does not matter whether we compute before or after mapping: $h(m + n) = h(m) +_p h(n)$, and likewise for the other operations. With $p = 5$, for instance, $7 + 9 = 16$ has remainder $1$, and so does the sum of the remainders $2$ and $4$.

```ocaml env=nat_p
let h n = n mod p
let () =
  let samples = List.init 30 (fun n -> n) in
  assert (h 0 = 0);
  List.iter (fun m ->
    assert (h (m + 1) = succ_p (h m));
    List.iter (fun n ->
      assert (h (m + n) = add_p (h m) (h n));
      assert (h (m * n) = mul_p (h m) (h n))) samples) samples
```

![Adding and then taking the remainder gives the same number as taking remainders and then adding modulo 5. A homomorphism is a map for which every such square commutes.](ch4-remainder-homomorphism.svg){.technical-figure}

In general, a *homomorphism* from algebraic structure $(A, \{f^A, g^A, \ldots\})$ to $(B, \{f^B, g^B, \ldots\})$ is a function $h : A \rightarrow B$ such that:

- $h(f^A(a_1, \ldots, a_{n_f})) = f^B(h(a_1), \ldots, h(a_{n_f}))$ for all $(a_1, \ldots, a_{n_f})$
- $h(g^A(a_1, \ldots, a_{n_g})) = g^B(h(a_1), \ldots, h(a_{n_g}))$ for all $(a_1, \ldots, a_{n_g})$
- and so on for all operations.

Two algebraic structures are *isomorphic* if there are homomorphisms $h_1 : A \rightarrow B$, $h_2 : B \rightarrow A$ from one to the other and back that compose to the identity in both orders: $\forall (b \in B) \ h_1(h_2(b)) = b$ and $\forall (a \in A) \ h_2(h_1(a)) = a$. Isomorphic structures differ only in the names of their elements. The remainder function is not part of an isomorphism: a homomorphism $g$ back to $\mathbb{N}$ would have to satisfy $g(0) = 0$ and $g(\text{succ}(x)) = g(x) + 1$, and $p$ applications of $\text{succ}$ to $0$ give $0$ again, which $g$ would have to send to both $0$ and $p$.

An algebraic specification all of whose implementations without junk are isomorphic is called *monomorphic*. Such a specification pins the structure down completely; only the names of the elements are left open. $\text{nat}_p$ is monomorphic: without junk, every element is some number of $\text{succ}$ applied to $0$, the last two axioms say that there are exactly $p$ different ones, and the remaining axioms determine every sum and product.

We usually put into a specification only the axioms that matter to us, so that implementations have room for optimization. The resulting specifications are often not monomorphic, and that is intended: a specification that is not monomorphic admits different implementations with different performance.

### 4.8 Example: Maps

One example will occupy us for the rest of the chapter. A *map* (also called dictionary or associative array) associates keys with values. Python's dictionaries, Java's `HashMap` and OCaml's `Map` module are maps.

Here is an algebraic specification of maps:

| $(\alpha, \beta) \ \text{map}$ |
|--------------------------------|
| uses $\text{bool}$, type parameters $\alpha, \beta$ |
| $\text{empty} : (\alpha, \beta) \ \text{map}$ |
| $\text{member} : \alpha \rightarrow (\alpha, \beta) \ \text{map} \rightarrow \text{bool}$ |
| $\text{add} : \alpha \rightarrow \beta \rightarrow (\alpha, \beta) \ \text{map} \rightarrow (\alpha, \beta) \ \text{map}$ |
| $\text{remove} : \alpha \rightarrow (\alpha, \beta) \ \text{map} \rightarrow (\alpha, \beta) \ \text{map}$ |
| $\text{find} : \alpha \rightarrow (\alpha, \beta) \ \text{map} \rightarrow \beta$ |
| Variables: $k, k_2 : \alpha$, $v, v_2 : \beta$, $m : (\alpha, \beta) \ \text{map}$ |
| Axioms: |
| $\text{member}(k, \text{empty}) = \text{false}$ |
| $\text{member}(k, \text{add}(k, v, m)) = \text{true}$ |
| $\text{member}(k, \text{remove}(k, m)) = \text{false}$ |
| $\text{member}(k, \text{add}(k_2, v, m)) = \text{true} \wedge k \neq k_2 \Leftrightarrow \text{member}(k, m) = \text{true} \wedge k \neq k_2$ |
| $\text{member}(k, \text{remove}(k_2, m)) = \text{true} \wedge k \neq k_2 \Leftrightarrow \text{member}(k, m) = \text{true} \wedge k \neq k_2$ |
| $\text{find}(k, \text{add}(k, v, m)) = v$ |
| $\text{find}(k, \text{remove}(k, m)) = \text{error}$, $\text{find}(k, \text{empty}) = \text{error}$ |
| $\text{find}(k, \text{add}(k_2, v_2, m)) = v \wedge k \neq k_2 \Leftrightarrow \text{find}(k, m) = v \wedge k \neq k_2$ |
| $\text{find}(k, \text{remove}(k_2, m)) = v \wedge k \neq k_2 \Leftrightarrow \text{find}(k, m) = v \wedge k \neq k_2$ |
| $\text{remove}(k, \text{empty}) = \text{empty}$ |

Adding a key with a value makes that key findable, removing a key makes it unfindable, and operations on one key do not disturb the others. The axioms with $\Leftrightarrow$ express the last point. Read the fourth one as: for $k \neq k_2$, the key $k$ is a member of $\text{add}(k_2, v, m)$ exactly when it is a member of $m$.

Two reading conventions. First, $\text{find}$ is partial: $\text{error}$ is the failed result, and the equations about values $v$ concern successful lookups. Second, the last axiom is the only one that equates two maps. We read it as *observational equality*: two maps are equal when every $\text{member}$ and $\text{find}$ gives the same answer on both. A specification should not force two maps to be the same value inside the computer when no user of the operations can tell them apart.

The specification says nothing about *how* a map is represented, only *what* its operations must answer.

### 4.9 Modules and Interfaces (Signatures): Syntax

![A camel shopkeeper serves through a small window with five differently shaped slots; behind the wall, unseen by the customer, the storeroom is a heap on one side and neat shelves on the other](Curious_OCaml-chapter_4-scene.jpg){.chapter-image width=100%}<!-- inline illustration -->

How do we express an algebraic specification in OCaml? Part of it goes into the *module system*. In the ML family of languages, a structure is a collection of type and value definitions between `struct` and `end`; it is given a name by a **module** binding. Signatures are the types of modules, written between `sig` and `end`. From outside a structure, we refer to its components with the dot notation `Module.value` that we have been using for `List.hd`.

Module names and module type names have to start with a capital letter. By convention, module types are often written in all capitals, and the central type of a signature, the one the signature is "about", is named `t`.

Here is the signature part of our map specification, and a first module with that signature. It uses the standard library's functions for *association lists*, lists of key-value pairs. The environment of Chapter 3's evaluator was such a list, from variable names to values.

```ocaml env=ch4
module type MAP = sig
  type ('a, 'b) t
  val empty : ('a, 'b) t
  val member : 'a -> ('a, 'b) t -> bool
  val add : 'a -> 'b -> ('a, 'b) t -> ('a, 'b) t
  val remove : 'a -> ('a, 'b) t -> ('a, 'b) t
  val find : 'a -> ('a, 'b) t -> 'b
end

module CounterexampleListMap : MAP = struct
  type ('a, 'b) t = ('a * 'b) list
  let empty = []
  let member = List.mem_assoc
  let add k v m = (k, v)::m
  let remove = List.remove_assoc
  let find = List.assoc
end
```

The annotation `: MAP` does two things. It checks that the structure provides every item of the signature with a type at least as general as required. And it hides everything else: outside the module, `('a, 'b) CounterexampleListMap.t` is an *abstract* type. We cannot see that it is a list, so we cannot apply list functions to a map, and the only way to obtain or inspect a map is through the five operations. A type whose representation is hidden behind its operations is an *abstract data type*.

What the annotation does not do is check the axioms. The module's name gives the verdict away, so before reading on, find the axiom it violates. Hint: `add` puts a new pair in front without looking at the rest, and `List.remove_assoc` removes the first pair with the given key.

```ocaml env=ch4
module C = CounterexampleListMap        (* A shorter name. *)
let () =
  let m = C.add 1 "new" (C.add 1 "old" C.empty) in
  assert (C.find 1 m = "new");
  let m = C.remove 1 m in
  assert (C.member 1 m);                (* The axiom says false. *)
  assert (C.find 1 m = "old")           (* The axiom says error. *)
```

Adding the same key twice creates two pairs; removing the key deletes only the newer one, and the older binding comes back. The module matches the signature and violates $\text{member}(k, \text{remove}(k, m)) = \text{false}$. The type checker enforces the signature and the abstraction. The axioms are our responsibility: we will meet them again as tests in Section 4.12 and as proof obligations in the exercises.

Two decisions in this interface should be stated. A missing key makes `find` raise the exception `Not_found`; that is how we render $\text{find}(\ldots) = \text{error}$. And the signature is polymorphic in the key type, with no comparison function in sight. This is only possible because of the polymorphic comparisons that Chapter 1 mentioned: equality `=` and ordering `<` work on values of most types. They fail on functions, and on some types they do not behave like the equality one has in mind (the float `nan` is not equal to itself). The standard library's maps avoid the problem by asking for the key type together with its comparison function, as we will see in Section 4.12. We keep the simple signature for this chapter, and test our maps with integer keys.

### 4.10 Implementing Maps: Association Lists

Let us now build correct implementations, starting with the most direct one. It may not be what you expect:

```ocaml env=ch4
module TrivialMap : MAP = struct
  type ('a, 'b) t =
    | Empty
    | Add of 'a * 'b * ('a, 'b) t
    | Remove of 'a * ('a, 'b) t

  let empty = Empty

  let rec member k m =
    match m with
    | Empty -> false
    | Add (k2, _, _) when k = k2 -> true
    | Remove (k2, _) when k = k2 -> false
    | Add (_, _, m2) -> member k m2
    | Remove (_, m2) -> member k m2

  let add k v m = Add (k, v, m)
  let remove k m = Remove (k, m)

  let rec find k m =
    match m with
    | Empty -> raise Not_found
    | Add (k2, v, _) when k = k2 -> v
    | Remove (k2, _) when k = k2 -> raise Not_found
    | Add (_, _, m2) -> find k m2
    | Remove (_, m2) -> find k m2
end
```

This implementation records the operations as a log: the data structure is the history of everything that was done to it. `add` and `remove` take constant time, since they prepend one node. `member` and `find` replay the history from the most recent entry backwards, and take $O(n)$ time, where $n$ is the number of operations performed, not the number of keys present.

Compare the code with the specification: each clause of `member` and `find` is one axiom, read from left to right. One axiom needs care. Is $\text{remove}(k, \text{empty}) = \text{empty}$ satisfied? `remove 1 Empty` is `Remove (1, Empty)`, a different value from `Empty`. But no `member` or `find` can tell the two apart, and observational equality is how we agreed to read that axiom.

Here is a more conventional implementation based on association lists, without the `Remove` constructor:

```ocaml env=ch4
module MyListMap : MAP = struct
  type ('a, 'b) t = Empty | Add of 'a * 'b * ('a, 'b) t

  let empty = Empty

  let rec member k m =
    match m with
    | Empty -> false
    | Add (k2, _, _) when k = k2 -> true
    | Add (_, _, m2) -> member k m2

  let rec add k v m =
    match m with
    | Empty -> Add (k, v, Empty)
    | Add (k2, _, m) when k = k2 -> Add (k, v, m)
    | Add (k2, v2, m) -> Add (k2, v2, add k v m)

  let rec remove k m =
    match m with
    | Empty -> Empty
    | Add (k2, _, m) when k = k2 -> m
    | Add (k2, v, m) -> Add (k2, v, remove k m)

  let rec find k m =
    match m with
    | Empty -> raise Not_found
    | Add (k2, v, _) when k = k2 -> v
    | Add (_, _, m2) -> find k m2
end
```

This implementation maintains an *invariant*: each key appears at most once in the list. `add` replaces the value of an existing key instead of creating a duplicate. Under the invariant, stopping at the first match is correct for `remove`; the counterexample stopped there too, with duplicates still behind it. All operations take $O(n)$ time in the worst case, with $n$ now the number of keys present.

The invariant is where junk and abstraction meet. The type `('a, 'b) MyListMap.t` has values that violate the invariant, such as `Add (1, "new", Add (1, "old", Empty))`. They are junk: `empty`, `add` and `remove` never produce them. On such a value `remove` would misbehave just like the counterexample. Because the signature hides the representation, no code outside the module can build one, and inside the module we only have to check that each operation preserves the invariant.

We can also compare the two modules as algebraic structures. Replaying a log with the operations of `MyListMap` is a homomorphism from the logs to the unique-key lists: it sends `empty` to `empty`, commutes with `add` and `remove`, and preserves the answers of `member` and `find`. No homomorphism goes back. In `MyListMap`, adding a binding that is already present changes nothing: with `x = add k v m`, the list `add k v x` is the same value as `x`. A homomorphism $g$ would have to send it to the log `add k v (g x)`, which is one entry longer than `g x`. So here are two implementations without junk (for `MyListMap`, counting only the lists that satisfy the invariant) that are not isomorphic, although no client can tell them apart. With its last axiom read observationally, the map specification is not monomorphic.

### 4.11 Implementing Maps: Binary Search Trees

Can we do better than linear time? Binary search trees are binary trees with elements stored at the interior nodes, such that the elements to the left of a node are smaller than the element at the node, and the elements to the right are bigger. For maps, the elements are key-value pairs, compared by their keys alone.

The ordering lets a search "divide and conquer": comparing the wanted key with the key at a node tells us which of the two subtrees can be ignored. Operations cost $O(h)$, where $h$ is the height of the tree. Keys inserted in random order give an expected height of $O(\log n)$. Each step discards one subtree, but that subtree need not contain half of the elements: in the worst case, when the keys are inserted in sorted order, the tree degenerates into a list and operations take $O(n)$.

We define the structure in two steps. `BTree` is the structure with its representation visible, and `BTreeMap` is the same structure seen through the signature. Clients use `BTreeMap` and cannot see trees; our own tests may use `BTree` and look at their shapes.

```ocaml env=ch4
module BTree = struct
  type ('a, 'b) t = Empty | T of ('a, 'b) t * 'a * 'b * ('a, 'b) t

  let empty = Empty

  (* "Divide and conquer" search through the tree. *)
  let rec member k m =
    match m with
    | Empty -> false
    | T (_, k2, _, _) when k = k2 -> true
    | T (m1, k2, _, _) when k < k2 -> member k m1
    | T (_, _, _, m2) -> member k m2

  (* Searches the tree in the same way as member
     but copies every node along the way. *)
  let rec add k v m =
    match m with
    | Empty -> T (Empty, k, v, Empty)
    | T (m1, k2, _, m2) when k = k2 -> T (m1, k, v, m2)
    | T (m1, k2, v2, m2) when k < k2 -> T (add k v m1, k2, v2, m2)
    | T (m1, k2, v2, m2) -> T (m1, k2, v2, add k v m2)

  (* A helper function, not part of the "exported" signature. *)
  let rec split_rightmost m =
    match m with
    | Empty -> raise Not_found
    | T (m1, k, v, Empty) ->  (* The largest node, bottom right: *)
        k, v, m1              (* its left subtree replaces it. *)
    | T (m1, k, v, m2) ->
        let rk, rv, rm = split_rightmost m2 in
        rk, rv, T (m1, k, v, rm)

  let rec remove k m =
    match m with
    | Empty -> Empty
    | T (m1, k2, _, Empty) when k = k2 -> m1
    | T (Empty, k2, _, m2) when k = k2 -> m2
    | T (m1, k2, _, m2) when k = k2 ->
        let rk, rv, rm = split_rightmost m1 in
        T (rm, rk, rv, m2)
    | T (m1, k2, v, m2) when k < k2 -> T (remove k m1, k2, v, m2)
    | T (m1, k2, v, m2) -> T (m1, k2, v, remove k m2)

  let rec find k m =
    match m with
    | Empty -> raise Not_found
    | T (_, k2, v, _) when k = k2 -> v
    | T (m1, k2, _, _) when k < k2 -> find k m1
    | T (_, _, _, m2) -> find k m2
end

module BTreeMap : MAP = BTree
```

`member` and `find` compare the wanted key with the key at the current node and continue in the appropriate subtree. `add` follows the same path and builds a new copy of every node on it, since our data structures are immutable. The subtrees off the path are shared between the old and the new tree.

`remove` is harder. A node without a left or without a right subtree is replaced by its other subtree. A node with two subtrees has to be replaced by an element that keeps the ordering intact, and `split_rightmost` finds one: the rightmost, hence largest, element of the left subtree. It is smaller than everything in the right subtree and larger than everything else in the left subtree. That rightmost node has no right child, but it may have a left child, and `split_rightmost` puts that child in its place. A version that drops the child, or that expects the rightmost node to be a leaf, passes many tests, so we check this shape specifically. Inserting 5, 3, 2, 7 in this order makes 3 the rightmost node of the root's left subtree, with left child 2. Removing 5 must move 3 to the root and put 2 where 3 was. (`let open BTree in` makes the components of `BTree` available without the prefix.)

```ocaml env=ch4
let () =
  let open BTree in
  let add k m = add k (string_of_int k) m in
  let leaf k = T (Empty, k, string_of_int k, Empty) in
  let before = add 7 (add 2 (add 3 (add 5 empty))) in
  assert (before = T (T (leaf 2, 3, "3", Empty), 5, "5", leaf 7));
  assert (remove 5 before = T (leaf 2, 3, "3", leaf 7))
```

![Removing 5 from the tree built by inserting 5, 3, 2, 7. The rightmost node of the left subtree, 3, moves to the root, and its left child 2 takes its place.](ch4-bst-remove.svg){.technical-figure}

Through the sealed module the same history shows only what a client can observe: 5 is gone and the other three keys are still found.

```ocaml env=ch4
let () =
  let add k m = BTreeMap.add k (string_of_int k) m in
  let m = add 7 (add 2 (add 3 (add 5 BTreeMap.empty))) in
  let m = BTreeMap.remove 5 m in
  assert (not (BTreeMap.member 5 m));
  List.iter (fun k ->
    assert (BTreeMap.find k m = string_of_int k)) [2; 3; 7]
```

### 4.12 One Law Suite for Every Map

We now have three implementations that are meant to satisfy the same axioms, and one that does not. Testing each by hand would repeat the same checks with a different module name. We would like to write the checks once, for *any* module with signature `MAP`.

A *functor* is a module parameterized by another module, a function from modules to modules. The definition `module F (M : S) = struct ... end` may use the components of `M` that the signature `S` promises, and nothing else. Applying it, `module A = F (B)`, yields the structure with `B` in place of `M`.

The functor below turns the axioms of Section 4.8 into assertions. Maps are abstract, so it compares them through observations: `find_opt` turns the `Not_found` failure into `None`, so that failed and successful lookups can be compared by `=`.

```ocaml env=ch4
module Map_laws (M : MAP) = struct
  let keys = [0; 1; 2; 3; 4; 5; 6; 7]
  let find_opt k m = try Some (M.find k m) with Not_found -> None
  let observe m = List.map (fun k -> find_opt k m) keys

  let check m =                   (* The axioms, for one map m. *)
    List.iter (fun k ->
      assert (M.member k m = (find_opt k m <> None));
      let added = M.add k "new" (M.add k "old" m) in
      assert (M.member k added);
      assert (find_opt k added = Some "new");
      assert (not (M.member k (M.remove k added)));
      assert (find_opt k (M.remove k added) = None);
      List.iter (fun j ->
        if j <> k then begin      (* Other keys are undisturbed. *)
          assert (M.member j (M.add k "new" m) = M.member j m);
          assert (M.member j (M.remove k m) = M.member j m);
          assert (find_opt j (M.add k "new" m) = find_opt j m);
          assert (find_opt j (M.remove k m) = find_opt j m)
        end) keys) keys

  let run () =
    assert (observe M.empty = List.map (fun _ -> None) keys);
    List.iter (fun k -> assert (not (M.member k M.empty))) keys;
    assert (observe (M.remove 1 M.empty) = observe M.empty);
    let rec histories depth m = (* Maps built in <= depth steps. *)
      check m;
      if depth > 0 then
        List.iter (fun k ->
          histories (depth - 1) (M.add k (string_of_int k) m);
          histories (depth - 1) (M.remove k m)) [1; 2; 3] in
    histories 3 M.empty
end

module Log_laws = Map_laws (TrivialMap)
module List_laws = Map_laws (MyListMap)
module Tree_laws = Map_laws (BTreeMap)
let () = Log_laws.run (); List_laws.run (); Tree_laws.run ()
```

`check` adds the same key twice before removing it, the history that defeated the counterexample. Its first assertion, that `member` agrees with `find`, is not among the axioms; it follows from them for every map built by the operations, and it is cheap to test. `run` checks the axioms about `empty` and then calls `check` on every map that can be built from `empty` by at most three additions and removals of the keys 1, 2, 3.

The suite does catch the counterexample: an assertion fails, which raises the exception `Assert_failure`.

```ocaml env=ch4
module Counterexample_laws = Map_laws (CounterexampleListMap)
let () =
  let caught =
    try Counterexample_laws.run (); false
    with Assert_failure _ -> true in
  assert caught
```

What have we established? The three implementations agree with the axioms on a few hundred small maps over three keys. That is evidence, not proof, and it has blind spots: the tree shape of the deletion test in Section 4.11 needs four insertions, more than these histories contain. A proof has a different structure. State the invariant of the representation (unique keys; the search-tree ordering), show that `empty` satisfies it and that `add` and `remove` preserve it, and then show that under the invariant each operation answers as the axioms demand. Exercise 12 does one step of this for `BTreeMap`. Tests and proofs complement each other: the tests are cheap and run again after every change, and the proof covers all inputs.

The standard library builds its maps with a functor, too. `Map.Make` takes a module providing the key type and a `compare` function for it, such as the library module `Int`, and returns a map module specialized to those keys. This puts the ordering of keys into the interface, where our `MAP` relied on polymorphic comparison.

```ocaml env=ch4
module IntMap = Map.Make (Int)
let () =
  let m = IntMap.add 1 "new" (IntMap.add 1 "old" IntMap.empty) in
  assert (IntMap.find 1 m = "new");
  assert (not (IntMap.mem 1 (IntMap.remove 1 m)))
```

### 4.13 Implementing Maps: Red-Black Trees

This section is based on Wikipedia's [Red-black tree article](http://en.wikipedia.org/wiki/Red-black_tree), Chris Okasaki's "Purely Functional Data Structures" and Matt Might's blog post on [red-black tree deletion](https://matt.might.net/articles/red-black-delete/).

Binary search trees are good when we encounter keys in random order, because the cost of operations is limited by the depth of the tree, which is then small relative to the number of nodes. But a tree can grow unbalanced: some path has sibling subtrees of very different sizes, and the depth becomes large. If keys arrive in sorted order, each insertion adds a node at the bottom of one long chain.

To remedy this, we *rebalance* the tree while building it, that is, while adding elements. In *red-black trees* we achieve balance by:

1. Remembering one of two colors (red or black) with each node
2. Keeping the same number of black nodes on every path from the root to a leaf
3. Not allowing a red node to have a red child

Together these rules bound the depth by twice the depth of a perfectly balanced tree with the same number of nodes. The number of black nodes on a path from the root to a leaf, the *black height*, is the same for all such paths, and red nodes can only occur between black ones, so the longest path has at most twice as many nodes as the shortest.

#### B-trees of Order 4 (2-3-4 Trees)

The coloring rules look arbitrary until we see where they come from: 2-3-4 trees, also known as B-trees of order 4.

How can a tree be perfectly balanced when the number of its elements is not of the form $2^k - 1$? By allowing nodes of variable width. **2-3-4 trees** store from 1 to 3 elements in each node and have 2 to 4 subtrees correspondingly:

- A **2-node** contains one element and has two children
- A **3-node** contains two elements and has three children
- A **4-node** contains three elements and has four children

To insert an element, we descend toward the leaf position where it belongs. When we meet a full node (a 4-node) on the way, we split it: its middle element moves up into the parent, and the two remaining elements become separate 2-nodes. All leaves stay at the same depth.

For example, take a tree whose root holds 10 and 20 and has three children: a node with 5, a node with 17, and a full node with 22, 24 and 29. To insert 25 we descend to the rightmost child, and it is full. We move its middle element 24 up into the root and split the rest into two 2-nodes, one with 22 and one with 29. The root now holds 10, 20 and 24, and 25 has room: it joins 29 in the last node.

![Inserting 25 into a 2-3-4 tree. The full node on the way is split first, its middle key 24 moving up; every leaf stays at the same depth.](ch4-234-insert.svg){.technical-figure}

Red-black trees are a way to represent 2-3-4 trees as binary trees with one element per node. We color the middle element of a 4-node, or the first element of a 2-node or 3-node, black, and make it the parent of its neighbor elements, which are colored red. The red elements in turn become the parents of the original subtrees. A 2-node becomes a black node alone, a 3-node a black node with one red child, and a 4-node a black node with two red children. So a black node together with its red children stands for one node of the 2-3-4 tree. Black height is the depth of the 2-3-4 tree, which explains the second rule; a red node with a red child would not correspond to any 2-3-4 node, which explains the third.

![A 2-node, a 3-node and a 4-node, each above its red-black encoding. The black node stands for the 2-3-4 node; its red children are the other keys of the same node.](ch4-234-red-black.svg){.technical-figure}

#### Red-Black Sets: Insertion

Red-black trees maintain two invariants on top of the search-tree ordering:

**Invariant 1.** No red node has a red child.

**Invariant 2.** Every path from the root to an empty node contains the same number of black nodes.

We begin with red-black tree based *sets* and with insertion only; Section 4.14 adds a value beside each element, as `BTreeMap` has, and deletion. The implementation proceeds almost exactly as for unbalanced binary search trees; we only add code that restores the invariants after an insertion.

In Okasaki's approach, the balance is restored at each step of constructing a node on the way back up from the insertion. It is then enough to check *locally*, around the root of the subtree just built, whether a violation has occurred.

```ocaml env=rb
type color = R | B
type 'a t = E | T of color * 'a t * 'a * 'a t

let empty = E

let rec member x m =   (* Like in unbalanced binary search tree. *)
  match m with
  | E -> false
  | T (_, _, y, _) when x = y -> true
  | T (_, a, y, _) when x < y -> member x a
  | T (_, _, _, b) -> member x b

let balance = function               (* Restoring invariants. *)
  | B, T (R, T (R,a,x,b), y, c), z, d  (* In the figure: left, *)
  | B, T (R, a, x, T (R,b,y,c)), z, d  (* top, *)
  | B, a, x, T (R, T (R,b,y,c), z, d)  (* bottom, *)
  | B, a, x, T (R, b, y, T (R,c,z,d))  (* right, *)
      -> T (R, T (B,a,x,b), y, T (B,c,z,d))    (* center tree. *)
  | color, a, x, b ->                  (* Red-red violation is *)
      T (color, a, x, b)               (* allowed for now. *)

let insert x s =
  (* Like in unbalanced binary search tree,
     but fix violation above created node. *)
  let rec ins = function
    | E -> T (R, E, x, E)
    | T (color, a, y, b) as s ->
        if x < y then balance (color, ins a, y, b)
        else if x > y then balance (color, a, y, ins b)
        else s
  in
  (* We could still have red-red violation at root,
     fixed by coloring it black. *)
  match ins s with
  | T (_, a, y, b) -> T (B, a, y, b)
  | E -> failwith "insert: impossible"
```

![The four ways a black node can have a red child with a red grandchild, named as in the comments of balance. Each is rebuilt into the center tree: red y with black children x and z.](ch4-red-black-balance.svg){.technical-figure}

(`failwith`, from Chapter 3, raises the exception `Failure` with the given message; here it marks a case that cannot occur, since `ins` never returns an empty tree.) A new node is created red. That keeps Invariant 2, since no path gains a black node, but it may violate Invariant 1 when the parent is red, too. `balance` repairs the violation one level higher, at the black grandparent. Its four cases are the four positions of a red child with a red grandchild:

- *left*: a red left child with a red left grandchild
- *top*: a red left child with a red right grandchild
- *bottom*: a red right child with a red left grandchild
- *right*: a red right child with a red right grandchild

The names are those of the code comments, and they say where each case is drawn in the figure. In each case the three elements involved are $x < y < z$ and the four subtrees hanging off them are `a`, `b`, `c`, `d` in left-to-right order. All four cases are rebuilt into the same *center* tree: the middle element `y` at the root, colored red, with black children `x` and `z` holding the four subtrees. The ordering is preserved, every path through the fragment still contains exactly one black node, and the red-red violation is gone. In terms of 2-3-4 trees, this is the split of a 4-node whose middle element moves up.

We can run the four cases. The subtrees are four distinct one-node trees, so the assertions also check that none of them is misplaced:

```ocaml env=rb
let () =
  let leaf k = T (B, E, k, E) in
  let a, b, c, d = leaf 1, leaf 3, leaf 5, leaf 7 in
  let x, y, z = 2, 4, 6 in
  let center = T (R, T (B,a,x,b), y, T (B,c,z,d)) in
  let rebuilt t = assert (balance t = center) in
  rebuilt (B, T (R, T (R,a,x,b), y, c), z, d);        (* left *)
  rebuilt (B, T (R, a, x, T (R,b,y,c)), z, d);        (* top *)
  rebuilt (B, a, x, T (R, T (R,b,y,c), z, d));        (* bottom *)
  rebuilt (B, a, x, T (R, b, y, T (R,c,z,d)))         (* right *)
```

The new red root `y` may in turn have a red parent. That violation is repaired by the call to `balance` one level further up, which is why `insert` calls `balance` after every recursive step. At the very top there is no further level, and the root is colored black. Every path starts at the root, so all paths gain the same number of black nodes (one or none) and Invariant 2 is kept.

The invariants can be checked by a function separate from the implementation. `check_red_black` verifies the ordering, the two invariants and the black root, and we run it after every insertion of three input sequences: ascending and descending, which ruin an unbalanced tree, and one with repetitions.

```ocaml env=rb
let check_red_black tree =
  let is_red = function T (R, _, _, _) -> true | _ -> false in
  (* The black height of a subtree, elements between lo and hi. *)
  let rec black_height lo hi = function
    | E -> 0
    | T (color, left, x, right) ->
        assert (match lo with None -> true | Some l -> l < x);
        assert (match hi with None -> true | Some h -> x < h);
        assert (color = B || not (is_red left || is_red right));
        let a = black_height lo (Some x) left in
        let b = black_height (Some x) hi right in
        assert (a = b);
        if color = B then a + 1 else a in
  assert (not (is_red tree));
  ignore (black_height None None tree)

let () =
  let rec test tree = function
    | [] -> tree
    | x :: xs ->
        let tree = insert x tree in
        check_red_black tree;
        test tree xs in
  let ascending = List.init 100 (fun i -> i) in
  let tree = test empty ascending in
  List.iter (fun x -> assert (member x tree)) ascending;
  assert (not (member 100 tree));
  ignore (test empty (List.init 100 (fun i -> 99 - i)));
  ignore (test empty [3; 1; 4; 1; 5; 9; 2; 6; 5])
```

### 4.14 Deleting from a Red-Black Tree

The red-black sets of Section 4.13 can grow and cannot shrink, so they do not implement `MAP` yet. This section adds what is missing: a value beside each key, and `remove`. The code is the library `projects/maps` in the book's repository, file `red_black.ml`, where it is compiled and tested (`dune runtest projects/maps`). The listings below are included from that file. The algorithm is Matt Might's, from the post cited at the start of Section 4.13.

#### From Sets to Maps

<!-- $MDX file=../projects/maps/red_black.ml,part=type -->
```ocaml
type color =
  | R | B                       (* The colors of a valid tree. *)
  | BB | NB                     (* Double and negative black: *)
                                (* only during removal. *)
type ('a, 'b) t =
  | E                           (* Empty, counts as black. *)
  | EE                          (* Double black empty. *)
  | T of color * ('a, 'b) t * ('a * 'b) * ('a, 'b) t
```

A node now holds a *binding*, a pair of a key and its value, and the tree is ordered by the keys. The colors `BB` and `NB` and the tree `EE` are new. They occur only while `remove` is running, and what they are for is the subject of this section. A finished tree is built from `R`, `B`, `E` and `T` alone.

`member` and `find` search the tree like their counterparts in Section 4.11. `balance` is word for word the function of Section 4.13: it never looked inside `x`, `y` and `z`, which are bindings now. `add` is `insert` with one change. When the key is already present, it replaces the value:

<!-- $MDX file=../projects/maps/red_black.ml,part=add -->
```ocaml
let add k v m =
  (* Like in unbalanced binary search tree,
     but fix violation above created node. *)
  let rec ins = function
    | E -> T (R, E, (k, v), E)
    | T (color, a, ((k2, _) as y), b) ->
        if k < k2 then balance (color, ins a, y, b)
        else if k > k2 then balance (color, a, y, ins b)
        else T (color, a, (k, v), b)   (* Replace the value. *)
    | EE -> failwith "add: impossible"
  in
  (* We could still have red-red violation at root,
     fixed by coloring it black. *)
  match ins m with
  | T (_, a, y, b) -> T (B, a, y, b)
  | E | EE -> failwith "add: impossible"
```

For the examples of this section we open the module and define three helpers. A node made by `node` carries its key, printed, as its value. `insert_all` adds keys in the order of a list.

```ocaml env=rbmap
open Maps.Red_black

let node color a k b = T (color, a, (k, string_of_int k), b)
let leaf color k = node color E k E

let insert_all keys =
  let rec go m = function
    | [] -> m
    | k :: keys -> go (add k (string_of_int k) m) keys in
  go empty keys
```

#### Why Deletion Is Harder

Insertion always adds a red node. That cannot disturb Invariant 2, and the one thing it can break, a red node with a red child, shows within a fragment of three nodes and is repaired there by `balance`.

Deletion takes a node away, and the node may be black. Take the smallest example. Which tree does inserting 1, 2, 3 produce?

```ocaml env=rbmap
let t3 = insert_all [1; 2; 3]
let () = assert (t3 = node B (leaf B 1) 2 (leaf B 3))
```

Three black nodes: the third insertion made a red-red pair, `balance` rebuilt it, and the root was colored black. Now remove 1. If we put `E` in its place and do nothing else, the paths into the left subtree pass one black node and the paths through 3 pass two, and Invariant 2 is broken.

Can a change near the removed node repair that? Look at what the result must be. A red-black tree with the two keys 2 and 3 is a black node with one red child; there is no other way to color two nodes. Its black height is 1, and the black height of `t3` is 2. So the repair has to take one black node off *every* path of the tree, including the paths through 3, which did not come near the removed leaf. No recoloring confined to the neighborhood of the removed node can do that in general. The fact "one black is missing below here" has to travel, possibly all the way to the root.

Might's method makes that fact part of the tree. Let every color have a *count*: red counts 0 and black counts 1, so that Invariant 2 says that all paths from the root to an empty tree have the same total count. Now add two colors that exist only during a removal: *double black* `BB`, which counts 2, and *negative black* `NB`, which counts $-1$. Add a second empty tree as well, the *double black empty tree* `EE`, which counts 1 where `E` counts 0. A black leaf that is removed is replaced by `EE`, and no path changes its count.

With this bookkeeping Invariant 2, read as a statement about counts, is never broken. What we get instead is a tree containing a color that must not stay. The rest of the algorithm moves that color upward without changing any count, until it can be removed. For `t3`:

```ocaml env=rbmap
let () =
  (* The black leaf 1 becomes the double black empty tree. *)
  assert (remove_root (leaf B 1) = EE);
  (* One black moves from both children of 2 to 2 itself. *)
  assert (bubble (B, EE, (2, "2"), leaf B 3)
          = node BB E 2 (leaf R 3));
  (* At the root, the double black becomes black. *)
  assert (remove 1 t3 = node B E 2 (leaf R 3))
```

![Removing 1 from the tree of three black nodes. The count of every path stays two while the double black moves from the leaf to the root; coloring the root black then lowers every path to one.](ch4-rb-remove-black-leaf.svg){.technical-figure}

The arithmetic on colors is two functions, "one black more" and "one black less", and `is_double` recognizes the two forms of a double black tree:

<!-- $MDX file=../projects/maps/red_black.ml,part=colors -->
```ocaml
let blacker = function               (* One black more. *)
  | NB -> R | R -> B | B -> BB
  | BB -> failwith "blacker: impossible"

let redder = function                (* One black less. *)
  | BB -> B | B -> R | R -> NB
  | NB -> failwith "redder: impossible"

let redder_tree = function           (* The same, for a tree. *)
  | EE -> E
  | T (color, a, x, b) -> T (redder color, a, x, b)
  | E -> failwith "redder_tree: impossible"

let is_double = function
  | EE | T (BB, _, _, _) -> true
  | E | T _ -> false
```

Three functions do the work: `remove_root`, `bubble` and `rebalance`. Each returns a tree that takes the place of a subtree of a valid tree, and for each we will check the same three promises:

1. *Counts.* Every path through the result has the count that the paths through the replaced subtree had.
2. *Colors.* The result contains no negative black and no red node with a red child. A double black can only be its root.
3. *Root.* The root of the result is red only if the root of the replaced subtree was red, and double black only if that root was black.

The third promise is what lets the level above go on. The parent of a red node is black, so a red result never ends up under a red parent. A double black result, if there is one, is handed to `bubble` one level up.

#### Removing a Node with at Most One Child

<!-- $MDX file=../projects/maps/red_black.ml,part=remove_root -->
```ocaml
let rec remove_root = function   (* Remove the root element. *)
  | T (R, E, _, E) -> E                  (* Red leaf. *)
  | T (B, E, _, E) -> EE                 (* Black leaf. *)
  | T (B, T (R, a, y, b), _, E)          (* Black node with *)
  | T (B, E, _, T (R, a, y, b)) ->       (* one red child. *)
      T (B, a, y, b)
  | T (color, (T _ as a), _, (T _ as b)) ->  (* Two children: *)
      let y, a = split_rightmost a in    (* take the largest *)
      bubble (color, a, y, b)            (* element on the left. *)
  | _ -> failwith "remove_root: impossible"
```

`remove_root m` removes the binding at the root of `m`. Leave its last case for the moment. The first three cases are the nodes with at most one child:

- *Red leaf.* It becomes `E`. The paths through it counted 0 below its parent and still do.
- *Black leaf.* It becomes `EE`. The paths counted 1 and still do; the result is double black, and its root was black.
- *Black node with one red child.* The child takes its place and is colored black. The paths counted 1, through the black node, and count 1 again, through the child.

![The three ways to remove a node that has at most one child. Each replacement counts as many blacks as the removed node did; only the black leaf leaves a color that has to be dealt with.](ch4-rb-remove-root.svg){.technical-figure}

A node with one child has no other shapes in a valid tree, which is why the final clause of `remove_root` can fail with "impossible". Suppose a node has an empty tree on one side. The paths to that side count nothing below the node, so the other side may not contain a black node. A child on the other side is therefore red. Its own children can be neither black, by the count, nor red, by Invariant 1, so they are empty. And the node itself is black, because a red node has no red child.

```ocaml env=rbmap
let () =
  assert (remove_root (leaf R 4) = E);
  assert (remove_root (node B E 3 (leaf R 4)) = leaf B 4);
  assert (remove_root (node B (leaf R 3) 4 E) = leaf B 3)
```

Inserting 1, 2, 3, 4 gives a tree in which both of these cases can be tried on a real path. Predict the two results:

```ocaml env=rbmap
let t4 = insert_all [1; 2; 3; 4]

let () =
  assert (t4 = node B (leaf B 1) 2 (node B E 3 (leaf R 4)));
  assert (remove 4 t4 = t3);                      (* Red leaf. *)
  assert (remove 3 t4 = node B (leaf B 1) 2 (leaf B 4))
```

#### A Node with Two Children

The last case of `remove_root` is the idea of Section 4.11. A node with two children is not removed; its binding is overwritten with the largest binding of its left subtree, and that binding's node is removed instead:

<!-- $MDX file=../projects/maps/red_black.ml,part=split_rightmost -->
```ocaml
and split_rightmost = function
  | T (_, _, y, E) as m ->               (* The largest node: *)
      y, remove_root m                   (* remove it. *)
  | T (color, a, x, b) ->
      let y, b = split_rightmost b in
      y, bubble (color, a, x, b)
  | E | EE -> raise Not_found
```

The largest node has no right child, so its removal is one of the three cases above. The ordering is kept for the reason given in Section 4.11. The difference lies in how the path is rebuilt. `BTree` put the nodes back with `T`. Here both `split_rightmost` and `remove_root` put them back with `bubble`, because the subtree that comes back may be double black.

Removing the root of `t3` shows it. The largest node on the left is the black leaf 1, which becomes `EE`; then 1 takes the place of 2, with a double black on its left:

```ocaml env=rbmap
let () =
  assert (split_rightmost (leaf B 1) = ((1, "1"), EE));
  assert (remove 2 t3 = node B E 1 (leaf R 3))
```

#### Moving a Double Black Up

<!-- $MDX file=../projects/maps/red_black.ml,part=bubble -->
```ocaml
let bubble (color, a, x, b) =
  if is_double a || is_double b then  (* A double black child: *)
    rebalance (blacker color,         (* one black more above, *)
               redder_tree a, x,      (* one black less in *)
               redder_tree b)         (* both children. *)
  else T (color, a, x, b)             (* Nothing to bubble. *)
```

`bubble (color, a, x, b)` builds the node `T (color, a, x, b)` when neither child is double black. Otherwise it takes one black from *both* children and gives one to the parent. Every path through the node passes the parent and exactly one of the children, so every count stays the same: that is the first promise. The double black child becomes an ordinary black node, or `E`.

What the step achieves depends on the colors of the parent and of the other child, the *sibling* of the double black. (The sibling is never empty: it counts as much as the double black does, which is at least 1.) There are three combinations, since a red parent has a black sibling:

- *Red parent.* The parent becomes black and the sibling red. No double black is left.
- *Black parent, black sibling.* The parent becomes double black and the sibling red. The double black is one level higher.
- *Black parent, red sibling.* The parent becomes double black and the sibling negative black.

![The three situations of bubble, before and after. The count of every path is unchanged; what changes is where the double black is, and in the third case a negative black appears below it.](ch4-rb-bubble.svg){.technical-figure}

In the first two combinations the sibling has turned red, and it may have a red child. In the third there is a negative black. So the recolored node is not built with `T`: it goes to `rebalance`, which is `balance` with more cases.

The tree for 1 to 5 has a red node, 4, with black children 3 and 5. Removing 3 puts `EE` under that red parent:

```ocaml env=rbmap
let t5 = insert_all [1; 2; 3; 4; 5]

let () =
  assert (t5 = node B (leaf B 1) 2
                 (node R (leaf B 3) 4 (leaf B 5)));
  assert (bubble (R, EE, (4, "4"), leaf B 5)
          = node B E 4 (leaf R 5));
  assert (remove 3 t5 = node B (leaf B 1) 2
                          (node B E 4 (leaf R 5)))
```

The second combination is the one we saw in `t3`, where the double black reached the root.

#### Ending a Double Black

<!-- $MDX file=../projects/maps/red_black.ml,part=rebalance -->
```ocaml
let rebalance = function     (* balance, extended for removal. *)
  | BB, T (R, T (R,a,x,b), y, c), z, d   (* Double black *)
  | BB, T (R, a, x, T (R,b,y,c)), z, d   (* above red-red: *)
  | BB, a, x, T (R, T (R,b,y,c), z, d)   (* left, top, *)
  | BB, a, x, T (R, b, y, T (R,c,z,d))   (* bottom, right, *)
      -> T (B, T (B,a,x,b), y, T (B,c,z,d))   (* black center. *)
  | BB, a, x, T (NB, T (B,b,y,c), z, (T (B,_,_,_) as d)) ->
      (* Negative right: *)
      T (B, T (B,a,x,b), y, balance (B, c, z, redder_tree d))
  | BB, T (NB, (T (B,_,_,_) as a), x, T (B,b,y,c)), z, d ->
      (* Negative left: *)
      T (B, balance (B, redder_tree a, x, b), y, T (B,c,z,d))
  | t -> balance t                       (* As for insertion. *)
```

**Double black above red-red.** The first four patterns are the four shapes of `balance`, under a double black node instead of a black one. `balance` would return the center tree with a red root; here the root is black. Count the blacks. Before, a path passes the double black node and then only red nodes of the fragment: 2. After, it passes the black root and one black child: 2. The double black has been used up, and the red-red pair is gone with it.

`t4` has this shape after its leaf 1 is removed: the sibling 3 is black with a red child 4, and `bubble` turns it red.

```ocaml env=rbmap
let () =
  assert (bubble (B, EE, (2, "2"), node B E 3 (leaf R 4))
          = node B (leaf B 2) 3 (leaf B 4));
  assert (remove 1 t4 = node B (leaf B 2) 3 (leaf B 4))
```

**Negative black.** A negative black node comes from a red sibling, and only from there. A red node has black children, and these are not empty here, because below the sibling the paths must still count at least 1. So a negative black node always sits under a double black parent and has two black nodes as children, which is what the two patterns for it require. In the pattern *negative right*, the fragment is rebuilt around `y`, the left child of the negative black `z`. The node `x` goes to the left of `y` and `z` to its right, both black, and the root of the subtree `d` is colored red.

![The two rewrites of rebalance that remove a double black. In the lower one the double black and the negative black cancel; the subtree d pays with a red root, and balance repairs a red-red pair if that creates one.](ch4-rb-rebalance.svg){.technical-figure}

The counts: a path into `a` passed the double black `x`, 2, and now passes the black `y` and the black `x`. A path into `b` or `c` passed `x`, `z` and `y`, that is $2 - 1 + 1$, and now passes two black nodes. A path into `d` passed `x`, `z` and the black root of `d`, again $2 - 1 + 1$, and now passes `y`, `z` and the red root of `d`: $1 + 1 + 0$. Both illegal colors are gone. The new red root of `d` may have a red child, and for that the right-hand part is built by `balance`.

`t5` is the smallest tree with this case: removing 1 leaves a double black whose sibling 4 is red.

```ocaml env=rbmap
let () =
  assert (bubble (B, EE, (2, "2"), node R (leaf B 3) 4 (leaf B 5))
          = node B (leaf B 2) 3 (node B E 4 (leaf R 5)));
  assert (remove 1 t5
          = node B (leaf B 2) 3 (node B E 4 (leaf R 5)))
```

With a sixth key, the subtree `d` is the node 5 with a red child 6, and the inner `balance` has work to do. It rebuilds `z = 4`, the red 5 and the red 6 into its center tree:

```ocaml env=rbmap
let () =
  let t6 = insert_all [1; 2; 3; 4; 5; 6] in
  let d = node B E 5 (leaf R 6) in
  assert (t6 = node B (leaf B 1) 2 (node R (leaf B 3) 4 d));
  assert (remove 1 t6
          = node B (leaf B 2) 3
              (node R (leaf B 4) 5 (leaf B 6)))
```

**Otherwise.** The final clause hands the node to `balance`. After the *red parent* combination the parent is black, and if the red sibling has a red child, `balance` rebuilds the fragment as it does after an insertion. Its center tree has a red root, which stands where a red node stood before, as the third promise demands. If nothing matches, the node is built as it is. In the *black parent, black sibling* combination that leaves a double black root, to be moved further by the next `bubble`.

#### The Whole Function

<!-- $MDX file=../projects/maps/red_black.ml,part=remove -->
```ocaml
let remove k m =
  (* Like in unbalanced binary search tree,
     but bubble a double black up the path. *)
  let rec del = function
    | E -> E                             (* k is not present. *)
    | T (_, _, (k2, _), _) as m when k = k2 -> remove_root m
    | T (color, a, ((k2, _) as x), b) when k < k2 ->
        bubble (color, del a, x, b)
    | T (color, a, x, b) -> bubble (color, a, x, del b)
    | EE -> failwith "remove: impossible"
  in
  (* A double black can reach the root:
     coloring it black removes one black from every path. *)
  match del m with
  | T (_, a, x, b) -> T (B, a, x, b)
  | E | EE -> E
```

`del` searches like `remove` in Section 4.11, and rebuilds the path with `bubble`. By the three promises, what `del` returns for the whole tree has every count unchanged and has no forbidden color, except that its root may be double black. The last step colors the root black. For a double black root that takes one black off every path at once, which is the nonlocal change that the example of `t3` showed to be unavoidable; it is the only place where the black height of a tree decreases. Removing an absent key rebuilds the path with nothing to bubble and returns an equal tree.

`bubble` and `rebalance` look at a bounded fragment of the tree and are called once per level of the path, so `remove` takes time proportional to the height, $O(\log n)$, like `add`.

#### A Full Map, Checked

The library seals the module with the signature, as `BTreeMap` sealed `BTree`. (`include` puts all components of a module into the current one.)

<!-- $MDX file=../projects/maps/red_black_map.ml,part=sealed -->
```ocaml
include (Red_black : Map_sig.MAP)
```

The invariant checker of Section 4.13, adapted to bindings, also rejects the three temporary colors. We run it after every step of a longer history: a hundred insertions, the removal of every second key, and then the removal of every key, present or not, in descending order.

```ocaml env=rbmap
let () =
  let keys = List.init 100 (fun i -> i) in
  let tree = insert_all keys in
  check_red_black tree;
  let rec remove_each m = function
    | [] -> m
    | k :: ks ->
        let m = remove k m in
        check_red_black m;
        assert (not (member k m));
        remove_each m ks in
  let evens = List.filter (fun k -> k mod 2 = 0) keys in
  let odd = remove_each tree evens in
  List.iter (fun k ->
    assert (member k odd = (k mod 2 = 1))) keys;
  assert (find 7 odd = "7");
  assert (remove_each odd (List.rev keys) = E)
```

The library's own tests go further: every order of inserting six keys followed by every order of removing them, and every `add` and `remove` on every valid tree of up to 14 keys.

Finally, the sealed module is a `MAP`, so the law suite of Section 4.12 applies to it unchanged:

```ocaml env=ch4
module Red_black_laws = Map_laws (Maps.Red_black_map)
let () = Red_black_laws.run ()
```

That makes four modules that satisfy one specification:

| Module | Representation | `member`, `find` | `add`, `remove` |
|--------|----------------|------------------|-----------------|
| `TrivialMap` | log of operations | $O(\text{operations})$ | $O(1)$ |
| `MyListMap` | list with unique keys | $O(n)$ | $O(n)$ |
| `BTreeMap` | search tree | $O(h)$, with $h$ up to $n$ | $O(h)$ |
| `Red_black_map` | red-black tree | $O(\log n)$ | $O(\log n)$ |

The axioms of Section 4.8 cannot tell the four apart, and neither can a client, because the signature hides the representations. What differs is cost, and the invariants that secure the cost: unique keys, the ordering, the two color invariants. Those are not visible through the interface. `Map_laws` would be just as satisfied with a red-black tree whose colors were wrong; it takes `check_red_black`, which looks at the representation, to notice.

### 4.15 Exercises

#### Exercise 1: Type Equation Solving

**Practice.** Derive the equations and solve them to find the type for:

```ocaml env=ex
let cadr l = List.hd (List.tl l) in
cadr (1::2::[]), cadr (true::false::[])
```

in environment $\Gamma = \{ \text{List.hd} : \forall \alpha . \alpha \ \text{list} \rightarrow \alpha ; \text{List.tl} : \forall \alpha . \alpha \ \text{list} \rightarrow \alpha \ \text{list} \}$. You can take "shortcuts" if it is too many equations to write down.

#### Exercise 2: Equations with and without Solutions

**Practice.** Derive the type of `fun f g x -> f (g x)` by the method of Section 4.1. Then write down the equations for `fun f -> f f` and for `fun x -> (x + 1, x ^ "!")`, and explain for each how solving fails. Why can no recursive equation such as $\gamma = \gamma \rightarrow \delta$ be solved by a finite type?

#### Exercise 3: Unification

**Project.** *Terms* $t_1, t_2, \ldots \in T(\Sigma, X)$ are built out of variables $x, y, \ldots \in X$ and function symbols $f, g, \ldots \in \Sigma$ the way you build values out of functions:

- $X \subset T(\Sigma, X)$: variables are terms; $X$ is usually an infinite set,
- for terms $t_1, \ldots, t_n \in T(\Sigma, X)$ and a function symbol $f \in \Sigma_n$ of arity $n$, $f(t_1, \ldots, t_n) \in T(\Sigma, X)$: bigger terms arise from applying function symbols to smaller terms; $\Sigma = \dot{\cup}_n \Sigma_n$ is called a signature.

In OCaml, we can define terms as `type term = V of string | T of string * term list`, where for example `V "x"` is the variable $x$ and `T ("f", [V "x"; V "y"])` is the term $f(x, y)$. Types are terms, with type constructors such as $\rightarrow$ and $\text{list}$ as the function symbols.

By *substitutions* $\sigma, \rho, \ldots$ we mean finite sets of variable-term pairs, which we can write as $\{x_1 \mapsto t_1, \ldots, x_k \mapsto t_k\}$ or $[x_1 := t_1; \ldots; x_k := t_k]$, but also functions from terms to terms $\sigma : T(\Sigma, X) \rightarrow T(\Sigma, X)$ related to the pairs as follows: if $\sigma = \{x_1 \mapsto t_1, \ldots, x_k \mapsto t_k\}$, then

- $\sigma(x_i) = t_i$ for $x_i \in \{x_1, \ldots, x_k\}$,
- $\sigma(x) = x$ for $x \in X \setminus \{x_1, \ldots, x_k\}$,
- $\sigma(f(t_1, \ldots, t_n)) = f(\sigma(t_1), \ldots, \sigma(t_n))$.

In OCaml, we can define substitutions $\sigma$ as `type subst = (string * term) list`, together with a function `apply : subst -> term -> term` which computes $\sigma(\cdot)$.

We say that a substitution $\sigma$ is *more general* than all substitutions $\rho \circ \sigma$, where $(\rho \circ \sigma)(x) = \rho(\sigma(x))$. In type inference, we are interested in most general solutions: the less general type judgement $\texttt{List.hd} : \text{int list} \rightarrow \text{int}$, although valid, is less useful than $\texttt{List.hd} : \forall \alpha . \alpha \ \text{list} \rightarrow \alpha$, because it limits the usage of `List.hd`.

A *unification problem* is a finite set of equations $S = \{s_1 =^? t_1, \ldots, s_n =^? t_n\}$, which we can also write as $s_1 \doteq t_1 \wedge \ldots \wedge s_n \doteq t_n$. A solution, or *unifier* of $S$, is a substitution $\sigma$ such that $\sigma(s_i) = \sigma(t_i)$ for $i = 1, \ldots, n$. A *most general unifier*, or *MGU*, is a most general such substitution.

A substitution is *idempotent* when $\sigma = \sigma \circ \sigma$. If $\sigma = \{x_1 \mapsto t_1, \ldots, x_k \mapsto t_k\}$, then $\sigma$ is idempotent exactly when no $t_i$ contains any of the variables $\{x_1, \ldots, x_k\}$.

1. Implement an algorithm that, given a set of equations represented as a list of pairs of terms, computes an idempotent most general unifier of the equations. Your tests should show that it rejects a clash of function symbols, a mismatch of arities, and an equation that fails the occurs check, and that every result is idempotent.

2. (*) (Ex. 4.22 in Franz Baader and Tobias Nipkow, "Term Rewriting and All That", p. 82.) Modify the implementation of unification to achieve linear space complexity by working with what could be called iterated substitutions. For example, the solution to $\{x =^? f(y), y =^? g(z), z =^? a\}$ should be represented as the variable-term pairs $(x, f(y)), (y, g(z)), (z, a)$. (Hint: iterated substitutions should be unfolded lazily, i.e. only so far that either a non-variable term or the end of the instantiation chain is found.)

3. Use your unifier to infer types for the expressions of Section 4.1: variables, `fun` and application. Keep the unknowns of one use of a polymorphic name distinct from those of another use. Compare your results with `Inference.infer` of Section 4.3.

4. The library of Section 4.3 has a conditional where the rules have pattern matching. Add to a copy of it an expression form for `match` with constructor patterns, and a clause of `generate` that follows the rules for patterns and clauses. Test it on `fun l -> match l with [] -> 0 | x :: tl -> x`.

#### Exercise 4: The Size of a Sequence

**Practice.** Write `size : 'a seq -> int` for the sequences of Section 4.4, in time proportional to the number of constructors rather than to the number of elements. Why does it need a polymorphic-recursion annotation? Then write `to_list : 'a seq -> 'a list`. Hint: generalize to a function that also takes `'a -> 'b list`.

#### Exercise 5: Typed Pairs

**Practice.** Extend the type `exp` of Section 4.5 with pairs:

```ocaml env=ex
type _ exp =
  | Number : float -> float exp
  | Add : float exp * float exp -> float exp
  | Less : float exp * float exp -> bool exp
  | If : bool exp * 'a exp * 'a exp -> 'a exp
  | Pair : 'a exp * 'b exp -> ('a * 'b) exp
  | Fst : ('a * 'b) exp -> 'a exp
  | Snd : ('a * 'b) exp -> 'b exp
```

1. Extend `eval`. For each new clause, say which equation about `a` the checker assumes.
2. Which type variable of `Fst` is existential? Which constructors can build a `float exp` now, and what happens to the pair of functions `eval_float` and `eval_bool`?
3. Add `Equal : 'a exp * 'a exp -> bool exp`, evaluated with OCaml's polymorphic `=`. What may `eval` do with the two values it gets, and what may it not do?

#### Exercise 6: Clauses as Constraints

**Proof.** Using the clause rule for GADTs of Section 4.5, write down the constraints for the clauses `Less (e1, e2) -> eval e1 < eval e2` and `If (condition, yes, no) -> ...` of `eval`, each asked for $a \ \text{exp} \rightarrow a$, and show that they hold for every $a$. Mark the equations that are solved by choosing an unknown and those that follow from a premise. Then write the constraint for the clause `Printable (value, print) -> value` asked for $\text{printable} \rightarrow \tau_2$, and show that no $\tau_2$ satisfies it.

#### Exercise 7: Lists That Know Their Length

**Practice.** An index does not have to be the type of anything stored. Here it counts:

```ocaml env=ex
type zero = Zero
type 'n succ = Succ of 'n

type (_, _) vec =
  | Nil : ('a, zero) vec
  | Cons : 'a * ('a, 'n) vec -> ('a, 'n succ) vec
```

1. What is the type of `Cons (1, Cons (2, Nil))`?
2. Write `head : ('a, 'n succ) vec -> 'a` without a clause for `Nil` and without a warning. Why is `head Nil` a type error and not an exception?
3. Write `zip`, which pairs up the elements of two vectors of the same length, with the type `(a, n) vec -> (b, n) vec -> (a * b, n) vec`. Which pairs of constructors need no clause, and which annotation does the function need?
4. Try to write `filter : ('a -> bool) -> ('a, 'n) vec -> ('a, 'n) vec`. What goes wrong, and which construction of Section 4.5 gives the function a type?

#### Exercise 8: Empty Types by Index

**Experiment.**

1. Define `type (_, _) eq = Refl : ('a, 'a) eq`. For which types $\tau_1$ and $\tau_2$ does the type $(\tau_1, \tau_2) \ \text{eq}$ have a value? Write `cast : (a, b) eq -> a -> b`, and write a function of type `(float, bool) eq -> 'a` whose only clause is a refutation.
2. The type `string exp` has no values either. Prove it, by induction on the size of an expression. Then ask OCaml, with `let no_strings : string exp -> 'a = function _ -> .`, and read its answer. Which step of your proof does the checker not take?

#### Exercise 9: Describing More Types

**Project.** Extend the checker of Section 4.5 to the pairs of Exercise 5. The description of an index becomes recursive:

```ocaml env=ex
type _ ty =
  | Float_ty : float ty
  | Bool_ty : bool ty
  | Pair_ty : 'a ty * 'b ty -> ('a * 'b) ty
```

There are now infinitely many indices, so `check` can no longer list the combinations for the two branches of a conditional. With the type `eq` of Exercise 8, write `same : a ty -> b ty -> (a, b) eq option`, which compares two descriptions and returns evidence when they describe the same type. Use it in `check` for `UIf` and for `Equal`. Extend `show` and `erase`, and test that `check (erase e)` gives back `e` for expressions of several indices.

#### Exercise 10: Algebraic Specifications and Junk

**Practice.**

1. What does it mean that an implementation has junk (as an algebraic structure for a given signature)? Is it bad?
2. Define a monomorphic algebraic specification (other than, but similar to, $\text{nat}_p$ or $\text{string}_p$) for some useful data type.
3. Discuss an example of a (monomorphic) algebraic specification where it would be useful to drop some axioms (giving up monomorphicity) to allow more efficient implementations.

#### Exercise 11: Map Specification Audit

**Practice.**

1. `CounterexampleListMap` violates one axiom of the map specification, as the text showed. Go through the remaining axioms: which hold, and which others fail? Here is the definition of `List.remove_assoc`; `compare a x` equals `0` if and only if `a = x`.

   ```ocaml env=ex
   let rec remove_assoc x = function
     | [] -> []
     | (a, b as pair) :: l ->
         if compare a x = 0 then l
         else pair :: remove_assoc x l
   ```

   Then repair the module in two different ways, changing only `add` or only `remove`. Instantiate `Map_laws` with each repair, and state its invariant and the cost of its operations.

2. Trick question: what is the computational complexity of `CounterexampleListMap` or `TrivialMap`?

3. (*) The implementation `MyListMap` is inefficient: it performs a lot of copying and is not tail-recursive. Optimize it (without changing the type definition).

4. Add (and specify) $\text{isEmpty} : (\alpha, \beta) \ \text{map} \rightarrow \text{bool}$ to the example algebraic specification of maps without increasing the burden on its implementations (i.e. without affecting implementations of other operations). Hint: equational reasoning might be not enough; consider an equivalence relation $\approx$ meaning "have the same keys", defined and used just in the axioms of the specification.

#### Exercise 12: Deletion Preserves the Ordering

**Proof.** Show that `BTreeMap.remove` preserves the binary-search ordering invariant. In the two-child case, explain why the left child of the rightmost node must be retained and why it may be put in that node's place.

#### Exercise 13: The Smallest Counterexample

**Experiment.** Add a deliberate bug to one of the map implementations and find the shortest sequence of operations on which `Map_laws` fails. Report the operation sequence, not the internal nodes. Can you plant a bug that the suite misses? What would you add to the suite to catch it?

#### Exercise 14: Queue ADT Design

**Project.** Design an algebraic specification and write a signature for first-in-first-out queues, with the removing operation typed `take : 'a t -> ('a * 'a t) option`. Provide two implementations: one straightforward using a list, and another one using two lists: one for freshly added elements providing efficient queueing of new elements, and a "reversed" one for efficient popping of old elements. Write a law functor for your signature and run both implementations through it. For the two-list queue, distinguish the worst-case cost of a single operation from the cost averaged over a sequence of operations.

#### Exercise 15: Partial Associativity

**Proof.** Prove that bounded-string concatenation is associative including its failure cases: for all $r, s, t$, either both sides of $r \hat{\ } (s \hat{\ } t) = (r \hat{\ } s) \hat{\ } t$ fail or both succeed with the same string. Hint: if the sum of the three lengths is below the bound, both intermediate sums are too; otherwise both complete expressions fail.

#### Exercise 16: Set ADT Design

**Project.** Design an algebraic specification and write a signature for sets. Provide two implementations: one straightforward using a list, and another one using a map into the unit type. To allow for a more complete specification of sets here, augment the maps ADT with generally useful operations that you find necessary or convenient for a map-based implementation of sets.

#### Exercise 17: Efficient Set Operations

**Practice.**

1. (Ex. 2.2 in Chris Okasaki, "Purely Functional Data Structures") In the worst case, `member` performs approximately $2d$ comparisons, where $d$ is the depth of the tree. Rewrite `member` to take no more than $d + 1$ comparisons by keeping track of a candidate element that *might* be equal to the query element (say, the last element for which $<$ returned false) and checking for equality only when you hit the bottom of the tree.

2. (Ex. 3.10 in Chris Okasaki, "Purely Functional Data Structures") The `balance` function currently performs several unnecessary tests: when e.g. `ins` recurses on the left child, there are no violations on the right child.
   - Split `balance` into `lbalance` and `rbalance` that test for violations of the left resp. right child only. Replace calls to `balance` appropriately.
   - One of the remaining tests on grandchildren is also unnecessary. Rewrite `ins` so that it never tests the color of nodes not on the search path.

   Run `check_red_black` on your versions.

#### Exercise 18: Maps with an Explicit Ordering

**Project.** Write a functor that takes a module with a key type and a comparison function, and returns a binary-search-tree map for those keys. State the contract the comparison must satisfy (a total order) and show what goes wrong when it does not. Adapt the law suite, and test it with a key type that is not `int`.

#### Exercise 19: AVL Map Implementation

**Project.** (*) Implement maps (i.e. write a module for the map signature) based on AVL trees. See `http://en.wikipedia.org/wiki/AVL_tree`. Check your module with `Map_laws`, and write an invariant checker in the style of `check_red_black`.

#### Exercise 20: Deleting by Hand

**Practice.** Inserting 1 to 7 in ascending order gives a red-black tree of seven black nodes.

1. Remove 4 by hand with the functions of Section 4.14. For each call of `remove_root`, `bubble` and `rebalance`, name the case that applies and draw the tree it returns. Check your result against `Maps.Red_black.remove`.
2. Find a tree and a key for which the *negative left* case of `rebalance` applies. Hint: insert 5, 4, 3, 2, 1.
3. Removing a key never increases the black height. For which trees does it decrease, and at which point of `remove` does that happen?

#### Exercise 21: An Invisible Bug

**Experiment.** In a copy of `projects/maps/red_black.ml`, change `is_double` so that it answers `false` for `EE`.

1. Find the shortest sequence of `add` and `remove` after which `check_red_black` fails.
2. Run `Map_laws` on the broken module. Does it fail? Explain the answer from the definitions of `member` and `find` and from the histories that the suite tries. Then find the shortest history on which an operation of the broken module raises an exception, and extend the suite so that it finds this history.
3. Change `add` and `remove` in your copy so that they treat `EE` like `E`. Does any operation answer wrongly now? Which invariant is lost, and what can that cost a client who never sees the tree?

**Selected answer (11.1, the repairs).** Replace an existing binding on insertion, or remove *all* matching bindings on removal. The first repair maintains a unique-key invariant, and it is `MyListMap`. The second allows duplicate keys inside the list and still meets the lookup and removal axioms, because `find` and `member` only ever see the newest binding of a key and `remove` leaves none behind. Under observational equality both are legitimate, different representations.
