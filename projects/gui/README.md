# Project: the book's GUI and incremental-library code

**Prerequisites:** Chapter 11 (Section 11.3) for the two libraries' sum
examples; Chapter 12 for the paddle game, its drivers and scenes; Chapter 6
for the honeycomb picture.

Chapters 6, 11 and 12 use three libraries that the book's core tests must not
depend on: [Bogue](https://github.com/sanette/bogue) for windows,
[`lwd`](https://github.com/let-def/lwd) and
[`incremental`](https://github.com/janestreet/incremental) for incremental
computation. Their code lives here as compiled modules. The chapters show it
through synchronized MDX includes, so a listing in the book cannot differ from
the source that is compiled and tested.

## What is here

| File | Needs | Contents |
|---|---|---|
| `display.ml` | nothing | Chapter 12's `driver` type, scene types and scene builders, `toward` |
| `game_drivers.ml` | nothing | `Game.incremental` and `Game.start` of `projects/reactive` as drivers |
| `honey_shapes.ml` | nothing | Chapter 6's `draw_honeycomb` for `Honey.task`, and the chapter's task |
| `laws.ml` | nothing | Tests of the three modules above |
| `lwd_intro.ml` | lwd | Section 11.3: the sum example |
| `lwd_frp.ml` | lwd | Section 12.4: `LwdFrp`, input variables, pulse, `step`, `rising_edge`, `integral` |
| `lwd_game.ml` | lwd | Sections 12.4 and 12.7: game node, scene graph and `lwd_driver`, as a functor `Make` |
| `lwd_laws.lwd.ml` | lwd | Tests of the three Lwd modules |
| `incr_intro.ml` | incremental | Section 11.3: the sum example |
| `incr_game.ml` | incremental | The game and scene graph on Incremental, with build counters (not listed in the book) |
| `incr_laws.incr.ml` | incremental | Tests of the two Incremental modules |
| `bogue_host.ml` | bogue | Section 12.7: `draw`, `bogue_board`, `run_bogue` |
| `honey_screen.ml` | bogue | Chapter 6: `screen_board`, `draw_to_screen` |
| `bogue_laws.bogue.ml` | bogue | Off-screen rendering tests of the two Bogue modules |
| `paddle.bogue.ml` | all three | The paddle game in a window, with a driver chosen by name |
| `honey_window.bogue.ml` | bogue | A Honey Islands solution in a window |

The first four files are part of the core build: Chapter 12 opens `Display`, and
Chapter 6 checks `Honey_shapes.draw_honeycomb` against the function in its text.

## Building with and without the libraries

Nothing needs to be configured. In a switch without the libraries, `dune build`
and `dune runtest` succeed: dune skips the optional libraries, and each test or
program that needs them is built from a generated stand-in instead (`dune`'s
`select` chooses between `NAME.<library>.ml` and an empty `NAME.none.ml`). The
stand-in tests do nothing, and the stand-in programs print which packages are
missing. The text of the chapter listings is still compared with the sources,
because that comparison needs no library.

To compile and test the real code, install the packages into the switch:

```text
opam install bogue lwd incremental
dune build ./projects/gui
dune runtest projects/gui
```

Bogue needs SDL2 with its image and font libraries from the system. The code was
last checked with OCaml 5.5.0, bogue 20260208, lwd 0.5 and incremental v0.17.0.
The three packages are optional dependencies (`depopts`) of `curious.opam`.

## What the tests execute

`lwd_laws` and `incr_laws` run everything that needs no window.

- The sum examples of Section 11.3 give 42 and then 43.
- The Lwd game node, `lwd_driver` and the Incremental driver reproduce
  `Game.through_stream` on the recorded inputs and on one hundred seeded random
  sequences of thirty inputs. A sample within a tick returns the cached
  snapshot, and a skipped tick raises `Invalid_argument`.
- `rising_edge` on Lwd passes the edge test of Section 12.4. A new tick alone
  invalidates the edge, and without a tick dependency the occurrence stays.
- Lwd has no cutoff. Setting a variable to the value it already holds
  invalidates its dependents, and after a tick without a paddle move the paddle
  scene is built again while the walls are physically the same value.
  `Lwd.peek` reads a variable without sampling, and `Lwd.quick_release`
  releases an acquired primitive exactly once.
- The default cutoff of an Incremental node is physical equality. It stops an
  unchanged integer and does not stop a freshly allocated pair. Over the
  recorded trace the scene parts are built 1, 4 and 15 times.

`bogue_laws` renders the two Bogue boards without a screen. Bogue's own main
loop, `Main.run`, creates an OpenGL window, which SDL's dummy video driver cannot
provide, so `run_bogue` and `draw_to_screen` themselves are compiled but never
executed by a test. Instead the test creates a plain SDL window under the dummy
driver, hands it to Bogue and steps Bogue's loop itself. It replays the recorded
game through `bogue_board` and checks pixels of every frame (walls, paddle cells,
ball position, row 0 at the bottom), then checks the honeycomb outlines of
`screen_board` against the polygon coordinates, with no vertical flip. Both run
at display scales 1 and 2. The dummy driver has no pointer, so the pointer
handler of `bogue_board` is not exercised.

## Running the programs

These open a window and need a graphical session.

```text
dune exec projects/gui/paddle.exe -- signal
dune exec projects/gui/paddle.exe -- effect
dune exec projects/gui/paddle.exe -- lwd
dune exec projects/gui/paddle.exe -- incremental 40
dune exec projects/gui/honey_window.exe
```

The paddle follows the pointer, one cell per tick of 150 ms. An optional second
argument closes the window after that many ticks.

## Notes for changes

- `Sdl_area` drawing functions only queue commands. Queue them from the timer
  callback after `Sdl_area.clear`, not from inside a queued command, or the
  queue grows with every frame.
- Drawing commands count in pixels of the area's surface
  (`Sdl_area.drawing_size`), pointer positions in Bogue's logical units.
- A renderer observes snapshots and never advances the game. Pass the recorded
  trace through a new driver before drawing anything.

`chapter11/chapter10.ml` is the second edition's demonstration program, with a
different, continuous game. It is built only with `--profile gui` and no test
covers it.
