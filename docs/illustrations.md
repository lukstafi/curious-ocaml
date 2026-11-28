# Illustrations

## Third edition

The cover and most chapter openers retain Gemini 3 Nano Banana's earlier art.
Three openers were refreshed with OpenAI image generation, using their previous
illustrations as visual references. The tool did not expose a model name.
The original JPEGs remain available for the historical editions.

| Chapter | New asset | Scene |
|---|---|---|
| 6 | `chapter6/Curious_OCaml-chapter_6-third-edition.png` | A camel builds expression trees in a lamplit workshop |
| 8 | `chapter8/Curious_OCaml-chapter_8-third-edition.png` | Opening one sluice draws one cup; earlier cups remain nearby |
| 12 | `chapter12/Curious_OCaml-chapter_12-third-edition.png` | A tabletop paddle game seen through three translucent views |

These scenes invite curiosity without prescribing an emotional response. They
carry no technical labels or claims. The five diagrams below do the explanatory
work, with editable vector text and corresponding explanations in the manuscript.

| Chapter | SVG (with a same-named PDF companion) | What it explains |
|---|---|---|
| 2 | `element-subtree-holes.svg` | Removing an element keeps its children; removing a subtree takes them along |
| 3 | `evaluator-frames.svg` | The actual machine states for `(2 + 3) * 4`, including pending frames |
| 9 | `search-interpretations.svg` | The nine leaves of `pairs 4`, observed as all, first, and count |
| 10 | `continuation-ownership.svg` | Clearing the owner's slot before continuing or cancelling |
| 12 | `shared-game-trace.svg` | Four selected event ticks from the identical fourteen-tick traces |

GPT-6 Astra authored these five diagrams. Their source is `scripts/render_figures.py`;
SVG and PDF use the same drawing primitives. SVGs include titles and descriptions,
and the chapter captions and surrounding text explain the content independently
of color. PDF labels remain text rather than raster pixels. The HTML uses SVGs;
`pdfs/vector-figures.lua` selects the vector PDF companions for print.

The evaluator, search, and game data come from the compiled implementations via
`projects/figures/data.ml`. Regeneration and checking commands are documented in
[the figure data project](../projects/figures/README.md). The ownership diagram
assumes the runtime's cooperative cancellation contract: finalizers do not
suspend, and tasks respect cancellation. It is not a general claim that arbitrary
effect handlers always terminate cleanup.

## Fourth edition: chapter diagrams

The fourth edition adds 104 diagrams, authored by Claude Fable 5.2, so
that every chapter shows its structures as well as describing them. Each is
defined in its chapter's `chapterN/figures.py` and rendered by
`scripts/render_figures.py` to an SVG for the web edition and a vector PDF for
print. File names start with `chN-` because the web edition keeps all assets in
one directory.

The same conventions hold as for the five earlier diagrams. A diagram shows the
chapter's own example with the names and values of the code beside it; values in
a picture are established by an executed assertion or transcript in the chapter
wherever the code can observe them; captions and the surrounding prose carry the
content without relying on color. Two of them replace second-edition raster
plots (`sin_cos_1.png`, `chain_reaction.png`) and are computed in `figures.py`
with the same arithmetic as the chapter's OCaml code. The chapter PDFs embed
Arial and Courier New, so labels can use Greek letters and arrows; rendering the
PDFs needs those fonts and ReportLab, while `--check` on the SVGs needs neither.

