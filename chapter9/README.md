## Chapter 9: Algebraic Effects and Their Handlers

![Chapter 9 illustration](Curious_OCaml-chapter_9.jpg){.chapter-image}

**Prerequisites:** Chapter 3's continuations, Chapter 5's type inference and
interfaces, Chapter 11's typed expressions (GADTs), and Chapter 8's monads,
probability models and cooperative threads. **Route:** Part III. The compiled
projects are `projects/effects` (the scheduler) and `projects/probability`
(inference, shared with Chapter 8).

Chapter 8 described a computation with side effects as a value: a monadic
program built with `let*` and handed to an interpreter. OCaml 5 offers a second
way to separate a program from the meaning of its operations. The program
*performs* an operation ("give me the current state", "let another task run",
"draw a random number") with an ordinary function call. A *handler* installed
around the program receives the operation together with a *continuation*: the
suspended rest of the computation. The handler decides what the operation
means, and whether and when the rest runs.

We learn the mechanism on small handlers first. Then we use it twice at a
larger scale. A scheduler for cooperative threads raises the question of who
owns a suspended computation and how it is cancelled. A family of interpreters
for probabilistic programs runs one model by rejection sampling, by importance
sampling, by exact enumeration and by a particle filter.

The syntax in this chapter requires OCaml 5.3 or later. The
[OCaml manual's chapter on effect handlers](https://ocaml.org/manual/5.3/effects.html)
is the reference for everything we use.

### 9.1 From Monads to Effects

In Chapter 8, the body of a cooperative thread was written in a monad. Every
step was sequenced with `let*`, including the steps that have nothing to do
with threads, and each bind was a point where the scheduler could switch to
another thread:

<!-- book-skip: uses the thread monad of Chapter 8, which is not loaded here -->
```ocaml skip
let rec loop s n =
  let* () = return (Printf.printf "-- %s(%d)\n%!" s n) in
  if n > 0 then loop s (n-1)
  else return ()
```

A monad is infectious. Once a function is monadic its callers are monadic too,
and a plain function such as `Printf.printf` has to be wrapped in `return`
before it can take part. With effects, the same loop is ordinary OCaml:

<!-- book-skip: `yield` is defined together with the scheduler in Section 9.6 -->
```ocaml skip
let rec loop s n =
  Printf.printf "-- %s(%d)\n%!" s n;
  yield ();   (* an effect, written as a normal call *)
  if n > 0 then loop s (n - 1)
```

The thread now asks to be suspended by calling `yield ()`. Three things have
changed.

1. **Direct style.** An effect looks like a function call, not like a bind.
2. **No infection.** Code that performs no effects, like `Printf.printf`, is
   used unchanged, and so is code that merely calls a function that performs
   them.
3. **Separation of concerns.** The program says *which* operations occur. A
   handler, possibly far away on the call stack, decides *what they mean*.

#### A First Example

The smallest useful effect asks its surroundings for a string:

```ocaml env=effects
type _ Effect.t += Ask : string Effect.t

let greeting () = "Hello, " ^ Effect.perform Ask

let answer () =
  match greeting () with
  | text -> text
  | effect Ask, k -> Effect.Deep.continue k "reader"

let () = assert (answer () = "Hello, reader")
```

The first line declares an operation `Ask` whose result is a `string`. The
function `greeting` performs it in the middle of a concatenation. At that
moment `greeting` stops, and control moves to the nearest enclosing handler
that has a case for `Ask`: the branch `effect Ask, k` in `answer`. The variable
`k` is the continuation. It stands for everything `greeting` still had to do:
take a string, put `"Hello, "` in front of it, and return. Calling
`Effect.Deep.continue k "reader"` resumes `greeting` as if `Effect.perform Ask`
had returned `"reader"`. When `greeting` finally returns, the ordinary branch
`text -> text` receives its value. On the call stack, the frame of `greeting`
sits above the frame of the handler. `perform` lifts it off as `k`, and
`continue` puts the same frame back.

![The call stack of answer () at three moments. Performing Ask detaches the frame of greeting, with its pending concatenation, as the continuation k. Continuing k puts the frame back with the hole filled.](ch9-perform-continue.svg){.technical-figure}

The program does not know where the name comes from. A different handler gives
the same program a different meaning, and can also post-process its result:

```ocaml env=effects
let shout () =
  match greeting () with
  | text -> String.uppercase_ascii text
  | effect Ask, k -> Effect.Deep.continue k "world"

let () = assert (shout () = "HELLO, WORLD")
```

What if nobody handles the operation? The type of `greeting` is
`unit -> string`; it does not mention `Ask`. OCaml does not track in types
which effects a function may perform, so a missing handler is found only at
run time, as the exception `Effect.Unhandled`:

```ocaml env=effects
let () =
  match greeting () with
  | _ -> assert false
  | exception Effect.Unhandled Ask -> ()
```

#### Effects and Exceptions

The handler syntax resembles `try ... with` on purpose. Performing an effect is
like raising an exception: both search the call stack for the nearest handler
with a matching case. The difference is what happens to the code between the
handler and the place where the search started. An exception discards it:

```ocaml env=effects
exception Missing_name

let greeting_exn () = "Hello, " ^ raise Missing_name

let fallback () =
  try greeting_exn () with Missing_name -> "Hello, nobody"

let () = assert (fallback () = "Hello, nobody")
```

The handler in `fallback` had to rebuild the whole greeting, because the
pending concatenation was thrown away together with the stack of
`greeting_exn`. `raise` never returns. `perform` can return, because the
handler receives the discarded part as a value and may run it.

| | Exception | Effect |
|---|---|---|
| Declaration | `exception E of t` extends `exn` | `type _ Effect.t += E : t -> r Effect.t` |
| Signalling | `raise (E x)` never returns | `perform (E x)` returns an `r` when resumed |
| Handling | `try ... with E x -> ...` | `match ... with effect (E x), k -> ...` |
| Rest of the computation | discarded | given to the handler as `k` |
| No handler | uncaught exception | `Effect.Unhandled` |

An exception is the special case of an effect whose handler never resumes.

#### Effects and Monads

Compare the handler with a monadic bind. In `let* name = ask in rest`, the
function `fun name -> rest` is passed to `bind` explicitly: it is the
continuation of `ask`, written by the programmer. With an effect, the
continuation is not written anywhere. The runtime finds it on the call stack
and hands it to the handler as `k`. Two consequences follow.

A monadic type such as `'a t` records that a computation uses the monad's
operations, and a program cannot run them without an interpreter for `t`. An
effectful function has an ordinary type, and forgetting the handler is a
run-time error.

A monadic continuation is an ordinary function, which an interpreter may call
any number of times; Chapter 8's list monad calls it once per alternative. An
effect continuation is a piece of the stack and may be resumed *at most once*.
Section 9.5 turns this restriction into a discipline, and the probabilistic
interpreters at the end of the chapter work around it.

### 9.2 Operations Have Result Types

`Ask : string Effect.t` declared an operation together with the type of its
result, and the handler was then obliged to continue `k` with a string. The
type `Effect.t` can express this because it is a *generalized algebraic
datatype* (GADT). Chapter 11 introduced GADTs with a typed expression
language. This section recalls that example and adds what Chapter 11 did not
need: the cases that an index type rules out, existential type variables, and
the place of refinement in Chapter 5's type inference. Then we return to
`Effect.t`.

#### Typed Expressions, Recalled

In a GADT each constructor is declared with its full type and chooses the
type parameter of its result. Here is the closed type `exp` of Chapter 11
again:

```ocaml env=gadt
type _ exp =
  | Number : float -> float exp
  | Add : float exp * float exp -> float exp
  | Less : float exp * float exp -> bool exp
  | If : bool exp * 'a exp * 'a exp -> 'a exp
```

`Add` accepts only expressions that produce floats, and `If` needs a
condition that produces a Boolean. The evaluator returns a value of the type
that the index of its argument promises:

```ocaml env=gadt
let rec eval : type a. a exp -> a = function
  | Number n -> n                         (* here a = float *)
  | Add (e1, e2) -> eval e1 +. eval e2    (* here a = float *)
  | Less (e1, e2) -> eval e1 < eval e2    (* here a = bool *)
  | If (condition, yes, no) ->
      if eval condition then eval yes else eval no

let () =
  let test = Less (Number 1., Number 2.) in
  assert (eval test = true);
  assert (eval (If (test, Number 3., Number 4.)) = 3.)
```

The annotation `type a. a exp -> a` introduces `a` as a *locally abstract
type*, which the checker refines in each branch. The argument has type
`a exp`. In the first branch it was built by `Number`, which only builds
values of type `float exp`, so in that branch `a = float`, and `n`, a
`float`, is an acceptable value of the result type `a`. In the `Less` branch
the same result type `a` is `bool`. One call of `eval` on the expression of
the assertion visits nodes of both types: the recursive call on the condition
returns a `bool`, and the one on the chosen branch a `float`.

![The expression of the assertion as a tree. Each node has its own index type, and eval returns a value of that type: a Boolean at the condition, floats elsewhere. The else-branch is never evaluated.](ch9-gadt-eval-tree.svg){.technical-figure}

#### Cases That Types Rule Out

Chapter 11 went on to *extensible* GADTs, where every match needs a catch-all
case because new constructors may appear. For a closed GADT the checker can
do the opposite and *remove* cases. A function on `float exp` need not
mention `Less`, and the exhaustiveness checker agrees, because a `Less` node
can never have type `float exp`:

```ocaml env=gadt
let rec size : float exp -> int = function
  | Number _ -> 1
  | Add (e1, e2) -> size e1 + size e2
  | If (_, yes, no) -> 1 + max (size yes) (size no)

let () =
  let test = Less (Number 1., Number 2.) in
  let choice = If (test, Number 2., Number 3.) in
  assert (size (Add (Number 1., choice)) = 3)
```

#### Existential Types in GADTs

A constructor may mention a type variable in its arguments that does not occur
in its result. Such a variable is *existential*: some type was used when the
value was built, but the type of the value no longer says which.

```ocaml env=gadt
type printable =
  | Printable : { value : 'a; print : 'a -> string } -> printable
```

Any value can be packed together with a function that knows how to print it,
and values of different types then fit into one list:

```ocaml env=gadt
let examples = [
  Printable { value = 42; print = string_of_int };
  Printable { value = "hello"; print = Fun.id };
  Printable { value = [1; 2; 3]; print = fun l ->
      "[" ^ String.concat "; " (List.map string_of_int l) ^ "]" }
]

let print_all items =
  List.map (fun (Printable { value; print }) -> print value) items

let () = assert (print_all examples = ["42"; "hello"; "[1; 2; 3]"])
```

Inside the pattern, `print value` is well typed because both fields refer to
the same unknown type. We cannot return `value` itself out of the match: its
type has no name outside.

#### Connection to Type Inference

Chapter 5 generated type constraints from a program. A pattern $p$ matched
against a value of type $\tau_1$ contributes
$[\![ \Sigma \vdash p \uparrow \tau_1 ]\!] = \exists \overline{\beta} [D] \Gamma'$:
fresh unknowns $\overline{\beta}$, equations $D$ saying that $\tau_1$ is an
instance of the constructor's result type, and an environment $\Gamma'$ for
the pattern's variables. A clause $p.e$ was then typed by

$$[\![ \Gamma, \Sigma \vdash p.e : \tau_1 \rightarrow \tau_2 ]\!] = \exists \overline{\beta} . (D \wedge [\![ \Gamma \Gamma' \vdash e : \tau_2 ]\!])$$

In this rule the equations $D$ are *obligations*. Unification discharges them
by choosing the unknowns $\overline{\beta}$ and the unknowns in $\tau_1$.

In `eval` that reading fails. The matched value has type `a exp`, and `a` is
not an unknown: the annotation says that `eval` must work for every `a`. For
the pattern `Number n`, the equations $D$ are
$\text{float exp} \doteq a \ \text{exp}$, that is $a \doteq \text{float}$,
and no choice of unknowns makes the parameter `a` equal to `float`. But this
equation does not need solving. When the clause runs, the value *was* built
by `Number`, so the equation holds. For a GADT the pattern's equations are
*assumptions* under which the body is checked, and the clause contributes an
implication:

$$[\![ \Gamma, \Sigma \vdash p.e : \tau_1 \rightarrow \tau_2 ]\!] = \forall \overline{\beta} . (D \Rightarrow [\![ \Gamma \Gamma' \vdash e : \tau_2 ]\!])$$

For the `Number n` clause of `eval`:

- the pattern gives $D = (a \doteq \text{float})$ and
  $\Gamma' = \{n : \text{float}\}$;
- the constraint is $(a \doteq \text{float}) \Rightarrow [\![ n : \text{float} \vdash n : a ]\!]$;
- under the assumption $a \doteq \text{float}$, the body `n : float` has the
  required type $a$.

Each branch is checked under its own assumptions, which is why different
branches of one match can return values of different types. The quantifier
$\forall \overline{\beta}$ accounts for existential types as well. In the
pattern `Printable { value; print }`, $\beta$ is the unknown type of `value`.
The body must be well typed for every $\beta$, so it may apply `print` to
`value`, but it cannot return a value whose type mentions $\beta$.

In general, the equations that only determine unknowns are still solved as in
Chapter 5, and those that constrain a parameter such as `a` are assumed.
Solving constraints with implications is harder than solving equations, and
OCaml asks for the `type a.` annotation instead of guessing where refinement
is intended.

#### GADTs and Effects

The standard library declares `type _ Effect.t = ..`. This is an extensible
GADT, like `type _ expr = ..` in Chapter 11: constructors can be added
anywhere in a program with `+=`, the way `exception` declarations add
constructors to `exn`, and each new constructor states the type its operation
returns:

```ocaml env=effects
type _ Effect.t +=
  | Get : int Effect.t           (* returns an int *)
  | Put : int -> unit Effect.t   (* takes an int, returns unit *)
```

Matching on an effect in a handler refines the type of the continuation, just
as matching on `Number` refined the result type of `eval`:

```ocaml env=effects
let with_constant_state f =
  match f () with
  | result -> result
  | effect Get, k -> Effect.Deep.continue k 42
      (* k expects an int, because Get : int Effect.t *)
  | effect (Put _), k -> Effect.Deep.continue k ()
      (* k expects unit, because Put _ : unit Effect.t *)

let () =
  let program () =
    Effect.perform (Put 1);
    Effect.perform Get + 1 in
  assert (with_constant_state program = 43)
```

Writing `Effect.Deep.continue k "hello"` in the `Get` branch is a type error.
An effect constructor is a typed request, not a tag in an untyped message
channel.

### 9.3 Performing and Handling Effects

#### Performing

`Effect.perform` takes an operation of type `'a Effect.t` and returns an `'a`.
It is customary to wrap each operation in a function:

```ocaml env=effects
let get () = Effect.perform Get
let put n = Effect.perform (Put n)
```

Now `get : unit -> int` and `put : int -> unit` look like the interface of a
mutable cell, although no cell exists yet.

Two restrictions are easy to trip over. The `Effect` module is still marked
unstable in the standard library, so details may change between OCaml
releases. And a handler does not reach across a call from C back into OCaml:
an effect performed inside such a callback must be handled inside it.

#### Handling

A handler is a `match ... with` or `try ... with` that has `effect` cases. Use
`try` when the result of the computation is returned unchanged:

```ocaml env=effects
let () =
  let state = ref 0 in
  let result =
    try put 10; get () + get () with
    | effect Get, k -> Effect.Deep.continue k !state
    | effect (Put n), k -> state := n; Effect.Deep.continue k ()
  in
  assert (result = 20)
```

Here the handler finally supplies a cell. `put 10` stores into it and each
`get ()` reads it.

The pattern `effect E, k` matches when the computation performs `E`. The
continuation has type `(a, b) Effect.Deep.continuation`, where `a` is the
result type of the operation and `b` is the type of the whole handled
expression. A handler can do three things with it:

- **continue**: `Effect.Deep.continue k v` resumes the computation, and `v`
  becomes the value of `perform`;
- **discontinue**: `Effect.Deep.discontinue k exn` resumes it by raising `exn`
  at the `perform`, so that the computation unwinds through its own exception
  handlers and cleanup code;
- **store** `k` in a data structure and do one of the two later. Schedulers
  work this way.

A `match` handler has three kinds of cases: ordinary patterns for the value the
computation returns, `exception` patterns for exceptions it raises, and
`effect` patterns for operations it performs.

`continue` is itself an expression with a value: the value of the handled
expression once the resumed computation has finished. A handler can therefore
do work *after* the rest of the computation. Here an operation `Emit` outputs
an integer, and the handler collects all outputs into a list:

```ocaml env=effects
type _ Effect.t += Emit : int -> unit Effect.t

let collect f =
  match f () with
  | () -> []
  | effect (Emit x), k -> x :: Effect.Deep.continue k ()

let () =
  let countdown () =
    for i = 3 downto 1 do Effect.perform (Emit i) done in
  assert (collect countdown = [3; 2; 1])
```

When `countdown` emits 3, the handler resumes it and waits. The resumed loop
emits 2, which is handled the same way, and so on, until the loop returns `()`
and the value case answers `[]`. Then the pending conses run from the inside
out. This works because the handler stays installed while the continuation
runs, a point we return to under "Deep and Shallow Handlers".

#### The Handler as a Record

The `effect` syntax is shorthand for a call to `Effect.Deep.match_with` with a
record of three functions. We will read a scheduler written in that form, so
here is the state handler again:

```ocaml env=effects
let run_state : type b. int -> (unit -> b) -> b = fun init f ->
  let state = ref init in
  Effect.Deep.match_with f () {
    retc = (fun result -> result);   (* the computation returned *)
    exnc = raise;                    (* the computation raised *)
    effc = (fun (type a) (operation : a Effect.t) ->
      match operation with
      | Get -> Some (fun (k : (a, b) Effect.Deep.continuation) ->
          Effect.Deep.continue k !state)
      | Put n -> Some (fun (k : (a, b) Effect.Deep.continuation) ->
          state := n; Effect.Deep.continue k ())
      | _ -> None) }

let () =
  let program () = put (get () + 1); get () in
  assert (run_state 1 program = 2)
```

`retc` and `exnc` are the value and exception cases. `effc` receives the
operation and answers `None` ("not mine, ask the next handler outward") or
`Some` function that takes the continuation. Both annotations are locally
abstract types as in Section 9.2. `b` names the result type of the handled
computation. `a` is the result type of the operation: matching `operation`
against `Get` refines `a` to `int`, which is what lets `continue k !state`
type-check.

#### Deep and Shallow Handlers

OCaml provides two kinds of handlers, in `Effect.Deep` and `Effect.Shallow`.

- A **deep** handler stays installed when it resumes a continuation.
  Operations performed after the resumption reach the same handler.
- A **shallow** handler handles one operation. The continuation it receives
  runs without it, and the code that resumes the continuation chooses a
  handler for the next operation.

Shallow handlers allow the interpretation to change from one operation to the
next, at the price of more bookkeeping. This chapter uses deep handlers
throughout.

### 9.4 State with Effects

The handler for `Get` and `Put` can be packaged as a function that runs any
computation with a private cell:

```ocaml env=effects
module State = struct
  type _ Effect.t +=
    | SGet : int Effect.t
    | SPut : int -> unit Effect.t

  let get () = Effect.perform SGet
  let put n = Effect.perform (SPut n)

  let run : type a. int -> (unit -> a) -> a = fun init f ->
    let state = ref init in
    try f () with
    | effect SGet, k -> Effect.Deep.continue k !state
    | effect (SPut n), k -> state := n; Effect.Deep.continue k ()
end
```

A stateful computation is written against `get` and `put` only:

```ocaml env=effects
let counter () =
  let open State in
  for _ = 1 to 5 do
    put (get () + 1)
  done;
  get ()

let () = assert (State.run 0 counter = 5)
```

`counter` describes *which* state operations happen. `State.run` decides *how*
they are implemented, here with a reference that no other code can see.
Another handler could log every `put`, keep a history for undo, or forbid
writes, and `counter` would not change.

Handlers nest like `try` blocks: an operation goes to the innermost handler
that has a case for it. Each `State.run` therefore owns a separate cell:

```ocaml env=effects
let () =
  let total =
    State.run 1 (fun () ->
      let inner = State.run 10 (fun () ->
        State.put (State.get () + 1);
        State.get ()) in
      inner + State.get ()) in
  assert (total = 12)
```

The inner computation saw 10 and stored 11. The outer cell still holds 1.

### 9.5 Consume a Continuation Exactly Once

A handler may store a continuation and return without resuming it. This is the
basis of everything that follows, and it comes with an obligation.

OCaml continuations are *one-shot*. A continuation is the suspended stack
itself, not a copy of it, and resuming it uses it up. A second resumption
raises `Effect.Continuation_already_resumed`:

```ocaml env=ownership
type _ Effect.t += Pause : unit Effect.t

let () =
  match Effect.perform Pause with
  | () -> ()
  | effect Pause, k ->
      Effect.Deep.continue k ();
      (match Effect.Deep.continue k () with
       | () -> assert false
       | exception Effect.Continuation_already_resumed -> ())
```

Resuming twice is detected. Resuming *never* is not, and is worse. A suspended
computation may be in the middle of a `Fun.protect`, holding a file or a lock
whose release code runs only when the computation returns or raises. If the
handler simply forgets `k`, that code never runs.

So a stored continuation has an *owner*: the one place responsible for
eventually consuming it, with `continue` if the computation should go on or
with `discontinue` if it should be abandoned. Discontinuing is how an
abandoned computation gets to clean up:

```ocaml env=ownership
exception Stop

let saved : (unit, unit) Effect.Deep.continuation option ref =
  ref None
let released = ref 0

let () =
  (match Fun.protect ~finally:(fun () -> incr released)
     (fun () -> Effect.perform Pause) with
   | () -> ()
   | effect Pause, k -> saved := Some k);
  assert (!released = 0);   (* suspended inside Fun.protect *)
  let k = Option.get !saved in
  saved := None;   (* empty the owner's slot before resuming *)
  (try Effect.Deep.discontinue k Stop with Stop -> ());
  assert (!released = 1)
```

The handler stores `k` in the slot `saved` and returns, so the `match` ends
while the protected computation is still suspended. Later the owner takes `k`
out of the slot and discontinues it. `Stop` is raised at the `perform`,
travels through `Fun.protect`, which runs the release function, and leaves the
computation.

The order of the two steps is the rule to remember: *empty the slot first,
then resume*. The resumed code can run anything, including code that looks
into the same slot. If the slot still held `k`, that code could try to consume
it a second time.

The scheduler of the next section stores continuations without following this
discipline. We will see what it gets right, then what it loses.

### 9.6 Lightweight Threads with Effects

Chapter 8 implemented cooperative threads as a monad, with thread bodies
written in `let*` style. With effects a thread is an ordinary function, and
the scheduler is a handler that keeps continuations in a queue.

#### The Thread Interface

Threads run concurrently, give up control voluntarily, and eventually produce
results:

```ocaml env=threads
module type THREADS = sig
  type 'a promise
  val async : (unit -> 'a) -> 'a promise  (* start a new thread *)
  val await : 'a promise -> 'a            (* wait for its result *)
  val yield : unit -> unit                (* let others run *)
  val run : (unit -> 'a) -> 'a            (* run the scheduler *)
end
```

A *promise* stands for a result that will exist later. `async` starts a thread
and returns its promise at once, `await` waits for the result, and `yield`
lets the other threads take a turn.

#### The Scheduler

There are three operations, one for each of `async`, `await` and `yield`. A
promise is a mutable cell: it starts as `Pending`, holding the continuations of
the threads that wait for it, and becomes `Done` when the result exists.

```ocaml env=threads
module Threads : THREADS = struct
  type 'a waiter = ('a, unit) Effect.Deep.continuation
  type 'a promise_state =
    | Pending of 'a waiter list   (* threads waiting for it *)
    | Done of 'a                  (* the result *)
  type 'a promise = 'a promise_state ref

  type _ Effect.t +=
    | Async : (unit -> 'a) -> 'a promise Effect.t  (* fork *)
    | Await : 'a promise -> 'a Effect.t            (* wait *)
    | Yield : unit Effect.t                        (* step aside *)

  let async f = Effect.perform (Async f)
  let await p = Effect.perform (Await p)
  let yield () = Effect.perform Yield

  let ready : (unit -> unit) Queue.t = Queue.create ()
  let enqueue job = Queue.push job ready

  let fulfill p v =
    match !p with
    | Done _ -> failwith "promise already fulfilled"
    | Pending waiters ->
        p := Done v;
        List.iter
          (fun k -> enqueue (fun () -> Effect.Deep.continue k v))
          (List.rev waiters)

  (* Enqueue a new thread for [f]; return its promise at once. *)
  let rec fork : 'a. (unit -> 'a) -> 'a promise = fun f ->
    let p = ref (Pending []) in
    enqueue (fun () ->
      match f () with
      | v -> fulfill p v
      | effect (Async g), k -> Effect.Deep.continue k (fork g)
      | effect (Await p'), k ->
          (match !p' with
           | Done v -> Effect.Deep.continue k v
           | Pending ks -> p' := Pending (k :: ks))
      | effect Yield, k ->
          enqueue (fun () -> Effect.Deep.continue k ()));
    p

  let run main =
    Queue.clear ready;
    let p = fork main in
    while not (Queue.is_empty ready) do (Queue.pop ready) () done;
    match !p with
    | Done v -> v
    | Pending _ -> failwith "main thread did not complete"
end
```

The queue `ready` holds jobs: functions that run one thread until it next
stops. The loop in `run` is the only code that takes jobs out of the queue.
Everything else puts jobs in.

- **Async.** `fork g` wraps the new thread in a handler, enqueues it, and
  returns a pending promise. The parent is continued immediately with that
  promise. The child has not run yet.
- **Yield.** The handler wraps the continuation in a job, puts it at the back
  of the queue and returns. Returning from a handler without resuming `k` ends
  the current job, so control falls back to the loop in `run`, which starts
  the next job. This is round-robin scheduling.
- **Await.** If the promise is `Done`, the thread continues at once with the
  value. If it is `Pending`, the continuation joins the promise's waiters and
  the handler returns: the thread is now parked outside the queue.
- **Completion.** When a thread's function returns `v`, `fulfill` stores the
  value and moves every waiter into the queue.

The polymorphic annotation on `fork` is needed because a thread of one result
type may start a thread of another.

#### Testing the Implementation

Here is the loop from the beginning of the chapter, in two threads:

```ocaml env=threads
let demo () =
  Threads.run (fun () ->
    let rec loop s n =
      Printf.printf "-- %s(%d)\n%!" s n;
      Threads.yield ();
      if n > 0 then loop s (n - 1) in
    let p1 = Threads.async (fun () -> loop "A" 3) in
    let p2 = Threads.async (fun () -> loop "B" 2) in
    Threads.await p1;
    Threads.await p2;
    Printf.printf "Done!\n%!")
```

Before reading on, predict the order of the lines.

```ocaml env=threads
# demo ();;
-- A(3)
-- B(2)
-- A(2)
-- B(1)
-- A(1)
-- B(0)
-- A(0)
Done!
- : unit = ()
```

Compare the thread body with the monadic version of Chapter 8, where every
step, the print included, went through `let*` and `return`. Here
`Printf.printf` is called directly, and the thread is suspended exactly where
it says `yield ()`. The bookkeeping has moved out of the thread bodies and
into the handler.

Promises carry results back to the thread that awaits them:

```ocaml env=threads
let () =
  let total = Threads.run (fun () ->
    let p = Threads.async (fun () -> Threads.yield (); 20) in
    let q = Threads.async (fun () -> 22) in
    let a = Threads.await p in
    let b = Threads.await q in
    a + b) in
  assert (total = 42)
```

A test should not depend on reading printed output. We record events in a list
and assert the interleaving:

```ocaml env=threads
let events = ref []
let log event = events := event :: !events
let trace program = events := []; program (); List.rev !events

let () =
  let worker name () =
    log (name ^ "1");
    Threads.yield ();
    log (name ^ "2") in
  let seen = trace (fun () ->
    Threads.run (fun () ->
      let a = Threads.async (worker "A") in
      let b = Threads.async (worker "B") in
      Threads.await a;
      Threads.await b)) in
  assert (seen = ["A1"; "B1"; "A2"; "B2"])
```

The trace follows from the queue alone. The main thread forks A and B, which
puts them in the queue in that order, and then parks itself on A's promise. A
logs `A1` and yields behind B. B logs `B1` and yields behind A. A logs `A2`,
finishes, and its promise moves the main thread into the queue behind B. B
logs `B2`. The main thread wakes up, finds B's promise already done, and
returns.

![The A/B program, one row per job that run takes from the ready queue. The queue after each job, and the main thread parked on the promise of A, determine the next row. The Logs column read downwards is the asserted trace.](ch9-threads-queue.svg){.technical-figure}

#### What This Scheduler Leaves Open

`Threads` stores continuations in a queue and in promises, and nothing owns
them. As long as every thread runs to completion, that is invisible. When one
thread fails, it is not:

```ocaml env=threads
let () =
  let seen = trace (fun () ->
    try
      Threads.run (fun () ->
        let _ = Threads.async (fun () ->
          Fun.protect ~finally:(fun () -> log "released")
            (fun () -> log "opened"; Threads.yield ())) in
        let _ = Threads.async (fun () -> failwith "child") in
        ())
    with Failure _ -> log "run failed") in
  assert (seen = ["opened"; "run failed"])
```

The first child opens its resource and yields. The second child raises; the
exception leaves the loop in `run`, and `run` fails. The first child is still
sitting in the queue, suspended inside `Fun.protect`, and nobody will ever
resume it. Its resource is never released.

The same loss happens when `run` ends with threads still parked on a promise
that is never fulfilled. There is also no way to cancel a thread, and because
the queue is global, a call to `run` inside a thread wipes the outer
scheduler's queue. Each of these needs a decision before it needs code.

### 9.7 Define the Scheduling Policy First

The rest of the scheduler story uses a second, more careful runtime, compiled
in `projects/effects`. Before its code, here is what it promises. Its
operations are `spawn`, `yield`, `await` and `cancel`; a spawned computation
is called a *task*, and the computation passed to `run` is the *root* task.

| Event | Policy |
|---|---|
| Spawn | Enqueue a new child; return its handle without running the child |
| Yield | Put the current continuation at the back of the FIFO ready queue |
| Await | Suspend until the target finishes; then return, or raise the target's exception |
| Cancel | Discontinue the target's suspended work with `Cancelled`; never start a cancelled child |
| Child failure | Stop the run, cancel unfinished tasks, then raise the first failure |
| Root completion | Cancel unfinished children before returning |
| No runnable task while the root is unfinished | Raise `Deadlock` after releasing suspended work |
| Nested run | Own a separate queue and reject handles from another run |

Every row answers a question that `Threads` left open. Under this policy no
continuation outlives the call to `run` that created it: when `run` returns or
raises, every task has either finished or been discontinued. This property is
called *structured concurrency*.

Tasks are cooperative. A task that never performs a scheduler operation keeps
all others from running. The runtime also relies on two rules it cannot
enforce: a task must not catch `Cancelled` and carry on indefinitely, and
cleanup code must not suspend. Finally, this is concurrency on one domain:
tasks interleave, and no two run at the same time. Running tasks in parallel
on several domains would need synchronization that this runtime does not have.

The public interface is small:

<!-- $MDX file=../projects/effects/runtime.mli -->
```ocaml
(** A single-domain teaching scheduler. Cancellation is
    cooperative: task code must not swallow Cancelled indefinitely,
    and cleanup must not suspend. *)
type task
exception Cancelled
exception Deadlock
val run : (unit -> unit) -> unit
val spawn : (unit -> unit) -> task
val yield : unit -> unit
val await : task -> unit
val cancel : task -> unit
```

To keep the task record simple, a task is a `unit -> unit` function. A task
that computes something stores it in a reference; Exercise 6 asks for typed
results.

The A/B program gives the same trace as before:

```ocaml env=threads
let worker name () =
  log (name ^ "1");
  Runtime.yield ();
  log (name ^ "2")

let () =
  let seen = trace (fun () ->
    Runtime.run (fun () ->
      let a = Runtime.spawn (worker "A") in
      let b = Runtime.spawn (worker "B") in
      Runtime.await a;
      Runtime.await b)) in
  assert (seen = ["A1"; "B1"; "A2"; "B2"])
```

### 9.8 The Runtime and Its Ownership Invariant

A task is in one of four states:

- `New f`: created, with its function `f` not yet called;
- `Running`: currently executing, or about to;
- `Paused s`: suspended at a `yield` or an `await`, with `s` holding the two
  ways to consume its continuation, `resume` and `abort`;
- `Finished r`: done, with `r` either `Ok ()` or `Error exn`.

Only a `Paused` task holds a continuation. The task record is the owner's
slot of Section 9.5, and the state field says whether the slot is full. A task
becomes `Running` at its first turn, alternates between `Running` and `Paused`
as it suspends and is resumed, and ends as `Finished`. A task that is
cancelled before its first turn goes from `New` straight to `Finished`.

![The states of a task and the moves between them. Both moves out of Paused, resumption by the driver and cancellation, set the state to Running before they consume the continuation.](ch9-task-states.svg){.technical-figure}

Here is the complete implementation. It uses the record form of a handler
from Section 9.3. Read the type definitions and the functions `enqueue`,
`create` and `finish` first, then the four `effc` cases, then `drive`.

<!-- $MDX file=../projects/effects/runtime.ml -->
```ocaml
open Effect
open Effect.Deep

exception Cancelled
exception Deadlock

type task = {
  owner : int;
  mutable state : state;
  mutable cancelled : bool;
  mutable queued : bool;
  mutable waiters : task list;
}
and state =
  | New of (unit -> unit)
  | Running
  | Paused of suspension
  | Finished of (unit, exn) result
and suspension = { resume : unit -> unit; abort : exn -> unit }

type _ Effect.t +=
  | Spawn : (unit -> unit) -> task Effect.t
  | Yield : unit Effect.t
  | Await : task -> unit Effect.t
  | Cancel : task -> unit Effect.t

let spawn f = perform (Spawn f)
let yield () = perform Yield
let await task = perform (Await task)
let cancel task = perform (Cancel task)
let next_owner = ref 0

let run main =
  incr next_owner;
  let owner = !next_owner in
  let queue = Queue.create () and tasks = ref []
  and failure = ref None in
  let enqueue task =
    match task.state with
    | Finished _ | Running -> ()
    | New _ | Paused _ ->
      if not task.queued then
        (task.queued <- true; Queue.add task queue) in
  let create f =
    let task = {owner; state=New f; cancelled=false; queued=false;
                waiters=[]} in
    tasks := task :: !tasks; enqueue task; task in
  let finish task result =
    task.state <- Finished result;
    (match result with
     | Error Cancelled | Ok () -> ()
     | Error exn -> if !failure = None then failure := Some exn);
    List.iter enqueue (List.rev task.waiters);
    task.waiters <- [] in
  let rec stop task =
    task.cancelled <- true;
    match task.state with
    | Finished _ -> ()
    | New _ -> finish task (Error Cancelled)
    | Running -> () (* Delivered at the next scheduler operation *)
    | Paused continuation ->
      (* Consume the ownership slot before resuming. *)
      task.state <- Running;
      continuation.abort Cancelled
  and start task f =
    match_with f () {
      retc = (fun () -> finish task (Ok ()));
      exnc = (fun exn -> finish task (Error exn));
      effc = (fun (type a) (operation : a Effect.t) ->
        match operation with
        | Yield -> Some (fun (k : (a, unit) continuation) ->
          if task.cancelled then discontinue k Cancelled
          else begin
            task.state <- Paused {
              resume=(fun () -> continue k ());
              abort=(fun exn -> discontinue k exn)};
            enqueue task
          end)
        | Spawn f -> Some (fun (k : (a, unit) continuation) ->
          if task.cancelled then discontinue k Cancelled
          else let child = create f in continue k child)
        | Cancel target ->
          Some (fun (k : (a, unit) continuation) ->
          if target.owner <> owner then
            discontinue k
              (Invalid_argument "task belongs to another run")
          else if target == task || task.cancelled then begin
            task.cancelled <- true; discontinue k Cancelled
          end else (stop target; continue k ()))
        | Await target -> Some (fun (k : (a, unit) continuation) ->
          if target.owner <> owner then
            discontinue k
              (Invalid_argument "task belongs to another run")
          else if task.cancelled then discontinue k Cancelled
          else
            let resume () = match target.state with
              | Finished (Ok ()) -> continue k ()
              | Finished (Error exn) -> discontinue k exn
              | _ ->
                failwith "scheduler resumed an unfinished await" in
            (match target.state with
             | Finished _ -> resume ()
             | _ ->
               let abort exn = discontinue k exn in
               task.state <- Paused {resume; abort};
               target.waiters <- task :: target.waiters))
        | _ -> None)
    }
  in
  let root = create main in
  let rec drive () =
    match !failure, root.state with
    | Some _, _ | _, Finished _ -> ()
    | None, _ when Queue.is_empty queue -> failure := Some Deadlock
    | None, _ ->
      let task = Queue.take queue in
      task.queued <- false;
      (match task.state with
       | New f -> task.state <- Running; start task f
       | Paused continuation ->
         task.state <- Running; continuation.resume ()
       | Running | Finished _ -> ());
      drive () in
  (* Scope exit cancels children, including blocked awaiters. *)
  Fun.protect ~finally:(fun () -> List.iter stop !tasks) drive;
  match !failure, root.state with
  | Some exn, _ -> raise exn
  | None, Finished (Ok ()) -> ()
  | None, Finished (Error exn) -> raise exn
  | _ -> raise Deadlock
```

**The driver.** `drive` is the only code that takes tasks out of the queue. It
stops when the root has finished or a failure has been recorded. Otherwise it
takes the next task and starts it (`New`) or resumes it (`Paused`). An empty
queue while the root is unfinished means every remaining task waits for
another: a deadlock.

**Spawn and yield** follow the policy table directly. `create` registers the
child and enqueues it; the parent continues with the handle. A yield stores
the continuation in the task and enqueues the task behind the others.

**Await.** If the target has finished, the awaiting task continues at once.
Otherwise it is parked: its state becomes `Paused` and it joins the target's
`waiters`, outside the queue. When the target finishes, `finish` enqueues its
waiters. The stored `resume` closure looks at the target's final result when
it eventually runs, and either continues or re-raises the target's exception.
Being woken does not by itself mean that the target succeeded.

**Cancel.** `stop` marks the target as cancelled, and then acts according to
its state. A `New` task is finished on the spot with `Error Cancelled`; its
function is never called, so it has acquired nothing. A `Paused` task is
discontinued with `Cancelled`, which unwinds it through its cleanup code
before `cancel` returns. For a `Running` task only the flag is set. Every
`effc` case checks the flag first, so such a task receives `Cancelled` at its
next scheduler operation. A task that cancels itself is discontinued at once.

**The ownership invariant.** Both `drive` and `stop` set the state to
`Running` *before* they call `resume` or `abort`. This is the rule "empty the
slot first" from Section 9.5. A queue can contain a stale entry for a task
that was cancelled while it waited for its turn. When `drive` reaches the
entry, the task is `Finished`, and nothing happens. The `queued` flag keeps a
task from being enqueued twice while it waits for one turn. A cancelled task
may still be listed among the waiters of the task it awaited; when that task
finishes, enqueueing the already finished waiter does nothing.

![The owner clears its slot before continuing or cancelling a suspended computation. A later suspension supplies a fresh continuation.](continuation-ownership.svg){.technical-figure}

**Scope exit.** `drive` runs under `Fun.protect`, whose finalizer calls `stop`
on every task of the run. Whatever ends the run (the root returning, a
failure, a deadlock), all tasks that are still paused are discontinued and
all tasks that never started are marked finished. If a child failed, its
exception was recorded by `finish` before the siblings were cancelled, so the
original failure is the one `run` raises.

We now check the rows of the policy table one at a time. Each task below
guards a resource and logs what happens to it:

```ocaml env=threads
let guarded name () =
  Fun.protect ~finally:(fun () -> log (name ^ " released"))
    (fun () ->
      log (name ^ " opened");
      Runtime.yield ();
      log (name ^ " done"))
```

**Root completion cancels children.** The root spawns a child, yields once so
that the child can start, and returns while the child is paused:

```ocaml env=threads
let () =
  let seen = trace (fun () ->
    Runtime.run (fun () ->
      ignore (Runtime.spawn (guarded "C"));
      Runtime.yield ())) in
  assert (seen = ["C opened"; "C released"])
```

The child never logs `C done`, and its resource is released.

**Cancellation.** Cancelling a paused task releases its resource before
`cancel` returns. Cancelling it again does nothing, because it is finished:

```ocaml env=threads
let () =
  let seen = trace (fun () ->
    Runtime.run (fun () ->
      let c = Runtime.spawn (guarded "C") in
      Runtime.yield ();          (* let C start and suspend *)
      Runtime.cancel c;
      log "cancelled";
      Runtime.cancel c)) in
  assert (seen = ["C opened"; "C released"; "cancelled"])
```

A task that is cancelled before its first turn never starts. Awaiting a
cancelled task raises `Cancelled` in the awaiting task:

```ocaml env=threads
let () =
  let seen = trace (fun () ->
    Runtime.run (fun () ->
      let c = Runtime.spawn (guarded "C") in
      Runtime.cancel c;
      match Runtime.await c with
      | () -> log "completed"
      | exception Runtime.Cancelled -> log "C was cancelled")) in
  assert (seen = ["C was cancelled"])
```

**Child failure.** This is the program that leaked in Section 9.6. One child
fails while its sibling is paused and the root waits. The sibling is cancelled
and releases its resource, the root is cancelled at its `await`, and `run`
raises the child's exception:

```ocaml env=threads
let () =
  let seen = trace (fun () ->
    match
      Runtime.run (fun () ->
        let _sibling = Runtime.spawn (guarded "S") in
        let bad = Runtime.spawn (fun () -> failwith "child") in
        Runtime.await bad;
        log "unreachable")
    with
    | () -> assert false
    | exception Failure message ->
        log ("run failed: " ^ message)) in
  assert (seen = ["S opened"; "S released"; "run failed: child"])
```

**Nested runs.** Handlers nest, so a task may call `Runtime.run` itself. The
inner run has its own queue and its own tasks. Each handle remembers the run
that created it, and operations on a handle from another run are rejected:

```ocaml env=threads
let () =
  let seen = trace (fun () ->
    Runtime.run (fun () ->
      let outer = Runtime.spawn (worker "outer") in
      Runtime.run (fun () ->
        let inner = Runtime.spawn (worker "inner") in
        Runtime.await inner;
        match Runtime.await outer with
        | () -> assert false
        | exception Invalid_argument _ -> log "foreign handle");
      Runtime.await outer)) in
  assert (seen =
    ["inner1"; "inner2"; "foreign handle"; "outer1"; "outer2"])
```

The whole inner run happens before `outer` gets its first turn. From the point
of view of the outer scheduler, a nested run is one long step of the task that
called it. Without the owner check, the inner root would have joined the
waiters of a task that only the outer scheduler can run, and the inner run
would have stopped with a deadlock.

**Deadlock.** A task that awaits itself can never be woken. When the queue
runs empty, the suspended tasks are discontinued and `run` raises `Deadlock`:

```ocaml env=threads
let () =
  let seen = trace (fun () ->
    match
      Runtime.run (fun () ->
        let self = ref None in
        let stuck = Runtime.spawn (fun () ->
          Fun.protect ~finally:(fun () -> log "released")
            (fun () -> Runtime.await (Option.get !self))) in
        self := Some stuck;
        Runtime.await stuck)
    with
    | () -> assert false
    | exception Runtime.Deadlock -> log "deadlock") in
  assert (seen = ["released"; "deadlock"])
```

This runtime has no I/O polling, timers, priorities or preemption, and it uses
one domain. Its purpose is to show a scheduler in which every suspension has
an owner. Libraries such as Eio build application runtimes on the same
mechanism.

### 9.9 A Monadic Program over the Same Operations

Chapter 8 represented a computation as data and interpreted it. The scheduler
operations can be represented that way too:

<!-- $MDX file=../projects/effects/script.ml -->
```ocaml
(* A monadic syntax for the same operations, interpreted by the
   teaching runtime. Bind builds a program; it does not run an
   action during construction. *)
type 'a t =
  | Return : 'a -> 'a t
  | Bind : 'b t * ('b -> 'a t) -> 'a t
  | Action : (unit -> 'a) -> 'a t
  | Yield : unit t
  | Spawn : unit t -> Runtime.task t
  | Await : Runtime.task -> unit t
  | Cancel : Runtime.task -> unit t
  | Protect : 'a t * (unit -> unit) -> 'a t

let return x = Return x
let ( let* ) m f = Bind (m,f)
let rec interpret : type a. a t -> a = function
  | Return x -> x
  | Bind (m,f) -> let x = interpret m in interpret (f x)
  | Action f -> f ()
  | Yield -> Runtime.yield ()
  | Spawn m -> Runtime.spawn (fun () -> interpret m)
  | Await task -> Runtime.await task
  | Cancel task -> Runtime.cancel task
  | Protect (m, release) ->
    Fun.protect ~finally:release (fun () -> interpret m)
let run m = Runtime.run (fun () -> interpret m)
```

A `Script.t` value is a syntax tree. `Bind` builds a larger tree and runs
nothing. `Action` holds ordinary OCaml work as a thunk, so that it is delayed
until interpretation. `Protect` records a cleanup scope. The interpreter is a
fold over the tree that calls the direct-style runtime, so `Script` adds a way
of writing programs, not a second scheduler.

The worker of the A/B program becomes:

```ocaml env=threads
let script_worker name =
  let open Script in
  let* () = Action (fun () -> log (name ^ "1")) in
  let* () = Yield in
  Action (fun () -> log (name ^ "2"))

let ab_script =
  let open Script in
  let* a = Spawn (script_worker "A") in
  let* b = Spawn (script_worker "B") in
  let* () = Await a in
  Await b

let () =
  (* Building a script runs nothing. *)
  assert (trace (fun () -> ignore (script_worker "A")) = []);
  assert (trace (fun () -> Script.run ab_script)
          = ["A1"; "B1"; "A2"; "B2"])
```

`projects/effects/laws.ml` goes further. It states the checks of Section 9.8
once, as a functor over a signature of programs, and applies the functor to
both representations: the interleaving trace, cleanup at scope exit, repeated
cancellation, cancellation before start, child failure and nested runs.

What does each style buy? A script is data, so another interpreter can give
the same script a different meaning: log every operation before performing
it, or run it under a different scheduling policy. In direct style the host
language's stack holds the
continuations, ordinary function calls and loops need no wrapping, and
effectful code composes with code that has never heard of the scheduler.
Neither style decides the ownership question for us. A `let*` does not make
resource use safe, and an effect handler does not make scheduling structured.
The policy of Section 9.7 did that, in both representations.

### 9.10 Probabilistic Programming with Effects

Chapter 8 treated probability with monads: one monad computed exact
distributions, another drew samples. Effects give the same separation in
direct style. A probabilistic program is an ordinary function that makes
random choices and states what was observed. A handler supplies the inference
algorithm.

#### The Operations

Two operations are enough to describe a model:

- **sample**: draw a value from a distribution;
- **observe**: state evidence, which makes some executions more plausible than
  others.

When a program performs `Sample`, the handler decides which value the program
continues with. When it performs `Observe`, the handler records how well the
current execution agrees with the evidence.

```ocaml env=prob
type _ Effect.t +=
  | Sample : float array -> int Effect.t   (* weights -> index *)
  | Observe : float -> unit Effect.t       (* likelihood *)
  | Fail : 'a Effect.t                     (* reject this run *)
```

`Sample` carries an array of weights and returns the index of the chosen
alternative; index `i` has probability proportional to `weights.(i)`. `Observe`
carries a *likelihood*: the probability of the evidence in the current
execution. `Fail` says that the current execution contradicts the evidence
outright. Since nothing can be returned to such an execution, its result type
is any `'a`.

The wrappers check their arguments, so that every handler may assume valid
weights:

```ocaml env=prob
let sample weights =
  let valid w = Float.is_finite w && w >= 0.0 in
  if not (Array.for_all valid weights)
     || Array.fold_left (+.) 0.0 weights <= 0.0
  then invalid_arg "sample: weights >= 0 with a positive sum";
  Effect.perform (Sample weights)

let observe likelihood =
  if not (Float.is_finite likelihood && likelihood >= 0.0) then
    invalid_arg "observe: finite likelihood >= 0 required";
  Effect.perform (Observe likelihood)

let fail () = Effect.perform Fail
```

`sample` itself is the categorical distribution: `sample [| 1.0; 2.0; 1.0 |]`
returns 1 half of the time. The other familiar distributions are built from
it:

```ocaml env=prob
(* [flip p] is true with probability p. *)
let flip p = sample [| p; 1.0 -. p |] = 0

let uniform choices =
  let n = Array.length choices in
  choices.(sample (Array.make n (1.0 /. float_of_int n)))
```

#### Example: Monty Hall

A prize is behind one of three doors. The player picks a door. The host, who
knows where the prize is, opens another door that hides nothing, and offers
the player the chance to switch to the remaining closed door. Does switching
help?

```ocaml env=prob
type door = A | B | C

let monty_hall ~switch =
  let doors = [| A; B; C |] in
  let prize = uniform doors in
  let chosen = uniform doors in
  (* The host opens a door with no prize that was not chosen. *)
  let can_open =
    doors
    |> Array.to_list
    |> List.filter (fun d -> d <> prize && d <> chosen)
    |> Array.of_list in
  let opened = uniform can_open in
  (* The player's final choice. *)
  let closed d = d <> opened && d <> chosen in
  let final =
    if switch then List.hd (List.filter closed [A; B; C])
    else chosen in
  final = prize
```

The model is the story, line by line. Nothing in it says how probabilities
are computed. Chapter 8 wrote the same model with a `let*` for every draw.

#### Example: The Burglary Network

This is the network of Chapter 8, without its radio report. A house alarm can
be set off by a burglary or by an earthquake. Two neighbours, John and Mary,
each phone when they hear the alarm, though John sometimes phones without
cause and Mary sometimes misses it. We learn who phoned. What happened at the
house?

```ocaml env=prob
type outcome = Safe | Burglary | Earthquake | Both

let burglary ~john_called ~mary_called =
  let earthquake = flip 0.002 in
  let burglary = flip 0.001 in
  let alarm_prob = match burglary, earthquake with
    | false, false -> 0.001
    | false, true -> 0.29
    | true, false -> 0.94
    | true, true -> 0.95 in
  let alarm = flip alarm_prob in
  let john_prob = if alarm then 0.9 else 0.05 in
  let mary_prob = if alarm then 0.7 else 0.01 in
  (* Condition on the observations. *)
  if flip john_prob <> john_called then fail ();
  if flip mary_prob <> mary_called then fail ();
  match burglary, earthquake with
  | false, false -> Safe
  | true, false -> Burglary
  | false, true -> Earthquake
  | true, true -> Both
```

The model simulates the two phone calls and calls `fail ()` when the simulated
calls differ from what we were told, where Chapter 8's monadic version wrote
`guard`. The posterior distribution is the distribution of the result among
the executions that do not fail.

A handler for these operations returns a list of `(value, probability)`
pairs. All of them finish with the same step, which adds up the weight of
each distinct result and divides by the total:

```ocaml env=prob
let normalize weighted =
  let total =
    List.fold_left (fun acc (_, w) -> acc +. w) 0.0 weighted in
  if total <= 0.0 then []   (* nothing agrees with the evidence *)
  else
    List.sort_uniq compare (List.map fst weighted)
    |> List.map (fun value ->
         let mass = List.fold_left (fun acc (v, w) ->
           if v = value then acc +. w else acc) 0.0 weighted in
         (value, mass /. total))

let probability value dist =
  Option.value (List.assoc_opt value dist) ~default:0.0

let close ?(tolerance = 1e-9) x y = abs_float (x -. y) < tolerance
```

Evidence that no execution satisfies yields the empty list, not a
distribution. Results are compared with the polymorphic `compare`, so models
should return plain data such as Booleans and constant constructors.

### 9.11 Rejection Sampling

The most direct interpreter runs the model many times with real random draws.
An execution that fails is thrown away, and the posterior is estimated by
counting the results of the rest.

A sampler needs to draw an index with probability proportional to its weight:

```ocaml env=prob
let sample_index weights =
  let total = Array.fold_left (+.) 0.0 weights in
  let r = Random.float total in
  (* Walk the cumulative sums; never return a weightless index. *)
  let rec find i acc fallback =
    if i = Array.length weights then fallback
    else
      let acc = acc +. weights.(i) in
      if weights.(i) > 0.0 && r < acc then i
      else if weights.(i) > 0.0 then find (i + 1) acc i
      else find (i + 1) acc fallback in
  find 0 0.0 0
```

```ocaml env=prob
module Rejection = struct
  exception Rejected

  let run_once : type a. (unit -> a) -> a option = fun f ->
    match f () with
    | result -> Some result
    | effect (Sample weights), k ->
        Effect.Deep.continue k (sample_index weights)
    | effect (Observe likelihood), k ->
        (* Keep the execution with probability [likelihood]. *)
        if likelihood > 1.0 then
          Effect.Deep.discontinue k
            (Invalid_argument "rejection: likelihood above 1")
        else if Random.float 1.0 < likelihood then
          Effect.Deep.continue k ()
        else Effect.Deep.discontinue k Rejected
    | effect Fail, k -> Effect.Deep.discontinue k Rejected
    | exception Rejected -> None

  let infer ?(samples = 10_000) f =
    List.init samples (fun _ -> run_once f)
    |> List.filter_map (Option.map (fun result -> (result, 1.0)))
    |> normalize
end
```

`Sample` is answered with a random index. `Fail` abandons the execution. The
handler does not just drop `k`: following Section 9.5 it discontinues `k` with
a private exception, which unwinds the model and comes back to the handler's
own `exception Rejected` case. An `Observe` is turned into a random rejection:
the execution survives with probability equal to the likelihood, which is why
this interpreter needs likelihoods that are probabilities, at most 1. Chapter 8
derived its `observe` from `flip` and `guard` in the same way.

All sampling runs in this chapter set the seed of the random generator first
and are asserted within a tolerance, so that the tests are reproducible:

```ocaml env=prob
let () =
  Random.init 2024;
  let wins switch =
    let model () = monty_hall ~switch in
    probability true (Rejection.infer model) in
  assert (close ~tolerance:0.03 (wins false) (1.0 /. 3.0));
  assert (close ~tolerance:0.03 (wins true) (2.0 /. 3.0))
```

Switching doubles the chance of winning. The first pick is right one time in
three, and switching wins exactly when the first pick was wrong.

#### Limitations of Rejection Sampling

Every rejected execution is wasted work. When the evidence is unlikely, almost
all work is wasted. In the burglary network both neighbours phone in about one
execution out of five hundred:

```ocaml env=prob
let both_called model () =
  model ~john_called:true ~mary_called:true

let () =
  Random.init 2024;
  let runs = List.init 100_000 (fun _ ->
    Rejection.run_once (both_called burglary)) in
  let accepted = List.length (List.filter Option.is_some runs) in
  assert (100 < accepted && accepted < 350)
```

A hundred thousand executions leave about two hundred samples, too few for a
steady estimate of a four-way distribution.

### 9.12 Importance Sampling and Soft Conditioning

*Importance sampling* keeps the executions that rejection sampling would
discard, and gives each one a weight. At an `Observe`, the weight is
multiplied by the likelihood. An execution that agrees poorly with the
evidence still finishes, but counts for little.

```ocaml env=prob
module Importance = struct
  exception Rejected

  let run_once : type a. (unit -> a) -> (a * float) option =
    fun f ->
    let weight = ref 1.0 in
    match f () with
    | result -> Some (result, !weight)
    | effect (Sample weights), k ->
        Effect.Deep.continue k (sample_index weights)
    | effect (Observe likelihood), k ->
        weight := !weight *. likelihood;
        Effect.Deep.continue k ()
    | effect Fail, k -> Effect.Deep.discontinue k Rejected
    | exception Rejected -> None

  let infer ?(samples = 10_000) f =
    List.init samples (fun _ -> run_once f)
    |> List.filter_map Fun.id
    |> normalize
end
```

Because draws still come from the prior and only observations change the
weight, this scheme is also called *likelihood weighting*.

The burglary model above conditions with `fail ()`, which this handler can
only reject. To benefit from weights, the model must state its evidence with
`observe`. Instead of simulating John's call and failing on a mismatch, we
observe the probability of the call we were told about. Conditioning by
`fail` is called *hard*, conditioning by `observe` *soft*:

```ocaml env=prob
let burglary_soft ~john_called ~mary_called =
  let earthquake = flip 0.002 in
  let burglary = flip 0.001 in
  let alarm_prob = match burglary, earthquake with
    | false, false -> 0.001
    | false, true -> 0.29
    | true, false -> 0.94
    | true, true -> 0.95 in
  let alarm = flip alarm_prob in
  (* Soft conditioning: observe the likelihood of the evidence. *)
  let john_prob = if alarm then 0.9 else 0.05 in
  let mary_prob = if alarm then 0.7 else 0.01 in
  observe (if john_called then john_prob else 1.0 -. john_prob);
  observe (if mary_called then mary_prob else 1.0 -. mary_prob);
  match burglary, earthquake with
  | false, false -> Safe
  | true, false -> Burglary
  | false, true -> Earthquake
  | true, true -> Both
```

Now every execution contributes. How do we know that the two models mean the
same thing, and that either sampler is right? We need the true posterior to
compare against.

### 9.13 Exact Enumeration by Replay

These models make finitely many choices, each among finitely many
alternatives. An interpreter could follow *every* alternative, weigh each
complete execution by the probability of its choices times the likelihood of
its observations, and add up. No sampling is involved.

The obvious handler for `Sample` would resume the continuation once per
alternative. That is exactly what a one-shot continuation forbids. The way out
is *replay*: to explore another alternative, run the model again from the
start, and answer its first few `Sample` operations from a recorded list of
choices, a *trace*.

```ocaml env=prob
module Exact = struct
  exception Branch of float array
  exception Rejected

  type 'a outcome =
    | Leaf of 'a * float      (* finished: result and likelihood *)
    | Node of float array     (* waits for a choice of index *)
    | Dead                    (* failed *)

  (* Run the model; the trace answers Sample while it lasts. *)
  let attempt : type a. (unit -> a) -> int list -> a outcome =
    fun f trace ->
    let remaining = ref trace and likelihood = ref 1.0 in
    match f () with
    | result -> Leaf (result, !likelihood)
    | effect (Sample weights), k ->
        (match !remaining with
         | choice :: rest ->
             remaining := rest;
             Effect.Deep.continue k choice
         | [] -> Effect.Deep.discontinue k (Branch weights))
    | effect (Observe w), k ->
        likelihood := !likelihood *. w;
        Effect.Deep.continue k ()
    | effect Fail, k -> Effect.Deep.discontinue k Rejected
    | exception Branch weights -> Node weights
    | exception Rejected -> Dead

  let infer f =
    let rec visit trace prior =
      match attempt f trace with
      | Dead -> []
      | Leaf (result, likelihood) ->
          [(result, prior *. likelihood)]
      | Node weights ->
          let total = Array.fold_left (+.) 0.0 weights in
          List.concat (List.mapi (fun choice w ->
            if w = 0.0 then []
            else visit (trace @ [choice]) (prior *. w /. total))
            (Array.to_list weights)) in
    normalize (visit [] 1.0)
end
```

`attempt f trace` runs the model along one path of its tree of choices. When
the trace runs out at a `Sample`, the handler discontinues the model and
reports the weights of the choice it met. `visit` then extends the trace by
each alternative in turn. Every call of `attempt` consumes its continuations
properly, by continuing or discontinuing them, and none is used twice.

![Part of the tree of choices of monty_hall with switching. The trace [0; 1; 0] names the highlighted path: prize A, chosen B, opened C. Reaching its leaf takes four runs, one for each prefix of the trace.](ch9-monty-replay-tree.svg){.technical-figure}

We can watch the enumerator reach one leaf of the Monty Hall model. Every
prefix of the trace `[0; 1; 0]` is one run. The first three stop at a `Sample`
they cannot answer, and the last returns:

```ocaml env=prob
let () =
  let model () = monty_hall ~switch:true in
  let weights trace =
    match Exact.attempt model trace with
    | Exact.Node weights -> Array.length weights
    | _ -> assert false in
  assert (weights [] = 3);         (* prize: three doors *)
  assert (weights [0] = 3);        (* chosen door: three doors *)
  assert (weights [0; 1] = 1);     (* host: one door to open *)
  assert (Exact.attempt model [0; 1; 0] = Exact.Leaf (true, 1.0))
```

The prize is behind door A (index 0) and the player chose B (index 1), so the
host can only open C, and switching wins. This path has probability
$\frac13 \cdot \frac13 \cdot 1 = \frac19$. There are six winning paths like
it, and six losing paths of probability $\frac{1}{18}$ each, where the player
chose the prize door and the host had two doors to choose from.

Replay costs time: a path with $d$ choices is run $d+1$ times. It also
restricts the model. Replay is sound when the model is a deterministic
function of the answers to its `Sample` operations, terminates on every path,
and does not catch the handler's private exceptions. A model that reads a
file, mutates a global or draws from `Random` directly may take a different
path on the second run.

The enumerator settles the questions of the last section:

```ocaml env=prob
let () =
  let wins switch =
    let model () = monty_hall ~switch in
    probability true (Exact.infer model) in
  assert (close (wins false) (1.0 /. 3.0));
  assert (close (wins true) (2.0 /. 3.0))

let burglary_posterior = Exact.infer (both_called burglary)

let () =
  (* Hard and soft conditioning describe the same posterior. *)
  let soft = Exact.infer (both_called burglary_soft) in
  List.iter (fun (outcome, p) ->
    assert (close p (probability outcome soft)))
    burglary_posterior;
  let posterior outcome = probability outcome burglary_posterior in
  assert (close ~tolerance:1e-3 (posterior Burglary) 0.284);
  assert (close ~tolerance:1e-3 (posterior Safe) 0.540);
  assert (close ~tolerance:1e-3 (posterior Earthquake) 0.175);
  assert (posterior Both < 0.001)
```

![The burglary network, with the operation that each node performs. The three hidden causes are drawn with Sample in both models. The models differ at the two evidence nodes: burglary samples the call and fails on a mismatch, burglary_soft observes its probability. Enumeration gives both the same posterior.](ch9-burglary-operations.svg){.technical-figure}

When both neighbours phone, a burglary has probability 0.284, and with
probability 0.540 nothing happened at all. Burglaries are rare, so a false
alarm or two coincidental calls remain the likelier explanation. With a
reference in hand we can test the samplers:

```ocaml env=prob
let () =
  let exact = probability Burglary burglary_posterior in
  let error dist =
    abs_float (probability Burglary dist -. exact) in
  Random.init 2024;
  let hard = both_called burglary in
  assert (error (Rejection.infer ~samples:100_000 hard) < 0.1);
  Random.init 2024;
  let soft = both_called burglary_soft in
  assert (error (Importance.infer ~samples:100_000 soft) < 0.06)
```

The tolerances are wide because both estimates are noisy. Weighting removes
the waste of rejected executions, but the draws still come from the prior,
under which burglaries and alarms are rare. Only the few executions in which
the alarm happened to ring carry real weight. Exercise 11 improves the sampler
by drawing from a better distribution.

### 9.14 A Particle Filter with Replay

Importance sampling runs each execution to the end before it learns its
weight. When a model interleaves draws and observations, we can do better: run
many executions, called *particles*, side by side; look at their weights after
each stretch; and move the effort from particles that already disagree with
the evidence to copies of particles that agree with it. Moving the effort is
called *resampling*, and the whole scheme a *particle filter*.

Copying a particle means copying a suspended computation, and again a one-shot
continuation cannot be copied. Replay solves this as it did for enumeration. A
particle is represented by its trace. To advance it, we run the model from the
start, answer the recorded draws from the trace, make one fresh draw, and
stop. To copy a particle, we copy its trace.

Three details decide whether the filter computes the right posterior.

**Pausing consumes the continuation.** At a fresh draw the handler stops the
run by discontinuing `k` with a private `Pause` exception that carries the
extended trace. The suspended run unwinds and is gone; only the trace remains.

**Each observation counts once.** Every replay passes the old observations
again. Their likelihoods are already part of the particle's weight, so the
handler multiplies only for observations that come after the last recorded
draw. Consider Chapter 8's hidden coin with a noisy sensor, followed by an
unrelated draw:

```ocaml env=prob
let observed_then_draw () =
  let b = flip 0.5 in
  observe (if b then 0.8 else 0.2);
  ignore (flip 0.5);
  b
```

The second flip is irrelevant, so the posterior of `true` is
$0.5 \cdot 0.8 / (0.5 \cdot 0.8 + 0.5 \cdot 0.2) = 0.8$. The particle is run
three times: up to the first flip, up to the second flip, and to the end. A
handler that multiplied the weight at every pass over the `observe` would
count it twice and report $0.64 / (0.64 + 0.04) \approx 0.94$.

**Resampling preserves mass.** Some particles may have finished while others
are still running. The finished ones keep the weight they ended with. When the
active ones are resampled, their weights are replaced by equal weights with
the same *total*, so that the active group as a whole keeps its share relative
to the finished group. A particle whose weight has reached zero can never
recover; it is dropped, and resampling never selects it.

Resampling is worth its cost only when the weights are uneven. The usual
measure is the *effective sample size*
$(\sum_i w_i)^2 / \sum_i w_i^2$, which equals the number of particles $m$ when
all weights are equal and 1 when a single particle holds all the weight. The
filter resamples when this quantity, divided by $m$, falls below a threshold.

```ocaml env=prob
module ParticleFilter = struct
  type trace = int list
  exception Pause of trace * float
  exception Rejected

  type 'a step =
    | Done of 'a * float        (* result, stretch weight *)
    | Paused of trace * float   (* longer trace, stretch weight *)
    | Failed

  (* Replay the trace, then run up to the next fresh Sample. *)
  let run_one_step : type a. (unit -> a) -> trace -> a step =
    fun f trace ->
    let remaining = ref trace and weight = ref 1.0 in
    match f () with
    | result -> Done (result, !weight)
    | effect (Sample weights), k ->
        (match !remaining with
         | choice :: rest ->   (* replay a recorded draw *)
             remaining := rest;
             Effect.Deep.continue k choice
         | [] ->               (* fresh draw: record, pause *)
             let trace = trace @ [sample_index weights] in
             Effect.Deep.discontinue k (Pause (trace, !weight)))
    | effect (Observe likelihood), k ->
        (* Count only what follows the last recorded draw. *)
        if !remaining = [] then weight := !weight *. likelihood;
        Effect.Deep.continue k ()
    | effect Fail, k -> Effect.Deep.discontinue k Rejected
    | exception Pause (trace, w) -> Paused (trace, w)
    | exception Rejected -> Failed

  (* Effective sample size divided by the number of weights. *)
  let effective_sample_size weights =
    let m = float_of_int (Array.length weights) in
    let total = Array.fold_left (+.) 0.0 weights in
    let squares =
      Array.fold_left (fun acc w -> acc +. w *. w) 0.0 weights in
    if total <= 0.0 then 0.0 else total *. total /. squares /. m

  let infer ?(n = 1000) ?(resample_threshold = 0.5) f =
    if n <= 0 then invalid_arg "infer: n must be positive";
    let traces = Array.make n [] and weights = Array.make n 1.0 in
    let active = ref (List.init n Fun.id) and finished = ref [] in
    while !active <> [] do
      (* Advance every active particle to its next fresh Sample. *)
      active := List.filter (fun i ->
        match run_one_step f traces.(i) with
        | Done (result, w) ->
            finished := (result, weights.(i) *. w) :: !finished;
            false
        | Paused (trace, w) ->
            traces.(i) <- trace;
            weights.(i) <- weights.(i) *. w;
            weights.(i) > 0.0   (* drop massless particles *)
        | Failed -> false) !active;
      (* Resample the active particles if weights are uneven. *)
      let ids = Array.of_list !active in
      let ws = Array.map (fun i -> weights.(i)) ids in
      if effective_sample_size ws < resample_threshold then begin
        let m = Array.length ids in
        let mass = Array.fold_left (+.) 0.0 ws in
        let chosen =
          Array.init m (fun _ -> traces.(ids.(sample_index ws))) in
        Array.iteri (fun j i ->
          traces.(i) <- chosen.(j);
          weights.(i) <- mass /. float_of_int m) ids
      end
    done;
    normalize !finished
end
```

One round of the loop does the following.

1. **Extension.** Each active particle is replayed and advanced to its next
   fresh `Sample`. The likelihoods of the observations in the new stretch
   multiply its weight.
2. **Completion.** A particle whose model returns is recorded with its final
   weight and leaves the active set. A particle that fails, or whose weight is
   zero, leaves without a record.
3. **Resampling.** If the effective sample size of the active particles is
   low, `m` traces are drawn among them with probability proportional to
   weight. Heavy particles are copied, light ones tend to disappear, and every
   survivor gets the weight `mass / m`.

![Top: the three runs of one particle of observed_then_draw. Each run replays the recorded draws, makes one fresh draw and pauses; the observation is counted in run 2 only. Bottom: resampling replaces uneven weights by equal ones with the same total, copying heavy traces.](ch9-particle-replay.svg){.technical-figure}

The steps of a single particle can be checked directly. The fresh draws are
random, so we fix the trace and look at the weight of each stretch:

```ocaml env=prob
let () =
  let open ParticleFilter in
  (match run_one_step observed_then_draw [] with
   | Paused ([_], w) -> assert (w = 1.0)
   | _ -> assert false);
  (match run_one_step observed_then_draw [0] with
   | Paused ([0; _], w) -> assert (w = 0.8)   (* counted here *)
   | _ -> assert false);
  (* Not counted again: the last stretch has weight 1. *)
  let last = run_one_step observed_then_draw [0; 1] in
  assert (last = Done (true, 1.0));
  (* Weights 0.8, 0.8, 0.2, 0.2: effective size 2.94 out of 4. *)
  let uneven = effective_sample_size [| 0.8; 0.8; 0.2; 0.2 |] in
  assert (close ~tolerance:1e-3 uneven 0.735)
```

Four particles with those weights have a total mass of 2.0. After resampling
each of the four has weight 0.5, and each is a copy of a heavy particle with
probability $1.6 / 2.0 = 0.8$.

Every `Sample` is a point where all particles pause, even when different
control paths reach different sampling sites. That keeps the particles
synchronized by the number of draws they have made.

We check the three details against the enumerator, without resampling
(`resample_threshold` 0) and with resampling at every opportunity (threshold
1):

```ocaml env=prob
let () =
  (* True particles draw again; false particles finish early. *)
  let early_finish () =
    let b = flip 0.5 in
    observe (if b then 0.8 else 0.2);
    if b then ignore (flip 0.5);
    b in
  List.iter (fun model ->
    let exact = probability true (Exact.infer model) in
    assert (close exact 0.8);
    List.iter (fun resample_threshold ->
      Random.init 42;
      let estimate =
        ParticleFilter.infer ~n:4000 ~resample_threshold model in
      let p = probability true estimate in
      assert (close ~tolerance:0.03 p exact))
      [0.0; 1.0])
    [observed_then_draw; early_finish];
  (* Zero mass stays zero: impossible evidence has no posterior. *)
  let impossible () = observe 0.0; ignore (flip 0.5); true in
  assert (Exact.infer impossible = []);
  let filtered =
    ParticleFilter.infer ~n:10 ~resample_threshold:1.0
      impossible in
  assert (filtered = [])
```

In `early_finish` half of the particles finish with weight 0.2 while the other
half pause with weight 0.8. If resampling reset the active weights to 1, the
`true` particles would gain mass against the finished `false` particles, and
the filter would report $1 / (1 + 0.2) \approx 0.83$.

The filter also runs the earlier models:

```ocaml env=prob
let () =
  Random.init 2024;
  let wins switch =
    let model () = monty_hall ~switch in
    probability true (ParticleFilter.infer ~n:5000 model) in
  assert (close ~tolerance:0.03 (wins false) (1.0 /. 3.0));
  assert (close ~tolerance:0.03 (wins true) (2.0 /. 3.0));
  let filtered =
    ParticleFilter.infer ~n:100_000 (both_called burglary_soft) in
  assert (close ~tolerance:0.08 (probability Burglary filtered)
            (probability Burglary burglary_posterior))
```

On the burglary network the filter is no better than importance sampling,
and the reason is visible in the model: both observations come after the last
draw, so no particle learns anything before it finishes. A filter pays off
when evidence arrives between the draws.

The weights here are plain floating-point products. For models with hundreds
of observations the products underflow to zero, and a serious implementation
adds logarithms of likelihoods instead.

### 9.15 Comparing Inference Methods

| Method | Strengths | Weaknesses |
|---|---|---|
| Exact enumeration | No sampling error; the reference for the others | Finite choices only; cost grows with the number of paths |
| Rejection sampling | Simplest; accepted samples come from the posterior | Wasteful when the evidence is unlikely; likelihoods at most 1 |
| Importance sampling | Every execution contributes | A few executions may carry nearly all the weight |
| Particle filter | Moves effort toward plausible executions during the run | More machinery; replay repeats work; the model must be replayable |

All four are handlers for the same three operations, so one model runs under
each of them unchanged:

```ocaml env=prob
let () =
  let model () = monty_hall ~switch:true in
  let exact = probability true (Exact.infer model) in
  List.iteri (fun i infer ->
    Random.init (100 + i);
    let estimate = probability true (infer model) in
    assert (close ~tolerance:0.03 estimate exact))
    [ (fun f -> Rejection.infer ~samples:10_000 f);
      (fun f -> Importance.infer ~samples:10_000 f);
      (fun f -> ParticleFilter.infer ~n:5_000 f) ]
```

The operations are an interface, and each inference algorithm is one of its
implementations. A monadic encoding offers the same choice of interpreters,
as Chapter 8 showed. The effect encoding lets the model stay an ordinary
function, at the price of replay wherever an algorithm wants to run a
continuation more than once.

### 9.16 A Typed Sampling Interface

`Sample` returns an index. `flip` has to compare that index with 0, and
`uniform` has to look it up in an array. An operation that returns the chosen
*element* would be more direct:

```text
Choose : 'a list -> 'a Effect.t
```

Section 9.2 tells us that this declaration is unproblematic: `Effect.t` is a
GADT, each constructor fixes its own result type, and a handler case
`effect (Choose xs), k` is checked with `k` expecting an element of `xs`. The
difficulty lies elsewhere. A replay trace would have to store chosen values
of many different types in one list.

It does not have to. A trace can store the *random draws*, which have few
types, and not the values they select: an index for a `Choose`, a float for a
draw from a continuous distribution. On replay, the index selects again from
the list that the model passes to `Choose`, and the model stays fully typed.

#### The Typed Operations

The compiled module `Probability.GProb` from `projects/probability` provides
this interface, and adds draws from a Gaussian (normal) distribution. The
following signature is checked against it:

```ocaml env=prob
module type GPROB = sig
  type _ Effect.t +=
    | Choose : 'a list -> 'a Effect.t             (* uniform *)
    | Gaussian : float * float -> float Effect.t  (* mu, sigma *)
    | GObserve : float -> unit Effect.t           (* likelihood *)
    | GFail : 'a Effect.t                         (* reject *)
  val choose : 'a list -> 'a          (* rejects the empty list *)
  val gaussian : mu:float -> sigma:float -> float   (* sigma > 0 *)
  val observe : float -> unit         (* finite weight >= 0 *)
  val normal_pdf : float -> mu:float -> sigma:float -> float
  val sample_gaussian : mu:float -> sigma:float -> float
end

module GProb : GPROB = Probability.GProb
```

`choose ["heads"; "tails"]` is a `string` and `choose [1; 2; 3; 4; 5; 6]` an
`int`. The last two functions are not operations. `normal_pdf x ~mu ~sigma`
is the density of the normal distribution at `x`,

$$\frac{1}{\sigma\sqrt{2\pi}} \exp\left(-\frac{(x-\mu)^2}{2\sigma^2}\right),$$

and `sample_gaussian` draws from that distribution by the Box-Muller
transform: from two uniform numbers $u_1, u_2$ in $(0,1)$ it computes
$\mu + \sigma \sqrt{-2 \ln u_1} \cos (2 \pi u_2)$.

#### Typed Importance Sampling

One weighted run over the typed operations differs from
`Importance.run_once` only in how draws are answered:

```ocaml env=prob
let weighted_run : type a. (unit -> a) -> (a * float) option =
  fun f ->
  let open Probability.GImportance in   (* for HardFail *)
  let weight = ref 1.0 in
  match f () with
  | result -> Some (result, !weight)
  | effect (GProb.Choose xs), k ->
      let i = Random.int (List.length xs) in
      Effect.Deep.continue k (List.nth xs i)
  | effect (GProb.Gaussian (mu, sigma)), k ->
      Effect.Deep.continue k (GProb.sample_gaussian ~mu ~sigma)
  | effect (GProb.GObserve w), k ->
      weight := !weight *. w;
      Effect.Deep.continue k ()
  | effect GProb.GFail, k -> Effect.Deep.discontinue k HardFail
  | exception HardFail -> None
```

In the `Choose` case the list `xs` has type `b list` for some type `b` that
differs from one perform to the next, and `k` expects a `b`. `List.nth xs i`
is a `b`, so the case type-checks without the handler ever knowing what `b`
is.

`Probability.GImportance` contains this handler and the same aggregation as
`Importance.infer`. Under the same seed, our transcription and the compiled
module make the same draws:

```ocaml env=prob
let typed_observed () =
  let b = GProb.choose [false; true] in
  GProb.observe (if b then 0.8 else 0.2);
  ignore (GProb.choose [0; 1]);
  b

let () =
  Random.init 11;
  let ours = List.init 20 (fun _ -> weighted_run typed_observed) in
  Random.init 11;
  let compiled = List.init 20 (fun _ ->
    Probability.GImportance.run_once typed_observed) in
  assert (ours = compiled)
```

#### Replay with Typed Draws

The trace of the typed filter is a list of draws:

```ocaml env=prob
module type TRACE = sig
  type draw =
    | DChoose of int       (* index into Choose's list *)
    | DGaussian of float   (* the sampled value *)
  type trace = draw list
  exception Pause of trace * float
  exception HardFail
  type 'a step =
    | Done of 'a * trace * float
    | Paused of trace * float
    | Failed
end

module PF = Probability.GParticleFilter
module _ : TRACE = PF
```

The last line makes the compiler check that the compiled filter has exactly
these definitions. The step function has the shape of
`ParticleFilter.run_one_step`, with one replay case per kind of draw:

```ocaml env=prob
let typed_step : type a. (unit -> a) -> PF.trace -> a PF.step =
  fun f trace ->
  let open PF in
  let remaining = ref trace and weight = ref 1.0 in
  let pause k draw =
    Effect.Deep.discontinue k (Pause (trace @ [draw], !weight)) in
  match f () with
  | result -> Done (result, trace, !weight)
  | effect (GProb.Choose xs), k ->
      (match !remaining with
       | DChoose i :: rest ->        (* replay: select again *)
           remaining := rest;
           Effect.Deep.continue k (List.nth xs i)
       | [] -> pause k (DChoose (Random.int (List.length xs)))
       | DGaussian _ :: _ -> Effect.Deep.discontinue k HardFail)
  | effect (GProb.Gaussian (mu, sigma)), k ->
      (match !remaining with
       | DGaussian x :: rest ->      (* replay: same number *)
           remaining := rest;
           Effect.Deep.continue k x
       | [] ->
           pause k (DGaussian (GProb.sample_gaussian ~mu ~sigma))
       | DChoose _ :: _ -> Effect.Deep.discontinue k HardFail)
  | effect (GProb.GObserve w), k ->
      if !remaining = [] then weight := !weight *. w;
      Effect.Deep.continue k ()
  | effect GProb.GFail, k -> Effect.Deep.discontinue k HardFail
  | exception Pause (trace, w) -> Paused (trace, w)
  | exception HardFail -> Failed
```

The trace needs no existential types and no unsafe casts. A recorded draw of
the wrong kind means that the model did not repeat its earlier path, which
violates the replay contract of Section 9.13; such a particle is rejected.

The compiled `PF.run_one_step` is this function, and `PF.infer` is the loop of
`ParticleFilter.infer`:

```ocaml env=prob
let () =
  let rec finish step trace =
    match step typed_observed trace with
    | PF.Paused (trace, _) -> finish step trace
    | last -> last in
  Random.init 5;
  let ours = finish typed_step [] in
  Random.init 5;
  let compiled = finish PF.run_one_step [] in
  assert (ours = compiled)
```

#### Checking Against Enumeration

`Probability.Enumerate` is the replay enumerator for `Choose`. It weighs every
alternative of a choice equally. On the model `typed_observed`, which is
`observed_then_draw` in typed form, all interpreters agree on 0.8:

```ocaml env=prob
let () =
  let exact = Probability.Enumerate.infer typed_observed in
  assert (close (probability true exact) 0.8);
  List.iteri (fun i infer ->
    Random.init (781 + i);
    let estimate = probability true (infer typed_observed) in
    assert (close ~tolerance:0.04 estimate 0.8))
    [ (fun f -> Probability.GImportance.infer ~samples:5000 f);
      (fun f -> PF.infer ~n:5000 ~resample_threshold:0.0 f);
      (fun f -> PF.infer ~n:5000 ~resample_threshold:1.0 f) ]
```

A Gaussian draw has infinitely many alternatives, and the enumerator refuses
it:

```ocaml env=prob
let () =
  let continuous () = GProb.gaussian ~mu:0.0 ~sigma:1.0 in
  match Probability.Enumerate.infer continuous with
  | _ -> assert false
  | exception Invalid_argument _ -> ()
```

`projects/probability/laws.ml` runs these comparisons, an early-completion
model and a zero-mass model as part of the project's tests.

#### Example: Monty Hall, Typed

With `choose`, the doors need no arrays and no indices:

```ocaml env=prob
let typed_monty_hall ~switch =
  let doors = [`A; `B; `C] in
  let prize = GProb.choose doors in
  let chosen = GProb.choose doors in
  let can_open =
    List.filter (fun d -> d <> prize && d <> chosen) doors in
  let opened = GProb.choose can_open in
  let closed d = d <> opened && d <> chosen in
  let final =
    if switch then List.hd (List.filter closed doors)
    else chosen in
  final = prize

let () =
  let model () = typed_monty_hall ~switch:true in
  let exact =
    probability true (Probability.Enumerate.infer model) in
  assert (close exact (2.0 /. 3.0));
  Random.init 2024;
  let weighted =
    Probability.GImportance.infer ~samples:10_000 model in
  let filtered = PF.infer ~n:5000 model in
  assert (close ~tolerance:0.03 (probability true weighted) exact);
  assert (close ~tolerance:0.03 (probability true filtered) exact)
```

#### Example: Sensor Fusion

The last model mixes a discrete choice with continuous draws. A robot is in
one of four rooms, whose centers are five meters apart. We receive a noisy
reading of its position. Which room is it in?

![The four room centers, with circles at one and two standard deviations of the robot's position, and four readings with their exact posteriors. Readings a and b fall where the prior expects the robot. Readings c and d fall between rooms.](ch9-sensor-rooms.svg){.technical-figure}

The model is compiled in `chapter9/sensor_model.ml`:

<!-- $MDX file=sensor_model.ml,part=model -->
```ocaml
type room = Kitchen | Living | Bedroom | Bathroom

let rooms = [Kitchen; Living; Bedroom; Bathroom]

let room_center = function
  | Kitchen -> (0.0, 0.0)
  | Living -> (5.0, 0.0)
  | Bedroom -> (0.0, 5.0)
  | Bathroom -> (5.0, 5.0)

let position_sigma = 1.0   (* robot's spread around a center *)
let sensor_sigma = 0.5     (* noise of one sensor reading *)

let sensor_fusion ~observed_x ~observed_y =
  let open GProb in
  (* Prior: the robot is in any room with equal probability. *)
  let room = choose rooms in
  let (cx, cy) = room_center room in
  (* Its true position is scattered around that room's center. *)
  let x = gaussian ~mu:cx ~sigma:position_sigma in
  let y = gaussian ~mu:cy ~sigma:position_sigma in
  (* Each reading is the true coordinate plus sensor noise. *)
  observe (normal_pdf observed_x ~mu:x ~sigma:sensor_sigma);
  observe (normal_pdf observed_y ~mu:y ~sigma:sensor_sigma);
  room
```

The two `gaussian` draws are the robot's unknown coordinates. The readings
are not drawn but observed: each `observe` states how likely the actual
reading is, given the coordinate that this execution guessed. A likelihood
here is a density, which may exceed 1; importance sampling and the particle
filter only ever multiply by it.

This model cannot be enumerated. It can be solved by hand. A reading is the
room's center, plus the robot's offset, plus sensor noise. The sum of two
independent normal variables is normal, and the variances add. So, given the
room, a reading is normally distributed around the room's center with
variance $1^2 + 0.5^2$, and the posterior of a room is proportional to the
product of two such densities:

<!-- $MDX file=sensor_model.ml,part=exact -->
```ocaml
let exact_posterior ~observed_x ~observed_y =
  let variance = position_sigma ** 2.0 +. sensor_sigma ** 2.0 in
  let sigma = sqrt variance in
  let evidence room =
    let (cx, cy) = room_center room in
    GProb.normal_pdf observed_x ~mu:cx ~sigma
    *. GProb.normal_pdf observed_y ~mu:cy ~sigma in
  let total =
    List.fold_left (fun acc r -> acc +. evidence r) 0.0 rooms in
  List.map (fun r -> (r, evidence r /. total)) rooms
```

A reading near the living room leaves no doubt. A reading halfway between
the bedroom and the bathroom splits evenly:

```ocaml env=prob
open Sensor_model

let () =
  let check ~tolerance ~observed_x ~observed_y =
    let model () = sensor_fusion ~observed_x ~observed_y in
    let exact = exact_posterior ~observed_x ~observed_y in
    Random.init 2024;
    let weighted =
      Probability.GImportance.infer ~samples:50_000 model in
    let filtered = PF.infer ~n:20_000 model in
    List.iter (fun (room, p) ->
      assert (close ~tolerance (probability room weighted) p);
      assert (close ~tolerance (probability room filtered) p))
      exact;
    exact in
  let near_living =
    check ~tolerance:0.01 ~observed_x:4.8 ~observed_y:0.2 in
  assert (probability Living near_living > 0.999);
  let between =
    check ~tolerance:0.1 ~observed_x:2.5 ~observed_y:5.1 in
  List.iter (fun room ->
    assert (close ~tolerance:1e-3 (probability room between) 0.5))
    [Bedroom; Bathroom];
  (* Two more readings, exact posterior only. *)
  let near_kitchen =
    exact_posterior ~observed_x:0.1 ~observed_y:(-0.3) in
  assert (probability Kitchen near_kitchen > 0.999);
  let center = exact_posterior ~observed_x:2.5 ~observed_y:2.5 in
  List.iter (fun (_, p) -> assert (close p 0.25)) center
```

The second tolerance is ten times the first. A reading between two rooms lies
2.5 standard deviations away from where the prior puts the robot, so few
particles land near it and those few carry the estimate. The program
`chapter9/sensor_fusion.ml` prints all three answers for several readings; run
it with `dune exec chapter9/sensor_fusion.exe`. For a reading at the very
center of the house the sampled estimates visibly wander around the exact
value of one quarter per room.

### 9.17 Exercises

#### Exercise 1: Typed Pairs

**Practice.** Extend the GADT `exp` of Section 9.2 with pairs:
`Pair : 'a exp * 'b exp -> ('a * 'b) exp`, `Fst : ('a * 'b) exp -> 'a exp`
and `Snd`. Add an equality test `Eq : float exp * float exp -> bool exp`.
Extend `eval`. Which type variable in `Fst` is existential, and where does the
type checker need the locally abstract type?

#### Exercise 2: Effectful Generators

**Practice.** Implement generators with a functor
`Generator (A : sig type t end)`. Inside it, define
`YieldGen : A.t -> unit Effect.t`; fixing the element type in the functor
argument connects the payload of the effect to the type of the resulting
sequence.

- Write `generate : (unit -> unit) -> A.t Seq.t`, which turns a procedure that
  performs `YieldGen` into a sequence. Each node of the sequence resumes the
  procedure up to its next `YieldGen`. A `Seq.t` can be forced twice at the
  same node; either specify single-use traversal or memoize the nodes, so that
  no continuation is resumed twice.
- Use it to write a generator of the Fibonacci numbers.
- What happens to the suspended procedure if the consumer stops after ten
  elements? Offer the consumer a way to discontinue it.

#### Exercise 3: Polymorphic State

**Practice.** The `State` module of Section 9.4 handles integer state only.
Generalize it to state of any type, using a functor over the state type or
first-class modules. Why can a single declaration `Get : 'a Effect.t` not do
the job?

#### Exercise 4: One Early Yield

**Practice.** Change the A/B program of Section 9.7 so that the root spawns A,
yields, and only then spawns B before awaiting both. Predict the trace before
running it, and write down the ready queue after each operation.

#### Exercise 5: Promise Timeouts

**Practice.** Extend `Threads` of Section 9.6 with timeouts. Add an operation
`Timeout : int * 'a promise -> 'a option Effect.t` that waits for a promise
for at most the given number of scheduler turns and returns `None` if the
promise is still pending. You will need a notion of elapsed time, measured in
jobs taken from the queue. Make sure that the waiting continuation is resumed
exactly once, whichever of the promise and the timeout comes first.

#### Exercise 6: Results for Tasks

**Practice.** Build `async : (unit -> 'a) -> 'a promise` and
`await : 'a promise -> 'a` on top of `Runtime`, without changing it. A promise
can pair a task handle with a reference for the result. What should `await`
do when the task was cancelled before it produced a value?

#### Exercise 7: The Ownership Invariant

**Proof.** List every place in `runtime.ml` where a task leaves the `Paused`
state. For each, show that the state is changed before the continuation is
consumed, and conclude that no continuation is consumed twice, even when a
task is cancelled twice or is cancelled while it sits in the ready queue.
Then list every way a call to `run` can end, and argue that no continuation
remains unconsumed.

#### Exercise 8: A Late Failure

**Experiment.** Write a child that yields once and then raises, next to a
sibling built with `guarded`. Check which exception `run` raises and that the
sibling's resource is released exactly once. Run the same program as a
`Script` and compare.

#### Exercise 9: Logical Deadlines

**Project.** Add a timeout to the runtime of `projects/effects`, measured in
logical scheduler ticks and not in wall-clock time. Before writing code, add a
row to the policy table: which side wins when completion and timeout fall on
the same tick? Add the expected trace to the shared test functor in
`laws.ml`, then implement the operation for both program representations.

#### Exercise 10: Two Coins

**Experiment.** You have a fair coin and a coin that shows heads with
probability 0.7. You pick one of them uniformly at random, flip it three
times, and see three heads. Write the model twice, with `fail` and with
`observe`. Compute the probability that you picked the biased coin with
`Exact`, then estimate it with `Rejection` and `Importance`. How many of
10,000 executions does rejection sampling keep?

#### Exercise 11: Proposals

**Experiment.** `Importance` draws from the prior and weights by the
likelihood. Compare it with rejection sampling on the burglary network for a
range of sample counts. Then write a handler that draws each `Sample` from a
different *proposal* distribution, supplied by the caller, and multiplies the
weight by the ratio of prior probability to proposal probability of the drawn
index. Choose a proposal under which burglaries and earthquakes are common,
and compare the error against `Exact`. Which condition must the proposal's
support satisfy for the estimate to remain correct?

#### Exercise 12: Early Completion

**Proof.** The project's law tests use this model:

```ocaml env=prob
let early () =
  let b = GProb.choose [false; true] in
  if b then true
  else begin
    GProb.observe 0.25;
    ignore (GProb.choose [0; 1]);
    false
  end
```

Derive the posterior probability of `true` by hand and confirm it with
`Probability.Enumerate`. Then work out what a particle filter reports if its
resampling step gives every active particle the weight 1 instead of
preserving the active mass. Which particles gain?

#### Exercise 13: Selective Pausing

**Project.** `ParticleFilter` pauses at every `Sample`, although resampling can
only help after the weights have changed. Modify it to pause at a `Sample`
only if at least one `Observe` has been counted since the last pause. Argue
that every observation is still counted exactly once across replays, and
check the result against `Exact` on the models of Section 9.14.

#### Exercise 14: Keeping Continuations

**Project.** Replay repeats work. Avoid it for particles that were not copied:
store the suspended continuation next to the trace in a paused particle, and
continue it directly. Represent ownership explicitly, for example with a
shared `continuation option ref`. Take the continuation out of the slot
before resuming it. Copies made by resampling share an emptied or soon to be
emptied slot, so all but one of them must fall back to replay. Do not detect
ownership by catching `Continuation_already_resumed` around `continue`, since
a broad handler there would also catch exceptions from the model. Make sure
that every continuation that is still stored when inference ends, or when its
particle is dropped, is discontinued.
