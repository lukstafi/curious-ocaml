## Chapter 3: Computation

![Chapter 3 illustration](Curious_OCaml-chapter_3.jpg){.chapter-image}

*Evaluation, recursion, and machines*

**Prerequisites:** functions, variants and pattern matching from Chapters 1 and 2.
**Route:** Part I. Chapter 4 relies on the exceptions, references and `result`
type of this chapter, and the optional Chapter 5 on its reduction rules.
Chapter 6 will express the evaluator below as a fold and differentiate its
expressions a third way, by automatic differentiation; Chapter 7 will parse and
extend the language.

A program's result is only one part of its behavior. Which subexpression is computed first? What remains to be done when a recursive call returns, and where is that remaining work kept? This chapter answers these questions twice. First on paper: *reduction semantics* describes computation as rewriting an expression, step by step, until only a value is left. Then in code: we write an evaluator for a small expression language and change the way it stores its pending work (on the call stack, in an accumulator, in a continuation function, and finally in an explicit stack of frames) without changing what it computes.

**In this chapter, you will:**

- Build functions out of functions with composition, and tell composition from a pipeline
- Evaluate programs by hand with reduction rules
- Use exceptions and mutable state, the first two effects, and say what each adds to those rules
- Write an evaluator, a printer and a symbolic differentiator for one small expression language
- Recognize tail calls and use accumulators, knowing what they save and what they do not
- Convert a recursive function to continuation-passing style (CPS), and its continuations to a data structure

**References:**

- "Using, Understanding and Unraveling the OCaml Language" by Didier Rémy, Chapter 1
- "The OCaml system" manual, the tutorial part, Chapter 1

### 3.1 Function Composition

Large functions are assembled from small ones, and the simplest way to assemble two functions is to feed the result of one into the other. Mathematics writes this as

$$
(f \circ g)(x) = f(g(x))
$$

Read it from right to left: $g$ is applied first, then $f$ is applied to its result. The function written on the left runs last, which is why this is sometimes called *backward* composition. Functional languages define it in one line:

| Language | Definition |
|----------|-----------|
| Math | $(f \circ g)(x) = f(g(x))$ |
| OCaml | `let compose f g x = f (g x)` |
| F# | `let (<<) f g x = f (g x)` |
| Haskell | `(.) f g = \x -> f (g x)` |

Many programmers prefer the mirror image, *forward* composition, in which the functions appear in the order they run and data flows in reading order:

| Language | Definition |
|----------|-----------|
| OCaml | `let compose_forward f g x = g (f x)` |
| F# | `let (>>) f g x = g (f x)` |

OCaml's standard library provides backward composition as `Fun.compose`. In this book we also give both directions infix names:

```ocaml env=ch3
let compose f g x = f (g x)
let (-|) f g x = f (g x)        (* backward: g runs first *)
let (|-) f g x = g (f x)        (* forward: f runs first *)
```

Here is the same two-stage function, "add one, then convert to a string", written four ways:

```ocaml env=ch3
let describe = string_of_int -| (+) 1
let describe' = (+) 1 |- string_of_int
let () =
  assert (describe 3 = "4");
  assert (describe' 3 = "4");
  assert (Fun.compose string_of_int ((+) 1) 3 = "4");
  assert ((3 |> (+) 1 |> string_of_int) = "4")
```

![The same two stages, drawn twice. Composition encloses them in a new function, describe, and runs nothing; the pipeline pushes the value 3 through them at once and is the string "4".](ch3-composition-pipeline.svg){.technical-figure}

The last line uses the **pipeline** operator `|>`, which is related but different: `x |> f |> g` means `g (f x)`. Composition builds a function and applies nothing yet; a pipeline starts from a value and applies each stage at once. `describe` is a function we can pass around; `3 |> (+) 1 |> string_of_int` is just the string `"4"`.

Composition needs fewer parentheses than nested application and makes the stages visible. In Chapter 2 we built the isomorphism `iso1` from three small steps as `step3r (step2r (step1r t))`. With forward composition its definition is

```text
let iso1 = step1r |- step2r |- step3r
```

and its inverse undoes the steps in the opposite order, which backward composition lets us write in the same left-to-right order of names:

```text
let iso2 = step1l -| step2l -| step3l
```

#### Partial Application

These definitions rely on **partial application** from Chapter 2: supplying fewer arguments than a function expects yields a function waiting for the rest. `(+) 1` has received one of the two integers that `(+)` needs, so it is a function that adds one to its argument.

The composition operators are themselves partially applied in the examples above. `(|-)` is defined with *three* parameters: two functions `f` and `g`, and a value `x`. In `step1r |- step2r` it receives only the two functions, and the result still waits for `x`.

Before reading on, work out the type: if `f : 'a -> 'b` and `g : 'b -> 'c`, what is the type of `f |- g`? The toplevel confirms that composition cancels the middle type:

```ocaml env=ch3
# (|-);;
- : ('a -> 'b) -> ('b -> 'c) -> 'a -> 'c = <fun>
```

#### Iterated Composition: `power`

If we can compose two functions, we can compose a function with itself any number of times:

$$
f^n(x) := \underbrace{(f \circ \cdots \circ f)}_{n \text{ times}}(x)
$$

So $f^0$ is the identity function, $f^1 = f$, $f^2 = f \circ f$, and so on. The recursive definition follows the equation $f^n = f \circ f^{n-1}$:

```ocaml env=ch3
let rec power f n =
  if n <= 0 then (fun x -> x) else f -| power f (n-1)
```

Note what `power f 3` returns: not a number but the function `f -| (f -| (f -| (fun x -> x)))`, built before any argument arrives.

With `power` we can define addition from the successor function, and multiplication from addition:

```ocaml env=ch3
let add n = power ((+) 1) n        (* add one, n times *)
let mult k n = power ((+) k) n 0   (* add k to 0, n times *)
let () =
  assert (add 5 7 = 12);
  assert (mult 3 4 = 12)
```

`add 5 7` computes $7 + 1 + 1 + 1 + 1 + 1$, and `mult 3 4` computes $0 + 3 + 3 + 3 + 3$. Nobody would implement arithmetic this way, but the definitions show how much a higher-order function such as `power` can express.

#### Numerical Derivative

A more practical use of `power` is to compute higher-order derivatives. We start with a numerical approximation of the derivative, the finite difference $\frac{f(x + dx) - f(x)}{dx}$:

```ocaml env=ch3
let derivative dx f = fun x -> (f (x +. dx) -. f x) /. dx
```

The explicit `fun x -> ...` stresses that `derivative dx f` is a function: `derivative dx` transforms a function `f` into (an approximation of) its derivative function. OCaml's curried syntax lets us write the same definition more compactly:

```ocaml env=ch3
let derivative dx f x = (f (x +. dx) -. f x) /. dx
```

**OCaml's numeric operators.** The type of `(+)` is `int -> int -> int`, so `+` cannot be used with `float` values. The floating-point operators carry a dot: `+.`, `-.`, `*.`, and `/.`. There are no implicit conversions between the two kinds of numbers; use `float_of_int` and `int_of_float` when you need one.

Because `derivative dx` maps functions to functions, it can be composed with itself. The third derivative of sine is `derivative dx` applied three times:

```ocaml env=ch3
let pi = 4.0 *. atan 1.0
let sin''' = power (derivative 1e-5) 3 sin
let () = assert (abs_float (sin''' pi -. 1.0) < 1e-3)
```

Mathematically the third derivative of $\sin$ is $-\cos$, and $-\cos(\pi) = 1$. The computed value is close to 1 but not equal to it, for two different reasons. The finite difference is only an approximation of the limit, with an error that shrinks as `dx` does. And `f (x +. dx) -. f x` subtracts two nearly equal floating-point numbers, so the rounding error left in the difference is then *divided* by the small `dx`, once per derivative. A smaller `dx` is therefore not automatically better (Exercise 11). Floating-point numbers are not the real numbers; we will meet this distinction again when we simplify expressions in Section 3.5.

### 3.2 Reduction Semantics

We have been writing OCaml programs and observing their results without saying precisely how those results are computed. **Reduction semantics** (a form of *operational semantics*) describes computation as a series of rewriting steps that transform an expression until it becomes a final value, much as we simplify $(1 + 2) \cdot 3$ to $3 \cdot 3$ and then to $9$ in school arithmetic.

A handful of rewrite rules is enough to predict what a program computes, to see why some programs never finish, and to count the steps and the space a computation needs. The same rules, turned into code, will become the evaluators of Sections 3.4–3.8.

#### Expressions

Programs consist of **expressions**. Here is the grammar of expressions for a simplified OCaml:

| | | |
|:--|:--|:--|
| $a \; ::=$ | $x$ | variables |
| $\quad \mid$ | `fun` $x$ `->` $a$ | (defined) functions |
| $\quad \mid$ | $a \; a$ | applications |
| $\quad \mid$ | $C^0$ | value constructors of arity 0 |
| $\quad \mid$ | $C^n(a, \ldots, a)$ | value constructors of arity $n$ |
| $\quad \mid$ | $f^n$ | built-in values (primitives) of arity $n$ |
| $\quad \mid$ | `let` $x$ `=` $a$ `in` $a$ | name bindings (local definitions) |
| $\quad \mid$ | `match` $a$ `with` $p$ `->` $a$ $\mid \cdots \mid$ $p$ `->` $a$ | pattern matching |
| $p \; ::=$ | $x$ | pattern variables |
| $\quad \mid$ | $(p, \ldots, p)$ | tuple patterns |
| $\quad \mid$ | $C^0$ | variant patterns of arity 0 |
| $\quad \mid$ | $C^n(p, \ldots, p)$ | variant patterns of arity $n$ |

**Arity** means how many arguments something requires. For a constructor it is the number of components the constructor holds; for a primitive it is the number of arguments needed before it can compute a result; for a tuple pattern it is the length of the tuple.

Familiar OCaml notation fits this grammar once we remove some syntactic sugar:

- Number literals, `true`, `false` and `[]` are constructors of arity 0; a tuple `(a, b)` is built by a constructor of arity 2.
- An infix operator is a primitive of arity 2: `x + 1` is the application `(+) x 1`.
- `fun x y -> a` abbreviates `fun x -> fun y -> a`, and `let f x = a in b` abbreviates `let f = fun x -> a in b`.
- `if a then b else c` abbreviates `match a with true -> b | false -> c`.

**Constructor notation.** OCaml constructors can have several arguments. As in Chapter 2, `C of int * string` declares two arguments, whereas `C of (int * string)` declares one tuple argument. Both are written `C (1, "one")` when constructing a value. The rules below use an explicit arity, as in $C^3(a_1,a_2,a_3)$.

#### Values

Expressions evaluate to **values**: expressions that cannot be reduced further, the final answers of computation.

$$
\begin{array}{lcll}
v & := & \texttt{fun } x \texttt{ -> } a & \text{(defined) functions} \\
  & |  & C^n(v_1, \ldots, v_n) & \text{constructed values} \\
  & |  & f^n \; v_1 \; \cdots \; v_k & k < n \text{ (partially applied primitives)}
\end{array}
$$

A function is a value: `fun x -> x + 1` has nothing to compute until it is applied, even though its body contains an addition. Constructed values such as `Some 42` or `(1, 2, 3)` are values when all their components are. A partially applied primitive such as `(+) 3` is also a value: it has received one argument and can do nothing until the second arrives.

#### Scope and Substitution

Every variable occurrence refers to a *binder*: a `fun x ->`, a `let x = ... in`, or a variable in a pattern. The part of the program where a binder is visible is its **scope**. The scope of `x` in `fun x -> a` is the body `a`. The scope of `x` in `let x = a1 in a2` is `a2` only; an `x` inside `a1` refers to some outer binding. A binder with the same name as an outer one **shadows** it, within its own scope and nowhere else:

```ocaml env=ch3
let () =
  let x = 2 in
  (* the inner x is 3; the last x is the outer one, 2 *)
  let y = (let x = x + 1 in x * x) + x in
  assert (y = 11)
```

Scope in OCaml is *lexical*: which binder a name refers to is fixed by the program text, not by the moment the code runs. A function keeps using the bindings that were visible where it was written.

```ocaml env=ch3
let () =
  let x = 1 in
  let f y = x + y in   (* this x is the one bound just above *)
  let x = 10 in        (* a new variable with the same name *)
  assert (f 1 = 2 && x = 10)
```

An occurrence of $x$ in an expression $a$ is **free** if no binder for $x$ inside $a$ encloses it. In `(let x = x + 1 in x * x) + x`, the first and the last occurrence of `x` are free; the two in `x * x` are bound by the inner `let`.

The central operation of reduction is **substitution**. We write $a[x := v]$ for the expression $a$ with every *free* occurrence of $x$ replaced by $v$. For example, `(x + x * y)[x := 3]` is `3 + 3 * y`, and

```text
((let x = x + 1 in x * x) + x)[x := 2]
  =  (let x = 2 + 1 in x * x) + 2
```

The bound occurrences stay as they are: they refer to the inner `x`, whatever the outer one is.

One more precaution is needed when the substituted expression itself has free variables. Replacing `x` by `y` in `fun y -> x + y` must not produce `fun y -> y + y`, in which the binder has *captured* a variable that used to refer to something outside. Substitution is therefore **capture-avoiding**: bound variables are renamed first when necessary, giving `fun y' -> y + y'`. When we run a complete program with the rules below, every substituted value is closed (it has no free variables), so no renaming is needed. Renaming does matter as soon as we rewrite program *fragments*; we will see it happen in Section 3.4.