| Chapter | SVG (with a same-named PDF companion) | Title |
|---|---|---|
| 1 | `ch1-assumption-scope.svg` | An assumption is scoped like a parameter |
| 1 | `ch1-cases-tagged.svg` | A variant value carries a tag, and cases reads it |
| 1 | `ch1-first-session.svg` | The toplevel reads first.ml one phrase at a time |
| 1 | `ch1-let-rec-scope.svg` | Where can the defined name be used? |
| 1 | `ch1-let-scope.svg` | Two bindings of outer, two scopes |
| 2 | `ch2-btree-context-path.svg` | An element context is a path from the root |
| 2 | `ch2-btree-series.svg` | A tree type, one size at a time |
| 2 | `ch2-iso-cases.svg` | Which trees does each match cover? |
| 2 | `ch2-list-series.svg` | A list type, one length at a time |
| 2 | `ch2-pattern-binding.svg` | Laying a pattern over a value |
| 2 | `ch2-plug-frames.svg` | plug rebuilds the tree from the hole outwards |
| 2 | `ch2-sum-product-count.svg` | Why a product multiplies and a sum adds |
| 2 | `ch2-ymd-contexts.svg` | Three ways to leave one field out |
| 3 | `ch3-composition-pipeline.svg` | Composition builds a function; a pipeline applies one |
| 3 | `ch3-context-continuation-frame.svg` | One pending computation, three representations |
| 3 | `ch3-cps-closure-chain.svg` | Continuations form a chain on the heap |
| 3 | `ch3-eval-call-stack.svg` | Four calls in progress when eval reaches the leaf 3 |
| 3 | `ch3-exception-unwinding.svg` | A raise discards the pending work |
| 3 | `ch3-factorial-pending-work.svg` | Pending work during factorial 2 |
| 3 | `ch3-program-syntax-tree.svg` | The syntax tree of program |
| 3 | `ch3-store-aliasing.svg` | Two names for one cell |
| 3 | `ch3-unfold-stack-accumulator.svg` | Where the pending conses wait |
| 4 | `ch4-234-insert.svg` | Inserting 25 into a 2-3-4 tree |
| 4 | `ch4-234-red-black.svg` | Each 2-3-4 node becomes a black node with red children |
| 4 | `ch4-bst-remove.svg` | Removing a node with two subtrees |
| 4 | `ch4-gadt-eval-tree.svg` | One evaluation, two index types |
| 4 | `ch4-rb-bubble.svg` | bubble: one black moves from both children to the parent |
| 4 | `ch4-rb-rebalance.svg` | rebalance: the two ways a double black ends |
| 4 | `ch4-rb-remove-black-leaf.svg` | Removing a black leaf: the missing black travels to the root |
| 4 | `ch4-rb-remove-root.svg` | remove_root: a node with at most one child |
| 4 | `ch4-red-black-balance.svg` | The four cases of balance and their one result |
| 4 | `ch4-remainder-homomorphism.svg` | The remainder map commutes with addition |
| 4 | `ch4-seq-binary.svg` | A sequence is a binary number with elements attached |
| 4 | `ch4-twice-inference.svg` | Collecting equations for twice |
| 5 | `ch5-church-arithmetic.svg` | Church numerals: adding and multiplying repetitions |
| 5 | `ch5-de-bruijn-indices.svg` | An index counts the lambdas between a variable and its binder |
| 5 | `ch5-fixpoint-by-value.svg` | Call-by-value: Y unfolds forever, fix stops at a function |
| 5 | `ch5-guarded-branches.svg` | A conditional under call-by-value, when m is zero |
| 5 | `ch5-pair-numeral.svg` | The pair-encoded number three |
| 5 | `ch5-predecessor-chain.svg` | Kleene's predecessor at work: cn_pred cn3 f x |
| 5 | `ch5-scott-tree.svg` | A Scott-encoded tree and the sum addtree computes |
| 5 | `ch5-term-notations.svg` | Three notations, one term |
| 5 | `ch5-two-redexes.svg` | One term, two redexes, two strategies |
| 6 | `ch6-concat-fold-tree.svg` | concat_fold: a fold whose steps branch |
| 6 | `ch6-dual-number-fold.svg` | A dual number travels up every edge |
| 6 | `ch6-expression-fold.svg` | fold puts an algebra field at every constructor |
| 6 | `ch6-exprs-tree.svg` | Backtracking in exprs [1; 2; 3] |
| 6 | `ch6-honeycomb-coordinates.svg` | Coordinates on the honeycomb |
| 6 | `ch6-let-dual-sharing.svg` | A binding is evaluated once, or copied |
| 6 | `ch6-lonely-search-tree.svg` | find_to_eat on the three-cell board |
| 6 | `ch6-map-fold-spine.svg` | map keeps the spine, fold replaces it |
| 6 | `ch6-print2-circuit.svg` | print2 as a circuit |
| 6 | `ch6-propagation-domains.svg` | Propagation shrinks the domains |
| 7 | `ch7-capture.svg` | Substituting y for x under a binder named y |
| 7 | `ch7-extension-grid.svg` | One table of code, sliced two ways |
| 7 | `ch7-lazy-results.svg` | A parser returns its answers on demand |
| 7 | `ch7-plugin-loading.svg` | Who knows whom when a plugin is loaded |
| 7 | `ch7-recursive-knot.svg` | Open recursion, closed by a knot |
| 7 | `ch7-tag-layers.svg` | Two tags on every node |
| 7 | `ch7-verdict-grid.svg` | The same table, nine verdicts |
| 7 | `ch7-visitor-dispatch.svg` | The data selects the branch |
| 8 | `ch8-chain-reaction.svg` | A decays into B, B decays into C |
| 8 | `ch8-dllist-links.svg` | Strict links forward, lazy links back |
| 8 | `ch8-doc-elements.svg` | One document, four pipes |
| 8 | `ch8-retention.svg` | What a lazy list keeps in memory |
| 8 | `ch8-scope-timeline.svg` | The scope closes the file, whatever the consumer does |
| 8 | `ch8-sharing-twice.svg` | Traversed twice: a stream rebuilds, a lazy list remembers |
| 8 | `ch8-sin-cos-coefficients.svg` | Two series that build each other |
| 8 | `ch8-sin-cos-lhorner.svg` | The stopping rule cuts both series at a fixed degree |
| 8 | `ch8-stream-demand.svg` | Three elements cost two tail calls |
| 9 | `ch9-bind-associativity.svg` | Two groupings of the same three steps |
| 9 | `ch9-burglary-net.svg` | The burglary network: who depends on whom |
| 9 | `ch9-guard-filter.svg` | A guard is a list with one element or none |
| 9 | `ch9-lift-join.svg` | Boxes inside boxes: lift, then join |
| 9 | `ch9-monty-hall.svg` | Monty Hall: where the car can be |
| 9 | `ch9-odd-even-lazy-lists.svg` | How much of a lazy list exists before we ask |
| 9 | `ch9-state-and-choice.svg` | Does the second branch see the first branch's update? |
| 9 | `ch9-thread-timeline.svg` | Two cooperative threads take turns |
| 10 | `ch10-burglary-operations.svg` | Which operation each node of the network performs |
| 10 | `ch10-ess-over-time.svg` | How many of 1000 particles still count, reading by reading |
| 10 | `ch10-monty-replay-tree.svg` | A trace names one path through the tree of choices |
| 10 | `ch10-particle-replay.svg` | A particle is a trace: replay advances it, resampling copies it |
| 10 | `ch10-perform-continue.svg` | perform hands the rest of the computation to the handler |
| 10 | `ch10-sensor-rooms.svg` | Where the readings fall |
| 10 | `ch10-task-states.svg` | The life of a task |
| 10 | `ch10-threads-queue.svg` | The ready queue decides the order |
| 11 | `ch11-datalog-rounds.svg` | What each round fires: naive against semi-naive |
| 11 | `ch11-delta-join.svg` | The change of a join: a product rule with its corner |
| 11 | `ch11-pull-out-step.svg` | Associativity rewrites the context, not the focus |
| 11 | `ch11-signal-cutoff.svg` | A cutoff stops a change that changes nothing |
| 11 | `ch11-zipper-location.svg` | A location: the focused subtree and the way back |
| 12 | `ch12-events-behaviors.svg` | An event occurs at instants; a behavior has a value at every time |
| 12 | `ch12-sampled-streams.svg` | Three behaviors over one sampled input |
| 12 | `ch12-staged-script.svg` | A staged script takes only the input it is waiting for |
| 12 | `ch12-tick-update-cycle.svg` | Why the game node depends on the tick |
| 12 | `ch12-wired-game.svg` | The game as a wiring diagram |
| 13 | `ch13-concept-lattice.svg` | The six concepts of the animal table |
| 13 | `ch13-fold-square.svg` | A fold commutes with the constructors |
| 13 | `ch13-kleisli-compose.svg` | Composing two functions that return lists |
| 13 | `ch13-lens-focus-context.svg` | A lens: split into focus and context, then put back |
| 13 | `ch13-naturality-squares.svg` | One square commutes, the other does not |
| 13 | `ch13-pipeline-graph.svg` | A pipeline is a path through the typed graph |
| 13 | `ch13-rounding-adjoints.svg` | Rounding 3.7: which side is adjoint to the embedding? |
| 13 | `ch13-three-categories.svg` | Three categories from this book |

