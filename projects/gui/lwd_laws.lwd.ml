(* Chapters 11 and 12's Lwd code run against the real library, without a
   display. Run by [dune runtest] when lwd is installed. *)
open Display

let fails_with_invalid_arg f =
  try ignore (f ()); false with Invalid_argument _ -> true

(* Section 11.3: the sum example. Its own assertion ran when the
   module was initialized. The root keeps following the
   variables. *)
let () =
  assert (Lwd_intro.now () = 43);
  Lwd.set Lwd_intro.b 0;
  assert (Lwd.peek Lwd_intro.b = 0);  (* peek reads the variable *)
  assert (Lwd_intro.now () = 11)

(* Claims of Sections 11.3 and 12.7 about the library. *)
let () =
  (* No cutoff: setting a variable invalidates its dependents even
     when the value is the one it already holds, and a recomputed
     node invalidates its own dependents whatever it returns. *)
  let runs = ref [] in
  let log name x = runs := name :: !runs; x in
  let seen () = let names = List.rev !runs in runs := []; names in
  let v = Lwd.var 6 in
  let half =
    Lwd.map (Lwd.get v) ~f:(fun x -> log "half" (x / 2)) in
  let next = Lwd.map half ~f:(fun x -> log "next" (x + 1)) in
  let root = Lwd.observe next in
  assert (Lwd.quick_sample root = 4 && seen () = ["half"; "next"]);
  assert (Lwd.quick_sample root = 4 && seen () = []);  (* cached *)
  Lwd.set v 6;                         (* the same value *)
  assert (Lwd.is_damaged root);        (* invalidated eagerly *)
  assert (seen () = []);               (* ...and not recomputed *)
  assert (Lwd.quick_sample root = 4 && seen () = ["half"; "next"]);
  Lwd.set v 7;                         (* half stays 3 *)
  assert (Lwd.quick_sample root = 4 && seen () = ["half"; "next"]);
  (* peek reads a variable without sampling or tracking. *)
  Lwd.set v 20;
  assert (Lwd.peek v = 20 && seen () = []);
  (* Liveness: a primitive is acquired when a root first reaches it
     and released by quick_release. *)
  let acquired = ref 0 and released = ref 0 in
  let prim =
    Lwd.prim ~acquire:(fun _ -> incr acquired; "resource")
      ~release:(fun _ _ -> incr released) in
  let doc = Lwd.map (Lwd.get_prim prim) ~f:String.length in
  let root = Lwd.observe doc in
  assert (!acquired = 0);
  assert (Lwd.quick_sample root = 8);
  assert (Lwd.quick_sample root = 8);
  assert (!acquired = 1 && !released = 0);
  Lwd.quick_release root;
  assert (!acquired = 1 && !released = 1);
  Lwd.quick_release root;              (* twice is safe *)
  assert (!released = 1)

(* Section 12.4: the FRP wrappers, the input variables, a pulse. *)
let () =
  let open Lwd_frp in
  let sample doc =
    let root = Lwd.observe doc in
    let value = Lwd.quick_sample root in
    Lwd.quick_release root; value in
  let e = Lwd.var None in
  let doubled = LwdFrp.mapE (Lwd.get e) ~f:(fun x -> 2 * x) in
  let even =
    LwdFrp.filterE (Lwd.get e)
      ~f:(fun x -> if x mod 2 = 0 then Some x else None) in
  let merged = LwdFrp.mergeE even (LwdFrp.returnB (Some 0)) in
  let both = LwdFrp.mapB2 doubled merged ~f:(fun a b -> a, b) in
  assert (sample both = (None, Some 0));
  Lwd.set e (Some 3);
  assert (sample both = (Some 6, Some 0));
  Lwd.set e (Some 4);
  assert (sample both = (Some 8, Some 4));
  assert (sample (LwdFrp.mapB (LwdFrp.returnB 20) ~f:succ) = 21);
  (* Inputs set in one step are seen together by one sample. *)
  let position =
    Lwd.observe (Lwd.pair (Lwd.pair mouse_x mouse_y) time_b) in
  assert (Lwd.quick_sample position = ((0, 0), 0.));
  Lwd.set mouse_v (30, 40); Lwd.set time_v 1.;
  assert (Lwd.quick_sample position = ((30, 40), 1.));
  (* A pulse lasts for the step in which the host holds it. *)
  let clicks = Lwd.observe click_e in
  assert (Lwd.quick_sample clicks = None);
  Lwd.set click_v (Some ());
  assert (Lwd.quick_sample clicks = Some ());
  Lwd.set click_v None;
  assert (Lwd.quick_sample clicks = None)

