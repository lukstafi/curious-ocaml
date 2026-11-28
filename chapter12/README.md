## Chapter 12: Functional Reactive Programming

![A camel studies three views of a tabletop paddle game](Curious_OCaml-chapter_12-third-edition.png){.chapter-image}

**Prerequisites:** Chapter 11's incremental engine `Signal`,
Chapter 8's lazy lists and sharing, and Chapter 10's effect handlers and owned
continuations. **Route:** the final chapter of Part III. Chapter 13 returns to
the laws that connect different representations of one program.

Chapter 11 kept change local in space: a zipper edits one place in a structure,
and an incremental engine recomputes only what an edit reaches. This chapter is
about change in time. Inputs keep arriving, and a ball moves across a screen.

- **Functional reactive programming** (FRP) describes values that vary over time
  and events that occur at instants, and composes them like ordinary values.
- **Direct-style scripts with effects**, built with the handlers of Chapter 10,
  suit interactions that proceed in stages.

The chapter carries one program through all of these: a small paddle game with
a single transition function and a recorded input trace. We fix the expected
trace first, interpret the game through streams, through incremental signals
and through effects, check that the three agree, and only then connect a
display.

**What we use from Chapter 11.** Chapter 11 built `Signal`, a pull-based
incremental engine, and it is the compiled module `Signal` of
`projects/reactive`. A value of type `'a Signal.t` is a node of a dependency
graph. `Signal.var v` makes an input and returns a pair of a setter and the
node. `Signal.map` and `Signal.map2` make nodes that apply a function to other
nodes and cache the result, and `Signal.sample` reads a node's current value,
first recomputing whatever is stale below it. Setting an input to the value it
already holds changes nothing. `Signal.cutoff` stops a change that leaves a
value equal to the previous one. The engine never shows a **glitch**, a result
computed from a mixture of old and new inputs, and it runs each node at most
once per sample:

```ocaml env=ch12
let () =
  let set_a, a = Signal.var 2 in
  let runs = ref 0 in
  let twice = Signal.map (fun a -> incr runs; 2 * a) a in
  assert (Signal.sample twice = 4 && !runs = 1);
  set_a 2; assert (Signal.sample twice = 4 && !runs = 1);
  set_a 5; set_a 3;
  assert (Signal.sample twice = 6 && !runs = 2)
```

The libraries `Lwd` and `Incremental`, compared in Chapter 11, are two
production engines with the same shape. Their code in this chapter lives, as
there, in compiled modules under `projects/gui`.

**Recommended reading.**

- Paul Hudak, *The Haskell School of Expression*: a classic source for FRP.
- Ingo Maier and Martin Odersky, *Deprecating the Observer Pattern with
  `Scala.React`*.
