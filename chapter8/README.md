## Chapter 8: Laziness, Streams, and Sharing

![A camel opens a sluice to draw one cup of water](Curious_OCaml-chapter_8-fourth-edition.jpg){.chapter-image}

**Prerequisites:** Chapter 3 (evaluation order, tail recursion and the cost of
pending work; exceptions, references and `Fun.protect`) and Chapter 6 (folds
and backtracking search).
**Route:** Part III begins here. Chapter 9 puts search on lazy lists so that it
can stop at the first solution; Chapter 12 builds a reactive game out of stream
transformers. Sections 8.1–8.5 are the core. Sections 8.6–8.7 (power
series) and 8.8–8.11 (circular structures, pipes, pretty-printing) are case
studies that can be read in either order.

*"Today's lecture is about lazy evaluation. Thank you for coming, goodbye!"*

Well, perhaps you have some questions? A lazy lecture is delivered only when
somebody asks for it, and only the parts that were asked for. This chapter is
about programs that work the same way.

A delayed computation is a promise to do work later. It is not a promise to do
less work, or to hold less memory. For every delayed structure in this chapter we
ask four questions:

1. What demands a value?
2. When a value is demanded twice, is the work shared or repeated?
3. What history stays reachable in memory?
4. Who closes a resource when demand stops early?

**In this chapter, you will:**

- Distinguish evaluation strategies (call-by-value, call-by-name, call-by-need)
  and observe their differences by counting calls
- Build infinite data structures with streams and lazy lists
- Decide who owns a file that a stream reads from
- Represent power series as lazy lists, solve differential equations with them,
  and separate what the coefficients say from what a numerical evaluation says
- Tie cyclic structures together with lazy links, and build a pretty-printer
  out of composable pipes

### 8.1 Evaluation Strategies and Parameter Passing

OCaml evaluates the arguments of a function before it enters the function's
body. Most of the time we do not notice. We do notice when we try to write a
conditional as an ordinary function:

```ocaml env=ch8
let strict_if cond e1 e2 = if cond then e1 else e2

let () =
  let evaluated = ref [] in
  let note name v = evaluated := name :: !evaluated; v in
  assert (strict_if true (note "then" 1) (note "else" 2) = 1);
  assert (List.sort compare !evaluated = ["else"; "then"])
```

Both branches ran, although only one result was used. For a recursive function
this is fatal: in `let rec fact n = strict_if (n <= 1) 1 (n * fact (n - 1))` the
recursive call is evaluated before `strict_if` gets to choose, so the recursion
never stops. The built-in `if` cannot be an ordinary function for exactly this
reason.

An **evaluation strategy** fixes the order in which expressions are computed,
above all *when arguments are computed*. The vocabulary is large and the terms
overlap:

**Strict evaluation**: Arguments are evaluated to values before the function is
applied. A value may itself contain a closure or a suspended lazy computation;
those are not forced by this rule.

**Non-strict evaluation**: Arguments are not evaluated unless they are actually
used in the evaluation of the function body.

**Eager evaluation**: An expression is evaluated as soon as it gets bound to a
variable.

**Lazy evaluation**: Non-strict evaluation which avoids repeating computation.

**Call-by-value**: The argument expression is evaluated, and the resulting value
is bound to the corresponding variable in the function.

**Call-by-reference**: A parameter aliases the caller's variable, so assigning to
the parameter changes the variable. Passing an OCaml reference cell is something
else: the cell is a value, passed by value. The callee can mutate the shared
cell, but cannot rebind the caller's variable. OCaml uses call-by-value,
including for values represented internally by pointers.

**Normal order**: The reduction strategy studied in the optional Chapter 5:
always reduce the leftmost, outermost reducible expression, even inside the body
of a `fun` when a full normal form is wanted.

**Call-by-name**: Arguments are substituted into the function body unevaluated,
and are evaluated wherever they are used. An argument is evaluated several times
if it is used several times. Unlike normal order, call-by-name does not reduce
inside the body of a function that has not been applied.

**Call-by-need**: Like call-by-name, but the first evaluation of an argument
stores its value for the later uses.

Programming languages do not compute inside the body of a function that has not
been applied. A curried function can still do work as soon as its first argument
arrives: `fun x -> let table = build x in fun y -> lookup table y` builds the
table once per `x`, before any `y` is known.

#### Simulating Call-by-Name with Thunks

In a call-by-value language we simulate call-by-name by passing, instead of a
value, a function that computes it. The type `unit`, with its single value `()`,
exists for such throw-away arguments: we pass `fun () -> expensive ()` instead of
`expensive ()`. A function of this shape is called a *thunk*. A closure is
already a value, so strict evaluation leaves its body alone until somebody calls
it. (Scala has call-by-name parameters built in, with no need to write the
argument functions.)

With thunks for the branches, the conditional becomes an ordinary function:

```ocaml env=ch8
let if_then_else cond e1 e2 =
  match cond with
  | true -> e1 ()
  | false -> e2 ()

let rec fact n =
  if_then_else (n <= 1) (fun () -> 1) (fun () -> n * fact (n - 1))

let () = assert (fact 5 = 120)
```

#### Call-by-Name Repeats the Work, Call-by-Need Shares It

A thunk runs its body every time it is called. OCaml's `lazy` keyword, which
Chapter 7's parser combinators used, builds a suspension that runs its body the first time it is forced and remembers the
result. Before reading the assertions below, predict the value of `!calls` at
each of the three points.

```ocaml env=ch8
let calls = ref 0
let work () = incr calls; 42
let thunk = fun () -> work ()
let shared = lazy (work ())
let () =
  assert (!calls = 0);
  ignore (thunk ()); ignore (thunk ());
  assert (!calls = 2);
  ignore (Lazy.force shared); ignore (Lazy.force shared);
  assert (!calls = 3)
```

Neither definition did any work when it was made. Two calls of the thunk ran
`work` twice: call-by-name. Two forcings of the lazy value ran it once:
call-by-need.

OCaml, like most ML-family languages, is *strict by default* and provides
explicit laziness (`lazy`, `Lazy.force` and the type `Lazy.t`). Haskell is *lazy
by default* and provides explicit strictness (`seq`, strict fields, bang
patterns). Each language makes one choice silent and the other visible in the
program text.

### 8.2 Call-by-Name: Streams

Call-by-name is useful for more than flow control. A **stream** is a list whose
tail is a thunk:

```ocaml env=ch8
type 'a stream = SNil | SCons of 'a * (unit -> 'a stream)
```

The tail is not a stream but a *function* that produces a stream when called.
Nothing past the head exists until somebody calls that function. A stream can
therefore describe a sequence that never ends:

```ocaml env=ch8
let rec s_ones = SCons (1, fun () -> s_ones)

let rec s_from n =
  SCons (n, fun () -> s_from (n + 1))
```

The stream `s_ones` is its own tail: one cell, in a cycle. The stream `s_from n`
builds a new cell for each integer from `n` upwards, and the thunk delays each
recursive call until that cell is requested. ("Infinite" describes how long the
stream keeps producing cells. The integers are ordinary machine integers and
eventually wrap around.)

To look at a stream we read a prefix of it into a list:

```ocaml env=ch8
let rec stake n = function
  | _ when n <= 0 -> []
  | SNil -> []
  | SCons (a, _) when n = 1 -> [a]    (* Last tail: not called. *)
  | SCons (a, s) -> a :: stake (n - 1) (s ())

let () =
  assert (stake 4 (s_from 0) = [0; 1; 2; 3]);
  assert (stake 3 s_ones = [1; 1; 1]);
  let unused () = failwith "not demanded" in
  assert (stake 1 (SCons (7, unused)) = [7]);
  let calls = ref 0 in
  let rec counted n =
    SCons (n, fun () -> incr calls; counted (n + 1)) in
  assert (stake 3 (counted 0) = [0; 1; 2]);
  assert (!calls = 2)
```

The call `s ()` is where the next part of the stream gets computed. The case for
`n = 1` matters: a consumer that asks for one element must not make the producer
compute a second one. In general `stake n` calls at most `n - 1` tails. That
sentence is a *demand contract*: it says how much of its argument an operation
forces, which is as much a part of its behaviour as the list it returns.