(* Section 12.4: the stateful combinators and the logical tick. *)
let () =
  let open Lwd_frp in
  (* step holds the latest occurrence. *)
  let e = Lwd.var None in
  let held = Lwd.observe (step 0 (Lwd.get e)) in
  assert (Lwd.quick_sample held = 0);
  Lwd.set e (Some 5);
  assert (Lwd.quick_sample held = 5);
  Lwd.set e None;
  assert (Lwd.quick_sample held = 5);
  Lwd.set e (Some 7);
  assert (Lwd.quick_sample held = 7);
  (* rising_edge with a tick: the test of the chapter's Signal
     version, on Lwd. *)
  let b = Lwd.var false and tick = Lwd.var 0 in
  let edge =
    Lwd.observe (rising_edge ~tick:(Lwd.get tick) (Lwd.get b)) in
  let at t value =
    Lwd.set tick t; Lwd.set b value; Lwd.quick_sample edge in
  assert (at 1 true = Some ());        (* the edge *)
  assert (Lwd.quick_sample edge = Some ());  (* same tick: same *)
  assert (at 2 true = None);           (* new tick, b unchanged *)
  assert (at 3 false = None);
  assert (at 4 true = Some ());        (* false -> true again *)
  (* A new tick alone invalidates the edge: the host does not touch
     the Boolean source at all. *)
  Lwd.set tick 5;
  assert (Lwd.quick_sample edge = None);
  (* Without a tick the occurrence outlives its step: while nobody
     sets b, the node keeps its cached Some (). *)
  let b = Lwd.var false in
  let stale =
    Lwd.observe (rising_edge ~tick:(Lwd.return 0) (Lwd.get b)) in
  assert (Lwd.quick_sample stale = None);
  Lwd.set b true;
  assert (Lwd.quick_sample stale = Some ());
  assert (Lwd.quick_sample stale = Some ());  (* later: wrong *)
  (* integral accumulates dt * v at every change of the time. *)
  let v = Lwd.var 2. and t = Lwd.var 0. in
  let area = Lwd.observe (integral (Lwd.get v) (Lwd.get t)) in
  assert (Lwd.quick_sample area = 0.);
  Lwd.set t 1.;
  assert (Lwd.quick_sample area = 2.);
  assert (Lwd.quick_sample area = 2.);  (* sampling is not time *)
  Lwd.set v 3.; Lwd.set t 3.;
  assert (Lwd.quick_sample area = 8.)

let seeded_traces f =
  let rng = Random.State.make [|2026; 10|] in
  for _ = 1 to 100 do
    f (List.init 30 (fun _ ->
      {Game.move = Random.State.int rng 3 - 1}))
  done

(* Sections 12.4 and 12.6: the Lwd game node against the trace. *)
let () =
  let module G = Lwd_game.Make () in
  assert (Lwd.quick_sample G.root = (Game.initial, []));
  let trace = List.map G.advance Game.recorded in
  assert (trace = Game.through_stream Game.recorded);
  assert (List.map (fun (s, _) -> s.Game.x, s.Game.y) trace
          = Game.expected_positions);
  assert (List.filter_map (fun (s, events) ->
            if events = [] then None
            else Some (s.Game.tick, events)) trace
          = [2, [Game.Paddle]; 5, [Game.Wall];
             8, [Game.Ceiling]; 14, [Game.Miss]]);
  (* Sampling again within a tick returns the cached snapshot and
     does not advance the game. *)
  let module G = Lwd_game.Make () in
  let first = G.advance {Game.move = 1} in
  assert (Lwd.quick_sample G.root == first);
  assert (Lwd.quick_sample G.root == first);
  (* The same input at a new tick: the game moves on. *)
  let second = G.advance {Game.move = 1} in
  assert (snd second = [Game.Paddle]);
  let poll = Game.consumer () in
  assert (poll (Lwd.quick_sample G.root) = [Game.Paddle]);
  assert (poll (Lwd.quick_sample G.root) = []);
  (* A tick that was never sampled is detected at the next one. *)
  Lwd.set G.tick_v (Lwd.peek G.tick_v + 1);
  Lwd.set G.tick_v (Lwd.peek G.tick_v + 1);
  assert (fails_with_invalid_arg
            (fun () -> Lwd.quick_sample G.root));
  (* One hundred seeded traces, a fresh game for each. *)
  seeded_traces (fun inputs ->
    let module G = Lwd_game.Make () in
    assert (List.map G.advance inputs
            = Game.through_stream inputs))

(* Sections 12.6 and 12.7: lwd_driver and the Lwd scene graph. *)
let () =
  let through inputs =
    let module G = Lwd_game.Make () in
    let driver = G.lwd_driver in
    Fun.protect ~finally:driver.close
      (fun () -> List.map driver.advance inputs) in
  assert (through Game.recorded
          = Game.through_stream Game.recorded);
  seeded_traces (fun inputs ->
    assert (through inputs = Game.through_stream inputs));
  let module G = Lwd_game.Make () in
  let parts () =
    match Lwd.quick_sample G.scene_root with
    | Group [walls; paddle; ball] -> walls, paddle, ball
    | _ -> assert false in
  let walls0, paddle0, ball0 = parts () in
  assert (Group [walls0; paddle0; ball0]
          = scene_of_state ~w:660 ~h:420 Game.initial);
  (* A tick with the paddle at rest. Lwd has no cutoff: the paddle
     is built again, an equal value at a new address, although the
     projected position is the same. The walls do not depend on the
     snapshot and are not rebuilt. *)
  let state, _ = G.lwd_driver.advance {Game.move = 0} in
  let walls1, paddle1, ball1 = parts () in
  assert (walls1 == walls0);
  assert (paddle1 = paddle0 && paddle1 != paddle0);
  assert (ball1 <> ball0);
  assert (Group [walls1; paddle1; ball1]
          = scene_of_state ~w:660 ~h:420 state);
  (* Sampling again rebuilds nothing. *)
  let walls2, paddle2, ball2 = parts () in
  assert (walls2 == walls1 && paddle2 == paddle1);
  assert (ball2 == ball1);
  (* A resize rebuilds every part and does not advance the game. *)
  Lwd.set G.size_v (800, 600);
  let walls3, _, _ = parts () in
  assert (walls3 = walls_scene ~w:800 ~h:600);
  assert (Lwd.quick_sample G.root == Lwd.quick_sample G.root);
  assert (fst (Lwd.quick_sample G.root) = state);
  (* Closing releases both roots; it may be repeated. *)
  G.lwd_driver.close (); G.lwd_driver.close ();
  assert (Lwd.is_damaged G.root && Lwd.is_damaged G.scene_root)
