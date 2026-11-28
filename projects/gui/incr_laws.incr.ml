(* Chapters 11 and 12's Incremental code run against the real library. Run
   by [dune runtest] when incremental is installed. *)
open Display

(* Section 11.3: the sum example. Its own assertion ran when the
   module was initialized. *)
let () =
  let open Incr_intro in
  assert (now () = 43);
  Incr.Var.set b 0;
  (* Not yet stabilized: reading the observer is only a read. *)
  assert (Incr.Observer.value_exn obs = 43);
  assert (now () = 11)

(* Section 11.3: every node has a cutoff, by default physical
   equality. *)
let () =
  let module Incr = Incremental.Make () in
  let runs = ref [] in
  let log name x = runs := name :: !runs; x in
  let seen () = let names = List.rev !runs in runs := []; names in
  let all = ["half"; "next"; "pair"; "sum"] in
  let v = Incr.Var.create 6 in
  let half =
    Incr.map (Incr.Var.watch v) ~f:(fun x -> log "half" (x / 2)) in
  let next = Incr.map half ~f:(fun x -> log "next" (x + 1)) in
  let pair = Incr.map half ~f:(fun x -> log "pair" (x, x)) in
  let sum = Incr.map pair ~f:(fun (x, y) -> log "sum" (x + y)) in
  assert (Incr.Cutoff.equal (Incr.get_cutoff half)
            Incr.Cutoff.phys_equal);
  let next_o = Incr.observe next and sum_o = Incr.observe sum in
  Incr.stabilize ();
  assert (Incr.Observer.value_exn next_o = 4);
  assert (Incr.Observer.value_exn sum_o = 6);
  assert (List.sort compare (seen ()) = all);
  Incr.stabilize ();
  assert (seen () = []);
  (* 7 / 2 is 3 again: half runs and the change stops there. *)
  Incr.Var.set v 7;
  Incr.stabilize ();
  assert (seen () = ["half"]);
  (* Setting a variable to its own value recomputes nothing. *)
  Incr.Var.set v 7;
  Incr.stabilize ();
  assert (seen () = []);
  (* 8 / 2 is 4: everything above runs. *)
  Incr.Var.set v 8;
  Incr.stabilize ();
  assert (List.sort compare (seen ()) = all);
  (* Physical equality does not stop a freshly allocated value that
     is structurally the same... *)
  let w = Incr.Var.create 1 in
  let boxed =
    Incr.map (Incr.Var.watch w)
      ~f:(fun x -> log "boxed" (abs x, 0)) in
  let above = Incr.map boxed ~f:(fun (x, _) -> log "above" x) in
  let above_o = Incr.observe above in
  Incr.stabilize ();
  assert (Incr.Observer.value_exn above_o = 1);
  assert (seen () = ["boxed"; "above"]);
  Incr.Var.set w (-1);
  Incr.stabilize ();
  assert (seen () = ["boxed"; "above"]);
  (* ...until the node is given a structural cutoff. *)
  Incr.set_cutoff boxed (Incr.Cutoff.of_equal ( = ));
  Incr.Var.set w 1;
  Incr.stabilize ();
  assert (seen () = ["boxed"])

let seeded_traces f =
  let rng = Random.State.make [|2026; 10|] in
  for _ = 1 to 100 do
    f (List.init 30 (fun _ ->
      {Game.move = Random.State.int rng 3 - 1}))
  done

(* The game node on Incremental against the shared trace. *)
let () =
  let through inputs =
    let module G = Incr_game.Make () in
    let driver = G.incr_driver in
    Fun.protect ~finally:driver.close
      (fun () -> List.map driver.advance inputs) in
  let trace = through Game.recorded in
  assert (trace = Game.through_stream Game.recorded);
  assert (List.map (fun (s, _) -> s.Game.x, s.Game.y) trace
          = Game.expected_positions);
  seeded_traces (fun inputs ->
    assert (through inputs = Game.through_stream inputs));
  (* Reading the observer again is only a read. *)
  let module G = Incr_game.Make () in
  let first = G.advance {Game.move = 1} in
  G.Incr.stabilize ();
  assert (G.Incr.Observer.value_exn G.snapshot_o == first);
  assert (snd (G.advance {Game.move = 1}) = [Game.Paddle])

(* Section 12.7: which parts of the scene are rebuilt. *)
let () =
  let idle = {Game.move = 0} in
  (* Default cutoffs only. *)
  let module G = Incr_game.Make () in
  let counts () = !G.walls_built, !G.paddle_built, !G.ball_built in
  assert (G.scene () = scene_of_state ~w:660 ~h:420 Game.initial);
  assert (counts () = (1, 1, 1));
  let last =
    List.fold_left (fun _ input -> G.advance input)
      (Game.initial, []) Game.recorded in
  assert (G.scene () = scene_of_state ~w:660 ~h:420 (fst last));
  (* The paddle input is nonzero three times: physical equality on
     the integer position stops the other eleven ticks. The ball
     moves at every tick of this trace. *)
  assert (counts () = (1, 4, 15));
  (* The game is lost and the ball rests. The pair of its
     coordinates is allocated again, so the ball is rebuilt. *)
  ignore (G.advance idle);
  assert (counts () = (1, 4, 16));
  (* A resize rebuilds every part once, within the next tick. *)
  G.Incr.Var.set G.size_v (800, 600);
  let state, _ = G.advance idle in
  assert (G.scene () = scene_of_state ~w:800 ~h:600 state);
  assert (counts () = (2, 5, 17));
  (* With a structural cutoff on the ball's coordinates the counts
     are those of Chapter 12's Signal graph with cutoff nodes. *)
  let module G = Incr_game.Make () in
  let counts () = !G.walls_built, !G.paddle_built, !G.ball_built in
  G.compare_ball_structurally ();
  ignore (G.scene ());
  List.iter (fun input -> ignore (G.advance input)) Game.recorded;
  assert (counts () = (1, 4, 15));
  ignore (G.advance idle);
  assert (counts () = (1, 4, 15));
  G.Incr.Var.set G.size_v (800, 600);
  ignore (G.scene ());
  assert (counts () = (2, 5, 16))