**Implementation note.** Substitution is the specification, not the implementation. OCaml does not copy $v$ into every place where $x$ occurs; it keeps the value once and records the binding in an *environment* which the code consults. Section 3.4 implements both views and checks that they agree.

#### Reduction Rules

Computation proceeds by finding a reducible expression, a **redex**, and rewriting it. We write $e_1 \rightsquigarrow e_2$ for "$e_1$ reduces to $e_2$ in one step" and $e_1 \rightsquigarrow^* e_2$ for "in zero or more steps".

**Function application (beta reduction):**
$$
(\texttt{fun } x \texttt{ -> } a) \; v \rightsquigarrow a[x := v]
$$

To apply a function `fun x -> a` to a value $v$, substitute $v$ for the parameter $x$ in the body $a$. The name "beta reduction" comes from the lambda calculus of the optional Chapter 5. For example, `(fun x -> x + 1) 5` $\rightsquigarrow$ `5 + 1` $\rightsquigarrow$ `6`.

**Let binding:**
$$
\texttt{let } x = v \texttt{ in } a \rightsquigarrow a[x := v]
$$

Once the bound expression has become a value $v$, substitute it into the body. The rule has the same right-hand side as beta reduction: `let x = e in a` computes the same result as `(fun x -> a) e`.

**Primitive application:**
$$
f^n \; v_1 \; \cdots \; v_n \rightsquigarrow f(v_1, \ldots, v_n)
$$

When a primitive has received all $n$ arguments, it computes its result; $f(v_1, \ldots, v_n)$ denotes the result of the built-in operation. For example, `(+) 2 3` $\rightsquigarrow$ `5`.

**Pattern matching with a variable pattern:**
$$
\texttt{match } v \texttt{ with } x \texttt{ -> } a \texttt{ | } \cdots \rightsquigarrow a[x := v]
$$

A variable pattern always matches and binds the whole value.

**Pattern matching with a non-matching constructor:**
$$
\frac{C_1 \neq C_2}{\begin{array}{c}\texttt{match } C_1^n(v_1, \ldots, v_n) \texttt{ with } C_2^k(p_1, \ldots, p_k) \texttt{ -> } a \texttt{ | } pm \\ \rightsquigarrow \texttt{match } C_1^n(v_1, \ldots, v_n) \texttt{ with } pm\end{array}}
$$

If the constructor of the value ($C_1$) differs from the constructor of the pattern ($C_2$), drop this branch and continue with the remaining ones ($pm$). This is how cases are tried from top to bottom.

**Pattern matching with a matching constructor:**
$$
\texttt{match } C_1^n(v_1, \ldots, v_n) \texttt{ with } C_1^n(x_1, \ldots, x_n) \texttt{ -> } a \texttt{ | } \cdots \rightsquigarrow a[x_1 := v_1; \ldots; x_n := v_n]
$$

If the constructors agree, substitute the components of the value for the pattern variables. For example, `match Some 42 with Some x -> x + 1 | None -> 0` reduces to `42 + 1`. For $n = 0$ the value is a constant constructor such as `None` or `[]` and there is nothing to substitute. We omit the rules for nested patterns.

#### Rule Variables

The rules are written with *metavariables*, placeholders that stand for pieces of program text:

- $x$ matches any variable name (`foo`, `n`, `result`)
- $a, a_1, \ldots, a_n$ match any expression
- $v, v_1, \ldots, v_n$ match any *value*

To apply a rule, find what each metavariable must stand for so that the left-hand side becomes your expression; the right-hand side, with the same choices, is the result. To apply beta reduction to `(fun n -> n * 2) 5`:

1. Match `fun x -> a` with `fun n -> n * 2`: $x$ is `n` and $a$ is `n * 2`.
2. Match $v$ with `5`.
3. The right-hand side $a[x := v]$ is `(n * 2)[n := 5]`, that is `5 * 2`.

#### Evaluation Context Rules

The rules so far apply only when the arguments are already values. In `(fun x -> x + 1) (2 + 3)` the argument `2 + 3` is not a value, so beta reduction does not apply yet. We need rules saying that a step may happen inside a subexpression. If $a_i \rightsquigarrow a_i'$, then:

$$
\begin{array}{lcl}
a_1 \; a_2 & \rightsquigarrow & a_1' \; a_2 \\
a_1 \; a_2 & \rightsquigarrow & a_1 \; a_2' \\
C^n(a_1, \ldots, a_i, \ldots, a_n) & \rightsquigarrow & C^n(a_1, \ldots, a_i', \ldots, a_n) \\
\texttt{let } x = a_1 \texttt{ in } a_2 & \rightsquigarrow & \texttt{let } x = a_1' \texttt{ in } a_2 \\
\texttt{match } a_1 \texttt{ with } pm & \rightsquigarrow & \texttt{match } a_1' \texttt{ with } pm
\end{array}
$$

These rules say *where* reduction may happen:

- In an application, either the function part or the argument part may take a step.
- In a constructor application, any argument may.
- In `let x = a1 in a2`, only the bound expression $a_1$ may. There is no rule for reducing inside $a_2$: the body waits for the substitution.
- In a `match`, only the scrutinee (the expression being matched) may; the branches wait.

There is also no rule for reducing under `fun`. Together with the requirement that arguments be values before beta reduction applies, this makes the language **strict** (call-by-value): arguments are computed before the call, and a function body is not touched until the function is called.

**Evaluation order.** The rules allow a choice when both parts of an application can take a step. So does OCaml: the language does not specify in which order a function and its arguments are evaluated, and current compilers happen to evaluate arguments from right to left. For expressions without effects the choice cannot change the result. When it could, as with printing or exceptions (Section 3.3 has an example), fix the order yourself with `let`, whose rule leaves no choice: `let a = e1 in let b = e2 in f a b` evaluates `e1` first. In the derivations below we always reduce the leftmost available redex.

#### The `fix` Primitive

The grammar has no `let rec`. To keep the semantics small we explain recursion with one extra primitive, `fix`:

$$
\texttt{let rec } f \; x = e_1 \texttt{ in } e_2 \equiv \texttt{let } f = \texttt{fix (fun } f \; x \texttt{ -> } e_1 \texttt{) in } e_2
$$

The argument of `fix` is the function body with the recursive name `f` turned into an ordinary parameter. `fix` is a *fixpoint combinator*: its job is to supply, for that parameter, the recursive function itself. Its reduction rule does exactly that:

$$
\texttt{fix}^2 \; v_1 \; v_2 \rightsquigarrow v_1 \; (\texttt{fix}^2 \; v_1) \; v_2
$$

1. `fix` is a primitive of arity 2: it does nothing until it has two arguments, the function $v_1$ and the argument $v_2$ of the recursive function.
2. Then it unrolls one level of recursion: it calls $v_1$ with `fix v1` (standing for "the recursive function itself") and with $v_2$.
3. Because the arity is 2, `fix v1` is a *partially applied primitive*, and those are values. It is not expanded again until $v_1$ applies it to an argument, that is, until the program makes a recursive call.

Point 3 is what keeps `fix` from looping. If `fix v1` were expanded eagerly, the expansion would never end.

`fix` is not an OCaml primitive. We can define it in OCaml, using the very feature it explains:

```ocaml env=ch3
let fix f =
  let rec self x = f self x in
  self

let factorial =
  fix (fun fact n -> match n with 0 -> 1 | m -> m * fact (m - 1))
let () = assert (factorial 2 = 2 && factorial 5 = 120)
```

#### Derivations by Hand

The way to learn these rules is to use them. In each example below, cover the derivation, reduce the expression yourself, then compare. We write `~>` for $\rightsquigarrow$ and name the rule used on the right: `let`, `fix`, `apply` for function application, the operator itself for the application of a primitive, and `variable`, `differ` and `match` for the three pattern-matching rules (a variable pattern, constructors that differ, constructors that match).

**A local function.** Start with `let double x = x + x in double 3`. Removing the sugar gives a `let` whose bound expression is a `fun`, already a value:

```text
   let double = fun x -> x + x in double 3
~> (fun x -> x + x) 3                               let
~> 3 + 3                                            apply
~> 6                                                (+)
```

**A function taking a function.** In `(fun f -> fun x -> f (f x)) (fun y -> y + 1) 0`, application associates to the left, so the first redex is the application of the leftmost function to `fun y -> y + 1`:

```text
   (fun f -> fun x -> f (f x)) (fun y -> y + 1) 0
~> (fun x -> (fun y -> y + 1) ((fun y -> y + 1) x)) 0   apply
~> (fun y -> y + 1) ((fun y -> y + 1) 0)                apply
~> (fun y -> y + 1) (0 + 1)                             apply
~> (fun y -> y + 1) 1                                   (+)
~> 1 + 1                                                apply
~> 2                                                    (+)
```

After the first step the body of `fun x -> ...` contains two applications, but nothing happens there until `x` is supplied: we do not reduce under `fun`. In the third line the outer application has to wait as well, because its argument is not yet a value; the context rule lets the inner application go first.

**A recursive function.** Let `F` abbreviate the argument of `fix` in the definition of `factorial` above:

```text
F  =  fun fact -> fun n ->
        match n with 0 -> 1 | m -> m * fact (m - 1)
```

so that `factorial` is `fix F`. Here is the complete computation of `factorial 2`. It is long; follow at least the first six steps, which make one full turn of the recursion.

```text
   fix F 2
~> F (fix F) 2                                          fix
~> (fun n -> match n with 0 -> 1
                        | m -> m * fix F (m - 1)) 2     apply
~> match 2 with 0 -> 1 | m -> m * fix F (m - 1)         apply
~> match 2 with m -> m * fix F (m - 1)                  differ
~> 2 * fix F (2 - 1)                                    variable
~> 2 * fix F 1                                          (-)
~> 2 * F (fix F) 1                                      fix
~> 2 * (fun n -> match n with ...) 1                    apply
~> 2 * (match 1 with 0 -> 1 | m -> m * fix F (m - 1))   apply
~> 2 * (match 1 with m -> m * fix F (m - 1))            differ
~> 2 * (1 * fix F (1 - 1))                              variable
~> 2 * (1 * fix F 0)                                    (-)
~> 2 * (1 * F (fix F) 0)                                fix
~> 2 * (1 * (fun n -> match n with ...) 0)              apply
~> 2 * (1 * (match 0 with 0 -> 1 | m -> ...))           apply
~> 2 * (1 * 1)                                          match
~> 2 * 1                                                (*)
~> 2                                                    (*)
```

Three things are worth checking in this derivation.

- In the second step `fix F` is substituted for `fact` unexpanded. It is a value, as point 3 above promised, and it is expanded only when it meets its argument (steps 7 and 13).
- `fix F (2 - 1)` is not a `fix` redex until `2 - 1` has been reduced to the value `1`.
- Each line is the *whole* state of the computation; there is no hidden memory. The multiplications that cannot happen yet pile up on the left: `2 * ...`, then `2 * (1 * ...)`. This surrounding part, the expression with a hole where the current redex sits, is the work that remains after the recursive call returns. The rest of the chapter is about ways to store it.

![The nineteen lines of the derivation of factorial 2, from left to right. A multiplication starts waiting when its recursive call starts and is performed when that call has a value, so the pending work grows by one layer per call and then shrinks again.](ch3-factorial-pending-work.svg){.technical-figure}

### 3.3 Effects: Exceptions and Mutable State

Under the rules of Section 3.2 an expression does one thing: it reduces, and if the reduction ends, it ends in a value. Two facts followed from this, and we used both without comment. A name can be replaced by the value it is bound to; the `let` rule does nothing else. And when an expression has two redexes, the result does not depend on which of them is reduced first.

OCaml also has expressions that do something besides producing a value. What they do is called an **effect**. Printing a line is an effect. This section introduces the two effects that the rest of the book relies on. An **exception** ends a computation without a value. **Mutable state** lets one expression change what a later expression will read. Each of them breaks one of the two facts above, and each needs an addition to the reduction rules. We need both soon: the evaluator of Section 3.4 raises an exception when a variable has no value, and Chapter 4 uses mutable cells to explain a rule of type inference.

#### Raising an Exception

What should `7 / 0` reduce to? The rule for primitives replaces `(/) 7 0` by the result of the built-in operation, and integer division by zero has no result.

```ocaml env=ch3
# 7 / 0;;
Exception: Division_by_zero.
```

The computation has ended, and not in a value. We say that the division **raised** the exception `Division_by_zero`.

An exception is itself a value, of the built-in type `exn`. This type is a variant like those of Chapter 2, with one difference: its list of constructors is open. An `exception` declaration adds a constructor to it, with arguments or without, and `raise e` raises the exception `e`.

Our running example is a price list: a list of pairs, each an item's name and its price. The function `price` searches the list, and raises when the item is not there:

```ocaml env=ch3
exception Unknown of string

let rec price item = function
  | [] -> raise (Unknown item)
  | (name, p) :: rest ->
    if name = item then p else price item rest

let prices = ["tea", 3; "milk", 2]
```

Decide what the two calls below do before reading the answers.

```ocaml env=ch3
# price "milk" prices;;
- : int = 2
# price "kiwi" prices;;
Exception: Unknown "kiwi".
```

One branch of `price` raises and the other returns a price, yet all branches of a `match` must have the same type. Chapter 1 explained why this is accepted: `raise e` never returns, so the type checker lets it stand where a result of any type is expected.

```ocaml env=ch3
# raise;;
- : exn -> 'a = <fun>
# price;;
- : string -> (string * 'a) list -> 'a = <fun>
```

The type of `price` does not mention `Unknown`. Chapter 1 warned that effects fall outside the reading of programs as proofs, and here the warning becomes concrete. Read as a proposition, the type claims an `'a` for every list of pairs, even for the empty list, which contains none. The type of a function that may raise promises less than it seems to: *if* the call returns, the result has the stated type. It does not promise that the call returns, and it does not say which exceptions may come instead. We can even ask `price` for a value of the empty type of Chapter 1:

```ocaml env=ch3
type void = |
```

```ocaml env=ch3
# (price "kiwi" [] : void);;
Exception: Unknown "kiwi".
```

The type checker accepted the annotation, or nothing would have run. No value of type `void` appeared, because there is none.

#### Handling an Exception

An exception that nobody handles ends the whole program. The expression `try e with p -> h` *handles* exceptions raised by `e`:

- If `e` reduces to a value, that value is the value of the `try`, and the handler `h` is not used.
- If `e` raises an exception that matches the pattern `p`, the value of the `try` is the value of `h`.
- If `e` raises an exception that does not match, the `try` raises the same exception.

A handler can have several cases, written like those of a `match`. Since a `try` produces either the value of `e` or the value of a handler, the two must have the same type.

```ocaml env=ch3
let price_or_zero item =
  try price item prices with Unknown _ -> 0
```

Predict `price_or_zero "tea"` and `price_or_zero "kiwi"`, and then the result of handling `Unknown` around a division by zero.

```ocaml env=ch3
let () =
  assert (price_or_zero "tea" = 3);
  assert (price_or_zero "kiwi" = 0)
```

```ocaml env=ch3
# try 7 / 0 with Unknown _ -> 0;;
Exception: Division_by_zero.
```

A `try` returns the value of `e` unchanged. Often we want to continue in one way with the value and in another way after a failure. For this, a `match` may list `exception` cases among its ordinary ones:

```ocaml env=ch3
let offer item =
  match price item prices with
  | p -> item ^ " costs " ^ string_of_int p
  | exception Unknown name -> "no " ^ name ^ " today"

let () =
  assert (offer "tea" = "tea costs 3");
  assert (offer "kiwi" = "no kiwi today")
```

An `exception` case handles what the scrutinee `price item prices` raises, and nothing else: an exception raised inside a branch is not caught by the cases next to it. With `try`, the handler would have to enclose the string concatenation too, which is more than we mean to protect.

#### Exceptions in the Reduction Rules

Follow the division by zero through a larger expression, using the rules of Section 3.2 and one new idea: a `raise` discards whatever surrounds it.

```text
   1 + 2 * (7 / 0)
~> 1 + 2 * raise Division_by_zero        (/)
~> 1 + raise Division_by_zero            propagate
~> raise Division_by_zero                propagate
```

In Section 3.2 an expression had two possible fates: it reduced to a value, or its reduction went on forever. There is now a third. Writing $v$ for an exception value, an expression may reduce to $\texttt{raise } v$, which is a final state as a value is. The rules gain three parts.

**A primitive may raise.** The result of applying a primitive is a value or a `raise`: $\texttt{7 / 0} \rightsquigarrow \texttt{raise Division\_by\_zero}$.

**A raise propagates.** Each evaluation context rule of Section 3.2 named a place where a subexpression may take a step. For each of them there is a propagation rule: a $\texttt{raise } v$ in that place replaces the whole expression.

$$
\begin{array}{lcl}
(\texttt{raise } v) \; a_2 & \rightsquigarrow & \texttt{raise } v \\
a_1 \; (\texttt{raise } v) & \rightsquigarrow & \texttt{raise } v \\
C^n(a_1, \ldots, \texttt{raise } v, \ldots, a_n) & \rightsquigarrow & \texttt{raise } v \\
\texttt{let } x = \texttt{raise } v \texttt{ in } a_2 & \rightsquigarrow & \texttt{raise } v \\
\texttt{match raise } v \texttt{ with } pm & \rightsquigarrow & \texttt{raise } v
\end{array}
$$

The derivation above used the second rule twice: `2 * raise ...` is the application of `(*) 2` to a `raise`. Where Section 3.2 has no context rule, there is no propagation rule either. A `raise` under a `fun`, in the body of a `let` or in a branch of a `match` is not being evaluated, and it does nothing until reduction brings it into one of the places above:

```ocaml env=ch3
let () = assert ((fun _ -> 1) (fun () -> 7 / 0) = 1)
```

**A handler stops the propagation.** `try` has a context rule, so that the protected expression can be reduced, and no propagation rule. In its place are the two rules that end a `try`:

$$
\begin{array}{lcll}
\texttt{try } a \texttt{ with } pm & \rightsquigarrow & \texttt{try } a' \texttt{ with } pm & \text{if } a \rightsquigarrow a' \\
\texttt{try } v \texttt{ with } pm & \rightsquigarrow & v & \\
\texttt{try raise } v \texttt{ with } pm & \rightsquigarrow & \texttt{match } v \texttt{ with } pm \texttt{ | } x \texttt{ -> raise } x &
\end{array}
$$

The last rule gives the exception value to the cases of the handler as an ordinary `match` would, with one more case at the end: if no pattern matches, the exception is raised again, now outside the `try`.

Now a recursive function, so that pending work builds up before the exception arrives. `total` adds up the prices of a list of items:

```ocaml env=ch3
let rec total = function
  | [] -> 0
  | item :: rest ->
    let p = price item prices in
    p + total rest

let basket = ["tea"; "milk"; "kiwi"; "tea"]
```

What is `try total basket with Unknown _ -> -1`? Reduce it by hand before reading on; `"kiwi"` is the third item. We write `~>*` for several steps at once and abbreviate the handler after the first line.

```text
    try total ["tea"; "milk"; "kiwi"; "tea"] with Unknown _ -> -1
~>* try 3 + total ["milk"; "kiwi"; "tea"] with ...
~>* try 3 + (2 + total ["kiwi"; "tea"]) with ...
~>* try 3 + (2 + (let p = price "kiwi" prices in
                  p + total ["tea"])) with ...
~>* try 3 + (2 + (let p = raise (Unknown "kiwi") in
                  p + total ["tea"])) with ...
~>  try 3 + (2 + raise (Unknown "kiwi")) with ...     propagate
~>  try 3 + raise (Unknown "kiwi") with ...           propagate
~>  try raise (Unknown "kiwi") with Unknown _ -> -1   propagate
~>* -1                                                handle
```

```ocaml env=ch3
let () =
  assert ((try total basket with Unknown _ -> -1) = -1);
  assert (total ["tea"; "milk"; "tea"] = 8)
```

Three observations about this derivation.

- When the price of `"kiwi"` was asked for, three layers of pending work surrounded the call: the addition `3 + ...`, the addition `2 + ...`, and the `let` waiting for `p`. In the derivation of `factorial 2`, the pending multiplications were performed one by one as values came back. Here the `raise` removes the layers one by one, innermost first, and none of them is performed.
- `total ["tea"]`, the rest of the basket, was never started. It sat in the body of the discarded `let`.
- Neither `total` nor `price` contains a `try`. The exception left both and passed through the pending work of three calls to a handler written by their caller. The scope of a variable is lexical, fixed by the program text. The handler of an exception is found *dynamically*: it is the innermost `try` among the contexts that surround the `raise` at the moment it happens.

![The nine states of the derivation, from top to bottom, cut into layers. Each waiting layer lasts from the call that created it to the state in which the raise passes it. No layer is performed, and the rest of the basket is never started.](ch3-exception-unwinding.svg){.technical-figure}

Section 3.5 will show that a running program keeps its pending work on a stack. Discarding it layer by layer, as the last steps of the derivation do, is called *unwinding* the stack.

#### Evaluation Order Becomes Visible

Section 3.2 remarked that the context rules allow a choice when both parts of an application can take a step, and that OCaml does not specify the choice either. Without effects nobody could tell. Now consider an addition whose two operands both raise:

```text
price "kiwi" prices + price "plum" prices
```

The propagation rules apply to whichever operand raises first. So the rules predict `Unknown "kiwi"` or `Unknown "plum"`, and do not say which. The toplevel currently answers:

```ocaml env=ch3
# price "kiwi" prices + price "plum" prices;;
Exception: Unknown "plum".
```

The right operand was evaluated first. This is what the present compiler does and not something the language promises, so a program must not rely on it. The remedy is the one Section 3.2 gave. `let` has a single context rule, for the bound expression, so a chain of `let`s fixes the order:

```ocaml env=ch3
let first_failure =
  match
    let a = price "kiwi" prices in
    let b = price "plum" prices in
    a + b
  with
  | _ -> "none"
  | exception Unknown name -> name

let () = assert (first_failure = "kiwi")
```

`total` was written this way on purpose: its `let` asks for the price of the first item before the recursive call can start. With `price item prices + total rest` in its place, the shape of the derivation above would depend on the compiler, and so would the exception reported for a basket with two unknown items. The evaluator of Section 3.4 uses the same pattern to give its language a left-to-right order.

#### Exceptions, `option` or `result`?

An exception is one of three ways for a function to say that it has no ordinary result. The other two put the failure into the result, where the type shows it.

The first is the `option` type of Chapter 2. The standard library's `List.assoc_opt` is our `price` with that interface. The second is the predefined type `result`:

```text
type ('a, 'e) result = Ok of 'a | Error of 'e
```

It is the two-way choice of Chapter 2 with names that say which side is the failure, and `Error` carries a description of what went wrong.

```ocaml env=ch3
let price_opt item = List.assoc_opt item prices

let price_res item =
  match price_opt item with
  | Some p -> Ok p
  | None -> Error ("no price for " ^ item)
```

```ocaml env=ch3
# price_opt;;
- : string -> int option = <fun>
# price_res;;
- : string -> (int, string) result = <fun>
# price_res "kiwi";;
- : (int, string) result = Error "no price for kiwi"
```

These types say what the type of `price` kept silent about, and they make the caller act on it: the only way to the integer is a `match`, and the `match` must also say what happens for `None` or `Error`. The cost appears where a failure is merely passed on. Here is `total` again, over `price_opt`:

```ocaml env=ch3
let rec total_opt = function
  | [] -> Some 0
  | item :: rest ->
    match price_opt item with
    | None -> None
    | Some p ->
      match total_opt rest with
      | None -> None
      | Some t -> Some (p + t)

let () =
  assert (total_opt ["tea"; "milk"; "tea"] = Some 8);
  assert (total_opt basket = None)
```

Each `None -> None` line is a propagation rule written out by hand, at a place that an exception would have passed without a trace in the code. (Chapter 9 shows how to write such plumbing once and reuse it.)

Which interface a function should have depends on what a failure means to its caller.

- **`option`**: the absence of a result is an ordinary answer, and there is nothing to explain. "Is this key in the table?" has two honest answers.
- **`result`**: a failure is an ordinary answer, and the caller will want the reason, for instance to show it to the person who typed the input.
- **An exception**: the failure means that an *invariant* is broken, a condition the program relies on at this point, such as "the divisor is not zero" or "every item in a basket has a price". The immediate caller usually has nothing useful to do about it, and the computation should not go on with made-up data.

The same event can be of either kind. If a basket comes straight from a customer, an unknown item is an ordinary answer, and `total_opt` has the right interface. If every basket is checked against the price list when it is built, an unknown item inside `total` means that our own program is wrong. Then the exception is the right choice: no caller should have to write a case for something that cannot happen, and if it happens anyway, the program stops at the place of the error.

The standard library often offers both interfaces: `List.assoc` raises `Not_found` where `List.assoc_opt` returns `None`, and `int_of_string` raises `Failure` where `int_of_string_opt` returns `None`. Some exceptions are predefined for broken invariants. `invalid_arg msg` raises `Invalid_argument msg`, to reject an argument outside a function's contract; `failwith msg` raises `Failure msg`; and an `assert` whose condition is false raises `Assert_failure`. Converting between the interfaces takes one line, and belongs at the boundary where the meaning of the failure changes:

```ocaml env=ch3
let () =
  let to_option item =
    try Some (price item prices) with Unknown _ -> None in
  assert (to_option "tea" = price_opt "tea");
  assert (to_option "kiwi" = price_opt "kiwi");
  assert (int_of_string_opt "twelve" = None);
  assert ((try int_of_string "twelve" with Failure _ -> 0) = 0);
  assert (try assert (1 > 2); false with Assert_failure _ -> true)
```

The opposite conversion, from `None` to a `raise`, is the first thing the evaluator of Section 3.4 does.

#### References: Cells That Change

Until now a name stood for one value for as long as it was in scope, and computing meant building new values from old ones. A **reference** is a value that points to a *cell*: a place that holds one value at a time and whose content can be replaced.

```ocaml env=ch3
# let cell = ref 5;;
val cell : int ref = {contents = 5}
# !cell;;
- : int = 5
# cell := !cell - 2;;
- : unit = ()
# !cell;;
- : int = 3
```

There are three operations. `ref v` makes a new cell containing `v` and returns a reference to it. `!r` reads the present content of the cell that `r` points to. `r := v` replaces the content with `v`. The name `cell` has not changed its meaning: it is bound to the same reference in all four phrases. What changed is the content of the cell. The types say that a cell holds values of one type for as long as it exists:

```ocaml env=ch3
# ref;;
- : 'a -> 'a ref = <fun>
# (!);;
- : 'a ref -> 'a = <fun>
# (:=);;
- : 'a ref -> 'a -> unit = <fun>
```

**Sequencing.** An assignment is evaluated for what it does and has nothing to return. Its type is `unit`, the type of Chapter 1 whose single value is `()`. To do one thing after another we write `a; b`: evaluate `a`, drop its value, which should be `()`, then evaluate `b`, whose value is the value of the whole. It abbreviates `let () = a in b`, so its order is that of `let`: `a` comes first, and there is no choice.

```ocaml env=ch3
let () =
  let sold = ref 0 in
  sold := !sold + 2;
  sold := !sold + 1;
  assert (!sold = 3)
```

This is the `;` that has stood between our `assert`s since Chapter 1; an `assert` that holds returns `()` as well. In a language without effects `a; b` would be pointless, since `a` could do nothing.

**Mutable fields and arrays.** The toplevel printed the reference as `{contents = 5}`. A reference is a record with one field, and the field is declared `mutable`, which allows assigning to it with `<-`:

```text
type 'a ref = { mutable contents : 'a }
```

So `!r` is `r.contents`, and `r := v` is `r.contents <- v`. Our own records can have mutable fields next to ordinary ones:

```ocaml env=ch3
type shelf = { label : string; mutable stock : int }

let () =
  let shelf = { label = "tea"; stock = 5 } in
  shelf.stock <- shelf.stock - 2;
  assert (shelf = { label = "tea"; stock = 3 });
  let r = ref 1 in
  r.contents <- r.contents + 1;
  assert (!r = 2)
```

An **array** is a row of cells of one type, numbered from 0. `[|10; 20; 30|]` creates one, `a.(i)` reads cell `i`, and `a.(i) <- v` assigns to it. The length is fixed at creation. An index outside the array is a broken invariant in the sense above, and it raises `Invalid_argument`:

```ocaml env=ch3
let () =
  let a = [|10; 20; 30|] in
  a.(1) <- a.(0) + a.(2);
  assert (a = [|10; 40; 30|]);
  assert (try a.(3) = 0 with Invalid_argument _ -> true)
```

#### Substitution Is Not Enough

Here is a program of two lines. Its value is 1: the cell is created with 0, changed to 1, and read.

```text
let r = ref 0 in
r := 1; !r
```

Now apply the `let` rule of Section 3.2 as if `ref 0` could be substituted for `r` like any other definition. The result is `ref 0 := 1; !(ref 0)`. Predict its value.

```ocaml env=ch3
let () =
  assert ((let r = ref 0 in r := 1; !r) = 1);
  assert ((ref 0 := 1; !(ref 0)) = 0)
```

The second program makes two cells, assigns to the first and reads the second. Replacing a name by its definition changed the answer, which could not happen in Section 3.2. Two things went wrong. `ref 0` is not a value: evaluating it *does* something, and doing it twice is not the same as doing it once. And even with a single cell, `!r` has no value of its own: it is 0 before the assignment and 1 after it. The expression alone no longer determines the result.

The repair keeps substitution and adds what is missing. The state of a computation becomes a pair: the expression, and beside it a **store**, a table from *locations* to values. A location is the address of a cell. We write locations as $\ell_1, \ell_2, \ldots$ in rules and as `loc1`, `loc2` in derivations; a location is a value. Three rules use the store, written $\sigma$:

$$
\begin{array}{lcll}
\langle \texttt{ref } v,\ \sigma \rangle & \rightsquigarrow & \langle \ell,\ \sigma[\ell \mapsto v] \rangle & \text{where } \ell \text{ is not in } \sigma \\
\langle \texttt{!}\ell,\ \sigma \rangle & \rightsquigarrow & \langle \sigma(\ell),\ \sigma \rangle & \\
\langle \ell \texttt{ := } v,\ \sigma \rangle & \rightsquigarrow & \langle \texttt{()},\ \sigma[\ell \mapsto v] \rangle &
\end{array}
$$

`ref v` chooses an unused location, records `v` there, and reduces to the location. `!` looks a location up. `:=` changes the entry and reduces to `()`. Every rule of Section 3.2 still applies, to the expression, and leaves the store as it is. That includes the `let` rule. What it substitutes for `r` is now a location, and copying a location does not copy a cell:

```text
   let r = ref 0 in r := 1; !r        store: empty
~> let r = loc1 in r := 1; !r         loc1 = 0        ref
~> loc1 := 1; !loc1                   loc1 = 0        let
~> (); !loc1                          loc1 = 1        :=
~> !loc1                              loc1 = 1        ;
~> 1                                  loc1 = 1        !
```

In Section 3.2 each line of a derivation was the whole state of the computation. Now the expression is half of it, and the order of the steps matters for a second reason: a read returns what the last write before it stored.

#### Aliasing

The store explains a situation that immutable values do not have. Predict the assertions below from the rules: `let b = a` substitutes a location, and each `ref 1` makes a new cell. The operator `=` compares contents; `==` asks whether two references are the same location.

```ocaml env=ch3
let () =
  let a = ref 1 in
  let b = a in        (* the same location as a *)
  let c = ref 1 in    (* a new cell with equal content *)
  assert (a == b && a = c && not (a == c));
  b := 2;
  assert (!a = 2 && !b = 2 && !c = 1);
  assert (a == b && a <> c)
```

`a` and `b` are **aliases**: two names for one cell. The assignment was made through `b`, and the next read through `a` returns what it stored. `c` had the same content and was equal to `a` under `=`, yet it was a different cell from the start, and the assignment made that visible.

![The store before and after b := 2. The names a and b hold the same location, so a read through a returns what was assigned through b. The name c holds another location, whose content was equal only until the assignment.](ch3-store-aliasing.svg){.technical-figure}

Aliasing is the reason why state makes programs harder to reason about. What we know about an immutable value stays true for as long as its name is in scope. What we know about `!a` can be changed by an assignment anywhere in the program, through any alias, in a line that does not mention `a`.

#### A Counter and a Memo Table

State is easiest to live with when it is small and enclosed. Two examples show the pattern.

**A counter.** `make_counter` returns a function that counts its own calls. (`incr n` is the library's name for `n := !n + 1`.)

```ocaml env=ch3
let make_counter () =
  let n = ref 0 in
  fun () -> incr n; !n
```

Nothing is reduced under a `fun`, so the `ref 0` in the body of `make_counter` is evaluated once per call of `make_counter`: every counter gets a cell of its own. The function that is returned holds the location of that cell. No other code can reach the cell, because `n` is not in scope anywhere else. What do two counters return when one is called twice and the other once?

```ocaml env=ch3
let () =
  let next = make_counter () in
  let other = make_counter () in
  let a = next () in
  let b = next () in
  let c = other () in
  assert ((a, b, c) = (1, 2, 1));
  assert (next () <> next ())
```

The last line shows what was lost. `next ()` and `next ()` are the same expression with different values, so `next` is not a function in the sense of mathematics, and the three `let`s before it are there to fix the order of the calls.

A counter can check what we have so far only read off a derivation. The derivation of `total basket` claimed that the exception spared the fourth item its lookup. Count the lookups:

```ocaml env=ch3
let () =
  let lookups = ref 0 in
  let rec counted = function
    | [] -> 0
    | item :: rest ->
      incr lookups;
      let p = price item prices in
      p + counted rest in
  assert ((try counted basket with Unknown _ -> -1) = -1);
  assert (!lookups = 3)
```

**A memo table.** A counter also shows wasted work. Here it counts the calls of the recursive Fibonacci function:

```ocaml env=ch3
let calls = ref 0

let rec fib n =
  incr calls;
  if n < 2 then n else fib (n - 1) + fib (n - 2)

let () =
  assert (fib 20 = 6765);
  assert (!calls = 21891)
```

`fib 20` has 21 different subproblems, `fib 0` to `fib 20`, and it computed them 21891 times altogether. A **memo table** stores each result when it is first computed and answers later calls from the table. The standard library's `Hashtbl` is a mutable table from keys to values: `Hashtbl.create 16` makes an empty one (the number is only an initial size), `Hashtbl.add table k v` records `v` under the key `k`, and `Hashtbl.find_opt table k` returns `Some v` or `None`. A missing key is an ordinary answer here; it is the answer we expect the first time.

```ocaml env=ch3
let computed = ref 0
let table : (int, int) Hashtbl.t = Hashtbl.create 16

let rec fib_memo n =
  match Hashtbl.find_opt table n with
  | Some v -> v
  | None ->
    incr computed;
    let v =
      if n < 2 then n
      else fib_memo (n - 1) + fib_memo (n - 2) in
    Hashtbl.add table n v;
    v
```

How often is the `None` branch taken by `fib_memo 20`? By a second call `fib_memo 20`? By `fib_memo 22` after that?

```ocaml env=ch3
let () =
  assert (fib_memo 20 = 6765 && !computed = 21);
  assert (fib_memo 20 = 6765 && !computed = 21);
  assert (fib_memo 22 = 17711 && !computed = 23)
```

A caller of `fib_memo` cannot tell that there is a table, except by the time the call takes: the same argument gives the same result whatever the table holds. That is the kind of state this book uses most, an effect that stays inside. It is correct only because `fib` has no effects of its own. A memo table around `next` would return 1 forever.

#### What an Exception Leaves Behind

The two effects meet in one rule of thumb: an exception discards pending work, and it does not undo assignments. In the store model, propagation changes the expression and leaves the store as it is.

Some work must not be discarded. A file that was opened has to be closed whether the code that uses it returns or raises. For this the library has `Fun.protect ~finally:f work`, which calls `work ()` and afterwards calls `f ()` in both cases; Chapter 8 uses it to close files. Predict the log at the end of the following program, where each note is put in front of the earlier ones.

```ocaml env=ch3
let () =
  let log = ref [] in
  let note s = log := s :: !log in
  let result =
    try
      Fun.protect ~finally:(fun () -> note "closed") (fun () ->
        note "opened";
        total basket)
    with Unknown _ -> -1 in
  assert (result = -1);
  assert (!log = ["closed"; "opened"])
```

The note `"opened"` was made before the `raise` and is still in the log after it. The note `"closed"` was made while the exception was on its way to the handler.

#### Why This Book Stays Mostly Pure

An expression without effects is called **pure**. Pure code is what the rules of Section 3.2 describe without any addition: a pure expression can be replaced by its value, tested without preparing a store, and evaluated in any order. This book therefore uses effects sparingly: exceptions for broken invariants such as an unbound variable, and state in small enclosed places such as a counter. State comes back as a subject of its own in Part III: as the cell in which a lazy value remembers its result (Chapter 8), as a store passed along without mutation (Chapter 9), as an effect interpreted by a handler (Chapter 10), and as the changing inputs of incremental and reactive programs (Chapters 11 and 12).

### 3.4 One Language, with a Specified Order

Rewriting by hand is slow and error-prone, so we now make evaluation itself a program. Full OCaml is too large to interpret in one chapter. We take a language small enough to read in one sitting, with numbers, named variables, four binary operations and local bindings, and we will use the same language again in Chapters 6, 7 and 13.

#### Syntax

An expression of the language is a value of an OCaml variant type, exactly the kind of tree Chapter 2 taught us to define:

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

`Binary (Add, a, b)` stands for `a + b`, and `Let (x, a, b)` for `let x = a in b`. `apply` gives the four primitives their meaning: they are OCaml's floating-point operations. In particular, division by zero does not raise an exception as the integer division of Section 3.3 did; it produces an infinity or NaN ("not a number").

An **environment** records the values of variables as a list of `(name, value)` pairs, and `lookup` finds the first pair with a given name. It is the `price` function of Section 3.3, with the change of interface made in plain sight. `List.assoc_opt` reports a missing key as `None`, an ordinary answer for a list. For the evaluator a variable with no binding is a broken invariant, since the environment is supposed to give a value to every free variable of the program, so `lookup` turns `None` into the exception `Unbound`, which carries the name of the variable. The exception also keeps failure cases out of the evaluators below; Exercise 17 writes one that returns a `result`.

The definitions of this language (the syntax above, and below the evaluators `eval` and `eval_cps` and the machine) come from the module `projects/expressions/expr.ml` in the book's repository, where they are compiled and tested (`dune runtest projects/expressions`). The other functions that this section and the next define on these trees live in the same directory, each in a module that we open where its code first appears. The first are a few infix constructors, so that expressions can be written almost like arithmetic; they are in `projects/expressions/notation.ml`:

<!-- $MDX file=../projects/expressions/notation.ml,part=constructors -->
```ocaml
let ( !: ) n = Number n
let ( +: ) a b = Binary (Add, a, b)
let ( -: ) a b = Binary (Sub, a, b)
let ( *: ) a b = Binary (Mul, a, b)
let ( /: ) a b = Binary (Div, a, b)
```

We open both modules and name three variables:

```ocaml env=ch3
open Expressions.Expr
open Expressions.Notation

let x = Variable "x"
let y = Variable "y"
let z = Variable "z"

let program = Let ("x", !:3., x *: !:4. +: !:2.)
let () =
  assert (program =
    Let ("x", Number 3.,
      Binary (Add,
        Binary (Mul, Variable "x", Number 4.),
        Number 2.)))
```

An operator's precedence is decided by its first character, so `*:` binds tighter than `+:` just as `*` binds tighter than `+`, and `program` is the tree for `let x = 3 in x * 4 + 2`.

![The tree that program denotes. Each constructor is a node and its arguments are its children. The shaded region is the scope of x: it covers the body of the Let and leaves out the bound expression.](ch3-program-syntax-tree.svg){.technical-figure}

#### A Printer

Constructor trees are hard to read once they grow, so we also want the opposite direction: from a tree to conventional notation. A printer must decide where parentheses are needed. The standard technique passes down a *precedence level*: the context tells a subexpression how tightly its surroundings bind, and the subexpression wraps itself in parentheses if its own operator binds less tightly. The printer is the second half of `Notation`:

<!-- $MDX file=../projects/expressions/notation.ml,part=printer -->
```ocaml
let symbol = function
  | Add -> "+" | Sub -> "-" | Mul -> "*" | Div -> "/"
let level = function Add | Sub -> 1 | Mul | Div -> 2

let rec show prec e =
  let paren own text =
    if prec > own then "(" ^ text ^ ")" else text in
  match e with
  | Number n -> Printf.sprintf "%g" n
  | Variable v -> v
  | Binary (op, a, b) ->
    let own = level op in
    paren own
      (show own a ^ " " ^ symbol op ^ " " ^ show (own + 1) b)
  | Let (v, value, body) ->
    paren 0
      ("let " ^ v ^ " = " ^ show 0 value ^ " in " ^ show 0 body)

let to_string e = show 0 e
```

The left operand is printed at the operator's own level and the right operand one level higher. So a right operand with an operator of the same level gets parentheses, while a left operand does not, matching the left associativity of the four operations:

```ocaml env=ch3
# to_string program;;
- : string = "let x = 3 in x * 4 + 2"
# to_string ((x -: y) -: z), to_string (x -: (y -: z));;
- : string * string = ("x - y - z", "x - (y - z)")
# to_string ((x +: y) *: z), to_string (x +: (y +: z));;
- : string * string = ("(x + y) * z", "x + (y + z)")
```

The printer keeps the parentheses in `x + (y + z)` although addition of real numbers is associative. The two trees are different expressions, and we will see in Section 3.5 that on floating-point numbers they can even have different values.

#### Evaluation with an Environment

The evaluator is a recursive function over the tree, with one case per constructor:

<!-- $MDX file=../projects/expressions/expr.ml,part=direct -->
```ocaml
let rec eval env = function
  | Number n -> n
  | Variable x -> lookup env x
  | Binary (op, a, b) ->
    let x = eval env a in
    let y = eval env b in
    apply op x y
  | Let (x, value, body) ->
    let v = eval env value in
    eval ((x, v) :: env) body
```

Compare the `Let` case with the reduction rule for `let`. The rule says: reduce the bound expression to a value $v$, then continue with the body in which $v$ has been substituted for $x$. The evaluator also computes `v` first, but instead of rewriting the body it *remembers* the binding by putting `(x, v)` in front of the environment, and looks it up when the body reaches a `Variable`. Because `lookup` returns the first match, a binding added at the front shadows an older one of the same name, and only while its body is being evaluated: the recursive call for the body gets the longer list, everyone else keeps the shorter one. That is lexical scope.

```ocaml env=ch3
let () =
  assert (eval [] program = 14.);
  (* (let x = x + 1 in x * 10) + x, evaluated where x is 1 *)
  let shadowing = Let ("x", x +: !:1., x *: !:10.) +: x in
  assert (eval ["x", 1.] shadowing = 21.)
```

Such an evaluator is called **big-step**: one call relates an expression directly to its final value, and the intermediate expressions of Section 3.2 never appear.

#### Left to Right

The two `let` bindings in the `Binary` case are the remedy of Section 3.3. Had we written `apply op (eval env a) (eval env b)`, the order of the two recursive calls would be left to the OCaml compiler, and the order of evaluation of *our* language would depend on how its interpreter happened to be compiled. With the `let`s, the left operand is always evaluated first. As in Section 3.3, the order is observable when both operands raise:

```ocaml env=ch3
let () =
  let both_fail = Variable "first" +: Variable "second" in
  let failure =
    try ignore (eval [] both_fail); None
    with Unbound v -> Some v in
  assert (failure = Some "first")
```

#### The Rewrite Rules as a Program

Can we see the individual steps, as in the hand derivations? For this small language the rules of Section 3.2 fit in a dozen lines. The values are the `Number`s. `reduce` performs one step on the leftmost redex and returns `None` if there is nothing to do:

<!-- $MDX file=../projects/expressions/reduction.ml,part=reduce -->
```ocaml
let rec reduce e =
  match e with
  | Number _ | Variable _ -> None
  | Binary (op, Number m, Number n) ->      (* primitive *)
    Some (Number (apply op m n))
  | Binary (op, (Number _ as a), b) ->      (* context: right *)
    in_context (fun b' -> Binary (op, a, b')) b
  | Binary (op, a, b) ->                    (* context: left *)
    in_context (fun a' -> Binary (op, a', b)) a
  | Let (v, (Number _ as value), body) ->   (* let *)
    Some (subst v value body)
  | Let (v, value, body) ->                 (* context: binding *)
    in_context (fun value' -> Let (v, value', body)) value

and in_context rebuild part =
  match reduce part with
  | Some part' -> Some (rebuild part')
  | None -> None
```

This code is the module `Reduction` (`projects/expressions/reduction.ml`), which we open:

```ocaml env=ch3
open Expressions.Reduction
```

The first argument of `in_context` is an expression with a hole in it, represented as a function that puts a reduced part back in its place. There are three such contexts: waiting for the left operand, waiting for the right operand next to a finished left value, and waiting for the value of a binding. Remember them; they return in Section 3.8.

`subst v value body` is the module's implementation of $\mathit{body}[v := \mathit{value}]$. It replaces free occurrences only and renames a binder that would capture a variable. Chapter 7 reads its code; here we only watch it at work on the example of Section 3.2, replacing `y` by `x` under a binder for `x`:

```ocaml env=ch3
# to_string (subst "y" x (Let ("x", !:5., x +: y)));;
- : string = "let x' = 5 in x' + x"
```

Now we can print a whole derivation. Printing is an effect, and `trace` puts it before the next step with the `;` of Section 3.3:

<!-- $MDX file=../projects/expressions/tracing.ml,part=trace -->
```ocaml
let rec trace e =
  print_endline (to_string e);
  match reduce e with
  | Some e' -> trace e'
  | None -> ()
```

The functions that print traces are kept apart from the others, in the module `Tracing` (`projects/expressions/tracing.ml`):

```ocaml env=ch3
open Expressions.Tracing
```

```ocaml env=ch3
# trace program;;
let x = 3 in x * 4 + 2
3 * 4 + 2
12 + 2
14
- : unit = ()
```

Predict the derivation of `(let a = 1 + 2 in a * a) - (let b = 2 in b / 4)` before looking: which `let` is reduced first, and when does the division happen?

```ocaml env=ch3
# let a = Variable "a" and b = Variable "b" in
  trace (Let ("a", !:1. +: !:2., a *: a)
         -: Let ("b", !:2., b /: !:4.));;
(let a = 1 + 2 in a * a) - (let b = 2 in b / 4)
(let a = 3 in a * a) - (let b = 2 in b / 4)
3 * 3 - (let b = 2 in b / 4)
9 - (let b = 2 in b / 4)
9 - 2 / 4
9 - 0.5
8.5
- : unit = ()
```

Nothing on the right of the subtraction moves until the left operand is a number: the order of the cases in `reduce` implements the same left-to-right order that the two `let`s give `eval`.

`reduce` is a **small-step** semantics, and it agrees with the big-step `eval`: repeating `reduce` until it returns `None` ends in the number that `eval` computes. When `eval` raises `Unbound`, the rewriting ends differently. `reduce` has no rule that produces a `raise`, so it stops in a *stuck* expression that is neither a value nor reducible, such as `x + 1`.

<!-- $MDX file=../projects/expressions/reduction.ml,part=normal_form -->
```ocaml
let rec normal_form e =
  match reduce e with Some e' -> normal_form e' | None -> e
```

```ocaml env=ch3
let () =
  assert (normal_form program = Number (eval [] program));
  assert (normal_form (x +: !:1.) = x +: !:1.)   (* stuck *)
```

The tests of `Reduction` check both claims on thousands of generated expressions, including divisions by zero, where the normal form is the same infinity or NaN that `eval` returns.

The two programs organize the same work differently. `eval` never builds an intermediate expression, but while it computes a left operand, the right operand and the pending operation wait invisibly in OCaml's own call stack. `reduce` keeps everything visible in the expression, at a price: each step starts again from the root and searches for the redex. Section 3.8 constructs a third evaluator that has the advantages of both.

### 3.5 Worked Example: Symbolic Differentiation

A program that treats expressions as data can do more with them than compute their values. As a larger example we differentiate expressions *symbolically*: from the tree of $3x + 2y + x^2 y$ we compute the tree of its derivative with respect to $x$, without choosing any numbers for $x$ and $y$.

#### The Derivative as a Function on Trees

The function `deriv exp dv` follows the rules of calculus, one per constructor:

<!-- $MDX file=../projects/expressions/symbolic.ml,part=expand -->
```ocaml
let rec expand = function
  | (Number _ | Variable _) as e -> e
  | Binary (op, a, b) -> Binary (op, expand a, expand b)
  | Let (v, value, body) -> subst v (expand value) (expand body)
```

<!-- $MDX file=../projects/expressions/symbolic.ml,part=deriv -->
```ocaml
let rec deriv exp dv =
  match exp with
  | Number _ -> !:0.
  | Variable v -> if v = dv then !:1. else !:0.
  | Binary (Add, f, g) -> deriv f dv +: deriv g dv
  | Binary (Sub, f, g) -> deriv f dv -: deriv g dv
  | Binary (Mul, f, g) -> f *: deriv g dv +: deriv f dv *: g
  | Binary (Div, f, g) ->
    (deriv f dv *: g -: f *: deriv g dv) /: (g *: g)
  | Let _ -> deriv (expand exp) dv
```

- The derivative of a constant is 0.
- The derivative of the variable `dv` we differentiate with respect to is 1; any other variable is treated as a constant.
- Sum and difference: $(f + g)' = f' + g'$ and $(f - g)' = f' - g'$.
- Product: $(f \cdot g)' = f \cdot g' + f' \cdot g$.
- Quotient: $(f / g)' = (f' \cdot g - f \cdot g') / g^2$.
- A local binding is an abbreviation, so we differentiate what it abbreviates. `expand` removes every `Let` by substituting the bound expression for the variable. This is the `let` rule of Section 3.2 applied to a bound expression that is not a value. Such an expression has free variables, so here substitution really must avoid capture.

Both functions are in the module `Symbolic` (`projects/expressions/symbolic.ml`), which we open:

```ocaml env=ch3
open Expressions.Symbolic
```

Take the polynomial from the beginning of the section, at the point $x = 1$, $y = 2$:

```ocaml env=ch3
let example = !:3. *: x +: !:2. *: y +: x *: x *: y
let env = ["x", 1.; "y", 2.]
```

```ocaml env=ch3
# to_string example;;
- : string = "3 * x + 2 * y + x * x * y"
# eval env example;;
- : float = 9.
```

By hand, the derivative with respect to $x$ is $3 + 2xy$, which is $7$ at our point. The program agrees on the value:

```ocaml env=ch3
# eval env (deriv example "x");;
- : float = 7.
# eval env (deriv example "y");;
- : float = 3.
```

We can also compare with the *numerical* derivative of Section 3.1. The two computations have nothing in common except the function they are about, so their agreement is good evidence for both:

```ocaml env=ch3
let () =
  let f v = eval ["x", v; "y", 2.] example in
  let numerical = derivative 1e-6 f 1. in
  let symbolic = eval env (deriv example "x") in
  assert (abs_float (numerical -. symbolic) < 1e-4)
```

Both computations end by evaluating at a point, and the symbolic one first builds a whole tree for the derivative. Chapter 6 computes the same numbers a third way, by *automatic differentiation*: it evaluates the expression once, on pairs of a value and its derivative, and builds no derivative tree.

A binding is differentiated through its expansion. With $s = x \cdot x$, the expression $s \cdot s$ is $x^4$, whose derivative $4x^3$ is $32$ at $x = 2$:

```ocaml env=ch3
let () =
  let s = Variable "s" in
  let fourth = Let ("s", x *: x, s *: s) in
  assert (to_string (expand fourth) = "x * x * (x * x)");
  assert (eval ["x", 2.] (deriv fourth "x") = 32.)
```

#### What the Derivative Looks Like

The *tree* that `deriv` returns is less pleasant than $3 + 2xy$. Before looking, apply the product case of `deriv` by hand to the first term, `3 * x`: with `f = 3` and `g = x` it builds `f * g' + f' * g`.

```ocaml env=ch3
# to_string (deriv (!:3. *: x) "x");;
- : string = "3 * 1 + 0 * x"
```

The other terms are treated the same way. The whole derivative is one long line, which we split in two to fit the page:

```ocaml env=ch3
let () =
  assert (to_string (deriv example "x")
          = "3 * 1 + 0 * x + (2 * 0 + 0 * y) "
            ^ "+ (x * x * 0 + (x * 1 + 1 * x) * y)")
```

The result is correct and unreadable. A person would cancel the terms with a zero factor and drop the factors of one, arriving at $3 + 2xy$. Making the program do so is Exercise 5. Before attempting it we need to know which cancellations are legitimate.

#### Real Numbers and Machine Numbers

The simplifications we want are identities of real-number algebra:

$$
0 + e = e \qquad 1 \cdot e = e \qquad 0 \cdot e = 0 \qquad e - 0 = e \qquad e / 1 = e \qquad e / e = 1 \; (e \neq 0)
$$

and so are the rules of calculus that `deriv` implements, which hold for differentiable functions where the denominators are nonzero. Our evaluator, however, computes with floating-point numbers and with variables that may be unbound, and there some of the identities fail:

```ocaml env=ch3
let () =
  let zero_times e = !:0. *: e in
  (* 0 * e is not 0 when e is infinite or not a number ... *)
  assert (Float.is_nan (eval ["x", infinity] (zero_times x)));
  (* ... or when e has no value at all. *)
  assert (try ignore (eval [] (zero_times x)); false
          with Unbound _ -> true);
  (* e / e is not 1 at zero. *)
  assert (Float.is_nan (eval ["x", 0.] (x /: x)));
  (* Regrouping a sum changes the rounding. *)
  assert ((0.1 +. 0.2) +. 0.3 <> 0.1 +. (0.2 +. 0.3))
```

So a simplifier comes with a contract. The identities above preserve the value of an expression *provided that* all its variables are bound and every subexpression evaluates to a finite number; rewriting `0 * e` to `0` is then exact, while regrouping sums and products is exact over the reals and only approximately right on floats. Some rewrites need no proviso at all. The module's `simplify` performs **constant folding**: it replaces an operation on two literal numbers by its result, using the very operation that `eval` would use, so the value cannot change.

```ocaml env=ch3
let () =
  assert (to_string (simplify (deriv example "x"))
          = "3 + 0 * x + (0 + 0 * y) "
            ^ "+ (x * x * 0 + (x * 1 + 1 * x) * y)")
```

Constant folding alone does not get far, because the zeros and ones mostly sit next to variables. (Chapter 6 shows how `simplify` is written.)

#### Watching the Recursion

How does `eval` proceed through `example`? To watch it, we add printing to a copy of the evaluator: a line when a call starts, a line when it returns, indented by the depth of the call. This copy is the second function of `Tracing`:

<!-- $MDX file=../projects/expressions/tracing.ml,part=eval_traced -->
```ocaml
let rec eval_traced indent env e =
  Printf.printf "%seval <-- %s\n" indent (to_string e);
  let deeper = indent ^ "  " in
  let result =
    match e with
    | Number n -> n
    | Variable v -> lookup env v
    | Binary (op, a, b) ->
      let m = eval_traced deeper env a in
      let n = eval_traced deeper env b in
      apply op m n
    | Let (v, value, body) ->
      let bound = eval_traced deeper env value in
      eval_traced deeper ((v, bound) :: env) body in
  Printf.printf "%seval --> %g\n" indent result;
  result
```

```ocaml env=ch3
# eval_traced "" env example;;
eval <-- 3 * x + 2 * y + x * x * y
  eval <-- 3 * x + 2 * y
    eval <-- 3 * x
      eval <-- 3
      eval --> 3
      eval <-- x
      eval --> 1
    eval --> 3
    eval <-- 2 * y
      eval <-- 2
      eval --> 2
      eval <-- y
      eval --> 2
    eval --> 4
  eval --> 7
  eval <-- x * x * y
    eval <-- x * x
      eval <-- x
      eval --> 1
      eval <-- x
      eval --> 1
    eval --> 1
    eval <-- y
    eval --> 2
  eval --> 2
eval --> 9
- : float = 9.
```

The arrows `<--` and `-->` mark calls and returns. The result is $3 \cdot 1 + 2 \cdot 2 + 1 \cdot 1 \cdot 2 = 9$, and the left operand is always finished before the right one starts.

Each level of indentation is a call that has started and not yet returned. The computer keeps one record for each such call, a **stack frame**, holding what the call needs in order to continue once the inner call comes back: here, which operation is pending and, for a right operand, the value `m` of the left one. At the line `eval <-- 3` four calls are in progress, so four frames are on the stack. The stack gets as deep as the expression tree is high.

![The call stack at the moment eval is called on the leaf 3: four calls are in progress, one for each node on the path from the root to that leaf. Each waiting frame remembers which operand to evaluate next and which operation to perform afterwards.](ch3-eval-call-stack.svg){.technical-figure}

The toplevel can produce such traces for any function defined in it, and it can be taught to display a type with a printer of our choice. Both are interactive directives. The printer for `#install_printer` must take a formatter, and `Notation` provides one built on `to_string`:

<!-- $MDX file=../projects/expressions/notation.ml,part=pp -->
```ocaml
let pp ppf e = Format.pp_print_string ppf (to_string e)
```

<!-- book-skip: #install_printer and #trace are interactive toplevel directives with version-dependent output -->
```ocaml skip
#install_printer pp;;    (* show values of type Expr.t with pp *)
#trace eval_traced;;     (* print every call and return *)
#untrace eval_traced;;
```

What happens when the tree is very high, so that very many calls are in progress at once?

### 3.6 Tail Calls and Tail Recursion

![Two camels cross the same dunes: one climbs a growing staircase of crates, the other walks level with one saddlebag](Curious_OCaml-chapter_3-scene.jpg){.chapter-image width=100%}<!-- inline illustration -->

The call stack is a finite region of memory, and every call in progress occupies a frame in it: the place to return to and the local values still needed afterwards. A function whose recursion goes one level deeper for each element of a long list can exhaust the stack, and the program stops with a *stack overflow*. Often this can be avoided.

#### What Is a Tail Call?

Not every call needs a frame of its own. A **tail call** is a call performed as the very last action of a function: nothing remains to be done with its result except to return it.

```ocaml env=ch3
let g x = 2 * x
let f x = g (x + 1)    (* a tail call: g's result is f's result *)
let f' x = 1 + g x     (* not a tail call: the addition waits *)
```

In `f`, once `g` returns, `f` would only pass the same value on. In `f'`, the frame of `f'` must survive the call to `g`, because someone has to remember to add 1.

In terms of Section 3.2: a call is in tail position when the context around it, within the function's body, is empty. `g (x + 1)` is the whole body of `f`; in `1 + g x` the call sits inside the context `1 + ...`.

#### Tail Call Optimization

When a call is a tail call, the caller's frame is no longer needed, and the compiler does not keep it: instead of pushing a new frame it reuses the current one and *jumps* to the called function. This is **tail call optimization** (TCO). OCaml compiles calls in tail position this way, so a chain of tail calls runs in constant stack space however long it is.

In a language where iteration is expressed by recursion, this is not a luxury. A loop that runs a million times is a function that calls itself a million times, and it must not need a million frames.

#### Tail-Recursive Functions

A function is **tail recursive** if all its recursive calls (including calls to functions it is mutually recursive with) are tail calls.

Writing one requires a change of plan. A plain recursive function builds its result as the recursive calls *return*. A tail-recursive function has nothing to do after the call, so it must do the work *before* calling, and hand the partial result to the next call in an extra argument called an **accumulator**.

#### Example: Counting

Compare two functions that count from `n` down to zero:

```ocaml env=ch3
let rec count n =
  if n <= 0 then 0 else 1 + (count (n-1))

let rec count_tcall acc n =
  if n <= 0 then acc else count_tcall (acc+1) (n-1)

let () =
  assert (count 1000 = 1000);
  assert (count_tcall 0 1_000_000 = 1_000_000)
```

In `count`, the addition waits for the recursive call. In `count_tcall`, the addition `acc+1` is done first, and the recursive call is the last action; its result is the result. Reducing both by hand, a few steps at a time, shows the difference in the shape of the expression:

```text
   count 3                          count_tcall 0 3
~> 1 + count 2                   ~> count_tcall 1 2
~> 1 + (1 + count 1)             ~> count_tcall 2 1
~> 1 + (1 + (1 + count 0))       ~> count_tcall 3 0
~> 1 + (1 + (1 + 0))             ~> 3
~> 1 + (1 + 1)
~> 1 + 2
~> 3
```

On the left the context `1 + (1 + ...)` grows with the input, as it did for `factorial`; that context is what the stack frames store. On the right the expression stays the same size: the pending additions have been replaced by one number.

If you intend a call to be a tail call, you can ask the compiler to check: with the annotation `[@tailcall]` it warns when the call is not in tail position.

```ocaml env=ch3
let rec count_checked acc n =
  if n <= 0 then acc else (count_checked [@tailcall]) (acc+1) (n-1)
```

#### Example: Building Lists

Counting produces a number; the effect is clearer when a data structure is built.

```ocaml env=ch3
let rec unfold n = if n <= 0 then [] else n :: unfold (n-1)
```

```ocaml env=ch3
# unfold 5;;
- : int list = [5; 4; 3; 2; 1]
```

`unfold` is not tail recursive: after `unfold (n-1)` returns, `n` must still be put in front of the result, so each call keeps a frame that remembers its `n`. In the OCaml 4 toplevel the consequence was easy to provoke:

<!-- book-skip: intentional stack overflow; the limit depends on the OCaml version and runtime settings -->
```ocaml skip
# unfold 100000;;
- : int list = [100000; 99999; 99998; 99997; ...]
# unfold 1000000;;
Stack overflow during evaluation (looping recursion?).
```

A hundred thousand elements were fine and a million were not, because the stack was limited to 8 MB. OCaml 5 lets the stack grow up to 1 GiB by default, so on a current system the second call succeeds, and `unfold 100_000_000` is what raises the exception `Stack_overflow`. The limit has moved. The fact behind it has not: `unfold n` needs stack space proportional to `n`.

The tail-recursive version puts each element on the accumulator before the recursive call:

```ocaml env=ch3
let rec unfold_tcall acc n =
  if n <= 0 then acc else unfold_tcall (n::acc) (n-1)
```

```ocaml env=ch3
# unfold_tcall [] 5;;
- : int list = [1; 2; 3; 4; 5]
```

The list comes out in the opposite order. `unfold` attaches `5` last, on the way out of the recursion, so `5` ends up in front. `unfold_tcall` attaches `5` first, on the way in, so `5` ends up at the back. An accumulator computes its result in "reverse order" in general: the work that plain recursion does while returning is done while descending instead.

![The call unfold 3 keeps one frame per call, and each frame conses when the call above it returns: 1 first and 3 last, so 3 ends up in front. The tail-recursive unfold_tcall, started with an empty accumulator, conses before each tail call, in a single frame: 3 first, so 3 ends up at the back.](ch3-unfold-stack-accumulator.svg){.technical-figure}

When the order matters, reverse the list at the end. Reversal is itself the standard example of an accumulator; the library's `List.rev` is written like this, with the accumulator hidden from callers inside a local function:

```ocaml env=ch3
let rev xs =
  let rec loop acc = function
    | [] -> acc
    | x :: rest -> loop (x :: acc) rest in
  loop [] xs

let () =
  assert (unfold 3 = [3; 2; 1]);
  assert (unfold 2 = [2; 1] && unfold 1 = [1]);
  assert (unfold_tcall [] 3 = [1; 2; 3]);
  assert (unfold_tcall [2; 3] 1 = [1; 2; 3]);
  assert (rev (unfold_tcall [] 5) = unfold 5);
  assert (List.length (unfold_tcall [] 1_000_000) = 1_000_000)
```

#### What an Accumulator Saves, and What It Costs

Tail recursion bounds the *call stack*. It is easy to credit it with more.

- **Stack.** `count n` and `unfold n` have up to `n` calls in progress; the tail-recursive versions have one.
- **Heap.** `unfold_tcall` still allocates `n` list cells, because the result has `n` elements. The accumulator has not removed the pending work, it has done that work earlier and in a different place: what was `n` waiting frames on the stack is now a partial result on the heap.
- **Time.** Both versions take a number of steps proportional to `n`. Tail recursion is about depth, not speed. If the order matters, `rev` adds a second pass and allocates `n` more cells, and the plain recursive version may well be the faster one on inputs it can handle.
- **Depth of the input.** Stack depth is a concern when recursion depth grows with the *length* of the data, as with long lists. A balanced tree with a million nodes has height 20, and plain recursion over it is both safe and clearer.

Building a list from front to back is so common that OCaml offers a third option. The attribute `[@tail_mod_cons]` asks the compiler to make a function tail recursive even though its recursive call sits under a constructor ("tail modulo constructor"). The compiled code allocates the list cell first, with a hole for its tail, and the recursive call fills the hole:

```ocaml env=ch3
let[@tail_mod_cons] rec unfold_tmc n =
  if n <= 0 then [] else n :: unfold_tmc (n-1)

let () =
  assert (unfold_tmc 5 = unfold 5);
  assert (List.length (unfold_tmc 1_000_000) = 1_000_000)
```

The source stays in the natural style, the list comes out in the right order, and the stack stays flat. The standard library's `List.map` is defined this way.

#### A Challenge: Tree Depth

An accumulator worked for `count` and `unfold` because each call makes *one* recursive call. Consider the binary trees of Chapter 2 and the depth (the height) of a tree:

```ocaml env=ch3
type btree = Tip | Node of int * btree * btree

let rec depth tree = match tree with
  | Tip -> 0
  | Node (_, left, right) -> 1 + max (depth left) (depth right)
```

Neither recursive call is a tail call: after both return, `1 + max ...` remains. A single running number cannot serve as the accumulator, because while we descend into the left subtree somebody has to remember that the right subtree is still unvisited. What must be remembered is a *collection* of subtrees. We can make it an explicit argument, a worklist of subtrees still to visit, each paired with the depth of its parent:

```ocaml env=ch3
let depth_worklist tree =
  let rec visit best = function
    | [] -> best
    | (Tip, _) :: todo -> visit best todo
    | (Node (_, left, right), d) :: todo ->
      let d = d + 1 in
      visit (max best d) ((left, d) :: (right, d) :: todo) in
  visit 0 [(tree, 0)]

let small_tree =
  Node (1, Node (2, Tip, Node (3, Tip, Tip)), Node (4, Tip, Tip))
let () =
  assert (depth small_tree = 3);
  assert (depth_worklist small_tree = depth small_tree)
```

`visit` is tail recursive, with two accumulators: the best depth seen so far and the worklist. The worklist is a heap representation of the pending visits. Since subtrees are taken from the front and their children put back at the front, the traversal is depth-first, and the length of the worklist never exceeds the height of the tree plus one. Tail recursion has removed the recursive call stack, not the need to remember where to go next.

The worklist was designed for this particular function. The next section gives a method that works for every recursive function, and Section 3.8 shows that worklists and accumulators are what this method produces.

#### A Note on Lazy Languages

In a **lazy** language such as Haskell, expressions are evaluated only when their values are needed, and the picture changes. There the cons operation does not evaluate its arguments; `n : unfold (n-1)` returns at once with a cell whose tail is a suspended computation (a "thunk"), and no stack is consumed until someone walks down the list. Conversely an accumulator may quietly collect a chain of unevaluated additions instead of a number. OCaml is strict, so `acc+1` is a number before the recursive call starts. Chapter 8 adds explicit laziness to OCaml.

### 3.7 Continuation-Passing Style

There is a uniform way to make every call a tail call. In **continuation-passing style** (CPS), a function does not return its result. It receives an extra argument, a function called the **continuation**, and passes the result to it. The continuation represents "what to do next with this result": precisely the pending work that a stack frame would otherwise hold.

#### Tree Depth in CPS

```ocaml env=ch3
let rec depth_cps tree k = match tree with
  | Tip -> k 0
  | Node (_, left, right) ->
    depth_cps left (fun dleft ->
      depth_cps right (fun dright ->
        k (1 + (max dleft dright))))

let depth' tree = depth_cps tree (fun d -> d)
let () = assert (depth' small_tree = 3)
```

1. **The continuation parameter.** `depth_cps` takes an extra parameter `k`. Read `depth_cps tree k` as "compute the depth of `tree`, and then do `k` with the answer".

2. **The base case.** The depth of `Tip` is 0. Instead of returning 0 we call `k 0`: give 0 to whoever is waiting for the answer.

3. **The recursive case.** We need the depths of both subtrees.
   - First compute the depth of the left subtree, and pass a continuation `fun dleft -> ...` that says what to do when that depth, call it `dleft`, is known:
   - compute the depth of the right subtree, passing another continuation `fun dright -> ...` for when *that* depth is known:
   - finally call the original continuation `k` with the combined result `1 + max dleft dright`.

4. **The wrapper.** To start, we supply the initial continuation. The identity function `fun d -> d` is the final consumer of the result: it hands it back.

Every call is now a tail call. `depth_cps left (...)` is the last action in its branch; so is `depth_cps right (...)` in the body of the first continuation, and so are the calls `k 0` and `k (...)`. Everything that used to happen *after* a recursive call has moved *inside* a continuation.

A reduction by hand, in the style of Section 3.2, shows where the pending work lives. Take the one-node tree `Node (1, Tip, Tip)` and write `id` for the initial continuation:

```text
    depth_cps (Node (1, Tip, Tip)) id
~>* depth_cps Tip (fun dleft ->
      depth_cps Tip (fun dright -> id (1 + max dleft dright)))
~>* (fun dleft ->
      depth_cps Tip (fun dright -> id (1 + max dleft dright))) 0
~>* depth_cps Tip (fun dright -> id (1 + max 0 dright))
~>* (fun dright -> id (1 + max 0 dright)) 0
~>* id (1 + max 0 0)
~>* 1
```

At no point is a call to `depth_cps` surrounded by a context. The work still to do is always in the last argument, as a function value. In a real run that value is a *closure*: a heap-allocated record holding the code of the `fun` and the variables it uses from its surroundings (`right` and `k` for the first continuation; `dleft` and `k` for the second). Each closure contains the previous continuation `k`, so the closures form a chain, exactly as long as the stack of `depth` would have been deep. On `small_tree`, when the traversal reaches the left `Tip` under node 3, the chain has three links: a closure made at node 3 that holds `right = Tip`, one made at node 2 that holds `dleft = 0` (the depth of the `Tip` already visited), and one made at node 1 that holds `right = Node (4, Tip, Tip)`.

![The continuation of depth_cps when it reaches the left Tip under node 3 of small_tree: three closures, one for each unfinished node on the path. Each holds what its node still needs and a pointer k to the next closure.](ch3-cps-closure-chain.svg){.technical-figure}

So CPS trades stack for heap. With OCaml's tail calls, `depth_cps` uses constant call-stack space, and its continuations occupy heap space proportional to the height of the tree. Constant stack does not mean constant memory.

#### The Recipe

The transformation is mechanical. Add a parameter `k`. Where the original function returns a value `v`, call `k v`. Where it makes a recursive call and then does something with the result `r`, make the call and pass `fun r -> ...` containing that something, ending in a call to `k`. Applied to `count`:

```ocaml env=ch3
let rec count_cps n k =
  if n <= 0 then k 0 else count_cps (n-1) (fun r -> k (1 + r))

let () = assert (count_cps 1_000_000 (fun r -> r) = 1_000_000)
```

(In languages without reliable tail calls, CPS programs are run by a small driver loop called a *trampoline*. OCaml does not need one.)

#### The Evaluator in CPS

The same recipe turns `eval` into an evaluator that receives a continuation `k`, "what to do with the number":

<!-- $MDX file=../projects/expressions/expr.ml,part=cps -->
```ocaml
let rec eval_cps env e k =
  match e with
  | Number n -> k n
  | Variable x -> k (lookup env x)
  | Binary (op, a, b) ->
    eval_cps env a (fun x ->
      eval_cps env b (fun y -> k (apply op x y)))
  | Let (x, value, body) ->
    eval_cps env value (fun v ->
      eval_cps ((x, v) :: env) body k)
```

```ocaml env=ch3
let () =
  assert (eval_cps [] program Fun.id = eval [] program);
  assert (eval_cps env example Fun.id = 9.)
```

`Fun.id` is the library's identity function. Where direct `eval` fixed the order of the operands with two `let`s, CPS fixes it by nesting: the evaluation of `b` is *inside* the continuation of `a`, so it cannot start before `a` has produced `x`.

The code creates continuations in three places, and each is one kind of pending work:

- after a left operand: evaluate the right operand `b` in the saved environment `env`;
- after a right operand: combine its value with the saved left value `x` using `op`;
- after the value of a binding: evaluate the `body` in the environment extended with `x`.

The `Let` case passes `k` itself to the evaluation of the body: when the body is done, nothing specific to this `Let` remains.

All recursive calls are tail calls, and the continuation closures live on the heap. The length of their chain is the nesting depth of the expression at the point being evaluated, and each closure keeps alive the environment it captured. As with `depth_cps`, the stack is constant and the total memory is not.

Continuations return in Chapter 10, where an effect handler receives the suspended rest of a computation as a value it can resume.

### 3.8 Defunctionalization: Closures Become Data

A continuation is a function, and all we can do with a function is call it. If we want to look at the pending work, count it, or save it and resume later, we need it as *data*. The transformation that turns a program's function values into a data type is called **defunctionalization**: find every `fun` that creates one of these functions, and replace it with a constructor whose fields are the variables that the function captures. One new function, playing the role of "call", says what each constructor means.

#### A Small Example First

`count_cps` creates its continuations in a single place, `fun r -> k (1 + r)`, apart from the initial identity. So every continuation it ever builds has the shape

```text
fun r -> 1 + (1 + ... (1 + r))
```

and is completely described by one natural number, the number of pending additions. Calling the continuation described by `acc` on `r` computes `acc + r`. Replace the function by that number and `count_cps` becomes

```ocaml env=ch3
let rec count_defun n acc =
  if n <= 0 then acc + 0 else count_defun (n-1) (1 + acc)

let () = assert (count_defun 1000 0 = 1000)
```

Here `acc + 0` is the call `k 0`. The new continuation `fun r -> k (1 + r)` computes `acc + (1 + r)`, which equals `(acc + 1) + r`, so it is described by the number `acc + 1`.

This is `count_tcall`, with the arguments in a different order. An accumulator is a continuation whose representation has been simplified until nothing of the function is left. In the same way, the worklist of `depth_worklist` plays the role of the continuations of `depth_cps` (Exercise 12).

#### Frames and a Machine

`eval_cps` has three continuation shapes, listed at the end of Section 3.7. Each becomes a constructor carrying the captured variables: `Right` records a pending right operand, `Combine` a pending operation, and `Bind` a pending body. Each continuation also captures the previous continuation `k`; instead of storing it in a field, we keep all the frames in a list, most recent first, and the empty list is the identity continuation.

<!-- $MDX file=../projects/expressions/expr.ml,part=machine -->
```ocaml
type frame =
  | Right of op * t * (string * float) list
  | Combine of op * float
  | Bind of string * t * (string * float) list

type state =
  | Eval of t * (string * float) list * frame list
  | Return of float * frame list

let step = function
  | Eval (Number n, _, stack) -> Return (n, stack)
  | Eval (Variable x, env, stack) -> Return (lookup env x, stack)
  | Eval (Binary (op, a, b), env, stack) ->
    Eval (a, env, Right (op, b, env) :: stack)
  | Eval (Let (x, value, body), env, stack) ->
    Eval (value, env, Bind (x, body, env) :: stack)
  | Return (x, Right (op, b, env) :: stack) ->
    Eval (b, env, Combine (op, x) :: stack)
  | Return (y, Combine (op, x) :: stack) ->
    Return (apply op x y, stack)
  | Return (v, Bind (x, body, env) :: stack) ->
    Eval (body, (x, v) :: env, stack)
  | Return (_, []) as final -> final

let rec run = function
  | Return (v, []) -> v
  | state -> run (step state)

let eval_machine env e = run (Eval (e, env, []))
```

The frame list is a *stack*, and this time it is ours, an ordinary OCaml value, not the hidden call stack of the OCaml runtime. A `state` is everything the computation consists of at one moment. `Eval (e, env, stack)` corresponds to a call `eval_cps env e k`: evaluate `e`, then continue with the frames. `Return (v, stack)` corresponds to a call `k v`: give `v` to the top frame. The four `Eval` cases of `step` are the four cases of `eval_cps`, and the three `Return` cases with a nonempty stack are the bodies of its three continuations.

`step` contains no recursion at all: every transition is a bounded amount of work. Such a program is called an **abstract machine**. `run` is the driver loop, and it is tail recursive.

For `2 + 3` in the empty environment the machine goes through six states. We write the expressions and frames in the printer's notation:

```text
Eval   (2 + 3, [], [])
Eval   (2,     [], [Right (Add, 3, [])])
Return (2,         [Right (Add, 3, [])])
Eval   (3,     [], [Combine (Add, 2)])
Return (3,         [Combine (Add, 2)])
Return (5,         [])
```

The figure shows a longer run, for `(2 + 3) * 4`.

![The ten machine states for (2 + 3) * 4. The stack records the work still pending, with its top on the left.](evaluator-frames.svg){.technical-figure}

Because a state is a value, we can collect the states instead of only running through them. This checks the figure's count, and it shows what a machine offers that a recursive function does not: the computation can be paused by keeping a `state`, inspected, counted, and resumed by calling `step` again.

```ocaml env=ch3
let rec states s =
  match s with
  | Return (_, []) -> [s]
  | _ -> s :: states (step s)

let () =
  let all = states (Eval ((!:2. +: !:3.) *: !:4., [], [])) in
  assert (List.length all = 10);
  assert (List.nth all 2
          = Eval (!:2., [],
                  [Right (Add, !:3., []); Right (Mul, !:4., [])]));
  assert (List.nth all 4
          = Eval (!:3., [],
                  [Combine (Add, 2.); Right (Mul, !:4., [])]))
```

#### Frames Are Contexts

We have met the three frames before. In `reduce` (Section 3.4) the contexts in which a step may happen were: the left operand of an operation, the right operand next to a finished left value, and the value of a binding. Those are `Right`, `Combine` and `Bind`. The frame stack as a whole is an expression with a hole, cut into layers. While the machine evaluates `2` in `(2 + 3) * 4`, the context is `(hole + 3) * 4`: its inner layer `hole + 3` is the frame `Right (Add, 3, [])` on top of the stack and the continuation that `eval_cps` creates after a left operand, and its outer layer `hole * 4` is the frame `Right (Mul, 4, [])` below. Once `2` has been returned, the inner layer becomes `2 + hole`, the frame `Combine (Add, 2)`.

![The pending work at two moments of the evaluation of (2 + 3) * 4, written three ways. Layer by layer, a context with a hole, a continuation closure and a machine frame carry the same information.](ch3-context-continuation-frame.svg){.technical-figure}

The correspondence also explains how the machine avoids the cost that `reduce` paid: `reduce` walks from the root to the redex again at every step, while the machine keeps that path on its stack and continues from where it stopped.

Chapter 2 also had expressions with holes, and it also called their layers frames: a subtree context there was a list of `From_left` and `From_right` frames, each remembering how to rebuild one level of the tree around the missing subtree. A machine frame remembers how to *finish a computation*. `Right` still carries a piece of syntax, the operand not yet evaluated, whereas `Combine` carries a number already computed. An evaluation context records how far the computation has come, not only which piece of syntax is missing.

The machine agrees with the other evaluators, including on which error is reported first, and it runs expressions nested far deeper than the examples so far:

```ocaml env=ch3
let () =
  assert (eval_machine [] program = 14.);
  assert (eval_machine env example = 9.);
  let both_fail = Variable "first" +: Variable "second" in
  let failure interpret =
    try ignore (interpret both_fail); None
    with Unbound v -> Some v in
  assert (failure (eval []) = Some "first");
  assert (failure (eval_machine []) = Some "first");
  let rec deep n e = if n = 0 then e else deep (n-1) (e +: !:1.) in
  let e = deep 100_000 !:0. in
  assert (eval_machine [] e = 100_000.);
  assert (eval_cps [] e Fun.id = 100_000.)
```

#### Why the Representations Agree

Tests on examples do not show that the four evaluators agree on *every* expression. An argument does, and it follows the constructions of this chapter.

Read each frame list as the nested continuation it stands for: `[]` is the identity, `Right (op, b, env) :: stack` is the first closure of `eval_cps` with `stack` read as its `k`, `Combine` is the second closure and `Bind` the third. Under this reading each machine transition performs one piece of the corresponding CPS computation, so `eval_machine` and `eval_cps` with the identity continuation reach the same result. That `eval_cps env e k` behaves as `k (eval env e)` follows by induction on the expression `e`, which is a finite tree.

"The same result" means the same float (two NaN results count as the same) or the same first `Unbound` error, provided the direct evaluator does not run out of stack. The project's tests (`dune runtest projects/expressions`) complement the argument by comparing the evaluators on several hundred generated expressions.

### 3.9 Exercises

The `btree` type is the one from Section 3.6: `type btree = Tip | Node of int * btree * btree`.

#### Exercise 1: Reduction by Hand

**Practice.** Evaluate the following expressions with the rules of Section 3.2, naming the rule used in each step.

1. `(fun f -> fun g -> fun x -> f (g x)) (fun y -> y + 1) (fun z -> z * 2) 5`
2. `match Some (1 + 2) with None -> 0 | Some n -> n * n`
3. `factorial 3`, with `factorial` defined through `fix` as in Section 3.2. You may abbreviate, but show every use of the `fix` rule. How many are there, and what is the largest context that builds up around the recursive call?

#### Exercise 2: Tree Traversals

**Practice.** By "traverse a tree" we mean: write a function that takes a tree and returns the list of the values in its nodes.

1. Write a function of type `btree -> int list` that traverses a binary tree in **prefix order** (*preorder*): first the value stored in a node, then the values in all nodes to the left, then the values in all nodes to the right.
2. Write a traversal in **infix order** (*inorder*): first the values in all nodes to the left, then the value stored in the node, then the values in all nodes to the right. For a binary search tree this lists the elements in sorted order.
3. Write a traversal in **breadth-first order** (*level order*): all nodes at depth 0, then all nodes at depth 1, and so on. Hint: keep a queue of the subtrees still to visit.

#### Exercise 3: CPS Transformation

**Practice.** Turn the prefix or infix traversal from Exercise 2 into continuation-passing style. Compare the structure of your CPS version with the original. Which of the two uses less stack, which uses less heap, and which would you rather maintain?

#### Exercise 4: Tree Derivatives Revisited

**Practice.** If you have not done it yet, do the context-finding exercise that closes Chapter 2: write `btree_deriv_at`, which takes a predicate over integers and a `btree`, and builds a `btree_deriv` whose "hole" is at the first position (in the traversal order of your choice) for which the predicate returns true. It should return a `btree_deriv option`, with `None` if no node satisfies the predicate.

#### Exercise 5: Expression Simplification

**Project.** Write a function `simplify_expr : t -> t` on the expressions of Section 3.4 such that `simplify_expr (deriv exp dv)` looks more like what a person would write as the derivative of `exp` with respect to `dv`. Simplifications to consider:

- $0 + e = e$ and $e + 0 = e$
- $0 \cdot e = 0$ and $e \cdot 0 = 0$
- $1 \cdot e = e$ and $e \cdot 1 = e$
- $e - 0 = e$
- $e / 1 = e$
- operations on two literal numbers (constant folding)

Proceed in steps.

1. Write `simplify_once`, which makes a single pass over the tree, applying a rule wherever the *original* tree matches one. Wrap it in a general function `fixpoint` that repeats an operation until a **fixed point** is reached: given $f$ and $x$ it computes $f^n(x)$ for the first $n$ with $f^n(x) = f^{n+1}(x)$. Find an expression for which a single pass is not enough.
2. Write a second version that simplifies the subexpressions *first* and then applies the rules to the node built from the simplified parts. Argue that for the rules above one such bottom-up pass reaches a fixed point.
3. State the contract of your simplifier in the terms of Section 3.5: under which assumptions on the environment does `eval env (simplify_expr e)` equal `eval env e`? Test it. Compare the symbolic derivatives of three polynomials of your choice with their derivatives computed by hand, on a small grid of points that you list. Include in your tests an expression with a division by zero and one with an unbound variable for which the simplified and the original expression behave differently.

#### Exercise 6: Sorting Algorithms

**Practice.** Write two sorting algorithms working on lists.

1. **Merge sort** splits the list roughly in half, sorts the parts recursively, and merges the sorted parts. You will need a helper function that merges two sorted lists.
2. **Quicksort** splits the list into the elements smaller than the first element (the "pivot") and those greater than or equal to it, sorts the parts recursively, and concatenates them.

Which parts of these algorithms can be written tail-recursively? Consider the helper functions (merge, partition) separately from the sorting functions, and say for each non-tail call how deep the recursion can get on a list of length $n$.

#### Exercise 7: Machine States

**Practice.** List every state of the machine for `program`, that is `let x = 3 in x * 4 + 2`, starting from `Eval (program, [], [])`. Check that `x` is visible in the body of the `Let` but not in its bound expression.

#### Exercise 8: A Worklist Invariant

**Proof.** State an invariant of the loop `visit` in `depth_worklist` and use it to prove that the result equals `depth tree`. Hint: each depth stored in the worklist is the depth of the parent of its subtree; `best` is the greatest depth among the nodes already visited.

#### Exercise 9: Counting Transitions

**Experiment.** Write a function that counts the transitions of the machine and one that records the maximal length of the frame stack during a run. Apply them to a balanced tree of additions and to a left-nested tree with the same number of nodes. Explain why the number of transitions is equal and the maximal stack length is not. What about a right-nested tree?

#### Exercise 10: Unary Negation

**Practice.** In a copy of the definitions of this chapter, add a unary negation `Negate of t` to the syntax, to `eval`, `reduce` and `eval_cps`, and to the machine. What is the new continuation shape, and which frame represents it? Add a test in which the operand of a negation is an unbound variable.

#### Exercise 11: The Step of a Numerical Derivative

**Experiment.** Compute `power (derivative dx) 3 sin pi` for `dx` equal to `1e-1`, `1e-2`, and so on down to `1e-8`. For which `dx` is the result closest to 1? Explain the two sources of error and why the best step for a third derivative is larger than the best step for a first derivative. Do not put the printed digits in a test: the last ones may differ between machines.

#### Exercise 12: Defunctionalizing `depth_cps`

**Practice.** `depth_cps` creates two kinds of continuations. Define a `depth_frame` type with one constructor for each, and write a tail-recursive `depth_machine` that keeps a list of frames in place of the continuation. Compare your frame list with the worklist of `depth_worklist`: what does each of them remember about a subtree that has already been visited?

#### Exercise 13: Propagation and the Store by Hand

**Practice.** Reduce the following expressions by hand with the rules of Section 3.3, naming the rule used in each step. For the last two, write the store beside each line. Then check each result with an assertion.

1. `try 1 + (match 6 / 0 with 0 -> 1 | n -> n) with Division_by_zero -> 2`
2. `let r = ref 1 in r := !r + !r; !r * 3`
3. `let a = ref 0 in let b = a in a := 1; b := !a + 1; !a + !b`

In the second expression, can the result depend on which of the two reads in `!r + !r` happens first? Replace the first read by `(r := 5; !r)` and answer again.

#### Exercise 14: Three Interfaces for One Function

**Practice.** A list may have no element at a given position.

1. Without the library's `List.nth`, write `nth_exn : 'a list -> int -> 'a`, which raises `Invalid_argument` for a position outside the list; `nth_opt`, which returns an `option`; and `nth_res`, which returns a `result` whose `Error` says whether the position was negative or too large.
2. Define `nth_opt` a second time from `nth_exn`, and `nth_exn` from `nth_opt`, in one or two lines each.
3. Say which interface fits each of these callers, and why: a program that reads the position from a person; a function that has just checked `0 <= i && i < List.length l`; a function three calls below the only place that can report the error.

#### Exercise 15: The Order of Effects

**Experiment.** With `let next = make_counter ()`, predict the values of `(next (), next ())`, of `[next (); next (); next ()]` and of `next () - next ()` on the assumption that everything is evaluated from left to right. Then run them, each with a fresh counter. Explain what you see with the rules of Section 3.3, and rewrite each expression so that its value is fixed by those rules and not by the compiler. Do not put the values you observed for the original expressions into a test.

#### Exercise 16: A Memoizing Fixpoint

**Practice.**

1. Write `memoize : ('a -> 'b) -> 'a -> 'b`. It returns a function with a table of its own, created inside `memoize`, as `make_counter` returns a function with a cell of its own. The identity function on functions has the same type. What does the type leave unsaid?
2. `let fast = memoize fib` answers the second call `fast 20` from the table. Use the counter `calls` to show that the first call still makes 21891 calls of `fib`, and explain why.
3. Section 3.2 defined `fix`, which hands a function to itself for its recursive calls. Write `memo_fix` with the type that OCaml infers for `fix`, such that `memo_fix (fun fib n -> if n < 2 then n else fib (n - 1) + fib (n - 2))` computes each Fibonacci number once. Check the count with a counter inside the function you pass.
4. Give a function `f` and two calls after which `memoize f` and `f` have returned different results.

#### Exercise 17: An Evaluator Without Exceptions

**Practice.** For the language of Section 3.4, write `eval_result : (string * float) list -> t -> (float, string) result`. It never raises: an unbound variable `v` gives `Error v`. Keep the left-to-right order, and check that `Variable "first" +: Variable "second"` gives `Error "first"`. Count the lines of your function whose only job is to pass an `Error` on. Which interface would you choose for an evaluator of expressions that a person types at a prompt, and which for one that only receives expressions that the program built itself, with every variable bound?

#### Exercise 18: Failure as a Second Continuation

**Practice.** In `eval_cps` (Section 3.7) a failure still travels as an OCaml exception. Write `eval_cps2 env e ok err`, which never raises: it calls the continuation `ok` with the value of `e`, or the continuation `err` with the name of an unbound variable. Every call must be a tail call.

1. Which `err` does the evaluation of a right operand receive? Compare the number of steps that `eval_cps2` and the propagation rules of Section 3.3 need to discard the pending work.
2. In a copy of the definitions, add `Default of t * t` to the syntax: `Default (a, b)` has the value of `a`, or the value of `b` if the evaluation of `a` fails. Its case in `eval_cps2` contains no `try`. Which `err` does it pass to the evaluation of `a`?
3. A `try` in direct style therefore saves something and restores it when an exception arrives. Say what, in terms of the two continuations.

**Selected answer (1.3).** The `fix` rule is used four times, for the arguments 3, 2, 1 and 0. The largest context is `3 * (2 * (1 * ...))`, three pending multiplications, just before the last `match` selects its first branch.

**Selected answer (5.1).** `(0 * x) + y`. A pass that only looks at the original tree finds nothing to do at the root, since `0 * x` is not the literal `0`, and rewrites the left operand; the result `0 + y` needs a second pass. A rewrite below can create a redex above it, which is why a single top-down pass is not enough and why simplifying the parts first is.

**Selected answer (7).** At `Let`, the machine first pushes `Bind ("x", body, [])` and evaluates `Number 3.` in the empty environment, so an `x` in the bound expression would be `Unbound`. After `Return (3., [Bind ...])` it evaluates the body under `[("x", 3.)]`. The multiplication returns `12.`, the addition returns `14.`, and `Return (14., [])` is final. A `Let` binding is not recursive: `Let ("x", Variable "x", ...)` cannot supply its own value.

**Selected answer (13.3).** Both `let`s substitute the same location, so the expression becomes `loc1 := 1; loc1 := !loc1 + 1; !loc1 + !loc1` beside the store `loc1 = 0`. The first assignment stores 1. The second reads 1 and stores 2. Both final reads return 2, and the result is 4. Read as if `a` and `b` were two cells, the program would give 1 + 2 = 3.