![The stream `s_from 0` while `stake 3` reads it. Each cell is built by a call of the tail thunk of the cell before it. The third cell's thunk is never called, so three elements cost two calls and no fourth cell is ever built.](ch8-stream-demand.svg){.technical-figure}

#### Stream Operations

The familiar higher-order functions carry over from lists. The recursive call
goes inside the new tail thunk, so that mapping a stream does only one step of
work:

```ocaml env=ch8
let rec smap f = function
  | SNil -> SNil
  | SCons (a, s) -> SCons (f a, fun () -> smap f (s ()))

let rec szip = function
  | SNil, SNil -> SNil
  | SCons (a1, s1), SCons (a2, s2) ->
      SCons ((a1, a2), fun () -> szip (s1 (), s2 ()))
  | _ -> raise (Invalid_argument "szip")

let () =
  assert (stake 4 (smap (( * ) 2) (s_from 0)) = [0; 2; 4; 6])
```

A stream may be finite, infinite, or fail part-way: `szip` of streams of
different lengths raises its exception only when the offending tail is called.

The head of our stream is an ordinary value, so `smap f s` applies `f` to the
first element when the mapped stream is built, before anybody asks for it. Only
the tails are delayed. The standard library's `Seq` module delays the first node
as well: a `'a Seq.t` is a function `unit -> 'a Seq.node`, where a node is
`Nil` or `Cons` of an element and another `'a Seq.t`.

```ocaml env=ch8
let () =
  let evens =
    Seq.ints 0 |> Seq.map (fun x -> 2 * x) |> Seq.take 4 in
  assert (List.of_seq evens = [0; 2; 4; 6])
```

How much is delayed is a property of each representation and each operation,
not of the word "stream".

Streams can serve as scaffolding for recursive definitions. The following stream
of Fibonacci numbers is defined in terms of itself:

```ocaml env=ch8
let rec sfib =
  SCons (1, fun () -> smap (fun (a, b) -> a + b)
    (szip (sfib, SCons (1, fun () -> sfib))))

let () = assert (stake 7 sfib = [1; 2; 3; 5; 8; 13; 21])
```

The tail of `sfib` adds two streams element by element: `sfib` itself, and `sfib`
with an extra `1` in front, which is `sfib` shifted one place to the right. Each
column of the table adds up to the next element of the first row:

| | | | | | | |
|----------|---|---|---|---|---|-----|
| `sfib` | 1 | 2 | 3 | 5 | 8 | ... |
| `sfib` shifted | 1 | 1 | 2 | 3 | 5 | ... |
| sum: the tail of `sfib` | 2 | 3 | 5 | 8 | 13 | ... |

The definition works because computing any element needs only elements that come
earlier in the same stream.

### 8.3 Lazy Values and Lazy Lists

Streams give call-by-name tails: every call of a tail computes it again. For
call-by-need we use lazy values. Any value can be lazy, not only a function
parameter.

Chapter 7 used `lazy`, `Lazy.force` and the type `llist` below for the
collection in which a parser returns its results. This section goes over them
again and adds what was left out there: when exactly a lazy value computes,
and what keeping its result costs.

A *lazy value* holds an expression until its result is needed, and from then on
it holds the result. It is also called a *suspension*. The word *thunk* is used
for a suspension that has not been evaluated yet, as well as for the unit
functions of the previous sections.

In OCaml we build lazy values explicitly: `lazy expr` has type `'a Lazy.t` when
`expr` has type `'a`, and creating it does not evaluate `expr`. There are two
ways to use a lazy value, and it pays to know exactly when each one computes:

- In expressions, `Lazy.force l_expr` evaluates the suspension, or returns the
  stored result.
- In patterns, `match l_expr with lazy v -> ...` forces the value while
  matching. Syntactically `lazy` behaves like a data constructor, which is why
  it can appear in patterns.

```ocaml env=ch8
# let v = lazy (print_endline "computing"; 6 * 7);;
val v : int lazy_t = <lazy>
# Lazy.force v;;
computing
- : int = 42
# Lazy.force v;;
- : int = 42
```

If the suspended expression raises an exception, the suspension remembers that
too: forcing it again raises the same exception without running the expression a
second time.

#### Lazy Lists

A lazy list is the memoizing version of a stream. Its tail is a lazy value
instead of a function:

```ocaml env=ch8
type 'a llist = LNil | LCons of 'a * 'a llist Lazy.t
```

Reading a prefix into a list forces only the tails it needs, with the same
demand contract as `stake`:

```ocaml env=ch8
let rec ltake n = function
  | _ when n <= 0 -> []
  | LNil -> []
  | LCons (a, _) when n = 1 -> [a]
  | LCons (a, l) -> a :: ltake (n - 1) (Lazy.force l)
```

We force the tail with `Lazy.force` in the last branch, and only there. Had we
written the pattern `LCons (a, lazy l)`, the tail would be forced while
matching, before the guard `n = 1` could send us to a branch that does not need
it.

The head of an `llist` is an ordinary value: to have such a list at all, we
must already know whether it is empty and what its first element is. Lazy lists
of this kind are called *odd*. An *even* lazy list suspends the whole list,
including the question of whether it is empty:

```ocaml env=ch8
type 'a elist = 'a enode Lazy.t
and 'a enode = ENil | ECons of 'a * 'a elist
```

An even list delays more, at the price of a `Lazy.force` before every match;
`Seq.t` is its call-by-name relative. We stay with odd lists in this chapter.
Chapter 9 meets the difference when a search should stop at its first solution,
and Chapter 12 uses even lists without an end as its streams.

Odd lazy lists can be infinite, just like streams:

```ocaml env=ch8
let rec l_ones = LCons (1, lazy l_ones)

let rec l_from n = LCons (n, lazy (l_from (n + 1)))

let rec llist_of_list = function
  | [] -> LNil
  | x :: xs -> LCons (x, lazy (llist_of_list xs))

let () =
  let tail = lazy (failwith "unrequested tail") in
  assert (ltake 0 (LCons (1, tail)) = []);
  assert (ltake 1 (LCons (1, tail)) = [1]);
  assert (ltake 3 (l_from 5) = [5; 6; 7])
```

#### Lazy List Operations

The higher-order functions look like their stream versions, with `lazy` and
`Lazy.force` in place of `fun () ->` and `()`:

```ocaml env=ch8
let rec lzip = function
  | LNil, LNil -> LNil
  | LCons (a1, ll1), LCons (a2, ll2) ->
      LCons ((a1, a2), lazy (
        lzip (Lazy.force ll1, Lazy.force ll2)))
  | _ -> raise (Invalid_argument "lzip")

let rec lmap f = function
  | LNil -> LNil
  | LCons (a, ll) ->
    LCons (f a, lazy (lmap f (Lazy.force ll)))
```

Both functions force the tails of their arguments *inside* the new suspension,
so that building one cell of the result looks at one cell of each argument.
Exercise 3 asks what goes wrong when the tails are matched with `lazy` patterns
instead.

With these operations the sequence of factorials can refer to itself:

```ocaml env=ch8
let posnums = l_from 1

let rec lfact =
  LCons (1, lazy (lmap (fun (a, b) -> a * b)
                    (lzip (lfact, posnums))))

let () = assert (ltake 6 lfact = [1; 1; 2; 6; 24; 120])
```

Each factorial is the product of the previous factorial and the next positive
integer, so each column of the table multiplies to the next element of the first
row:

| | | | | | | |
|---------|---|---|---|----|-----|-----|
| `lfact` | 1 | 1 | 2 |  6 |  24 | ... |
| `posnums` | 1 | 2 | 3 |  4 |   5 | ... |
| product: the tail of `lfact` | 1 | 2 | 6 | 24 | 120 | ... |

### 8.4 Sharing, Retention, and Productivity

Streams and lazy lists return the same elements. They differ in the answers to
our second and third questions: whether work is shared, and what stays in memory.

#### Sharing Saves Recomputation

Here are the Fibonacci numbers again, once as a stream and once as a lazy list,
with a counter on the addition. Taking the first 20 elements needs 19 new
numbers. Predict how many additions each version performs.

```ocaml env=ch8
let additions = ref 0
let plus (a, b) = incr additions; a + b

let rec sfib' =
  SCons (1, fun () -> smap plus
    (szip (sfib', SCons (1, fun () -> sfib'))))

let rec lfib =
  LCons (1, lazy (lmap plus (lzip (lfib, LCons (1, lazy lfib)))))

let () =
  additions := 0;
  ignore (stake 20 sfib');
  assert (!additions = 28635);
  additions := 0;
  ignore (ltake 20 lfib);
  assert (!additions = 19);
  ignore (ltake 20 lfib);
  assert (!additions = 19)
```

The lazy list performs the 19 additions, and a second traversal performs none.
The stream performs 28,635. Each call of a tail thunk of `sfib'` builds a fresh
mapped stream, which calls the tails of two copies of `sfib'`, each of which
builds a fresh mapped stream, and so on: the number of additions grows like the
Fibonacci numbers themselves. A self-referential definition on call-by-name
streams gives the right elements and may take exponential time to produce them.

Any stream can be converted to a lazy list that caches whatever has been
computed:

```ocaml env=ch8
let rec memoize = function
  | SNil -> LNil
  | SCons (x, tail) -> LCons (x, lazy (memoize (tail ())))

let () =
  let calls = ref 0 in
  let rec from n = SCons (n, fun () -> incr calls; from (n + 1)) in
  let s = from 0 in
  ignore (stake 3 s); ignore (stake 3 s);
  assert (!calls = 4);      (* The stream recomputes its tails. *)
  let l = memoize s in
  ignore (ltake 3 l); ignore (ltake 3 l);
  assert (!calls = 6)       (* The lazy list computes them once. *)
```

Two traversals of the stream call four tails and build the cells for `1` and `2`
twice. Two traversals of the lazy list force two tails, both during the first
traversal; the second one finds the cells already there.

![Taking three elements twice. Every call of a stream's tail thunk builds a new cell, so two traversals make four calls. A lazy list stores the cell a forced tail produced, so the second traversal costs nothing new: two forcings in all.](ch8-sharing-twice.svg){.technical-figure}

#### Sharing Retains History

The cache has a price. Every forced cell of a lazy list stays reachable from the
cells before it. As long as some variable holds the head of the list, the whole
forced prefix stays in memory. If `nats` is a top-level `l_from 0` and some
function has walked a million cells into it, those million cells are kept for as
long as `nats` is.

A consumer that walks down the list and keeps no reference to where it started
lets the garbage collector reclaim the cells behind it. A closure that still
captures the head prevents that. A stream keeps nothing, and pays by recomputing
a prefix each time it is revisited. Neither representation is uniformly faster
or smaller:

| Representation | A tail is demanded again | What may be retained |
|---|---|---|
| Thunk tail (`stream`) | Recomputed; effects are repeated | Whatever the closure captures |
| Lazy tail (`llist`) | Result is shared (or the failure is) | Forced prefix reachable from old roots |
| Mutable reader (Section 8.5) | The external cursor has moved on | Open resource until its owner closes it |

![The lazy list `nats` after `ltake 5 nats`. As long as `nats` points at the first cell, every cell that was forced stays in memory. If only a later tail is still held, the cells before it are unreachable and can be collected.](ch8-retention.svg){.technical-figure}

The safest way to use a stream is *linearly*: every stream value is used once.
When a sequence has to be computed once and read several times, a lazy list is
the right tool, with attention to who holds its head.

#### Productivity

A self-referential definition is *productive* when every requested cell is
produced after a finite amount of work. `sfib` and `lfact` are productive: the
first cell is given outright, and each later cell needs only earlier ones. The
`lazy` keyword does not make a definition productive by itself. A suspension
that needs its own value to compute its value has nothing to start from. OCaml
detects the attempt and raises `Lazy.Undefined`:

```ocaml env=ch8
let rec stuck : int Lazy.t = lazy (Lazy.force stuck + 1)

let () =
  assert (try ignore (Lazy.force stuck); false
          with Lazy.Undefined -> true)
```

The same mistake written with thunks, `let rec loop () = loop () + 1`, recurses
until the stack runs out.

### 8.5 Streams and Input-Output

A stream's tail can do anything a function can do, including reading from a
file. Here is the natural first attempt at a stream of the lines of a file:

```ocaml env=ch8
let file_stream_leaky name =
  let ch = open_in name in
  let rec ch_read_line () =
    try SCons (input_line ch, ch_read_line)
    with End_of_file -> SNil in
  ch_read_line ()
```

Two of our four questions get uncomfortable answers.

*Is work shared or repeated?* Reading a line is a side effect: it advances the
channel. Calling the same tail twice does not return the same line twice, it
returns two different lines. We can watch this with any reader, where a *reader*
is a function `unit -> 'a option` that returns the next item or `None` at the
end:

```ocaml env=ch8
let rec stream_of_reader next =
  match next () with
  | None -> SNil
  | Some x -> SCons (x, fun () -> stream_of_reader next)

let counter_reader limit =
  let n = ref 0 in
  fun () -> if !n >= limit then None else (incr n; Some !n)

let () =
  let s = stream_of_reader (counter_reader 6) in
  assert (stake 3 s = [1; 2; 3]);
  assert (stake 3 s = [1; 4; 5])    (* Head kept; tails read on. *)
```

A stream over a reader does not behave like a value: evaluating the same
expression twice gives two different results. It must be used linearly. The
standard library's documentation of `Seq` has names for
the distinction: a sequence is *persistent* if traversing it twice gives the
same elements, and *ephemeral* otherwise. `Seq.memoize` turns an ephemeral
sequence into a persistent one, and `Seq.once` makes a second traversal fail
loudly instead of returning different data. Our `memoize` does the same for
streams: over a reader, the resulting lazy list reads each item once and can be
traversed many times.

```ocaml env=ch8
let llist_of_reader next = memoize (stream_of_reader next)

let () =
  let l = llist_of_reader (counter_reader 6) in
  assert (ltake 3 l = [1; 2; 3]);
  assert (ltake 3 l = [1; 2; 3])
```

*Who closes the resource?* In `file_stream_leaky`, nobody. Closing the channel
when `End_of_file` arrives would handle one case only. A consumer that takes the
first line and stops never reaches the end of the file, and neither does a
consumer that raises an exception. A stream cannot know that its consumer has
lost interest: the consumer simply stops calling tails.

#### Resource Ownership Is a Scope

The party that knows when reading is over is the consumer. So we give the
consumer a *scope*: a function that opens the resource, runs the consumer inside
it, and closes the resource however the consumer finishes. This is the compiled
module `Scoped`, from `projects/streams/scoped.ml`:

<!-- $MDX file=../projects/streams/scoped.ml -->
```ocaml
(* The callback owns the resource scope; an escaped reader is
   invalidated. *)
let with_source ~acquire ~read ~close consume =
  let resource = acquire () in
  let active = ref true in
  let next () =
    if not !active then
      invalid_arg "reader used outside its scope";
    read resource in
  Fun.protect
    ~finally:(fun () -> active := false; close resource)
    (fun () -> consume next)

let with_lines filename consume =
  with_source
    ~acquire:(fun () -> open_in filename)
    ~read:(fun ch ->
      try Some (input_line ch) with End_of_file -> None)
    ~close:close_in_noerr consume
```

`with_source` hands the consumer a reader `next` and uses `Fun.protect`, which
Chapter 3 introduced for work that an exception must not discard, to run
`close` when the consumer returns normally, returns early, or raises. It also
switches `next` off, so a reader that escapes the scope raises an error instead
of reading from a closed resource. The type system does not prevent the escape;
the check happens at run time. Values that were read, such as strings, may leave
the scope freely. `with_lines` closes with `close_in_noerr`, so that a failure
while closing does not replace an exception raised by the consumer.

![The six steps of `first_lines 2` on a file with three lines, and of a late call through an escaped tail. The channel is closed when the consumer leaves the scope, although the third line was never read; the late call raises instead of reading from a closed channel.](ch8-scope-timeline.svg){.technical-figure}

Inside the scope we may build a stream over the reader and consume as much of it
as we like:

```ocaml env=ch8
let first_lines n filename =
  Scoped.with_lines filename (fun next ->
    stake n (stream_of_reader next))
```

To try it we need a file. The helper below writes a temporary one and removes it
afterwards, itself an instance of the scope pattern:

```ocaml env=ch8
let with_temp_lines lines consume =
  let filename = Filename.temp_file "curious-lines" ".txt" in
  Fun.protect ~finally:(fun () -> Sys.remove filename) (fun () ->
    Out_channel.with_open_text filename (fun ch ->
      List.iter (fun l -> output_string ch (l ^ "\n")) lines);
    consume filename)

let () =
  with_temp_lines ["first"; "second"; "third"] (fun filename ->
    assert (first_lines 2 filename = ["first"; "second"]);
    (* A stream that leaves the scope keeps its head only: *)
    match Scoped.with_lines filename stream_of_reader with
    | SCons ("first", tail) ->
      assert (try ignore (tail ()); false
              with Invalid_argument _ -> true)
    | _ -> assert false)
```

`first_lines 2` read exactly two lines, by the demand contract of `stake`, and
the channel was closed although the file has a third line. To check the
bookkeeping without a file, we count acquisitions, reads and closes of an
in-memory source:

```ocaml env=ch8
let () =
  let opened = ref 0 and closed = ref 0 and reads = ref 0 in
  let with_numbers consume =
    Scoped.with_source
      ~acquire:(fun () -> incr opened; ref [1; 2; 3; 4; 5])
      ~read:(fun r ->
        incr reads;
        match !r with [] -> None | x :: xs -> r := xs; Some x)
      ~close:(fun _ -> incr closed)
      consume in
  (* Early stop: one acquisition, two reads, one close. *)
  let two =
    with_numbers (fun next -> stake 2 (stream_of_reader next)) in
  assert (two = [1; 2]);
  assert (!opened = 1 && !closed = 1 && !reads = 2);
  (* Consumer failure: closed all the same. *)
  (try with_numbers (fun _ -> failwith "consumer gave up")
   with Failure _ -> ());
  assert (!opened = 2 && !closed = 2)
```

A lazy list built with `llist_of_reader` inside a scope behaves the same way at
the boundary. The prefix that was forced inside the scope stays available
afterwards. A tail forced for the first time after the scope has closed raises
`Invalid_argument`, and the suspension remembers that failure. Lazy lists answer
"is the work shared?"; they do not answer "who closes the file?".

### 8.6 Power Series and Differential Equations

Lazy lists are a good fit for power series. The idea of solving differential
equations this way is due to Henning Thielemann.

The expression $P(x) = \sum_{i=0}^{n} a_i x^i$ defines a polynomial when
$n < \infty$ and a power series when $n = \infty$. We represent both as lazy
lists of coefficients $[a_0; a_1; a_2; \ldots]$, with floating-point
coefficients.

Two different things can be done with such a list, and we keep them apart:

- **Formal operations** produce coefficients from coefficients: the sum,
  product, quotient, derivative or integral of series. Each coefficient of the
  result depends on finitely many coefficients of the arguments, so any finite
  prefix can be computed. Nothing here claims that a series converges anywhere.
  This section is about formal operations.
- **Numerical evaluation** asks for the value of the infinite sum at a
  particular $x$. That requires an argument about the terms we did not look at.
  It is the subject of Section 8.7.

#### Power Series / Polynomial Operations

Addition and subtraction work coefficient by coefficient. A list that ends
stands for a polynomial, with zeros from there on:

```ocaml env=ch8
let (~-:) = lmap (fun x -> -.x)   (* Unary negation for series. *)

let rec add xs ys =
  match xs, ys with
  | LNil, _ -> ys
  | _, LNil -> xs
  | LCons (x, xs), LCons (y, ys) ->
    LCons (x +. y, lazy (add (Lazy.force xs) (Lazy.force ys)))

let rec sub xs ys =
  match xs, ys with
  | LNil, _ -> ~-: ys
  | _, LNil -> xs
  | LCons (x, xs), LCons (y, ys) ->
    LCons (x -. y, lazy (sub (Lazy.force xs) (Lazy.force ys)))

let scale s = lmap (fun x -> s *. x)

let rec shift n xs =
  if n = 0 then xs
  else if n > 0 then                         (* Multiply by x^n. *)
    LCons (0., lazy (shift (n - 1) xs))
  else match xs with                         (* Divide by x^|n|. *)
    | LNil -> LNil
    | LCons (0., lazy xs) -> shift (n + 1) xs
    | _ -> failwith "shift: fractional division"
```

For multiplication, split the second factor into its constant coefficient and
the rest: $Y = y_0 + x \cdot Y'$. Then $X \cdot Y = y_0 X + x \cdot (X \cdot
Y')$. The second summand starts with a zero coefficient, which is what lets the
recursion produce one coefficient before it needs the next:

```ocaml env=ch8
let rec mul xs ys =
  match xs, ys with
  | LNil, _ | _, LNil -> LNil
  | _, LCons (y, ys) ->
    add (scale y xs) (LCons (0., lazy (mul xs (Lazy.force ys))))
```

Division is long division from the low-order end. Write $X = x_0 + x \cdot X'$,
$Y = y_0 + x \cdot Y'$ and look for $Q = q_0 + x \cdot Q'$ with $X = Q \cdot Y$.
Comparing constant coefficients gives $q_0 = x_0 / y_0$, and what is left over
gives $Q' = (X' - q_0 Y') / Y$, which is again a division by $Y$. The step
divides by $y_0$, so the contract of `div` is that *the denominator's constant
coefficient is nonzero*:

```ocaml env=ch8
let rec div xs ys =
  match ys with
  | LNil | LCons (0., _) ->
    invalid_arg "div: constant coefficient must be nonzero"
  | LCons (y, ys') ->
    match xs with
    | LNil -> LNil
    | LCons (x, xs') ->
      let q = x /. y in       (* Leading quotient coefficient. *)
      LCons (q, lazy (div (sub (Lazy.force xs')
                             (scale q (Lazy.force ys'))) ys))
```

The quotient of two polynomials is in general an infinite series: $1/(1-x) = 1 +
x + x^2 + \ldots$ Because the list is lazy, `div` returns at once and computes
coefficients as they are requested.

Integration and differentiation shift the coefficients by one place and rescale
them. The integral of $a_0 + a_1 x + a_2 x^2 + \ldots$ is $c + a_0 x + a_1 x^2/2
+ a_2 x^3/3 + \ldots$, and the derivative is $a_1 + 2 a_2 x + 3 a_3 x^2 +
\ldots$

```ocaml env=ch8
let rec map_coefficients f n = function
  | LNil -> LNil
  | LCons (x, xs) ->
    LCons (f x n,
           lazy (map_coefficients f (n +. 1.) (Lazy.force xs)))

let integrate c xs =
  LCons (c, lazy (map_coefficients (/.) 1. xs))

let differentiate = function
  | LNil -> LNil
  | LCons (_, xs) -> map_coefficients ( *. ) 1. (Lazy.force xs)
```

We check the operations on small polynomials, including the zero polynomial
`LNil`, and on the geometric series:

```ocaml env=ch8
let () =
  let p = llist_of_list [2.; 3.] in                  (* 2 + 3x *)
  assert (ltake 10 (integrate 1. p) = [1.; 2.; 1.5]);
  assert (ltake 10 (differentiate p) = [3.]);
  assert (ltake 10 (differentiate LNil) = []);
  assert (ltake 10 (mul p p) = [4.; 12.; 9.]);
  assert (ltake 10 (shift 2 p) = [0.; 0.; 2.; 3.]);
  let one = llist_of_list [1.] in
  let one_minus_x = llist_of_list [1.; -1.] in
  assert (ltake 5 (div one one_minus_x) = [1.; 1.; 1.; 1.; 1.]);
  assert (ltake 5 (div p one) = [2.; 3.]);
  assert (try ignore (div one (llist_of_list [0.; 1.])); false
          with Invalid_argument _ -> true)
```

The coefficients are floats, so identities that hold for exact coefficients hold
here only up to rounding. The small integers in this test happen to be exact.

#### Differential Equations

The exponential function is its own derivative, and $e^0 = 1$. Integrating both
sides of $\frac{d}{dx} e^x = e^x$ from $0$ to $x$ gives $e^x = 1 + \int_0^x e^t
\, dt$. Read as a statement about coefficient lists, this is a productive
recursive definition: the constant coefficient is $1$, and each further
coefficient of the integral needs only an earlier coefficient of the series.

Why the integral equation and not the differential one? Integration puts the
known initial value in front and pushes everything else one place to the right,
which is the one step of delay a self-referential lazy list needs.

Our first attempt is a direct transcription:

<!-- book-skip: rejected by the compiler; the wording of the error depends on the OCaml version -->
```ocaml skip
let rec exp_series = integrate 1. exp_series
```

The compiler rejects it: this kind of expression is not allowed as the
right-hand side of `let rec`. A recursive definition of a value, as opposed to a
function, must have a right-hand side that OCaml can allocate before running any
code, such as a constructor applied to arguments. A call to `integrate` is not
of that form, even though it would not look at its argument right away.

The solution is to inline the outer layer of `integrate`, so that the first
`LCons` is visible in the definition:

```ocaml env=ch8
let integ xs = map_coefficients (/.) 1. xs

let rec exp_series = LCons (1., lazy (integ exp_series))
```

The coefficients are $1/0!, 1/1!, 1/2!, \ldots$, the same list as the directly
computed inverse factorials:

```ocaml env=ch8
let inv_fact =
  let rec loop n coefficient =
    LCons (coefficient,
           lazy (loop (n +. 1.) (coefficient /. (n +. 1.)))) in
  loop 0. 1.

let () =
  assert (ltake 5 exp_series
          = [1.; 1.; 0.5; 0.5 /. 3.; 0.5 /. 3. /. 4.]);
  assert (ltake 30 exp_series = ltake 30 inv_fact)
```

The recurrence in `inv_fact` divides step by step and never forms $n!$ as a
machine integer, which would overflow. The coefficients are still rounded, and
far enough out they underflow to zero.

Systems of equations work the same way. Sine and cosine satisfy

$$\frac{d \sin x}{dx} = \cos x, \quad \frac{d \cos x}{dx} = -\sin x, \quad \sin 0 = 0, \quad \cos 0 = 1,$$

and the corresponding integral equations become two mutually recursive lazy
lists:

```ocaml env=ch8
let rec sin_series = LCons (0., lazy (integ cos_series))
and cos_series = LCons (1., lazy (integ (~-: sin_series)))
```

Each right-hand side is `LCons` applied to a value and a suspension. Nothing is
forced during the definition, so the mutual recursion is unproblematic. When a
tail is forced, the computation proceeds one coefficient at a time, alternating
between the two lists.

![The first six coefficients of `sin_series` and `cos_series`. The two constant coefficients are given; every other one is computed from the coefficient one place to its left in the other series. Nothing depends on a coefficient to its right, which is why the mutual recursion is productive.](ch8-sin-cos-coefficients.svg){.technical-figure}

In Haskell, where every value is lazy, the same program needs no `LCons` and
`lazy` wrappers and no inlining of `integrate`.

The formal operations combine with the solutions. The series of the tangent is a
quotient, and $\sin^2 + \cos^2$ is the constant series $1$ up to rounding:

```ocaml env=ch8
let () =
  let close a b = abs_float (a -. b) < 1e-12 in
  assert (List.for_all2 close (ltake 6 sin_series)
            [0.; 1.; 0.; -1. /. 6.; 0.; 1. /. 120.]);
  assert (List.for_all2 close (ltake 6 cos_series)
            [1.; 0.; -1. /. 2.; 0.; 1. /. 24.; 0.]);
  assert (List.for_all2 close (ltake 6 (div sin_series cos_series))
            [0.; 1.; 0.; 1. /. 3.; 0.; 2. /. 15.]);
  let square xs = mul xs xs in
  assert (List.for_all2 close
            (ltake 8 (add (square sin_series) (square cos_series)))
            [1.; 0.; 0.; 0.; 0.; 0.; 0.; 0.])
```

Nonlinear systems with analytic right-hand sides, such as the Lotka–Volterra
equations and the Lorenz system, can be expanded in the same way, using `mul`
for the products of unknowns. A series about one initial time need not converge
on the whole interval of interest; a practical solver restarts the expansion at
successive times and controls the error of each step.

### 8.7 Evaluating a Series: Floating-Point Approximations

So far we have computed coefficients. Now we want numbers: the value of a series
at a given $x$.

#### Horner's Method, and a Fold That Can Stop

For a polynomial there is nothing to decide. Horner's method evaluates $a_0 +
a_1 x + a_2 x^2 + \ldots$ as $a_0 + x(a_1 + x(a_2 + \ldots))$, which is a right
fold over the coefficients:

```ocaml env=ch8
let rec lfold_right f l base =
  match l with
  | LNil -> base
  | LCons (a, lazy l) -> f a (lfold_right f l base)

let horner x l =
  lfold_right (fun c sum -> c +. x *. sum) l 0.

let () = assert (horner 2. (llist_of_list [1.; 0.; 3.]) = 13.)
```

On an infinite series `lfold_right` never returns: it walks to the end of the
list before it calls `f` for the first time. Does it make sense to fold an
infinite list at all? It does when the function `f` can decide not to look at
the result for the rest of the list. For that, `f` must receive that result
unevaluated. We make the second argument of `f` lazy:

```ocaml env=ch8
let rec lazy_foldr f l base =
  match l with
  | LNil -> base
  | LCons (a, ll) ->
    f a (lazy (lazy_foldr f (Lazy.force ll) base))
```

The second question is when to stop. Mathematically, the sum of the terms from
$n$ on must be small. A program that looks at one coefficient at a time cannot
see that sum. Our first evaluator settles for a **heuristic**: stop at the first
coefficient that is nonzero and smaller than the machine epsilon.

```ocaml env=ch8
let lhorner x l =            (* This is a bit of a hack: we hope *)
  let upd c sum =            (* to hit the interval (0, eps]. *)
    if c = 0. || abs_float c > epsilon_float
    then c +. x *. Lazy.force sum
    else 0. in               (* Stop when c is tiny but nonzero. *)
  lazy_foldr upd l 0.

let e = lhorner 1. inv_fact

let () = assert (abs_float (e -. exp 1.) < 1e-12)
```

For $e = e^1$ the heuristic does well: the coefficients $1/n!$ fall off quickly
and $x = 1$ does not magnify them.

#### Where the Heuristic Fails

A small coefficient says nothing about the coefficients after it, and nothing
about what the powers of $x$ do to them. Two examples, the first artificial and
the second not:

```ocaml env=ch8
let () =
  (* tiny is 1 + 1e-20 x + x^2 *)
  let tiny = llist_of_list [1.; 1e-20; 1.] in
  assert (horner 1. tiny = 2.);
  assert (lhorner 1. tiny = 1.);
  assert (lhorner 30. inv_fact < 0.01 *. exp 30.)
```

In the first, the evaluation stops at the tiny middle coefficient and never sees
the last one. In the second, `lhorner` stops at $1/18!$, the first coefficient
below the machine epsilon. At $x = 30$ the term $30^{18}/18!$ is about
$6 \cdot 10^{10}$, and the terms keep growing until $n = 30$. The result is less
than a hundredth of $e^{30}$.

The same thing happens to the sine and cosine series from Section 8.6. The
following function samples a series at `w` points of the interval from `t_beg`
to `t_end` and converts the values to pixel coordinates, ready to be drawn as an
open curve:

```ocaml env=ch8
let plot_1D f ~w ~h0 ~scale ~t_beg ~t_end =
  let dt = (t_end -. t_beg) /. float_of_int w in
  Array.init w (fun i ->
    let y = lhorner (t_beg +. dt *. float_of_int i) f in
    i, h0 + int_of_float (scale *. y))
```

![The sine and cosine series summed by `lhorner` (thick) against the true functions (dashed), for $x$ from 0 to 10. The curves coincide up to about $x = 6$. Beyond that the sums climb away and leave the picture; at $x = 10$ they are 65.4 and 121.8.](ch8-sin-cos-lhorner.svg){.technical-figure}

The sums follow sine and cosine up to about $x = 6$ and then leave them. The
reason is visible in `lhorner`: its test looks at the coefficient and never at
$x$. It stops at the same place for every $x$, at $1/19!$ for the sine and at
$1/18!$ for the cosine, so what it computes is one fixed polynomial of degree
17 or 16. A polynomial cannot stay between $-1$ and $1$ forever.

```ocaml env=ch8
let () =
  let prefix n series = llist_of_list (ltake n series) in
  let sin17 = prefix 18 sin_series in           (* Up to x^17. *)
  let cos16 = prefix 17 cos_series in           (* Up to x^16. *)
  List.iter (fun x ->
    assert (lhorner x sin_series = horner x sin17);
    assert (lhorner x cos_series = horner x cos16))
    [0.5; 3.; 10.];
  assert (abs_float (lhorner 10. sin_series -. 65.39) < 0.01);
  assert (abs_float (lhorner 10. cos_series -. 121.75) < 0.01)
```

In pixels, with the standard library's `sin` as the reference:

```ocaml env=ch8
let () =
  let w = 800 and h0 = 400 and scale = 100. in
  let curve =
    plot_1D sin_series ~w ~h0 ~scale ~t_beg:0. ~t_end:10. in
  let error i =
    let t = 10. *. float_of_int i /. float_of_int w in
    abs (snd curve.(i) - (h0 + int_of_float (scale *. sin t))) in
  for i = 0 to 240 do assert (error i <= 1) done;   (* x up to 3 *)
  assert (error 799 > 1000)                     (* x close to 10 *)
```

#### A Sequence of Approximations

Instead of one number, we can compute the whole *sequence of partial sums* and
watch it. Horner's scheme produces them all in one lazy fold:

```ocaml env=ch8
let infhorner x l =
  let upd c sum =
    LCons (c, lazy (lmap (fun apx -> c +. x *. apx)
                      (Lazy.force sum))) in
  lazy_foldr upd l (LCons (0., lazy LNil))

let () =
  let p = llist_of_list [1.; 1.; 1.] in           (* 1 + x + x^2 *)
  assert (ltake 9 (infhorner 2. p) = [1.; 3.; 7.; 7.])
```

The $k$-th element is the sum of the first $k$ terms. For a polynomial the list
is finite and ends with the full sum (twice, because of the base case). For a
series it is infinite. The partial sums need not improve monotonically, and
outside the domain of convergence they do not approach anything. Each new
approximation passes through one more `lmap`, so producing $k$ of them costs on
the order of $k^2$ operations.

Now we need a rule for picking an element of the sequence. This one takes the
first value that appears three times in a row, after applying a rounding
function `f`:

```ocaml env=ch8
let rec stabilized f = function
  | LNil -> invalid_arg "stabilized: no approximations"
  | LCons (x0, lazy LNil) -> f x0   (* Polynomial: the last sum. *)
  | LCons (x0, lazy (LCons (x1, lazy (LCons (x2, _)))))
      when f x0 = f x1 && f x0 = f x2 -> f x0
  | LCons (_, lazy tl) -> stabilized f tl
```

Why three and not two? Every other coefficient of the sine series is zero, so
its partial sums come in equal pairs:

```ocaml env=ch8
let () =
  match ltake 5 (infhorner 0.5 sin_series) with
  | [s0; s1; s2; s3; s4] ->
    assert (s0 = 0. && s1 = 0.5 && s1 = s2 && s2 <> s3 && s3 = s4)
  | _ -> assert false
```

A series with a zero in two out of every three places would need four. The rule
has to be tuned to the series, which already tells us what kind of rule it is.

For plotting, we stop when the *pixel* stops changing:

```ocaml env=ch8
let plot_1D_stabilized f ~w ~h0 ~scale ~t_beg ~t_end =
  let dt = (t_end -. t_beg) /. float_of_int w in
  let eval = stabilized (fun y -> int_of_float (scale *. y)) in
  Array.init w (fun i ->
    let y = infhorner (t_beg +. dt *. float_of_int i) f in
    i, h0 + eval y)

let () =
  let w = 800 and h0 = 400 and scale = 100. in
  let curve =
    plot_1D_stabilized sin_series ~w ~h0 ~scale
      ~t_beg:0. ~t_end:10. in
  Array.iter (fun (i, y) ->
    let t = 10. *. float_of_int i /. float_of_int w in
    let truth = h0 + int_of_float (scale *. sin t) in
    assert (abs (y - truth) <= 1)) curve
```

All 800 pixels are now within one pixel of the true curve.

`stabilized` is still a heuristic, with a better track record than `lhorner`.
"The last three values agree" is an observation about the past of the sequence
and proves nothing about its future. The polynomial $1 + x^{100}$ at $x = 1$
has a hundred partial sums equal to $1$ before the sum becomes $2$:

```ocaml env=ch8
(* The coefficients of 1 + x^100. *)
let sparse = 1. :: List.init 99 (fun _ -> 0.) @ [1.]

let value x series = stabilized Fun.id (infhorner x series)

let () =
  assert (horner 1. (llist_of_list sparse) = 2.);
  assert (value 1. (llist_of_list sparse) = 1.)
```

No fixed number of equal partial sums certifies the unseen tail of an arbitrary
coefficient list.

There is a second gap, between a sum of floats and a sum of real numbers. Even
when the floating-point partial sums stop changing for good, they stop at the
*rounded* sum. At $x = 30$ the terms of the sine series grow to about $10^{12}$
before they shrink, and the true value, of size at most $1$, is what is left
after they cancel. Each of the large terms carries a rounding error of about
$10^{-4}$:

```ocaml env=ch8
let () =
  assert (abs_float (value 10. sin_series -. sin 10.) < 1e-9);
  assert (abs_float (value 30. sin_series -. sin 30.) > 1e-6)
```

The same code can be run over exact rational coefficients, for instance with the
`Q` module of the Zarith library, which is sometimes called arbitrary-precision
computation. Rationals remove the rounding of each operation. They do not remove
the need for a stopping rule, and three equal rounded values remain a heuristic
there too.

#### What a Guarantee Looks Like

A guarantee names a domain, a truncation rule fixed in advance, and a bound on
the error. The compiled module `Polynomial`, from
`projects/numerical/polynomial.ml`, shows one for $e^x$, together with strict,
finite-list counterparts of this section's operations:

<!-- $MDX file=../projects/numerical/polynomial.ml -->
```ocaml
(* Coefficients are listed in increasing powers; [] is the zero
   polynomial. *)
let trim xs =
  let rec drop = function 0.::xs -> drop xs | xs -> xs in
  List.rev (drop (List.rev xs))
let evaluate x xs =
  List.fold_right (fun c acc -> c +. x *. acc) xs 0.
let integrate c xs =
  c :: List.mapi (fun i a -> a /. float_of_int (i+1)) xs
let differentiate = function
  | [] -> []
  | _::xs -> List.mapi (fun i a -> float_of_int (i+1) *. a) xs
let finite x = Float.is_finite x
let quotient ~terms numerator denominator =
  if terms < 0 then invalid_arg "negative prefix length";
  if not (List.for_all finite (numerator @ denominator)) then
    invalid_arg "nonfinite coefficient";
  let denominator = trim denominator in
  match denominator with
  | [] -> invalid_arg "zero denominator"
  | 0.::_ -> invalid_arg "constant coefficient must be nonzero"
  | b0::_ ->
    let a = Array.of_list numerator
    and b = Array.of_list denominator in
    let q = Array.make terms 0. in
    for n = 0 to terms - 1 do
      let acc = ref (if n < Array.length a then a.(n) else 0.) in
      for k = 1 to min n (Array.length b - 1) do
        acc := !acc -. b.(k) *. q.(n-k)
      done;
      q.(n) <- !acc /. b0;
      if not (finite q.(n)) then
        invalid_arg "nonfinite quotient coefficient"
    done;
    Array.to_list q

(* A fixed finite Taylor polynomial, not a convergence detector. *)
let exp_unit ~degree x =
  if not (finite x) || x < 0. || x > 1.
     || degree < 0 || degree > 20 then
    invalid_arg "exp_unit: x in [0,1], degree in [0,20]";
  let term = ref 1. and sum = ref 1. in
  for n = 1 to degree do
    term := !term *. x /. float_of_int n;
    sum := !sum +. !term
  done;
  !sum
```

`exp_unit ~degree:n x` adds exactly $n+1$ Taylor terms, for $0 \le x \le 1$. It
has no stopping test at all. Taylor's theorem bounds what was left out: the
remainder is $e^{\xi} x^{n+1}/(n+1)!$ for some $\xi$ between $0$ and $x$, and
$e^{\xi} \le e < 3$ on this interval, so

$$\left| e^x - \sum_{k=0}^{n} \frac{x^k}{k!} \right| \le \frac{3}{(n+1)!} \qquad \text{for } 0 \le x \le 1.$$

For degree 12 the bound is below $5 \cdot 10^{-10}$. It is a bound on the
*truncation* error, in real arithmetic. The rounding of the floating-point
operations comes on top; here it is some orders of magnitude smaller, and a
complete guarantee would bound it as well. The test below compares with
the standard library on a grid, which checks the claim without proving it:

```ocaml env=ch8
let () =
  for i = 0 to 100 do
    let x = float_of_int i /. 100. in
    let approx = Polynomial.exp_unit ~degree:12 x in
    assert (abs_float (approx -. exp x) < 1e-9)
  done
```

`quotient ~terms` is the formal division of Section 8.6 for finite lists, with
the length of the prefix requested up front. It computes each coefficient from
the recurrence $q_n = (a_n - \sum_{k=1}^{n} b_k q_{n-k}) / b_0$, has the same
contract as `div` (the constant coefficient of the denominator is nonzero; an
all-zero denominator is rejected), and serves as a reference for our lazy
version:

```ocaml env=ch8
let () =
  let agree num den =
    ltake 6 (div (llist_of_list num) (llist_of_list den))
    = Polynomial.quotient ~terms:6 num den in
  assert (agree [1.] [1.; -1.]);
  assert (agree [1.; 2.] [1.; 1.; 0.]);
  assert (Polynomial.evaluate 1. sparse = 2.)
```

#### Example: Nuclear Chain Reaction

Consider a decay chain in which substance A decays into B, which decays into C.
With decay constants $\lambda_A$ and $\lambda_B$ and amounts $N_A$ and $N_B$,

$$\frac{dN_A}{dt} = -\lambda_A N_A, \quad \frac{dN_B}{dt} = \lambda_A N_A - \lambda_B N_B.$$

Substance A decays at a rate proportional to its amount. Substance B is produced
by the decay of A and itself decays into C. We solve the equations as we did for
sine and cosine, with two infix operators to keep the right-hand sides readable:

```ocaml env=ch8
let (+:) = add
let ( *:. ) = scale

let n_chain ~nA0 ~nB0 ~lA ~lB =
  let rec nA =
    LCons (nA0, lazy (integ (~-.lA *:. nA)))
  and nB =
    LCons (nB0, lazy (integ (~-.lB *:. nB +: lA *:. nA))) in
  nA, nB
```

![The decay chain with 20 units of A and 5 of B at time 0 and decay constants 1/2 and 1/3, from the series solution. A falls off exponentially. B is fed by A at first, peaks at about 11.3 near $t = 2$, and then decays more slowly than A did.](ch8-chain-reaction.svg){.technical-figure}

These equations have a closed-form solution for $\lambda_A \ne \lambda_B$,

$$N_A(t) = N_A(0)\, e^{-\lambda_A t}, \qquad N_B(t) = N_B(0)\, e^{-\lambda_B t} + N_A(0) \frac{\lambda_A}{\lambda_B - \lambda_A} \left( e^{-\lambda_A t} - e^{-\lambda_B t} \right),$$

so we can check the series solution, evaluated with `stabilized`, on the range
of the plot:

```ocaml env=ch8
let () =
  let lA = 0.5 and lB = 1. /. 3. in
  let nA, nB = n_chain ~nA0:20. ~nB0:5. ~lA ~lB in
  List.iter (fun t ->
    let a = 20. *. exp (-. lA *. t) in
    let b =
      5. *. exp (-. lB *. t)
      +. 20. *. lA /. (lB -. lA)
         *. (exp (-. lA *. t) -. exp (-. lB *. t)) in
    assert (abs_float (value t nA -. a) < 1e-9);
    assert (abs_float (value t nB -. b) < 1e-9))
    [0.; 1.; 5.; 10.; 15.];
  (* Near the peak of B: *)
  assert (abs_float (value 2. nB -. 11.3) < 0.01);
  assert (value 1. nB < value 2. nB && value 3. nB < value 2. nB)
```

(See [Radioactive decay chain processes](http://en.wikipedia.org/wiki/Radioactive_decay#Chain-decay_processes) for more information.)

### 8.8 Circular Data Structures: Double-Linked Lists

OCaml accepts some cyclic values written out statically, such as `let rec ones =
1 :: ones`. Building a cyclic structure *dynamically*, from data that arrives at
run time, is a different problem: a strict constructor needs all its arguments
before it can build a cell, and in a cycle every cell is an argument of another.

Double-linked lists are the classic example. The list itself has a beginning and
an end, but each pair of neighbours forms a cycle: node A points forward to node
B, and node B points back to node A.

We break the cycles by making the backward links lazy:

```ocaml env=ch8
type 'a dllist =
  DLNil | DLCons of 'a dllist Lazy.t * 'a * 'a dllist
```

![The double-linked list of `[1; 2; 3]`. Forward links are ordinary strict fields. Each backward link is a suspension, the same one that produces the previous cell, and is forced only when somebody walks backwards.](ch8-dllist-links.svg){.technical-figure}

A cell has three components: a lazy backward link, the element, and a strict
forward link. Going forward is ordinary list traversal:

```ocaml env=ch8
let rec dldrop n l =
  match l with
  | DLCons (_, _, xs) when n > 0 -> dldrop (n - 1) xs
  | _ -> l

let rec dltake n l =
  match l with
  | DLCons (_, x, xs) when n > 0 -> x :: dltake (n - 1) xs
  | _ -> []
```

Going backward forces the lazy link:

```ocaml env=ch8
let rec dlbackwards n l =
  match l with
  | DLCons (lazy xs, x, _) when n > 0 ->
    x :: dlbackwards (n - 1) xs
  | _ -> []
```

The interesting part is the construction from an ordinary list. Each cell must
contain its successor, and the successor must refer back to the cell, which does
not exist yet:

```ocaml env=ch8
let dllist_of_list l =
  let rec dllist prev l =
    match l with
    | [] -> DLNil
    | x :: xs ->
      let rec cell =
        lazy (DLCons (prev, x, dllist cell xs)) in
      Lazy.force cell in
  dllist (lazy DLNil) l
```

The line to study is `let rec cell = lazy (DLCons (prev, x, dllist cell
xs))`. The suspension `cell` mentions itself. When we force it, it builds the
rest of the list by calling `dllist cell xs`, which stores `cell` as the
backward link of the next cell *without forcing it*. Only when the whole
`DLCons` is built does the forcing of `cell` finish, and from then on every
backward link that was stored along the way leads to a finished cell. In the
terms of Section 8.4, the definition is productive because the forward
construction never demands a backward link.

```ocaml env=ch8
let () =
  let dl = dllist_of_list [1; 2; 3; 4; 5] in
  assert (dltake 3 dl = [1; 2; 3]);
  assert (dlbackwards 3 (dldrop 3 dl) = [4; 3; 2]);
  let short = dllist_of_list [1; 2; 3] in
  assert (dlbackwards 3 (dldrop 2 short) = [3; 2; 1]);
  (* The back link leads to the same cell, not to a copy: *)
  match dl with
  | DLCons (_, _, DLCons (lazy back, _, _)) ->
    assert (back == dl)
  | _ -> assert false
```

### 8.9 Input-Output Streams

Let us return to streams and generalize them. The tail of a stream takes a
throw-away argument, whose only purpose is to delay the computation. What if the
tail took a *real* argument, an input for the rest of the stream?

```ocaml env=ch8
type ('a, 'b) iostream =
  EOS | More of 'b * ('a -> ('a, 'b) iostream)
```

This is an *interactive* stream: it produces an output of type `'b` and, when
given an input of type `'a`, produces the rest of the stream. It alternates
between producing and consuming.

```ocaml env=ch8
(* An input stream produces output when "asked". *)
type 'a istream = (unit, 'a) iostream
(* An output stream consumes the provided input. *)
type 'a ostream = ('a, unit) iostream
```

The names follow the terminology of files, which takes getting used to. An
"input stream" is one we read from, like an input file: it *produces* values. An
"output stream" is one we write to: it *consumes* values. Up to the names of the
constructors, an `'a istream` is an `'a stream`.

Interactive streams can be composed, directing the output of one to the input of
another:

```ocaml env=ch8
let rec io_compose sf sg =
  match sg with
  | EOS -> EOS                        (* No more output from sg. *)
  | More (z, g) ->
    match sf with
    | EOS -> More (z, fun _ -> EOS)   (* No more input from sf. *)
    | More (y, f) ->                  (* Feed sf's output to sg. *)
      let update x = io_compose (f x) (g y) in
      More (z, update)
```

Think of boxes connected by wires: every box has one incoming wire and one
outgoing wire, and composition plugs the outgoing wire of `sf` into the incoming
wire of `sg`. The composite is "one step ahead" on its output side: `sg` shows
its first output `z` before `sf` has delivered anything.

As an example, we feed the positive integers into a stream of running sums. The
first output of `sums` is the sum of no inputs:

```ocaml env=ch8
let rec nats n : int istream = More (n, fun () -> nats (n + 1))

let rec sums acc = More (acc, fun x -> sums (acc + x))

let rec io_take n (s : 'a istream) =
  match s with
  | _ when n <= 0 -> []
  | EOS -> []
  | More (z, _) when n = 1 -> [z]
  | More (z, f) -> z :: io_take (n - 1) (f ())

let () =
  let running = io_compose (nats 1) (sums 0) in
  assert (io_take 5 running = [0; 1; 3; 6; 10])
```

### 8.10 Pipes

![Camels pass parcels along a line across a ford; one carries a stack on its back while it waits to learn how long the bundle is](Curious_OCaml-chapter_8-scene.jpg){.chapter-image width=100%}<!-- inline illustration -->

An `iostream` must alternate strictly: one output, one input, one output. Many
transformations do not fit that rhythm:

- one that consumes several inputs before producing an output (computing an
  average),
- one that produces several outputs from a single input (splitting a string),
- one that produces output without any input (a constant source).

Following the Haskell tradition, we call the more flexible structure a `pipe`:

```ocaml env=ch8
type ('a, 'b) pipe =
  EOP                             (* Done processing. *)
| Yield of 'b * ('a, 'b) pipe     (* Output b, then continue. *)
| Await of ('a -> ('a, 'b) pipe)  (* Wait for input a, continue. *)
```

A pipe is in one of three states: finished (`EOP`), ready with an output
(`Yield`), or waiting for an input (`Await`). `Yield` contains the rest of the
pipe directly, so several outputs can follow one another without any input in
between, and `Await` can be followed by another `Await`.

```ocaml env=ch8
let rec sum_pairs =                  (* Two inputs, one output. *)
  Await (fun x -> Await (fun y -> Yield (x + y, sum_pairs)))

let rec twice =                      (* One input, two outputs. *)
  Await (fun x -> Yield (x, Yield (x, twice)))
```

Again we can specialize to pipes that only produce and pipes that only consume:

```ocaml env=ch8
type 'a ipipe = (unit, 'a) pipe
type void = |
type 'a opipe = ('a, void) pipe
```

Why `void` for the output pipe, where the output stream had `unit`? With `unit`
as its output type, a consuming pipe could still yield `()` values. The type
`void` has no constructors (Chapter 1's empty type), so an `opipe` has nothing
it could yield: its type guarantees that it only consumes.

#### Pipe Composition

Composition connects pipes "in space", like boxes on a wire: the output of `pf`
becomes the input of `pg`. The definition is driven by the *downstream* pipe
`pg`, and looks at `pf` only when `pg` is waiting:

```ocaml env=ch8
let rec compose pf pg =
  match pg with
  | EOP -> EOP             (* pg is done: so is the composition. *)
  | Yield (z, pg') ->      (* pg has output: pass it on. *)
    Yield (z, compose pf pg')
  | Await g ->             (* pg needs input: look at pf. *)
    match pf with
    | EOP -> EOP           (* pf is done: no more input for pg. *)
    | Yield (y, pf') ->    (* pf has output: feed it to pg. *)
      compose pf' (g y)
    | Await f ->           (* Both wait: wait for outside input. *)
      let update x = compose (f x) pg in
      Await update

let (>->) pf pg = compose pf pg
```

The operator `>->` chains pipes like a Unix pipeline: `source >-> transform >->
sink`.

Appending connects pipes "in time": when the first pipe is finished, the second
takes over.

```ocaml env=ch8
let rec append pf pg =
  match pf with
  | EOP -> pg              (* pf is exhausted: continue with pg. *)
  | Yield (z, pf') -> Yield (z, append pf' pg)
  | Await f ->
    let update x = append (f x) pg in
    Await update
```

A list of ready results can be put in front of a pipe, and the outputs that a
pipe has ready can be read off into a list:

```ocaml env=ch8
let rec yield_all l tail =
  match l with
  | [] -> tail
  | x :: xs -> Yield (x, yield_all xs tail)

let rec to_list = function
  | Yield (x, p) -> x :: to_list p
  | EOP | Await _ -> []

let () =
  let source = yield_all [1; 2; 3; 4; 5] EOP in
  assert (to_list (source >-> sum_pairs) = [3; 7]);
  let doubled = source >-> twice >-> sum_pairs in
  assert (to_list doubled = [2; 4; 6; 8; 10]);
  assert (to_list (source >-> sum_pairs >-> twice) = [3; 3; 7; 7])
```

Finally, `iterate` makes a consuming pipe out of a side-effecting function. It
is not functional, and it is what we need at the end of a pipeline that prints:

```ocaml env=ch8
let rec iterate f : 'a opipe =
  Await (fun x -> let () = f x in iterate f)
```

What does demand look like here? The tail of a `Yield` is an ordinary value, not
a suspension, so a pipe built from `Yield`s has already computed all the outputs
it can produce without input. Composition is equally eager: `compose` keeps
feeding `pg` for as long as `pf` has outputs ready. Composing a finite source
with a sink therefore *runs* the pipeline, and what is left over is the value
`EOP`. Our pipes organize a computation into stages; they do not by themselves
bound how much is buffered between the stages. A variant with `Yield of 'b *
('a, 'b) pipe Lazy.t` would let a source produce its outputs on demand.

### 8.11 Example: Pretty-Printing

We now apply pipes to a larger example: printing a hierarchically organized
document within a limited line width. When a group of text fits on the rest of
the line, we keep it together; when it does not, we break it over several lines.

```ocaml env=ch8
type doc =
  Text of string | Line | Cat of doc * doc | Group of doc
```

The document type has four constructors:

- `Text s`: literal text,
- `Line`: a potential line break, printed as a space if the enclosing group fits
  on the line and as a newline if it does not,
- `Cat (d1, d2)`: concatenation,
- `Group d`: a part that should be kept on one line if possible.

Two helpers for building documents:

```ocaml env=ch8
let (++) d1 d2 = Cat (d1, Cat (Line, d2))
let text s = Text s

let test_doc =
  Group (text "Document" ++
           Group (text "First part" ++ text "Second part"))
```

The whole document is 31 characters wide and the inner group is 22. With 60
columns everything should fit on one line; with 30, only the inner group; with
20, nothing.

#### Straightforward Solution

Before any pipes, a direct recursive solution:

```ocaml env=ch8
let pretty w d =                 (* Allowed width of line w. *)
  let rec width = function       (* Total length of subdocument. *)
    | Text z -> String.length z
    | Line -> 1                  (* Space or newline: 1 char. *)
    | Cat (d1, d2) -> width d1 + width d2
    | Group d -> width d in
  let rec format f r = function  (* f: flatten? r: space left. *)
    | Text z -> z, r - String.length z
    | Line when f -> " ", r - 1  (* Flatten mode: a space. *)
    | Line -> "\n", w            (* Break mode: full width. *)
    | Cat (d1, d2) ->
      let s1, r = format f r d1 in
      let s2, r = format f r d2 in
      s1 ^ s2, r
    | Group d ->                 (* Flatten if the group fits. *)
      format (f || width d <= r) r d
  in
  fst (format false w d)         (* Start outside any group. *)
```

`format` takes a flag `f` (are we flattening?) and the remaining space `r` on
the current line, and returns the text together with the space that remains
after it. On entering a `Group` it checks whether the whole group fits into the
remaining space. If so, the group is formatted in flatten mode, where every
`Line` becomes a space.

```ocaml env=ch8
# print_endline (pretty 30 test_doc);;
Document
First part Second part
- : unit = ()
# print_endline (pretty 20 test_doc);;
Document
First part
Second part
- : unit = ()
# print_endline (pretty 60 test_doc);;
Document First part Second part
- : unit = ()
```

#### Stream-Based Solution

The direct solution computes `width` by traversing the whole subtree of a group,
so a text nested in $k$ groups can be measured $k$ times. The stream-based
solution makes one pass over a flat sequence of document elements and computes
positions as it goes.

Elements carry annotations. The beginning of a group gets a type parameter of
its own, because it will end up carrying different information from the other
elements:

```ocaml env=ch8
(* Annotated nodes; a group start has its own annotation type. *)
type ('a, 'b) doc_e =
  TE of 'a * string | LE of 'a | GBeg of 'b | GEnd of 'a
```

We normalize a subdocument to remove empty groups:

```ocaml env=ch8
let rec norm = function
  | Group d -> norm d
  | Text "" -> None
  | Cat (Text "", d) -> norm d
  | d -> Some d
```

and generate the elements by an in-order traversal:

```ocaml env=ch8
let rec gen = function
  | Text z -> Yield (TE ((), z), EOP)
  | Line -> Yield (LE (), EOP)
  | Cat (d1, d2) -> append (gen d1) (gen d2)
  | Group d ->
    match norm d with
    | None -> EOP
    | Some d ->
      Yield (GBeg (),
             append (gen d) (Yield (GEnd (), EOP)))
```

The next pipe annotates each element with its position, counted in characters
from the beginning of the document as if it were printed on one line:

```ocaml env=ch8
let rec docpos curpos =
  Await (function          (* Input from a doc_e pipe, *)
  | TE (_, z) ->           (* output annotated with position. *)
    Yield (TE (curpos, z),
           docpos (curpos + String.length z))
  | LE _ ->                (* Space or line break: 1 character. *)
    Yield (LE curpos, docpos (curpos + 1))
  | GBeg _ ->              (* Groups themselves have no width. *)
    Yield (GBeg curpos, docpos curpos)
  | GEnd _ ->
    Yield (GEnd curpos, docpos curpos))

let docpos = docpos 0      (* The document starts at position 0. *)
```

```ocaml env=ch8
let () =
  assert (to_list (gen test_doc >-> docpos) =
    [GBeg 0; TE (0, "Document"); LE 8; GBeg 9;
     TE (9, "First part"); LE 19; TE (20, "Second part");
     GEnd 31; GEnd 31])
```

To decide whether a group fits, we must know where it *ends* at the moment it
begins. But `GBeg` arrives before `GEnd`. So the next pipe buffers the elements
of a group until its end shows up, and then releases them with the `GBeg`
annotated by the end position. The buffers of nested groups form a stack:

```ocaml env=ch8
let rec grends_simple grstack =
  Await (function
  | TE _ | LE _ as e ->
    (match grstack with
    | [] ->                  (* No group open: pass it on. *)
      Yield (e, grends_simple [])
    | gr :: grs ->           (* Inside a group: buffer it. *)
      grends_simple ((e :: gr) :: grs))
  | GBeg _ ->                (* New group: new buffer. *)
    grends_simple ([] :: grstack)
  | GEnd endp ->
    match grstack with       (* End the group on top of stack. *)
    | [] -> failwith "grends: unmatched group end marker"
    | [gr] ->                (* Outermost group: release it. *)
      yield_all
        (GBeg endp :: List.rev (GEnd endp :: gr))
        (grends_simple [])
    | gr :: par :: grs ->    (* Nested: move to parent's buffer. *)
      let par = GEnd endp :: gr @ [GBeg endp] @ par in
      grends_simple (par :: grs))
```

```ocaml env=ch8
let () =
  let ends = gen test_doc >-> docpos >-> grends_simple [] in
  assert (to_list ends =
    [GBeg 31; TE (0, "Document"); LE 8; GBeg 31;
     TE (9, "First part"); LE 19; TE (20, "Second part");
     GEnd 31; GEnd 31])
```

This pipe holds back a whole outermost group before it yields anything, which
for a document that is one big group means the whole document. We can do
better. A group that is already wider than the line will not fit, wherever it
ends, so there is no need to wait for its end. When the innermost open group
grows wider than `w`, so have all the groups around it, and we flush the entire
stack, marking those groups as `Too_far`:

```ocaml env=ch8
type grp_pos = Pos of int | Too_far

let rev_concat_map ~prep f l =
  let rec cmap_f accu = function
    | [] -> accu
    | a :: l -> cmap_f (prep :: List.rev_append (f a) accu) l in
  cmap_f [] l

let rec grends w grstack =
  let flush tail =         (* When a group exceeds width w, *)
    yield_all              (* yield everything buffered, *)
      (rev_concat_map ~prep:(GBeg Too_far) snd grstack)
      tail in              (* marking the groups as Too_far. *)
  Await (function
  | TE (curp, _) | LE curp as e ->
    (match grstack with    (* A buffer knows its group's start. *)
    | [] ->                (* No group open: pass it on. *)
      Yield (e, grends w [])
    | (begp, _) :: _ when curp - begp > w ->
      flush (Yield (e, grends w []))  (* Group too wide. *)
    | (begp, gr) :: grs -> grends w ((begp, e :: gr) :: grs))
  | GBeg begp -> grends w ((begp, []) :: grstack)
  | GEnd endp as e ->
    match grstack with     (* An empty stack is no error now: *)
    | [] ->                (* the group was flushed earlier. *)
      Yield (e, grends w [])
    | (begp, _) :: _ when endp - begp > w ->
      flush (Yield (e, grends w []))  (* Too wide after all. *)
    | [_, gr] ->           (* Group fits: annotate with its end. *)
      yield_all
        (GBeg (Pos endp) :: List.rev (GEnd endp :: gr))
        (grends w [])
    | (_, gr) :: (par_begp, par) :: grs ->
      let par =
        GEnd endp :: gr @ [GBeg (Pos endp)] @ par in
      grends w ((par_begp, par) :: grs))

let grends w = grends w []   (* Initial stack is empty. *)
```

With a width of 30, the outer group of the test document is too wide and the
inner group is not:

```ocaml env=ch8
let () =
  assert (to_list (gen test_doc >-> docpos >-> grends 30) =
    [GBeg Too_far; TE (0, "Document"); LE 8; GBeg (Pos 31);
     TE (9, "First part"); LE 19; TE (20, "Second part");
     GEnd 31; GEnd 31])
```

The last pipe produces the strings. Its state is a stack of booleans, one for
each open group, saying whether the group is printed flat, and the position at
which the current line ends:

```ocaml env=ch8
(* inline: flatten the group? endlpos: where the line ends. *)
let rec format w (inline, endlpos as st) =
  Await (function
  | TE (_, z) ->                 (* Text: output directly. *)
    Yield (z, format w st)
  | LE _ when List.hd inline ->  (* Flatten mode: a space. *)
    Yield (" ", format w st)
  | LE p ->                      (* Break: line starts at p + 1. *)
    Yield ("\n", format w (inline, p + 1 + w))
  | GBeg Too_far ->              (* Too wide: do not flatten. *)
    format w (false :: inline, endlpos)
  | GBeg (Pos p) ->              (* Fits if it ends on the line. *)
    format w ((p <= endlpos) :: inline, endlpos)
  | GEnd _ ->                    (* Pop the stack. *)
    format w (List.tl inline, endlpos))

(* Start with no flattening and a full first line. *)
let format w = format w ([false], w)
```

A line break at position `p` occupies that position, so the next line holds the
positions `p + 1` to `p + w`. The end position of a group is the position just
after its last character, so the group fits on that line when its end is at most
`p + 1 + w`. This is the test `width d <= r` of the direct solution, expressed
in absolute positions.

The complete pipeline:

```text
+---------+  +--------+  +----------+  +----------+  +---------+
| gen doc |->| docpos |->| grends w |->| format w |->| iterate |
+---------+  +--------+  +----------+  +----------+  +---------+
```

`gen` produces the document elements, `docpos` annotates them with positions,
`grends` annotates the beginnings of groups with their ends, `format` decides
where to break and produces strings, and `iterate print_string` prints them. The
function below takes the final consumer of strings as a parameter. Composing
with `iterate` runs the pipeline, as explained at the end of Section 8.10; the
leftover pipe is discarded.

For the test document at width 30, the stages produce the following. The outer
group is `Too_far`, so its `Line` becomes a newline. The inner group ends at
position 31, and the line that starts after the break at position 8 extends to
position 39, so the inner `Line` becomes a space.

![The test document as nested groups, and below it, column by column, what each pipe contributes at width 30: the elements, their positions, the group ends, and the printed strings.](ch8-doc-elements.svg){.technical-figure}

```ocaml env=ch8
let run_format w doc consume =
  ignore (gen doc >-> docpos >-> grends w >-> format w
          >-> iterate consume)
```

```ocaml env=ch8
# run_format 20 test_doc print_string; print_newline ();;
Document
First part
Second part
- : unit = ()
```

#### Factored Solution

`format` does two jobs: it decides where the lines break, and it converts
elements to strings. Splitting it into two pipes lets us replace the breaking
strategy and keep the rest:

```ocaml env=ch8
(* breaks: decides where to break, outputs annotated elements. *)
let rec breaks w (inline, endlpos as st) =
  Await (function
  | TE _ as e -> Yield (e, breaks w st)  (* Pass text through. *)
  | LE p when List.hd inline ->          (* Flatten: a space. *)
    Yield (TE (p, " "), breaks w st)
  | LE p as e ->                         (* Break: keep as LE. *)
    Yield (e, breaks w (inline, p + 1 + w))
  | GBeg Too_far as e ->
    Yield (e, breaks w (false :: inline, endlpos))
  | GBeg (Pos p) as e ->
    Yield (e, breaks w ((p <= endlpos) :: inline, endlpos))
  | GEnd _ as e ->
    Yield (e, breaks w (List.tl inline, endlpos)))

let breaks w = breaks w ([false], w)

(* emit: converts doc_e elements to strings. *)
let rec emit =
  Await (function
  | TE (_, z) -> Yield (z, emit)    (* Text: output directly. *)
  | LE _ -> Yield ("\n", emit)      (* A surviving line break. *)
  | GBeg _ | GEnd _ -> emit)        (* Group markers: skip. *)

let run_breaks w doc consume =
  ignore (gen doc >-> docpos >-> grends w >-> breaks w >->
          emit >-> iterate consume)

let pretty_print w doc = run_breaks w doc print_string
```

After `breaks`, the only `LE` elements left are real line breaks; the others
have become text. A different strategy, for example one that indents, replaces
`breaks` and leaves `emit` alone. The pipeline reads like a description of the
algorithm: generate elements, compute positions, annotate groups with their
ends, decide where to break, convert to strings, print.

#### Three Solutions, One Behaviour

Three implementations of one specification should agree, and it is cheap to
check. We collect the output of the pipelines in a buffer and compare with
`pretty` at every width from 0 to 40, on documents chosen to hit the edges: a
group that fits exactly on the line after a break, an empty group, a single word
wider than the line, and a `Line` outside any group.

```ocaml env=ch8
let to_string run =
  let b = Buffer.create 80 in
  run (Buffer.add_string b);
  Buffer.contents b

let () =
  let docs = [
    test_doc;
    Group (text "aaaa" ++ Group (text "bb" ++ text "cc"));
    Group (Group (text "") ++ text "a"
           ++ Group (text "bb" ++ text "c"));
    text "unbreakable" ++ Group (text "x" ++ text "y");
    Cat (Line, Group Line);
  ] in
  List.iter (fun d ->
    for w = 0 to 40 do
      let expected = pretty w d in
      assert (to_string (run_format w d) = expected);
      assert (to_string (run_breaks w d) = expected)
    done) docs
```

The second document separates a correct `format` from one that is off by one in
its bookkeeping of line ends. At width 5 the outer group must break, and the
inner group, `bb cc`, is exactly five characters wide:

```ocaml env=ch8
# pretty_print 5
    (Group (text "aaaa" ++ Group (text "bb" ++ text "cc")));
  print_newline ();;
aaaa
bb cc
- : unit = ()
```

A word that is wider than the line is printed as it is: none of the three
solutions breaks inside a `Text`.

### 8.12 Exercises

#### Exercise 1: Counting Demand

**Practice.** Instrument `smap` and `stake` with counters for the calls of the
mapped function and for the calls of tail thunks. Record both counts when
requesting zero, one and three elements of `smap f (s_from 0)`, including the
work done while the mapped stream is constructed. Repeat with `lmap` and
`ltake`.

#### Exercise 2: The Demand Contract of `stake`

**Proof.** State the demand contract of `stake` precisely and prove it by
induction on `n`: a request for `n > 0` elements calls at most `n - 1` tails,
and fewer if the stream ends earlier.

#### Exercise 3: Lazy List Combinators

**Experiment.** My first impulse was to define the lazy list functions as
follows:

```ocaml env=ch8
let rec wrong_lzip = function
  | LNil, LNil -> LNil
  | LCons (a1, lazy l1), LCons (a2, lazy l2) ->
      LCons ((a1, a2), lazy (wrong_lzip (l1, l2)))
  | _ -> raise (Invalid_argument "lzip")

let rec wrong_lmap f = function
  | LNil -> LNil
  | LCons (a, lazy l) -> LCons (f a, lazy (wrong_lmap f l))
```

What is wrong with these definitions: for which arguments do they not work as
intended? Find out by experiment: apply them to a list whose second tail fails
when forced, and substitute them in the definition of `lfact`.

#### Exercise 4: Cyclic Lazy Lists

**Practice.**

1. Implement a function `cycle : 'a list -> 'a llist` that creates a lazy list
   with the elements of a standard list, and with the whole lazy list as the
   tail after the last element: `[a1; a2; ...; aN]` becomes a cyclic structure
   in which the cell of `aN` points back to the cell of `a1`. Your function may
   return `LNil` or fail for an empty argument.

2. `inv_fact` holds the power series of $e^x$. Using `cycle` and `inv_fact`,
   define the power series of the sine and the cosine without solving a
   differential equation. Compare their coefficients with `sin_series` and
   `cos_series`, and plot them with `plot_1D_stabilized`.

#### Exercise 5: Retention

**Experiment.** Build a long lazy list and traverse a prefix of it twice. Then
arrange for only an advanced tail to stay reachable. Explain which cells have
become unreachable. Reason about reachability from the roots of your program;
do not infer garbage collection from a comparison of running times.

#### Exercise 6: A Consumer That Fails

**Practice.** Change the consumer in the `with_numbers` test of Section 8.5 so
that it raises after its first read, and verify one acquisition, one read and
one close. A selected solution is the exception-path check in
`projects/streams/laws.ml`.

#### Exercise 7: Lazy Puzzle Search

**Experiment.** Modify one of the puzzle-solving programs of Chapter 6 to
produce a lazy list of solutions, implementing the higher-order lazy list
functions it needs. Add a counter for the candidates examined, and check that
asking for the first of several solutions examines fewer candidates than the
original program does.

#### Exercise 8: Hamming Numbers

**Practice.** *Hamming's problem*: generate in increasing order the numbers of
the form $2^{a_1} 3^{a_2} 5^{a_3} \cdots p_k^{a_k}$, that is, the numbers not
divisible by any prime greater than the $k$-th prime.

In the original problem, posed by Dijkstra, $k = 3$; those numbers are the
[regular numbers](http://en.wikipedia.org/wiki/Regular_number).

Starter code:

```ocaml env=ch8
let rec lfilter f = function
  | LNil -> LNil
  | LCons (n, ll) ->
      if f n then LCons (n, lazy (lfilter f (Lazy.force ll)))
      else lfilter f (Lazy.force ll)

let primes =
  let rec sieve = function
    | LCons (p, nf) ->
        LCons (p, lazy (sieve (sift p (Lazy.force nf))))
    | LNil -> failwith "Impossible! Internal error."
  and sift p = lfilter (fun n -> n mod p <> 0)
  in sieve (l_from 2)

let times ll n = lmap (fun i -> i * n) ll

(* Merge two increasing lists, without repeats. *)
let rec merge xs ys =
  match xs, ys with
  | LCons (x, xr), LCons (y, yr) ->
      if x < y then LCons (x, lazy (merge (Lazy.force xr) ys))
      else if x > y then LCons (y, lazy (merge xs (Lazy.force yr)))
      else LCons (x, lazy (merge (Lazy.force xr) (Lazy.force yr)))
  | r, LNil | LNil, r -> r

let hamming k =
  let _pr = ltake k primes in         (* The first k primes. *)
  let rec h = LCons (1, lazy (
    ignore h;                 (* TODO: the rest, from h and _pr. *)
    failwith "hamming: not implemented")) in
  h
```

#### Exercise 9: Division with a Common Factor

**Practice.** `div` rejects a denominator whose constant coefficient is zero.
When the numerator starts with at least as many zero coefficients as the
denominator, the quotient is still a power series: the common factor $x^k$
cancels. Write `div_cancel` that handles this case with `shift` and delegates
to `div`. Decide, and document, what it does for a zero denominator given as
`LNil`, as a finite list of zeros, and as an infinite list of zeros.

#### Exercise 10: An Approximation with a Stated Error

**Project.** Implement a numerical approximation of a function other than
$e^x$ on $[0, 1]$, with a stated domain and a remainder estimate, following the
acceptance criteria in `projects/numerical/README.md`. Either account for
rounding explicitly, or state that your bound is a truncation bound in real
arithmetic.

#### Exercise 11: Flattening State as a Number

**Practice.** Modify `format` and/or `breaks` to use a single number instead of
a stack of booleans to keep track of which groups are printed flat.

#### Exercise 12: Indentation

**Project.** Add *indentation* to the pretty-printer: if a group does not fit on
a single line, its consecutive lines are indented by a given amount `tab` of
spaces deeper than the lines of its parent group would be. For comparison, do
several implementations.

1. Modify the straightforward implementation of `pretty`.
2. Modify the first pipe-based implementation by changing `format`.
3. Modify the second pipe-based implementation by changing `breaks`. Recover
   the positions of elements, the number of characters from the beginning of
   the document, by keeping track of the growing offset.
4. (Harder) Modify a pipe-based implementation to provide a different style of
   indentation: when a group starts on a new line, indent its first line at the
   same level as its consecutive lines, rather than at the parent's level.

Extend the agreement test at the end of Section 8.11 to your implementations.

#### Exercise 13: Line and Column Annotations

**Practice.** Write a pipe that takes document elements annotated with a linear
position and produces document elements annotated with (line, column)
coordinates.

Write another pipe that takes elements annotated in this way and adds a line
number indicator in front of each line. Do not update the column coordinate.
Test the pipes by plugging them in before `emit`.

```text
1: first line
2: second line, etc.
```

#### Exercise 14: Reconstructing Subdocuments

**Practice.** Write a pipe that consumes document elements `doc_e` and yields
the top-level subdocuments `doc` that would generate those elements.

You may change the definition of documents to allow annotations, so that the
annotations of the elements are preserved (`gen` should ignore annotations, to
keep things simple):

```ocaml env=ex14
type 'a doc =
  Text of 'a * string | Line of 'a | Cat of 'a doc * 'a doc
| Group of 'a * 'a doc
```

#### Exercise 15: How Much Is Buffered?

**Experiment.** Instrument `grends` to record the largest total number of
elements held in its stack. Measure it for deeply nested groups that fit on the
line and for groups that do not, at several widths, and relate what you see to
the width `w`. Then count how many elements exist between `gen` and `docpos`
when the composition `gen doc >-> docpos` has been evaluated, and explain the
number from the definitions of `Yield` and `compose`.

#### Exercise 16: Memoizing Pipe Fan-Out

**Project.** (Harder) Design and implement a way to duplicate the arrow going
out of a pipe box, memoizing the stream so that the pipes "upstream" are not
run again for each consumer. Such duplicated arrows should behave well with
pipes that read from files; say who closes the file.