- The [`lwd`](https://github.com/let-def/lwd) documentation: the engine of
  Sections 12.4 and 12.7.

### 12.1 Functional Reactive Programming

Incremental computing, as in Chapter 11, updates a *pure* computation when
some inputs change.
**Functional reactive programming** is about programs that live in a changing
world of key presses, network packets, sensor readings and animation frames,
and about structuring them *without giving up declarative composition*.

FRP has a small vocabulary.

- A **behavior** is a value that exists at every time: the mouse position, the
  window size, the current score.
- An **event** is a discrete occurrence: a key press, a click, a timer tick.
- A **signal** is a generic word for either. Usage varies between libraries.

Two constraints shape every FRP design.

1. **Causality.** A signal at time $t$ may depend on the past and the present,
   never on the future. A feedback loop must contain a delay: a "previous
   value", an integration, an explicit state step.
2. **Efficiency and consistency.** We must not replay the whole history of the
   world on every sample, and we must not observe glitches.

In practice an FRP system has a notion of an **update step**, also called a
tick, a frame or a stabilization. During one step it takes in all inputs that
"happened simultaneously" and then recomputes derived signals in an order that
respects dependencies.

#### Idealized Definitions

In the most mathematical presentation, a behavior is a function of time and an
event is a sequence of time-stamped occurrences:

```ocaml env=ideal
type time = float
type 'a behavior = time -> 'a
type 'a event = (time * 'a) list     (* increasing time stamps *)
```

An event may have infinitely many occurrences, so the idealized definition uses
a stream. A list is enough to experiment with. Here are a behavior, an event,
and the combinator `step` that turns an event into the behavior holding its
most recent value:

```ocaml env=ideal
let seconds : time behavior = fun t -> t
let clicks : string event =
  [1.0, "left"; 2.5, "right"; 4.0, "left"]

let step init (e : 'a event) : 'a behavior = fun t ->
  List.fold_left
    (fun last (t', v) -> if t' <= t then v else last) init e

let last_click = step "none" clicks
let () =
  assert (List.map last_click [0.5; 1.0; 3.0; 4.5]
          = ["none"; "left"; "right"; "left"])
```

These definitions are a good *specification*: they say what `last_click` means
at every time, with no mention of sampling. They are a poor *implementation*.
Each call of `last_click` scans the event history from the beginning, so a
sample costs more the longer the program has run. And the history of a live
input is not a list we hold: at time $t$ only the occurrences up to $t$ exist.

#### Behaviors as Applicative (Static Wiring)

Behaviors compose pointwise. We can make a constant behavior, apply a function
at every time, and apply a time-varying function to a time-varying argument:

```ocaml env=ideal
let pure a : 'a behavior = fun _t -> a
let map f (b : 'a behavior) : 'b behavior = fun t -> f (b t)
let ap (bf : ('a -> 'b) behavior) (ba : 'a behavior)
  : 'b behavior = fun t -> (bf t) (ba t)

let lift2 f a b = ap (map f a) b
let lift3 f a b c = ap (lift2 f a b) c

let () =
  let stamped =
    lift2 (fun t click -> (t, click)) seconds last_click in
  assert (stamped 3.0 = (3.0, "right"));
  assert (lift2 ( +. ) seconds (pure 1.0) 2.0 = 3.0)
```

`pure` and `ap` make behaviors an *applicative functor*: a way of applying
ordinary functions inside a context, here the context "at each time". They are
the same operations as `Signal.return` and `Signal.map2`, and Chapter 11's
lesson about static and dynamic dependencies carries over. Code written with
`map` and `lift2` is a fixed wiring diagram, known before any input arrives.
Idealized behaviors also admit a `bind`, `fun t -> f (b t) t`, which chooses
the behavior to follow from a value. That is a dynamic dependency, with the
costs Chapter 11 noted for `Signal.bind`. Most FRP code
stays in the applicative style.

#### Converting Between Events and Behaviors

Four combinators connect the two kinds of signal.

- `step : 'a -> 'a event -> 'a behavior` holds the value of the latest
  occurrence, starting from an initial value. We defined it above.
- `snapshot : 'a event -> 'b behavior -> ('a * 'b) event` samples a behavior
  whenever an event occurs.
- `switch : 'a behavior -> 'a behavior event -> 'a behavior` follows the
  behavior carried by the latest occurrence.
- `until : 'a behavior -> 'a behavior event -> 'a behavior` switches once, at
  the first occurrence.

In the idealized model `snapshot` is a single line:

```ocaml env=ideal
let snapshot (e : 'a event) (b : 'b behavior) : ('a * 'b) event =
  List.map (fun (t, v) -> t, (v, b t)) e

let () =
  assert (snapshot clicks seconds
          = [1.0, ("left", 1.0); 2.5, ("right", 2.5);
             4.0, ("left", 4.0)])
```

On a time axis, `clicks` is three dots. `last_click` is a staircase that takes
each click's value from the instant it occurs until the next one. And
`snapshot clicks seconds` has dots at the same instants as `clicks`, each
carrying the time as well.

![The event clicks, the behavior last_click and the event snapshot clicks seconds on one time axis. The behavior holds each click's value from its instant (filled dot) up to the next click (open dot); triangles mark the four sampled times of the assertion.](ch12-events-behaviors.svg){.technical-figure}

Section 12.3 implements `step` and `snapshot` on streams. `switch` and `until`
are Exercise 3.

#### A Concrete Input Model

A real program reacts to *external* events. We need a type for what the user
can do:

```ocaml env=ch12
type time = float

type user_action =
  | Key of char * bool                 (* which key, pressed? *)
  | Button of int * int * bool * bool  (* x, y, left, right down *)
  | MouseMove of int * int
  | Resize of int * int
```

How should a behavior receive these? We refine the idealized type in three
steps. Each definition below replaces the one before it.

The first step makes the dependence on input explicit: a behavior is a function
of the input events and the time.

For the sequences we take Chapter 8's lazy lists, with two changes. Input never
ends, so there is no empty case. And the suspension wraps the whole cell, head
included, not only the tail, because later the head of one sequence will depend
on other sequences that are still being defined. Following the FRP literature
we call these sequences *streams*. In Chapter 8's terms they are memoizing lazy
lists, not its call-by-name streams.

```ocaml env=ch12
type 'a stream = 'a stream_ Lazy.t
and 'a stream_ = Cons of 'a * 'a stream

type 'a event = (time * 'a) stream
type 'a behavior = user_action event -> time -> 'a
```

Such a behavior still rescans the input for every sample. But we never sample
at arbitrary times. We sample at an increasing sequence of times, so a behavior
can consume a stream of sampling times and produce a stream of values,
remembering between samples how far into the input it has read:

```ocaml env=ch12
type 'a behavior = user_action event -> time stream -> 'a stream
```

This is the improvement from intersecting two unsorted lists, which compares
every pair in $O(mn)$ steps, to intersecting two sorted lists by walking both
at once in $O(m + n)$.

The third step merges the two input streams into one. Each element is a
sampling time together with the user action, if any, that arrived at that time:

```ocaml env=ch12
type 'a behavior = (user_action option * time) stream -> 'a stream
```

A behavior has become a **stream transformer**: a function from one stream to
another, as `lmap f` is in Chapter 8.

With that representation an event needs no type of its own. It is a behavior
that is `None` at most samples and `Some v` at the samples where it occurs:

```ocaml env=ch12
type 'a event = 'a option behavior
```

The game of the next section advances by one tick per sample, so there the
time stamps simply count: 0, 1, 2, …

### 12.2 One Game, One Expected Trace

The rest of the chapter needs a running example with enough state, events and
interaction to be interesting: a paddle game. A ball bounces around a
rectangular field, and the player moves a paddle along the bottom edge to keep
it from falling out.

A moving ball on a screen is not a specification. Before comparing styles of
reactive programming, we define the game as one transition function on a
logical clock, record a list of inputs, and work out the expected output. Then
streams, signals and effects are three *interpreters* of that same program, and
a display is one more consumer of states we have already verified.

#### A Discrete World

The field is a grid with x-coordinates 0 to 10 and y-coordinates 0 to 6. Time
advances in ticks, and each tick carries one input: move the paddle left (−1),
right (+1) or not at all (0). One tick does the following, in this order.

1. The paddle moves. It is three cells wide, covering its center and one cell
   on either side, and its center is clamped to the range 1–9.
2. The ball moves one cell along each axis, according to its velocity.
3. Collisions are resolved at the ball's new position. At x = 0 or x = 10 the
   horizontal velocity reverses. At y = 6 the vertical velocity reverses. At
   y = 0 the ball bounces if it is within the paddle, and otherwise the game is
   lost.

When several collisions happen at once, their events are reported in the order
wall, ceiling, paddle or miss. After a loss the clock keeps running and the
paddle keeps responding, but the ball stays where it fell and no further events
occur.

<!-- $MDX file=../projects/reactive/game.ml,part=transition -->
```ocaml
type status = Playing | Lost
type state = { tick:int; x:int; y:int; vx:int; vy:int;
               paddle:int; status:status }
type input = { move:int }
type event = Paddle | Wall | Ceiling | Miss
let initial =
  {tick=0; x=5; y=2; vx=1; vy=(-1); paddle=5; status=Playing}
let clamp lo hi x = max lo (min hi x)
let step s input =
  if input.move < -1 || input.move > 1 then
    invalid_arg "move must be -1, 0 or 1";
  let paddle = clamp 1 9 (s.paddle + input.move) in
  let tick = s.tick + 1 in
  if s.status = Lost then {s with tick; paddle}, []
  else
    let x = s.x + s.vx and y = s.y + s.vy in
    let wall = x = 0 || x = 10 in
    let ceiling = y = 6 in
    let bottom = y = 0 in
    let hit = bottom && abs (x - paddle) <= 1 in
    let missed = bottom && not hit in
    let state = {tick; x; y; paddle;
      vx=(if wall then -s.vx else s.vx);
      vy=(if ceiling || hit then -s.vy else s.vy);
      status=(if missed then Lost else Playing)} in
    let events =
      (if wall then [Wall] else [])
      @ (if ceiling then [Ceiling] else [])
      @ (if hit then [Paddle] else [])
      @ (if missed then [Miss] else []) in
    state, events
```

This code is the module `Game` of `projects/reactive`. `step` takes a state and
an input and returns the next state together with the events of that tick. We
call such a pair a *snapshot*. It is a pure function, defined for the states
reachable from `initial` by valid inputs.

The world is discrete on purpose. Integer cells and one step per tick make every
trace exactly reproducible on every machine, which is what lets us state and
test that two implementations agree. A game with variable time steps and
fractional velocities is a different model with harder collision rules, and
Section 12.7 says where it would connect.

#### The Expected Trace

We record fourteen paddle moves:

```text
1, 1, 0, -1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
```

The ball starts at (5,2) moving right and down, and the paddle starts centered
at 5. Work out the first two ticks by hand. The first input moves the paddle to
6, and the ball moves to (6,1). The second moves the paddle to 7. The ball
arrives at (7,0), which is the paddle's center, so it bounces: the vertical
velocity becomes +1. Continuing in this way gives the whole trace.

| Tick | Ball position | Event |
|---|---|---|
| 1 | (6,1) | none |
| 2 | (7,0) | paddle |
| 3 | (8,1) | none |
| 4 | (9,2) | none |
| 5 | (10,3) | wall |
| 6 | (9,4) | none |
| 7 | (8,5) | none |
| 8 | (7,6) | ceiling |
| 9 | (6,5) | none |
| 10 | (5,4) | none |
| 11 | (4,3) | none |
| 12 | (3,2) | none |
| 13 | (2,1) | none |
| 14 | (1,0) | miss |

The fourth input moved the paddle back to 6, where it still is at tick 14. It
covers cells 5 to 7, the ball lands on cell 1, and the game is lost. The trace
therefore exercises every rule: a paddle bounce, a wall, the ceiling and a
miss.

The simplest interpreter of the game is a recursive function over the list of
inputs. It is our reference: every other interpretation must reproduce its
output.

```ocaml env=ch12
type snapshot = Game.state * Game.event list

let rec run state = function
  | [] -> []
  | input :: rest ->
    let (next, _) as snap = Game.step state input in
    snap :: run next rest

let trace : snapshot list = run Game.initial Game.recorded

let () =
  assert (List.map (fun (s, _) -> s.Game.x, s.Game.y) trace
          = Game.expected_positions);
  assert (List.filter_map (fun (s, events) ->
            if events = [] then None
            else Some (s.Game.tick, events)) trace
          = [2, [Game.Paddle]; 5, [Game.Wall];
             8, [Game.Ceiling]; 14, [Game.Miss]])
```

`Game.recorded` is the input list above and `Game.expected_positions` is the
middle column of the table. The assertions compare the code against the trace
we derived by hand, positions and events both.

A snapshot is plain data, so showing it is an ordinary function. This one draws
the field as text, with `o` for the ball, `x` for a lost ball and `=` for the
paddle:

```ocaml env=ch12
let picture (s : Game.state) =
  String.concat "\n" (List.init 7 (fun row ->
    let y = 6 - row in
    String.init 11 (fun x ->
      if x = s.x && y = s.y then
        (if s.status = Game.Lost then 'x' else 'o')
      else if y = 0 && abs (x - s.paddle) <= 1 then '='
      else '.')))
```

```ocaml env=ch12
# print_endline (picture (fst (List.nth trace 0)));;
...........
...........
...........
...........
...........
......o....
.....===...
- : unit = ()
# print_endline (picture (fst (List.nth trace 13)));;
...........
...........
...........
...........
...........
...........
.x...===...
- : unit = ()
```

![Four event ticks from the common game trace. Streams, signals, and effects produce the same positions and events.](shared-game-trace.svg){.technical-figure}

### 12.3 Reactivity by Stream Processing

We now implement the FRP vocabulary of Section 12.1 with behaviors as stream
transformers, and then build the game from behaviors and events.

We need to map over one, two or three streams in step, to fold with a running
result, and to look at a finite prefix. `lmap` and `ltake` are Chapter 8's
functions of the same names, adapted to our cells; `lmap2` and `lmap3` do the
work of its `lzip`:

```ocaml env=ch12
let rec lmap f l = lazy (
  let Cons (x, xs) = Lazy.force l in
  Cons (f x, lmap f xs))

let rec lmap2 f xs ys = lazy (
  let Cons (x, xs) = Lazy.force xs in
  let Cons (y, ys) = Lazy.force ys in
  Cons (f x y, lmap2 f xs ys))

let rec lmap3 f xs ys zs = lazy (
  let Cons (x, xs) = Lazy.force xs in
  let Cons (y, ys) = Lazy.force ys in
  let Cons (z, zs) = Lazy.force zs in
  Cons (f x y z, lmap3 f xs ys zs))

let rec lfold acc f (l : 'a stream) = lazy (
  let Cons (x, xs) = Lazy.force l in  (* fold f over the stream, *)
  let acc = f acc x in                (* giving partial results *)
  Cons (acc, lfold acc f xs))

let rec ltake n l =
  if n = 0 then []
  else let Cons (x, xs) = Lazy.force l in x :: ltake (n - 1) xs
```

All of these are *synchronous*: element $n$ of the output is computed from
elements up to $n$ of the inputs, and forcing it forces nothing later.

A behavior is a function from the input stream to an output stream. That raises
a sharing problem. If a behavior is used in two places and each use applies the
function to the input, we get two output streams and compute everything twice.
In a recursive definition the duplication compounds at every sample. For any
one input stream, each behavior must produce exactly one output stream, so a
behavior remembers its latest argument and result:

```ocaml env=ch12
type ('a, 'b) memo1 =
  {memo_f : 'a -> 'b; mutable memo_r : ('a * 'b) option}

let memo1 f = {memo_f = f; memo_r = None}

let memo1_app f x =
  match f.memo_r with
  | Some (y, res) when x == y -> res   (* physical equality *)
  | _ ->
    let res = f.memo_f x in
    f.memo_r <- Some (x, res);         (* cache for next time *)
    res

let ($) = memo1_app                    (* memoized application *)

type 'a behavior =
  ((user_action option * time) stream, 'a stream) memo1

type 'a event = 'a option behavior
```

The comparison is physical (`==`), not structural (`=`). The input stream is one
object in memory, and "the same stream" means the same pointer. Structural
comparison would force and traverse two infinite streams.

The memo keeps the first cell of the input and of the output reachable, and
with them every later cell that has been forced. For as long as a behavior
remembers an input stream, the whole history of that run stays in memory. This
is the sharing trade-off of Chapter 8, and for a long-running program it is a
reason to drive behaviors from a scope that ends (Exercise 13).

#### Building Complex Behaviors

The applicative operations of Section 12.1 become stream operations. A constant
behavior is a cyclic stream, and lifting a function maps it over the output
streams:

```ocaml env=ch12
(* a constant behavior: the same value at all times *)
let returnB x : 'a behavior =
  let rec xs = lazy (Cons (x, xs)) in  (* a cyclic stream of x *)
  memo1 (fun _ -> xs)

let ( !* ) = returnB                   (* prefix operator *)

(* lift a unary function to behaviors *)
let liftB f fb = memo1 (fun uts -> lmap f (fb $ uts))

(* lift binary and ternary functions *)
let liftB2 f fb1 fb2 = memo1
  (fun uts -> lmap2 f (fb1 $ uts) (fb2 $ uts))

let liftB3 f fb1 fb2 fb3 = memo1
  (fun uts -> lmap3 f (fb1 $ uts) (fb2 $ uts) (fb3 $ uts))

(* lift a function to events: None -> None, Some e -> Some (f e) *)
let liftE f (fe : 'a event) : 'b event = memo1
  (fun uts -> lmap
    (function Some e -> Some (f e) | None -> None)
    (fe $ uts))

let (=>>) fe f = liftE f fe            (* map over an event *)
let (->>) e v = e =>> fun _ -> v       (* replace the value *)

(* keep the occurrences that satisfy a predicate *)
let filterE p (fe : 'a event) : 'a event = memo1
  (fun uts -> lmap
    (function Some e when p e -> Some e | _ -> None)
    (fe $ uts))
```

The variable `uts` stands for the stream of user actions and times. With types
this deeply nested, annotations such as `: 'a behavior` are worth writing: they
turn a confusing error at a distant use into a clear one at the definition.

Events come out of behaviors when a condition holds or starts to hold:

```ocaml env=ch12
(* whileB: an occurrence at each sample where the behavior holds *)
let whileB (fb : bool behavior) : unit event =
  memo1 (fun uts ->
    lmap (function true -> Some () | false -> None)
      (fb $ uts))

(* unique: suppress an occurrence equal to the previous sample's *)
let unique fe : 'a event =
  memo1 (fun uts ->
    let xs = fe $ uts in
    lmap2 (fun x y -> if x = y then None else y)
      (lazy (Cons (None, xs))) xs)     (* pair with the previous *)

(* whenB: an occurrence when the behavior becomes true (an edge) *)
let whenB fb =
  memo1 (fun uts -> unique (whileB fb) $ uts)

(* snapshot: at each occurrence, capture the behavior's value *)
let snapshot fe fb : ('a * 'b) event =
  memo1 (fun uts -> lmap2
    (fun x -> function Some y -> Some (y, x) | None -> None)
      (fb $ uts) (fe $ uts))
```

`whileB` reports a *level* and `whenB` reports an *edge*. The difference decides
whether something happens once or at every sample, and we will need it in the
game.

Behaviors come out of events by remembering:

```ocaml env=ch12
(* step: hold the latest occurrence's value, starting with acc *)
let step acc fe =
  memo1 (fun uts -> lfold acc
    (fun acc -> function None -> acc | Some v -> v)
    (fe $ uts))

(* step_accum: each occurrence carries a function to apply *)
let step_accum acc ff =
  memo1 (fun uts ->
    lfold acc (fun acc -> function
      | None -> acc | Some f -> f acc)
      (ff $ uts))
```

For motion we integrate a behavior over time, which needs the time stamps of
the samples:

```ocaml env=ch12
let integral fb =
  let rec loop t0 acc uts bs =
    let Cons ((_, t1), uts) = Lazy.force uts in
    let Cons (b, bs) = Lazy.force bs in
    (* left rectangle rule: b is the value at t0, *)
    (* acc is the integral up to t0 *)
    let acc = acc +. (t1 -. t0) *. b in
    Cons (acc, lazy (loop t1 acc uts bs)) in
  memo1 (fun uts -> lazy (
    let Cons ((_, t), uts') = Lazy.force uts in
    Cons (0., lazy (loop t 0. uts' (fb $ uts)))))
```

Read the forcing order closely, because the game depends on it. The first
output is 0 and needs only the first time stamp. Output $n$ adds the area of
the rectangle between samples $n-1$ and $n$, whose height is the value of `fb`
at sample $n-1$. So output $n$ of the integral forces `fb` only up to sample
$n-1$: **integration delays its argument by one sample**. That delay will let
position depend on velocity while velocity depends on position.

Finally, the user's actions become events by filtering the input stream, and
`step` turns those events into behaviors:

```ocaml env=ch12
(* left button press *)
let lbp : unit event =
  memo1 (fun uts -> lmap
    (function
      | Some (Button (_, _, true, _)), _ -> Some ()
      | _ -> None)
    uts)

(* mouse movement, carrying the coordinates *)
let mm : (int * int) event =
  memo1 (fun uts -> lmap
    (function
      | Some (MouseMove (x, y)), _ -> Some (x, y)
      | _ -> None)
    uts)

(* window resize *)
let screen : (int * int) event =
  memo1 (fun uts -> lmap
    (function Some (Resize (x, y)), _ -> Some (x, y) | _ -> None)
    uts)

let mouse_x : int behavior = step 0 (liftE fst mm)
let mouse_y : int behavior = step 0 (liftE snd mm)
(* the window size *)
let width : int behavior = step 640 (liftE fst screen)
let height : int behavior = step 512 (liftE snd screen)
let time : time behavior = memo1 (fun uts -> lmap snd uts)
```

To try these out we script an input stream: a list of optional actions sampled
at times 0, 1, 2, …, followed by idle samples forever.

```ocaml env=ch12
let rec samples_from t = function
  | [] -> lazy (Cons ((None, t), samples_from (t +. 1.) []))
  | action :: rest ->
    lazy (Cons ((action, t), samples_from (t +. 1.) rest))

let script = samples_from 0.
  [None; Some (MouseMove (30, 40)); None;
   Some (Resize (800, 600)); Some (MouseMove (50, 40))]
```

Predict the three results before reading them. The third needs the one-sample
delay of `integral`.

```ocaml env=ch12
# ltake 6 (mouse_x $ script);;
- : int list = [0; 30; 30; 30; 50; 50]
# ltake 6 (whenB (liftB (fun x -> x > 20) mouse_x) $ script);;
- : unit option list = [None; Some (); None; None; None; None]
# ltake 6 (integral (liftB float_of_int mouse_x) $ script)
  = [0.; 0.; 30.; 60.; 90.; 140.];;
- : bool = true
```

The integral is the area under `mouse_x` so far, counted in whole rectangles.
The rectangle between two samples is as high as `mouse_x` was at the earlier
one, which is why the mouse move at time 1 first shows in the integral at
time 2.

![The scripted samples and three signals computed from them. mouse_x holds the last mouse position, the edge event occurs once, and the integral at each sample is the area of the rectangles ending there, each as high as mouse_x was one sample earlier.](ch12-sampled-streams.svg){.technical-figure}

#### The Paddle Game Example

We build the game of Section 12.2 out of behaviors and events: a velocity is a
behavior, a bounce is an event, a position is the integral of a velocity. The
result is a wiring diagram instead of a transition function, and we will check
it against the expected trace.

Lifted operators let us write behavior expressions that look like ordinary
arithmetic:

```ocaml env=ch12
let (+*) = liftB2 (+)
let (-*) = liftB2 (-)
let (&&*) = liftB2 (&&)
let (||*) = liftB2 (||)
let ( =* ) fb1 fb2 = liftB2 ( = ) fb1 fb2
```

Each sample is one tick of the game, and its user action decides the paddle
move. We use the keys `a` and `d` for left and right. The first sample, at time
0, carries no action. It stands for the moment the program starts, and the
behaviors' values there are the initial state.

```ocaml env=ch12
let action_of_move = function
  | -1 -> Some (Key ('a', true))
  | 1 -> Some (Key ('d', true))
  | _ -> None

let samples (inputs : Game.input list) =
  samples_from 0.
    (None :: List.map (fun i -> action_of_move i.Game.move) inputs)

let move : int event =
  memo1 (fun uts -> lmap
    (function
      | Some (Key ('a', true)), _ -> Some (-1)
      | Some (Key ('d', true)), _ -> Some 1
      | _ -> None)
    uts)

let paddle : int behavior =
  step_accum 5 (move =>> fun m p -> Game.clamp 1 9 (p + m))
```

The paddle is the easy part: start at 5, and at each `move` occurrence apply
"add `m` and clamp" to the current position.

The ball is harder, because its parts depend on each other in a circle. Take
the horizontal axis.

- The velocity `xvel` starts at 1 and changes sign at each `wall` event:
  `step_accum 1. (wall ->> (~-.))`. The event's value is replaced by the
  negation function, which `step_accum` applies.
- The position `xpos` is 5 plus the integral of the velocity.
- The `wall` event occurs when the position becomes 0 or 10:
  `whenB ((xpos =* !*0) ||* (xpos =* !*10))`.

Velocity depends on the wall event, the event on position, and position on
velocity. This is not a paradox, thanks to the delay in `integral`: the
position at tick $n$ needs velocities only up to tick $n-1$, while the wall
event and the new velocity at tick $n$ use the position at tick $n$. Each value
depends only on values that are already known. This is the causality constraint
of Section 12.1 in action.

The vertical axis has the same shape with two differences. A bounce comes from
the ceiling or from the paddle, and at the bottom row we must decide between a
hit and a miss. For that we use `snapshot`: when the ball *arrives* at y = 0,
we capture whether the paddle is under it. The arrival is an edge (`whenB`),
not a level, and that matters after a loss. The lost ball stays on the bottom
row, so a level would report a miss at every later tick, or a hit if the paddle
later slides under the ball. The edge occurs once.

After a loss the ball must also stop. The behavior `lost` becomes true at the
first `miss`, and `moving` replaces a velocity by 0 from then on, so the
integrals stop growing.

**Tying the knot with memo records.** Strict OCaml will not let us define
behaviors by `let rec xvel = step_accum 1. (wall ->> ...)`: the right-hand side
would be evaluated while `wall` is not yet defined. Instead, the recursion goes
through *functions*. Each behavior is a record whose `memo_f` field is a named
function, and that function mentions the other records only when it is applied
to an input stream. `let rec` accepts mutually recursive functions and records
built directly from them.

```ocaml env=ch12
let wired_game : snapshot behavior =
  (* horizontal motion; the recursion is between memo1 records *)
  let rec xvel_ uts = step_accum 1. (wall ->> (~-.)) $ uts
  and xvel = {memo_f = xvel_; memo_r = None}
  and xpos_ uts =
    (!*5 +* liftB int_of_float (integral (moving xvel))) $ uts
  and xpos = {memo_f = xpos_; memo_r = None}
  and wall_ uts = whenB ((xpos =* !*0) ||* (xpos =* !*10)) $ uts
  and wall = {memo_f = wall_; memo_r = None}
  (* vertical motion *)
  and yvel_ uts = step_accum (-1.) (ybounce ->> (~-.)) $ uts
  and yvel = {memo_f = yvel_; memo_r = None}
  and ypos_ uts =
    (!*2 +* liftB int_of_float (integral (moving yvel))) $ uts
  and ypos = {memo_f = ypos_; memo_r = None}
  and ceiling_ uts = whenB (ypos =* !*6) $ uts
  and ceiling = {memo_f = ceiling_; memo_r = None}
  (* arriving at the bottom row: is the paddle under the ball? *)
  and arrive_ uts =
    snapshot (whenB (ypos =* !*0))
      (liftB2 (fun x p -> abs (x - p) <= 1) xpos paddle) $ uts
  and arrive = {memo_f = arrive_; memo_r = None}
  and hit_ uts = filterE (fun ((), under) -> under) arrive $ uts
  and hit = {memo_f = hit_; memo_r = None}
  and miss_ uts =
    filterE (fun ((), under) -> not under) arrive $ uts
  and miss = {memo_f = miss_; memo_r = None}
  and ybounce_ uts =
    liftB2
      (fun c h -> if c = None && h = None then None else Some ())
      ceiling hit $ uts
  and ybounce = {memo_f = ybounce_; memo_r = None}
  (* losing stops the ball *)
  and lost_ uts = step false (miss ->> true) $ uts
  and lost = {memo_f = lost_; memo_r = None}
  and moving vel =
    liftB2 (fun lost v -> if lost then 0. else v) lost vel in
  (* assemble the snapshot: the state record and the events *)
  let tag ev fe =
    liftB (function Some _ -> [ev] | None -> []) fe in
  let events =
    liftB2 (@)
      (liftB2 (@) (tag Game.Wall wall) (tag Game.Ceiling ceiling))
      (liftB2 (@) (tag Game.Paddle hit) (tag Game.Miss miss)) in
  let pair a b = liftB2 (fun a b -> (a, b)) a b in
  let state =
    liftB3 (fun (t, paddle) ((x, vx), (y, vy)) lost ->
        {Game.tick = int_of_float t; x; y; paddle;
         vx = int_of_float vx; vy = int_of_float vy;
         status = if lost then Game.Lost else Game.Playing})
      (pair time paddle)
      (pair (pair xpos xvel) (pair ypos yvel)) lost in
  pair state events
```

Building these records computes nothing, and applying one to an input stream
only allocates suspended stream cells. The cycle from `xpos` back to itself
passes through `integral`, which returns a lazy cell before it looks at its
argument, so the construction terminates.

Drawn as a wiring diagram, the definitions form two loops, one per axis, each
running from a velocity through an integral to a position, on to a bounce
event, and back to the velocity.

![The signals of wired_game and what each one reads. Both feedback loops, from a velocity through a position and a bounce event back to the velocity, pass through an integral, which uses velocities only up to the previous sample.](ch12-wired-game.svg){.technical-figure}

Sample times are 0, 1, 2, … and velocities are ±1, so the floating-point
integrals are small whole numbers and exactly representable. Now the test.
Element 0 of the output is the initial state. The following fourteen must be
the expected trace, every field and every event:

```ocaml env=ch12
let through_wiring inputs =
  let n = List.length inputs + 1 in
  match ltake n (wired_game $ samples inputs) with
  | start :: rest -> assert (start = (Game.initial, [])); rest
  | [] -> assert false

let () = assert (through_wiring Game.recorded = trace)
```

One trace exercises each rule once. It does not reach the cases we argued about
above, such as a paddle sliding under a lost ball, or a wall and the bottom row
in the same tick. Section 12.6 compares all the interpretations on a hundred
random input sequences.

#### The Same Game as One Fold

The wiring style spreads the game over a dozen small signals. The opposite
extreme keeps the whole state in one accumulator and applies the transition at
every tick. On streams that is a single `step_accum`:

```ocaml env=ch12
let tick_input : Game.input event =
  memo1 (fun uts -> lmap
    (fun (action, t) ->
      if t = 0. then None            (* the start is not a tick *)
      else Some (match action with
        | Some (Key ('a', true)) -> {Game.move = -1}
        | Some (Key ('d', true)) -> {Game.move = 1}
        | _ -> {Game.move = 0}))
    uts)

let folded_game : snapshot behavior =
  step_accum (Game.initial, [])
    (tick_input =>> fun input (state, _) -> Game.step state input)

let () =
  assert (ltake 15 (folded_game $ samples Game.recorded)
          = (Game.initial, []) :: trace)
```

A fold that exposes every intermediate result is called a *scan*, and a scan of
the transition function is the most direct stream interpretation of the game.
The project module `Game` provides it on the standard `Seq.t`, without the FRP
vocabulary. Inside `Game` the names `step` and `initial` need no prefix:

<!-- $MDX file=../projects/reactive/game.ml,part=stream -->
```ocaml
let rec stream state inputs () =
  match inputs with
  | [] -> Seq.Nil
  | input :: rest ->
    let (next, _) as snap = step state input in
    Seq.Cons (snap, stream next rest)

let through_stream inputs = List.of_seq (stream initial inputs)
```

```ocaml env=ch12
let () =
  assert (List.of_seq (Game.stream Game.initial Game.recorded)
          = trace);
  assert (Game.through_stream Game.recorded = trace)
```

`Game.through_stream` collects the output of `Game.stream` into a list. A
`Seq.t` is not memoized: traversing it twice applies `step` twice per element. The inputs are an immutable list and `step` is pure, so both
traversals give the same trace. With a live input source that would no longer
hold: the sequence would be *ephemeral* in the sense of Chapter 8, to be read
once and inside the scope that owns the source.

Which style is better? The fold is short, plainly equal to the specification,
and easy to extend by editing `step`. The wiring makes each quantity a value we
can name, reuse and observe on its own (`paddle` is used twice above), at the
price of the knot-tying and of reasoning about which sample each signal has
reached. In a lazy language the recursive definitions read more directly, but
they need the same delay to be meaningful.

### 12.4 Reactivity by Incremental Computing

The stream implementation makes time explicit: a signal *is* its whole history,
produced one sample at a time. The alternative is to keep only the present.
Inputs live in mutable variables, derived signals are nodes of an incremental
graph as in Chapter 11, and the host program advances time by changing the
variables.

1. **Inputs** are variables (`Signal.var`, or `Lwd.var`).
2. **Derived signals** are computations over them (`map`, `map2`, `bind`).
3. The host program defines an **update step**: it sets the inputs that changed
   and then samples a root.

The discipline of *one sample per step* gives the update cycle its meaning.
Inputs set within one step are simultaneous, since the sample sees all of them.
Sampling between two sets of the same step would show a half-updated world, so
we set everything first and sample once.

#### Mapping FRP Concepts to an Incremental Engine

The correspondence is direct.

| FRP | `Signal` (Chapter 11) | `Lwd` |
|---|---|---|
| Behavior | `'a Signal.t` | `'a Lwd.t` |
| Event | `'a option Signal.t`, a pulse | `'a option Lwd.t`, or a queue held in a variable |
| Lifting | `Signal.map`, `Signal.map2` | `Lwd.map`, `Lwd.map2` |
| Observation | `Signal.sample` | `Lwd.observe`, then `Lwd.quick_sample` on the root |

In `Lwd` the FRP operations are thin wrappers:

<!-- $MDX file=../projects/gui/lwd_frp.ml,part=frp -->
```ocaml
module LwdFrp = struct
  type 'a behavior = 'a Lwd.t
  type 'a event = 'a option Lwd.t

  let returnB = Lwd.return
  let mapB = Lwd.map
  let mapB2 = Lwd.map2

  let mapE e ~f = Lwd.map e ~f:(Option.map f)
  let filterE e ~f =
    Lwd.map e ~f:(function None -> None | Some x -> f x)

  let mergeE a b =
    Lwd.map2 a b
      ~f:(fun a b -> match a with Some _ -> a | None -> b)
end
```

Neither engine has a built-in notion of time. We supply one as a variable that
the host updates at every step, next to the variables for user input:

<!-- $MDX file=../projects/gui/lwd_frp.ml,part=inputs -->
```ocaml
let time_v : float Lwd.var = Lwd.var 0.0
let time_b : float Lwd.t = Lwd.get time_v

let mouse_v : (int * int) Lwd.var = Lwd.var (0, 0)
let mouse_b : (int * int) Lwd.t = Lwd.get mouse_v
let mouse_x : int Lwd.t = Lwd.map mouse_b ~f:fst
let mouse_y : int Lwd.t = Lwd.map mouse_b ~f:snd
```

#### Events as Pulses

A behavior fits a cached graph well: its value persists until an input changes.
An event does not persist. It belongs to one update step. The simplest
representation is a *pulse*, a variable that the host sets to `Some v` for one
step and back to `None` for the next:

<!-- $MDX file=../projects/gui/lwd_frp.ml,part=pulse -->
```ocaml
let click_v : unit option Lwd.var = Lwd.var None
let click_e : unit option Lwd.t = Lwd.get click_v
```

Pulses have three limits, and each one shapes the rest of this section.

- If several occurrences can arrive between two samples, a single `option` cell
  loses all but one. Then the variable should hold a list or queue that the
  host fills and empties once per step.
- Mutation belongs to the host. A derived signal that wants something to happen
  should return a request as data (`Some msg`) and let the host act on it in
  the next step.
- A node caches its value until a dependency changes, so "this step" must be
  something the graph can see. The next subsection shows what goes wrong when
  it is not.

#### Stateful Combinators and the Logical Tick

Feedback needs delay: a "previous value". On streams the delay came from the
structure of the stream. In a graph we give a node a little private state.

Edge detection is the standard example. Here is a first attempt for our
`Signal` engine. It remembers the previous value of a Boolean signal and
reports `true` when the signal has just become true:

```ocaml env=ch12
let rising_edge_no_tick b =
  let was_true = ref false in
  Signal.map (fun now ->
    let fire = now && not !was_true in
    was_true := now; fire) b

let () =
  let set_b, b = Signal.var false in
  let edge = rising_edge_no_tick b in
  assert (not (Signal.sample edge));
  set_b true;
  assert (Signal.sample edge);       (* the edge: correct *)
  assert (Signal.sample edge);     (* later, b unchanged: wrong *)
  assert (Signal.sample edge)      (* ...and at every later step *)
```

The node's only dependency is `b`. While `b` stays true nothing invalidates the
node, so it keeps returning its cached `true`. The "occurrence" lasts until `b`
changes again. The node cannot tell a second sample within the same step from a
sample in a later step.

The repair is to give events a **logical tick**: an integer variable that the
host increments once per update step, and on which every stateful node depends
explicitly.

```ocaml env=ch12
let rising_edge ~tick b =
  let was_true = ref false in
  Signal.map2 (fun now _tick ->
    let fire = now && not !was_true in
    was_true := now; fire) b tick

let () =
  let set_b, b = Signal.var false in
  let set_tick, tick = Signal.var 0 in
  let edge = rising_edge ~tick b in
  let at t value = set_tick t; set_b value; Signal.sample edge in
  assert (at 1 true);                (* the edge *)
  assert (Signal.sample edge);       (* same tick: same answer *)
  assert (not (at 2 true));          (* new tick, b unchanged *)
  assert (not (at 3 false));
  assert (at 4 true)                 (* false -> true again *)
```

Now each tick invalidates the node. Repeated samples within one tick return the
same cached answer, which is what "the event occurs at this tick" should mean.
The project module has the same detector as a plain function of the tick,
`Game.rising_edge`. It caches its answer per tick itself, where the `Signal`
node relied on the engine's cache:

<!-- $MDX file=../projects/reactive/game.ml,part=rising_edge -->
```ocaml
let rising_edge () =
  let previous = ref false and last_tick = ref (-1) in
  let cached = ref false in
  fun ~tick value ->
    if tick < !last_tick then
      invalid_arg "ticks must be monotone";
    if tick <> !last_tick then begin
      cached := value && not !previous;
      previous := value; last_tick := tick
    end;
    !cached
```

It passes the same test:

```ocaml env=ch12
let () =
  let edge = Game.rising_edge () in
  assert (edge ~tick:1 true);
  assert (edge ~tick:1 true);
  assert (not (edge ~tick:2 true));
  assert (not (edge ~tick:3 false));
  assert (edge ~tick:4 true)
```

There is a second obligation. A stateful node updates its memory only when it is
computed, and in a pull-based engine that is when something samples it. A tick
that nobody samples is a tick the node never sees. So stateful nodes must be
sampled at every tick, and in `Lwd` they must stay reachable from a live root.

The `Lwd` versions of the standard stateful combinators follow the same
pattern. `step` holds the latest event value, `rising_edge` takes the tick, and
`integral` accumulates over a time signal:

<!-- $MDX file=../projects/gui/lwd_frp.ml,part=stateful -->
```ocaml
(* step: hold the last event value, starting from [init] *)
let step (init : 'a) (e : 'a option Lwd.t) : 'a Lwd.t =
  let last = ref init in
  Lwd.map e ~f:(function
    | None -> !last
    | Some v -> last := v; v)

(* rising_edge: Some () at the tick where b turns true *)
let rising_edge ~(tick : int Lwd.t) (b : bool Lwd.t)
  : unit option Lwd.t =
  let was_true = ref false in
  Lwd.map2 b tick ~f:(fun now _ ->
    let fire = now && not !was_true in
    was_true := now;
    if fire then Some () else None)

(* integral: add dt * v at every change of the time signal *)
let integral (v : float Lwd.t) (t : float Lwd.t) : float Lwd.t =
  let acc = ref 0.0 in
  let prev_t = ref 0.0 in
  Lwd.map2 v t ~f:(fun v t ->
    let dt = t -. !prev_t in
    prev_t := t;
    acc := !acc +. dt *. v;
    !acc)
```

These nodes are not pure functions of their inputs. They are small state
machines whose transitions are triggered by invalidation. That is exactly the
local memory causality asks for, and it is safe under the two rules above: an
explicit dependency on the clock, and one sample per tick.

#### The Game as a Signal Graph

The game has two inputs, the tick and the paddle move, and one stateful node,
which applies the transition. This is the function `incremental` of the module
`Game`, so `initial`, `step` and the field `move` need no prefix. It is built
on the same compiled `Signal` as the examples above:

<!-- $MDX file=../projects/reactive/game.ml,part=incremental -->
```ocaml
let incremental () =
  let state = ref initial in
  let set_tick, tick = Signal.var 0 in
  let set_input, input = Signal.var {move = 0} in
  let recomputations = ref 0 in
  let output =
    Signal.map2 (fun tick input ->
        if tick = 0 then initial, []
        else begin
          if tick <> (!state).tick + 1 then
            invalid_arg "skipped logical tick";
          let (next, _) as snap = step !state input in
          state := next; incr recomputations;
          snap
        end)
      tick input in
  let update next_input =            (* one update step *)
    let current = Signal.sample tick in
    if (!state).tick <> current then
      invalid_arg "previous tick not sampled";
    set_input next_input; set_tick (current + 1) in
  update, output, (fun () -> !recomputations)

let through_incremental inputs =
  let update, output, _ = incremental () in
  List.map (fun input -> update input; Signal.sample output)
    inputs
```

`incremental ()` returns three things: the function `update` that performs
one update step, the root node `output`, and a counter of the node's runs.
`through_incremental` feeds a list of inputs, one update and one sample per
input.

The node depends on **both** the tick and the input value. Suppose it depended
on the input alone, and the player held the paddle still for two ticks. The
second `set_input` would set the variable to the value it already has, nothing
would be invalidated, and the ball would not move. Time passing is a change
even when no input changes, and the tick is how the graph sees it.

The two `invalid_arg` checks enforce the sampling rule. `update` refuses to
start a tick while the previous one has not been sampled, and the node refuses
to compute a tick that does not follow the one it last saw.

```ocaml env=ch12
let () =
  let update, output, cost = Game.incremental () in
  update {Game.move = 1};
  let first = Signal.sample output in
  assert (Signal.sample output = first);          (* cached *)
  assert (cost () = 1);
  update {Game.move = 1};            (* same input, new tick *)
  let second = Signal.sample output in
  assert (snd second = [Game.Paddle] && cost () = 2);
  assert (try update {Game.move = 0}; update {Game.move = 0}; false
          with Invalid_argument _ -> true)

let () = assert (Game.through_incremental Game.recorded = trace)
```

![Two update steps with the same paddle move. The second update leaves the input variable unchanged, so the game node runs again only because the tick changed.](ch12-tick-update-cycle.svg){.technical-figure}

Sampling twice within a tick returns the cached snapshot and does not advance
the game: a redraw is not a tick.

The snapshot of a tick contains that tick's events, and it stays cached, events
included, for as long as the tick lasts. Caching an occurrence and *consuming*
it are different things. A consumer that polls twice in one tick, say a sound
effect triggered from two places, must not play the paddle bounce twice. Each
consumer therefore remembers the last tick it handled:

```ocaml env=ch12
let () =
  let update, output, _ = Game.incremental () in
  update {Game.move = 1}; ignore (Signal.sample output);
  update {Game.move = 1};
  let poll = Game.consumer () in
  assert (poll (Signal.sample output) = [Game.Paddle]);
  assert (poll (Signal.sample output) = [])  (* already consumed *)
```

`Game.consumer ()` creates a cursor that returns a snapshot's events the first
time it sees a tick and the empty list afterwards:

<!-- $MDX file=../projects/reactive/game.ml,part=consumer -->
```ocaml
(* Each consumer has its own cursor: the last tick it handled. *)
let consumer () =
  let seen = ref (-1) in
  fun (state, events) ->
    if state.tick = !seen then []
    else (seen := state.tick; events)
```
 Every consumer owns its own
cursor. The alternative, clearing the event in the graph once somebody has read
it, would let one observer take an occurrence away from the others.

With `Lwd` the game node is the same code against a different interface:

<!-- $MDX file=../projects/gui/lwd_game.ml,part=game -->
```ocaml
let tick_v : int Lwd.var = Lwd.var 0
let input_v : Game.input Lwd.var = Lwd.var {Game.move = 0}

let snapshot_b : snapshot Lwd.t =
  let state = ref Game.initial in
  Lwd.map2 (Lwd.get tick_v) (Lwd.get input_v) ~f:(fun tick input ->
    if tick = 0 then Game.initial, []
    else begin
      if tick <> (!state).Game.tick + 1 then
        invalid_arg "skipped logical tick";
      let (next, _) as snap = Game.step !state input in
      state := next;
      snap
    end)

let root = Lwd.observe snapshot_b

let advance input =                  (* one update step *)
  Lwd.set input_v input;
  Lwd.set tick_v (Lwd.peek tick_v + 1);
  Lwd.quick_sample root
```

Treat each step as a transaction: set the input cells, advance the tick, sample
the root. Keep the root alive for as long as the game runs, because `Lwd` may
release nodes that no root reaches.

`Lwd.set` invalidates the node even when it stores a value equal to the old
one, so in `Lwd` a repeated input would by itself cause a recomputation. The
tick is still what tells the node which step it is computing, and what lets it
detect a skipped one.

In the source file, `projects/gui/lwd_game.ml`, these definitions form the body
of a functor `Make`, so that a test can create as many independent games as it
needs. The test `lwd_laws` drives such games with the recorded inputs and with
the hundred random sequences of Section 12.6, and compares every snapshot with
the reference trace. It also puts the stateful combinators above through the
edge test that we wrote for `Signal`.

Compared with streams, the graph version keeps no history and needs no
knot-tying, and it fits an imperative main loop. In exchange its stateful nodes
are correct only under a discipline that the types do not express: depend on
the tick, be sampled once per tick, and never rely on the order in which
sibling nodes are computed.

### 12.5 Direct Control with Effects

![A camel puppeteer holds one marionette paused mid-step by a single string; scissors and a coiled string lie on the bench](Curious_OCaml-chapter_12-scene.jpg){.chapter-image width=100%}<!-- inline illustration -->

FRP suits programs that are mostly *wiring*: combine signals, transform them,
show the result. Many interactions are instead **staged**:

- wait for a mouse button to go down,
- then follow the mouse until the button is released,
- then wait for the next press, and so on.

A recipe has the same shape: preheat the oven, mix, bake, cool. It is not a
diagram of simultaneous connections. It is a program that *proceeds*, and once
it has moved on, a further occurrence of an earlier stage's event means nothing
to it. Combinators such as "map over an event" or "whenever this behavior
changes" do not express moving forward. We can encode stages in FRP, with a
state variable and a `switch` per stage, but then we are writing a state
machine by hand.

Chapter 10 showed that effect handlers let a computation suspend in the middle
and be resumed later by whoever holds its continuation. That is what a staged
interaction needs. We write the interaction as a *script* in direct style, and
an *interpreter* supplies the inputs.

#### An Effect Interface: Await Inputs, Render Snapshots

A script talks to the world through two operations.

```ocaml env=ch12
type input =
  | Tick of Game.input           (* one tick and its paddle move *)
  | User of user_action          (* anything else the user did *)

type _ Effect.t +=
  | Await : (input -> 'a option) -> 'a Effect.t
  | Render : snapshot -> unit Effect.t

let await p = Effect.perform (Await p)
let render snap = Effect.perform (Render snap)
```

`await p` means: suspend until an input arrives for which `p` returns `Some v`,
then continue with `v`. Inputs that `p` rejects are skipped. This is how a
script says "the next occurrence of this, and nothing else until then".

`render snap` is the output side: hand a snapshot to whatever is displaying the
game. The script does not know what displaying means. A test collects the
snapshots in a list, and a window draws them.

A script is thus a cooperative thread. It runs until its next `Await` and then
yields to its driver. To wait for whichever of two things happens first, we
combine the predicates:

```ocaml env=ch12
let await_either p q =
  await (fun u ->
    match p u with
    | Some a -> Some (`A a)
    | None ->
      match q u with
      | Some b -> Some (`B b)
      | None -> None)
```

#### A Driver: Run Until the Script Needs Input

To connect a script to an event loop, or to a test, we run it until it blocks
and represent what remains as a value:

```ocaml env=ch12
exception Stop

type 'a paused =
  | Done of 'a
  | Awaiting of {feed : input -> 'a paused; cancel : unit -> unit}

let drive ~(on_render : snapshot -> unit) (script : unit -> 'a)
  : 'a paused =
  match script () with
  | v -> Done v
  | effect (Render snap), k ->
    (match on_render snap with
     | () -> Effect.Deep.continue k ()
     | exception exn -> Effect.Deep.discontinue k exn)
  | effect (Await p), k ->
    let rec feed u =
      match p u with
      | None -> Awaiting {feed; cancel}  (* not awaited: wait on *)
      | Some v -> Effect.Deep.continue k v
    and cancel () =
      match Effect.Deep.discontinue k Stop with
      | _ -> ()
      | exception Stop -> () in
    Awaiting {feed; cancel}
```

`drive` returns either `Done` with the script's result or `Awaiting` with two
ways to dispose of the suspended continuation `k`. `feed` offers an input: if
the script is not waiting for it, nothing happens and the same paused state
comes back, and otherwise the script resumes and runs to its next pause.
`cancel` discontinues the script with the exception `Stop`, which unwinds its
stack and runs its cleanup code.

The handler is deep, so effects performed after a resumption are handled by the
same `drive`. And if `on_render` raises, the exception is delivered *into* the
script with `discontinue`, where a `Fun.protect` can see it, instead of escaping
past a continuation that would then be abandoned.

#### A Handler: Replay a Script of Inputs

The simplest interpreter feeds a recorded list of inputs. It needs no window
and no clock, which makes it the interpreter for tests.

```ocaml env=ch12
let run_script ~inputs ~on_render script =
  let rec go paused inputs =
    match paused, inputs with
    | Done v, _ -> Some v
    | Awaiting {cancel; _}, [] ->
      cancel (); None                (* out of inputs *)
    | Awaiting {feed; _}, u :: rest -> go (feed u) rest in
  go (drive ~on_render script) inputs
```

The result is `Some v` if the script finished and `None` if the inputs ran out
first, in which case the script is cancelled, not just dropped.

Here is the staged interaction from the start of the section: a drag gesture.
Wait for the button to go down, collect mouse positions until it comes up, and
return the path.

```ocaml env=ch12
let is_down = function
  | User (Button (x, y, true, _)) -> Some (x, y) | _ -> None
let is_move = function
  | User (MouseMove (x, y)) -> Some (x, y) | _ -> None
let is_up = function
  | User (Button (_, _, false, _)) -> Some () | _ -> None

let drag () =
  let start = await is_down in
  let rec track path =
    match await_either is_move is_up with
    | `A p -> track (p :: path)
    | `B () -> List.rev path in
  track [start]

let () =
  let inputs = List.map (fun a -> User a)
    [MouseMove (90, 90); Button (100, 100, true, false);
     MouseMove (110, 105); Key ('x', true); MouseMove (120, 110);
     Button (120, 110, false, false); MouseMove (0, 0)] in
  assert (run_script ~inputs ~on_render:ignore drag
          = Some [100, 100; 110, 105; 120, 110])
```

The mouse move before the press is ignored, because the script is waiting for a
press. The key press during the drag is ignored. The move after the release is
never consumed, because the script has finished. No state variable says which
stage we are in. The stage is the place in the code where the script is
suspended.

#### Example: The Paddle Game in Direct Style

The game script is a loop: wait for a tick, apply the transition, show the
result.

```ocaml env=ch12
let is_tick = function Tick input -> Some input | User _ -> None

let paddle_game () =
  let rec loop state =
    let input = await is_tick in
    let (next, _) as snap = Game.step state input in
    render snap;
    loop next in
  loop Game.initial

let through_script inputs =
  let output = ref [] in
  let on_render snap = output := snap :: !output in
  ignore (run_script ~inputs:(List.map (fun i -> Tick i) inputs)
            ~on_render paddle_game);
  List.rev !output

let () = assert (through_script Game.recorded = trace)
```

The state is a function argument. There is no mutable cell and no stream. The
script never returns, so `run_script` cancels it when the inputs run out.

Stages compose by ordinary function calls. A *match* waits for the space bar,
plays one round until the ball is lost, counting paddle bounces, and then waits
for space to play again or `q` to quit:

```ocaml env=ch12
let is_key c = function
  | User (Key (c', true)) when c = c' -> Some () | _ -> None

let rec play (state : Game.state) score =
  let input = await is_tick in
  let (next, events) as snap = Game.step state input in
  render snap;
  let score =
    if List.mem Game.Paddle events then score + 1 else score in
  if next.status = Game.Lost then score else play next score

let rec rounds scores =
  match await_either (is_key ' ') (is_key 'q') with
  | `B () -> List.rev scores
  | `A () -> rounds (play Game.initial 0 :: scores)

let () =
  let idle = Tick {Game.move = 0} in
  let space = User (Key (' ', true)) in
  let recorded = List.map (fun i -> Tick i) Game.recorded in
  let inputs =
    [idle; space] @ recorded              (* round 1: one bounce *)
    @ [idle; space; idle; space; idle]    (* round 2: lost soon *)
    @ [User (Key ('q', true)); idle] in
  let frames = ref 0 in
  assert (run_script ~inputs ~on_render:(fun _ -> incr frames)
            (fun () -> rounds []) = Some [1; 0]);
  assert (!frames = 16)
```

![The inputs of the test, with the function that is waiting when each one arrives. rounds lets ticks pass and play lets keys pass. The accepted inputs make two rounds, sixteen frames and the scores 1 and 0.](ch12-staged-script.svg){.technical-figure}

Ticks that arrive before the first space bar are skipped: the game is not
running. A space bar pressed during a round is skipped: `play` is waiting for
ticks. Both rounds use the same `Game.step`. Doing this with signals would take
a mode variable, a `switch` on it, and care that a round's signals are reset
when the next round begins.

#### Who Owns a Paused Script?

Chapter 10 gave a stored continuation an owner, for two reasons. A continuation
is one-shot, so resuming it twice raises `Effect.Continuation_already_resumed`.
And a continuation that is never resumed or discontinued never runs its cleanup
code. Both apply to our paused scripts. An `Awaiting` value looks like ordinary
immutable data, but it contains a continuation, and feeding it twice resumes
that continuation twice:

```ocaml env=ch12
let () =
  match drive ~on_render:ignore (fun () -> await is_tick) with
  | Done _ -> assert false
  | Awaiting {feed; _} ->
    ignore (feed (Tick {Game.move = 0}));
    assert (try ignore (feed (Tick {Game.move = 0})); false
            with Effect.Continuation_already_resumed -> true)
```

The opposite mistake is silent: a paused script that is forgotten never cleans
up. So each paused state must be used exactly once, fed with an awaited input
or cancelled. `run_script` does this by construction. A long-lived owner, such
as a window that receives inputs one at a time, needs a slot holding the
current state. It follows Chapter 10's rule, *empty the slot first, then
resume*, so that a failure during the resumption cannot leave a used-up state
behind:

```ocaml env=ch12
type session = {push : input -> unit; close : unit -> unit}

let start ~on_render (script : unit -> unit) : session =
  let slot = ref (drive ~on_render script) in
  let take () = let paused = !slot in slot := Done (); paused in
  let push u =
    match take () with
    | Done () -> invalid_arg "script has finished or was closed"
    | Awaiting {feed; _} -> slot := feed u
  and close () =
    match take () with
    | Done () -> ()
    | Awaiting {cancel; _} -> cancel () in
  {push; close}
```

`push` delivers one input, and `close` cancels the script and may be called more
than once. We check the cleanup with a script that holds a resource, in three
situations: closing while the script waits, closing twice, and a renderer that
fails.

```ocaml env=ch12
let () =
  let released = ref 0 and output = ref [] in
  let script () =
    Fun.protect ~finally:(fun () -> incr released) paddle_game in
  let on_render snap = output := snap :: !output in
  let session = start ~on_render script in
  Fun.protect ~finally:session.close
    (fun () ->
      List.iter (fun i -> session.push (Tick i)) Game.recorded);
  session.close ();
  assert (List.rev !output = trace && !released = 1);
  assert (try session.push (Tick {Game.move = 0}); false
          with Invalid_argument _ -> true);
  let bad =
    start ~on_render:(fun _ -> failwith "renderer") script in
  assert (try bad.push (Tick {Game.move = 0}); false
          with Failure _ -> true);
  assert (!released = 2)
```

The project module packages the same design for the endless game script as
`Game.start`, with an input effect that carries every tick, a `publish`
callback in place of `Render`, and a `release` function run when the script
ends for any reason:

<!-- $MDX file=../projects/reactive/game.ml,part=start -->
```ocaml
type _ Effect.t += Input : input Effect.t
exception Stop

type session = {push : input -> unit; close : unit -> unit}

let start ~publish ~release =
  let pending
    : (input, unit) Effect.Deep.continuation option ref =
    ref None in
  let closed = ref false in
  let rec script state =
    let input = Effect.perform Input in
    let (next, _) as snap = step state input in
    publish snap;
    script next in
  (match Fun.protect ~finally:release
           (fun () -> script initial) with
   | () -> closed := true
   | effect Input, k -> pending := Some k
   | exception Stop -> closed := true
   | exception exn -> closed := true; raise exn);
  let take () =                      (* empty the slot first *)
    match !pending with
    | None -> invalid_arg "reactive script is not waiting"
    | Some k -> pending := None; k in
  let push input =
    if !closed then invalid_arg "reactive script is closed";
    Effect.Deep.continue (take ()) input in
  let close () =
    if not !closed then begin
      closed := true;
      Effect.Deep.discontinue (take ()) Stop
    end in
  {push; close}
```

There is no separate `drive` here. The script performs `Input`, the handler
around its first run stores the continuation in the slot `pending`, and
`push` and `close` take it out of the slot before they resume or discontinue
it, following the same rule as this section's own `start`.

```ocaml env=ch12
let () =
  let released = ref 0 and output = ref [] in
  let session = Game.start
    ~publish:(fun snap -> output := snap :: !output)
    ~release:(fun () -> incr released) in
  Fun.protect ~finally:session.close
    (fun () -> List.iter session.push Game.recorded);
  assert (List.rev !output = trace);
  assert (!released = 1);
  assert (Game.through_effects Game.recorded = trace)
```

A session is single-threaded: its render callback must not call `push` on the
same session. And a script should stay a function `unit -> _` until a driver
runs it. Calling it while building some larger structure performs its effects
too early, outside any handler.

### 12.6 Three Interpretations, One Trace

We now have the game as a recursive function, as two stream programs, as a
signal graph and as a direct-style script. Each has reproduced the recorded
trace. To put them side by side we give them a common shape: a *driver* takes
this tick's input and returns this tick's snapshot.

<!-- $MDX file=../projects/gui/display.ml,part=driver -->
```ocaml
type driver =
  {advance : Game.input -> snapshot; close : unit -> unit}
```

The window host of Section 12.7 is compiled against this type, so it cannot be
defined in the chapter's text alone. It belongs to the compiled module `Display`
of `projects/gui`, which also holds the scenes of Section 12.7 and uses no
library beyond the game. We open the module and wrap the signal graph and the
effect script as drivers:

```ocaml env=ch12
open Display

let signal_driver () =
  let update, output, _ = Game.incremental () in
  {advance = (fun input -> update input; Signal.sample output);
   close = ignore}

let effect_driver () =
  let latest = ref (Game.initial, []) in
  let session =
    start ~on_render:(fun snap -> latest := snap) paddle_game in
  {advance = (fun input -> session.push (Tick input); !latest);
   close = session.close}
```

A stream behavior wants its whole input as one stream, but a driver learns the
inputs one at a time. We bridge the two with an *append-only* stream: each cell's
tail is a lazy value that reads a mutable hole, and the hole is filled when the
next input arrives.

```ocaml env=ch12
let stream_driver (game : snapshot behavior) =
  let cell sample =                   (* its tail is a hole *)
    let hole = ref (lazy (assert false)) in
    lazy (Cons (sample, lazy (Lazy.force !hole))), hole in
  let first, hole0 = cell (None, 0.) in
  let hole = ref hole0 and tick = ref 0 in
  (* the first cell is the start sample *)
  let Cons (_, rest) = Lazy.force (game $ first) in
  let cursor = ref rest in
  let advance (input : Game.input) =
    incr tick;
    let next, hole' =
      cell (action_of_move input.move, float_of_int !tick) in
    !hole := next; hole := hole';     (* extend the input by one *)
    let Cons (snap, rest) = Lazy.force !cursor in
    cursor := rest; snap in           (* take one snapshot *)
  {advance; close = ignore}
```

This works because our stream functions are synchronous: producing snapshot $n$
forces the input up to sample $n$ and no further, so the unfilled hole is never
read.

Now the comparison. For the recorded inputs and for one hundred pseudo-random
sequences of thirty inputs from a fixed seed, every driver must return exactly
the reference trace, comparing every field of every state and the ordered event
lists:

```ocaml env=ch12
let agrees inputs =
  let expected = run Game.initial inputs in
  List.for_all (fun make ->
      let driver = make () in
      Fun.protect ~finally:driver.close
        (fun () -> List.map driver.advance inputs = expected))
    [signal_driver; effect_driver;
     (fun () -> stream_driver wired_game);
     (fun () -> stream_driver folded_game)]
  && Game.through_stream inputs = expected
  && Game.through_incremental inputs = expected
  && Game.through_effects inputs = expected

let () =
  assert (agrees Game.recorded);
  let rng = Random.State.make [|2026; 10|] in
  for _ = 1 to 100 do
    assert (agrees (List.init 30 (fun _ ->
      {Game.move = Random.State.int rng 3 - 1})))
  done
```

The random sequences reach what the recorded trace does not: early losses,
paddles moving under a lost ball, corners. The wired game, which never calls
`Game.step`, passes them all. `projects/reactive/laws.ml` runs the same
comparison for the project's three interpreters, together with the tests for
repeated sampling, repeated consumption, unchanged edges, and closed or failing
scripts.

For every interpreter that calls `Game.step`, agreement is also easy to prove.
The invariant is: *after consuming the first $n$ inputs, the interpreter has
emitted the first $n$ snapshots of the reference trace and holds its $n$-th
state.* It holds for $n = 0$, since each starts from `Game.initial`. Each
interpreter consumes the next input exactly once and emits exactly the result
of `Game.step` on the state it holds, which establishes the invariant for
$n + 1$. The signal graph needs one extra premise, that every tick is delivered
and sampled in order, and its `invalid_arg` checks enforce that premise. The
effect script needs its render callback to return normally. The wired game has
no such one-line proof. Its agreement rests on the argument in Section 12.3
about edges and delays, and on the tests.

### 12.7 Drawing and Timing

Only now do we connect a display. The rule that makes this safe is that a
renderer *observes* snapshots and never produces them. Redrawing a window must
not advance the game. Something else, a timer or an input adapter, decides when
a logical tick happens.

#### Scenes Are Data

We describe what to draw as a value, a *scene graph*, and leave the drawing to
an interpreter of that value. These definitions are the part of `Display` that
gave the module its name:

<!-- $MDX file=../projects/gui/display.ml,part=scene -->
```ocaml
type color = int * int * int            (* RGB components *)

type scene =
  | Rect of int * int * int * int       (* x, y, width, height *)
  | Circle of int * int * int           (* x, y, radius *)
  | Group of scene list
  | Color of color * scene              (* color of the subscene *)
  | Translate of float * float * scene  (* offset *)

let blue = (0, 0, 255)
let black = (0, 0, 0)
let red = (255, 0, 0)

let walls_scene ~w ~h =                 (* left, top, right *)
  Color (blue, Group
    [Rect (0, 0, 4, h); Rect (0, h - 4, w, 4);
     Rect (w - 4, 0, 4, h)])

let paddle_scene ~w ~h paddle =
  let cw = w / 11 and ch = h / 7 in     (* size of one cell *)
  Color (black, Rect ((paddle - 1) * cw, 0, 3 * cw, ch / 4))

let ball_scene ~w ~h (x, y) =
  let cw = w / 11 and ch = h / 7 in
  let cx = x * cw + cw / 2 and cy = y * ch + ch / 2 in
  Translate (float_of_int cx, float_of_int cy,
    Color (red, Circle (0, 0, min cw ch / 3)))

let scene_of_state ~w ~h (s : Game.state) =
  Group [walls_scene ~w ~h; paddle_scene ~w ~h s.paddle;
         ball_scene ~w ~h (s.x, s.y)]
```

The scene is a pure function of the window size and the state, with the origin
at the bottom left. We can inspect it like any value:

```ocaml env=ch12
# paddle_scene ~w:660 ~h:420 5;;
- : scene = Color ((0, 0, 0), Rect (240, 0, 180, 15))
```

An *animation* is a scene behavior. Given the game, it costs one lift, with
the window size taken from the `Resize` events of Section 12.3:

```ocaml env=ch12
let animation : scene behavior =
  liftB3 (fun w h (s, _) -> scene_of_state ~w ~h s)
    width height wired_game

let () =
  assert (ltake 1 (animation $ samples [])
          = [scene_of_state ~w:640 ~h:512 Game.initial])
```

Drawing a scene on a real window is a recursive walk. We use the `Sdl_area`
widget of the Bogue GUI library, in the module `Bogue_host` of `projects/gui`,
which is compiled when Bogue is installed. An `Sdl_area` holds a queue of
drawing commands and executes the queue whenever the area has to be rendered.
So `draw` paints nothing itself: each `Sdl_area.draw_...` call below appends
one command to the queue of `area`.

<!-- $MDX file=../projects/gui/bogue_host.ml,part=draw -->
```ocaml
let draw area ~h sc =
  let open Bogue in
  let f2i = int_of_float in
  let flip_y y = h - y in  (* Bogue uses a top-left origin *)
  let rec aux t_x t_y (r, g, b) = function
    | Rect (x, y, w, ht) ->
      let color = Draw.opaque (r, g, b) in
      let x0, y0 = f2i t_x + x, flip_y (f2i t_y + y + ht) in
      Sdl_area.draw_rectangle area ~color ~thick:2 ~w ~h:ht
        (x0, y0)
    | Circle (x, y, rad) ->
      let color = Draw.opaque (r, g, b) in
      let cx, cy = f2i t_x + x, flip_y (f2i t_y + y) in
      Sdl_area.draw_circle area ~color ~thick:2 ~radius:rad
        (cx, cy)
    | Group scs ->
      List.iter (aux t_x t_y (r, g, b)) scs
    | Color (c, sc) ->
      aux t_x t_y c sc
    | Translate (dx, dy, sc) ->
      aux (t_x +. dx) (t_y +. dy) (r, g, b) sc
  in
  aux 0. 0. (255, 255, 255) sc  (* default color: white *)
```

#### A Bogue Interpreter for Drivers

A window gives us pointer positions and timer callbacks. The game wants one
move per logical tick. The *input adapter* between them is a decision we must
make explicitly. Ours: the paddle follows the pointer, one cell per tick.

<!-- $MDX file=../projects/gui/display.ml,part=toward -->
```ocaml
let toward ~target position =
  if target < position then -1
  else if target > position then 1
  else 0

let () =
  assert (List.map (fun t -> toward ~target:t 5) [2; 5; 9]
          = [-1; 0; 1])
```

Since every interpretation is a `driver`, one host serves all of them. It keeps
the latest snapshot in a reference. `redraw` only reads that reference: it
empties the area's queue and fills it with the commands for the current scene.
The timer callback is the only place where the game advances.

<!-- $MDX file=../projects/gui/bogue_host.ml,part=host -->
```ocaml
let bogue_board ?(period = 150) ~(w : int) ~(h : int)
    (driver : driver) : Bogue.Main.board =
  let open Bogue in
  let area_widget = Widget.sdl_area ~w ~h () in
  let area = Widget.get_sdl_area area_widget in

  let current : snapshot ref = ref (Game.initial, []) in
  let pointer_cell = ref Game.initial.Game.paddle in

  (* Drawing only observes the latest snapshot. It replaces the
     queued drawing commands by those for the current scene. *)
  let redraw () =
    let pw, ph = Sdl_area.drawing_size area in  (* in pixels *)
    let grey = Draw.opaque (Draw.find_color "grey") in
    Sdl_area.clear area;
    Sdl_area.fill_rectangle area ~color:grey ~w:pw ~h:ph (0, 0);
    draw area ~h:ph (scene_of_state ~w:pw ~h:ph (fst !current))
  in
  redraw ();

  (* Input adapter, part 1: remember the pointer's cell. *)
  let action _w _l ev =
    let mx, _my = Mouse.pointer_pos ev in
    pointer_cell := mx * 11 / w
  in
  let connection =
    Widget.connect_main area_widget area_widget action
      Trigger.pointer_motion
  in
  Widget.add_connection area_widget connection;

  (* Input adapter, part 2: one logical tick every [period] ms. *)
  let rec tick () =
    let paddle = (fst !current).Game.paddle in
    let move = toward ~target:!pointer_cell paddle in
    current := driver.advance {Game.move};
    redraw ();
    Widget.update area_widget;
    Timeout.add_ignore period tick
  in
  Timeout.add_ignore period tick;

  Main.of_layout (Layout.resident area_widget)

let run_bogue ~(w : int) ~(h : int) (driver : driver) : unit =
  let board = bogue_board ~w ~h driver in
  Fun.protect ~finally:driver.close
    (fun () -> Bogue.Main.run board)
```

The area measures `w` by `h` in Bogue's logical units. On a high-density
display its drawing surface has more pixels than that, and drawing commands
count in pixels, so `redraw` asks for `Sdl_area.drawing_size` and builds the
scene at that size. Pointer positions arrive in logical units, which is why
`action` divides by `w`.

`bogue_board` builds the contents of the window. `run_bogue` opens the window
and runs Bogue's main loop until the window closes. They are separate so that
the host can be tested without a display: Bogue's main loop needs a screen, but
a board can also be stepped from outside. The test `bogue_laws` gives the board
a window of SDL's dummy video driver, which exists only in memory, and a driver
that plays the recorded inputs. After each step it reads pixels back: the walls
on three edges, the paddle on the bottom row under exactly the cells it covers,
the ball's outline around the center of its cell, with row 0 at the bottom. It
does so at display scales 1 and 2. The dummy driver has no pointer, so the
first part of the input adapter is compiled but not exercised.

The program `projects/gui/paddle.bogue.ml` runs the game in a window, with the
interpretation chosen by name on the command line:

<!-- $MDX file=../projects/gui/paddle.bogue.ml,part=launch -->
```ocaml
let driver_named = function
  | "signal" -> Game_drivers.signal ()
  | "effect" -> Game_drivers.effects ()
  | "lwd" ->
    let module G = Lwd_game.Make () in G.lwd_driver
  | "incremental" ->
    let module G = Incr_game.Make () in G.incr_driver
  | name -> invalid_arg ("unknown driver: " ^ name)

let () =
  let name, ticks = arguments () in
  run_bogue ~w:660 ~h:420 (limited ticks (driver_named name))
```

`Game_drivers.signal` is `signal_driver` in compiled form, and
`Game_drivers.effects` wraps `Game.start` as a driver in the way
`effect_driver` wraps this chapter's `start`. The other two
drivers come from the next subsection. `arguments` reads the driver's name and
an optional number of ticks from the command line, and `limited` wraps a driver
so that after that many ticks its `advance` raises Bogue's `Main.Exit`, which
ends the main loop. A driver is a value, so a policy such as "stop after twenty
ticks" is a function from drivers to drivers and needs no change in the host.
With Bogue, `lwd` and `incremental` installed, this opens the window:

```text
dune exec projects/gui/paddle.exe -- lwd
```

When the window closes, `driver.close` cancels the effect script, so its
cleanup runs. The stream drivers of Section 12.6 are defined in this chapter's
text and not in a compiled module, so the program does not offer them
(Exercise 12). The older executable `chapter11/chapter10.ml` holds earlier
GUI experiments, with different game rules. It is kept for reference and is
not part of any test.

#### An Incremental Scene Graph

So far every tick rebuilds the whole scene. Scenes are where incremental
computing earns its keep, because most of a scene does not change from one
frame to the next. The walls depend only on the window size, the paddle on the
size and the paddle position, the ball on the size and the ball position.

The snapshot node is recomputed at every tick, so by itself that knowledge
gains nothing: every part would be rebuilt every time. This is the situation
Chapter 11's `cutoff` node was made for. Each part of the scene projects
what it needs from the snapshot, cuts off, and builds its piece. We log every
rebuild with the logging helpers of Chapter 11, restated here: each node
pushes its name onto `log`, and `recomputed ()` returns the names logged since
the last call, oldest first.

```ocaml env=ch12
let log = ref []
let recomputed () = let names = List.rev !log in log := []; names
```

```ocaml env=ch12
let scene_graph ~size (output : snapshot Signal.t)
  : scene Signal.t =
  let part name project build =
    let key = Signal.cutoff (Signal.map project output) in
    Signal.map2
      (fun (w, h) k -> log := name :: !log; build ~w ~h k)
      size key in
  let walls =
    Signal.map
      (fun (w, h) -> log := "walls" :: !log; walls_scene ~w ~h)
      size in
  let paddle =
    part "paddle" (fun (s, _) -> s.Game.paddle) paddle_scene in
  let ball =
    part "ball" (fun (s, _) -> s.Game.x, s.Game.y) ball_scene in
  Signal.map2 (fun w (p, b) -> Group [w; p; b])
    walls (Signal.map2 (fun p b -> p, b) paddle ball)
```

```ocaml env=ch12
let set_size, size = Signal.var (660, 420)
let update, output, _ = Game.incremental ()
let scene = scene_graph ~size output
let count name = List.length (List.filter (( = ) name) !log)
let frame input = update input; ignore (Signal.sample scene)
```

How often is each part rebuilt over the recorded trace? The paddle input is
nonzero three times. Predict the three counts, including the first sample
before any tick. Then predict what one more tick rebuilds, and what a resize
rebuilds.

```ocaml env=ch12
# ignore (recomputed ()); ignore (Signal.sample scene);
  List.iter frame Game.recorded;
  count "walls", count "paddle", count "ball";;
- : int * int * int = (1, 4, 15)
# ignore (recomputed ()); frame {Game.move = 0}; recomputed ();;
- : string list = []
# set_size (800, 600); ignore (Signal.sample scene);
  recomputed ();;
- : string list = ["walls"; "paddle"; "ball"]
```

The walls are built once. After the game is lost a tick still changes the
state, since its tick counter advances, but neither projection changes and
nothing is rebuilt. A resize rebuilds everything once. For a scene this small
the bookkeeping costs more than it saves. For a document with thousands of
widgets, rebuilding only the part under the cursor is the difference that
matters.

The same graph in `Lwd`, reading the game from the `snapshot_b` node of
Section 12.4:

<!-- $MDX file=../projects/gui/lwd_game.ml,part=scene -->
```ocaml
let size_v : (int * int) Lwd.var = Lwd.var (660, 420)
let size_b : (int * int) Lwd.t = Lwd.get size_v

let walls : scene Lwd.t =
  Lwd.map size_b ~f:(fun (w, h) -> walls_scene ~w ~h)

let paddle : scene Lwd.t =
  Lwd.map2 size_b
    (Lwd.map snapshot_b ~f:(fun (s, _) -> s.Game.paddle))
    ~f:(fun (w, h) p -> paddle_scene ~w ~h p)

let ball : scene Lwd.t =
  Lwd.map2 size_b
    (Lwd.map snapshot_b ~f:(fun (s, _) -> (s.Game.x, s.Game.y)))
    ~f:(fun (w, h) xy -> ball_scene ~w ~h xy)

let game : scene Lwd.t =
  Lwd.map2 walls (Lwd.pair paddle ball)
    ~f:(fun w (p, b) -> Group [w; p; b])

let scene_root = Lwd.observe game

let lwd_driver : driver =
  {advance = (fun input ->
     Lwd.set input_v input;
     Lwd.set tick_v (Lwd.peek tick_v + 1);
     ignore (Lwd.quick_sample scene_root);
     Lwd.quick_sample root);
   close = (fun () ->
     Lwd.quick_release scene_root; Lwd.quick_release root)}
```

`Lwd` propagates invalidation without comparing values, so here `paddle` is
rebuilt at every tick while `walls` is not. `Incremental` applies its default
cutoff at every node, which is enough to stop an unchanged integer such as the
paddle position. It is not enough for the ball. The pair of its coordinates is
allocated anew at every tick and is never physically equal to the previous
pair, so that node needs a structural cutoff, set with `Incr.set_cutoff`. This
is the design difference Chapter 11 described, in a concrete program.

`projects/gui/incr_game.ml` is the `Incremental` version of this graph, with a
counter in each part, and the tests check the statements above. After a tick
without a paddle move, `lwd_laws` finds the walls physically unchanged and the
paddle built anew. `incr_laws` counts 1, 4 and 15 builds over the recorded
trace, as for `Signal`, and at the next tick one more build of the resting
ball, unless the structural cutoff is set.

#### Timing Is a Policy

Our host advances one logical tick per timer callback. If drawing is slow, the
callbacks come late and the game slows down, but no tick is skipped and the
trace for a given sequence of moves is unchanged. That is one policy among
several, and none of them follows from the word "reactive".

- *Slow down*, as here. Simple and deterministic. Game time drifts from wall
  time.
- *Catch up*: on each callback, run as many ticks as the elapsed wall time
  calls for, up to a limit. Game time follows wall time, and the host must
  decide which input each of the caught-up ticks receives.
- *Coalesce or drop inputs*: when several user actions arrive within one tick,
  keep the last, or combine them. Our adapter coalesces pointer motions by
  remembering only the latest cell.

A game with real-valued physics faces the same choice with one more twist. Its
transition takes a time step `dt`, and a long `dt` can carry the ball through a
wall between two samples. The usual remedy is to subdivide a long step into
several short ones and to cap the total catch-up. Such a game can still be
specified as one transition function and tested against a recorded trace. The
trace then records the time steps along with the inputs.

Whatever the policy, record the logical inputs it produces. A recorded input
list replays the session exactly, in any of the interpretations, with no window
at all.

### 12.8 Summary

Each technique of this chapter makes something explicit that a naive program
leaves implicit.

**Functional reactive programming** adds time. Behaviors have a value at every
time and events occur at instants. Idealized as functions of time they are a
specification. Implemented as stream transformers they make time explicit and
need a delay in every feedback loop. Implemented on an incremental engine they
keep only the present and need a logical tick, one sample per tick, and a
separate consumption policy for events.

**Direct-style scripts with effects** make *stages* explicit as positions in
code. A script awaits the input it cares about and ignores the rest. Its
interpreter can be a test that replays inputs or a window, and whoever holds a
paused script must resume or cancel it exactly once.

One method ran through the chapter. We wrote the game as a single pure
transition, recorded inputs, derived the expected trace by hand, and treated
streams, signals and effects as interpreters to be checked against it before
anything was drawn. User-interface and dataflow systems in OCaml today often
have an incremental engine underneath (`Lwd`, or `Incremental` under Bonsai).
With or without such a framework, the same habits apply: choose a clear
update-step boundary, keep input and output at the edge, make dependencies
explicit, and keep a replayable trace.

### 12.9 Exercises

#### Exercise 1: A Miss at Tick 2

**Practice.** Record an input list for the game of Section 12.2 for which the
paddle misses at tick 2. Check all fields of the final state, not only that its
status is `Lost`, and draw it with `picture`.

#### Exercise 2: Integration Rule Comparison

**Experiment.** The `integral` of Section 12.3 uses the left rectangle rule.
Implement and compare:

1. the midpoint rule,
   $\int_a^b f(x)\,dx \approx (b-a) \cdot f\left(\frac{a+b}{2}\right)$;
2. the trapezoidal rule,
   $\int_a^b f(x)\,dx \approx (b-a) \cdot \frac{f(a) + f(b)}{2}$;
3. Simpson's rule,
   $\int_a^b f(x)\,dx \approx \frac{b-a}{6} \left( f(a) + 4f\left(\frac{a+b}{2}\right) + f(b) \right)$.

Test the accuracy by integrating $\sin(x)$ from 0 to $\pi$ (the exact answer is
2) with a tolerance. Then explain why the trapezoidal rule cannot replace
`integral` inside the feedback loop of `wired_game`.

#### Exercise 3: FRP Switching and Termination

**Practice.** Implement `switch` and `until` for the stream-based behaviors of
Section 12.3:

- `switch : 'a behavior -> 'a behavior event -> 'a behavior` behaves as the
  behavior carried by the most recent occurrence;
- `until : 'a behavior -> 'a behavior event -> 'a behavior` switches once, at
  the first occurrence.

#### Exercise 4: Event Debouncing

**Practice.** Implement a `debounce` combinator for stream-based events:

```text
val debounce : float -> 'a event -> 'a event
```

The debounced event fires only when the original event has not fired for the
given time interval. This is how an auto-complete field avoids sending a
request at every keystroke. Test it on a scripted sample stream.

#### Exercise 5: Virtual Time

**Practice.** Our tests drive `integral` with scripted time stamps, and a GUI
host would use the wall clock.

1. Write a `Clock` module with `advance : float -> unit` and
   `now : unit -> float`.
2. Build a sample stream whose time stamps come from the clock, with steps of
   unequal length.
3. Use it to test a behavior that integrates a velocity, with exactly
   representable numbers so that the test is deterministic.

#### Exercise 6: Remove the Tick Dependency

**Experiment.** Copy `Game.incremental` of Section 12.4 and change the copy so
that the game node depends on the input alone. Feed it repeated equal inputs and find the first
tick at which its output differs from `trace`. Keep the failing input list as a
regression test for the correct version.

#### Exercise 7: Two Event Consumers

**Practice.** Create two independent event consumers with `Game.consumer`.
Check that each receives the paddle event of tick 2 exactly once, whatever the
order and number of their polls within the tick.

#### Exercise 8: Flow Timeouts

**Practice.** Extend the effect interface of Section 12.5 with timeouts:

```text
val await_timeout : ticks:int -> (input -> 'a option) -> 'a option
```

The function returns `Some v` if an awaited input arrives within the given
number of ticks, and `None` otherwise. Write a scripted test with `run_script`.

#### Exercise 9: Parallel Effect Flows

**Project.** Implement `parallel` for effect-based scripts:

```text
val parallel : (unit -> 'a) list -> 'a list
```

It runs several scripts concurrently, offering each input to all of them, and
collects their results. Decide and document what happens when one script fails
and how the others are cancelled, using Chapter 10's ownership rule for every
paused script.

#### Exercise 10: The Prefix Invariant

**Proof.** Write out the invariant of Section 12.6 for `stream`, `incremental`
and `paddle_game`, and prove each by induction on the inputs. Point to the step
where the premise "no tick is skipped" is used.

#### Exercise 11: Paddle Game Extensions

**Project.** Extend the game, by changing the transition first and deriving a
new expected trace before touching any interpreter:

1. score keeping: count the paddle bounces in the state;
2. restart: a key press after a loss starts a new round;
3. speed: as the score grows, the ball makes two moves per tick.

Which of the interpretations needed changes beyond the transition? Which needed
the most?

#### Exercise 12: Port the Renderer

**Project.** With the libraries of `projects/gui` installed, run the game in a
window. Then port the host to another GUI library, or move `stream_driver` and
`wired_game` into a compiled module so that `paddle.exe` can offer them. Pass
the recorded trace through your driver first, verify that closing the window
closes the script, and only then measure how many scene parts are rebuilt per
frame. State your policy for slow rendering.

#### Exercise 13: Memory Profiling

**Experiment.** Compare the memory behavior of the three approaches.

1. Run each driver of Section 12.6 for $N$ ticks and measure live memory
   (`Gc.stat`) for growing $N$.
2. Explain the growth of the stream driver using the memo records of Section
   12.3, and change `stream_driver` so that the history can be collected.
3. Measure the time per tick of a scene graph with $N$ parts when one input
   changes, with and without `cutoff`, and plot the results.