## Proposed scene illustrations

These are briefs for painted scenes inside the chapters, in the style of the
chapter openers: a camel in a storybook setting acting out the idea, with no
text or labels in the picture. None has been generated. Each names where the
scene would go.

| Chapter | Placement | Scene |
|---|---|---|
| 1 | Reasoning by cases | A camel at a fork in a trail; both paths wind around a rock and arrive at the same well. |
| 1 | Functions as implications | A camel hands a sealed letter through a gatehouse window and receives a key in exchange. |
| 2 | Types as polynomials | A camel sorts beads: one tray holds every pairing in a grid, another holds two kinds in a single row. |
| 2 | Differentiating types | A camel holds one tile lifted from a mosaic wall; the gap and everything around it stay in place. |
| 3 | Tail calls | Two camels cross the same dunes: one climbs a growing staircase of crates to deliver on the way back, the other walks level with one saddlebag that fills as it goes. |
| 3 | Defunctionalization | A camel at a caravanserai desk takes sealed scrolls off a spike one at a time and sorts them into three differently shaped boxes. |
| 4 | Modules and interfaces | A camel serves customers through a shuttered window with five differently shaped slots; behind it the storeroom is a pile on one side and neat shelves on the other. |
| 4 | Red-black trees | A camel gardener prunes a lopsided tree hung with red and black lanterns, turning a branch so both sides hang level. |
| 5 | Church numerals | A camel crosses a stream on identical stepping stones; a second camel sets off one stone late and arrives one stone short. |
| 5 | Looping recursion | A camel at a fork breaks the seal on one of two scrolls; behind it another camel has unrolled both, and one runs off over the horizon. |
| 6 | Honey Islands | A camel beekeeper holds a honeycomb frame to a lantern; a few cells are scooped dark, leaving three golden clusters. |
| 6 | Countdown | A camel at a branching desert trail; small cairns mark the abandoned paths, one trail leads to an oasis. |
| 7 | Recursive modules | A camel on a quay splices two ropes from different ships into one loop around a bollard. |
| 7 | Dynamic code loading | At a caravanserai a camel slides a new drawer of spices into a merchant's cabinet while customers are still being served. |
| 8 | Sharing and retention | A camel hauls a bucket up a well for every cup; beside it another fills a row of jars once and serves from them, the jars crowding the courtyard. |
| 8 | Pretty printing | A caravan passes parcels down a line at a river crossing; one camel holds an armful while it waits to learn how long the bundle is. |
| 9 | Backtracking | A camel at a fork in a canyon with three ghost camels: one walks every path, one stops at the first oasis, one tallies oases on an abacus. |
| 9 | Monad transformers | Two camels at a fork each carry their own ledger; at a third fork a single shared ledger is nailed to the signpost. |
| 10 | One-shot continuations | A camel frozen mid-stride on a rope bridge; a stationmaster at the bridgehead holds the single rope that keeps it up, with one empty hook beside him. |
| 10 | Particle filters | A caravan of identical camels sets out across forking paths; some fade to outlines, those nearing an oasis split into twins. |
| 11 | Incremental computing | A camel replaces one tile in a mosaic path; only the lanterns along the way from that tile to the gate relight. |
| 12 | Direct control with effects | A camel puppeteer holds one marionette paused mid-step by a single string, with scissors and a coiled string on the bench. |
| 13 | Algebras and folds | A camel at a loom unravels a patterned ribbon bead by bead into several different jars, the same ribbon feeding every jar. |
| 13 | Galois connections | A camel on a pier between a river and a staircase lifts a floating lantern to the nearest step above the waterline. |
