(* The paddle game and its scene on Jane Street's Incremental: the
   counterpart of lwd_game.ml. Chapters 11 and 12 compare the
   engines in prose; incr_laws.ml measures the difference with the
   counters kept here. Each [Make ()] is an independent game with its own
   Incremental state. *)
open Display

module Make () = struct
  module Incr = Incremental.Make ()

  let tick_v = Incr.Var.create 0
  let input_v = Incr.Var.create {Game.move = 0}

  let snapshot_i : snapshot Incr.t =
    let state = ref Game.initial in
    Incr.map2 (Incr.Var.watch tick_v) (Incr.Var.watch input_v)
      ~f:(fun tick input ->
        if tick = 0 then Game.initial, []
        else begin
          if tick <> (!state).Game.tick + 1 then
            invalid_arg "skipped logical tick";
          let (next, _) as snap = Game.step !state input in
          state := next;
          snap
        end)

  let size_v = Incr.Var.create (660, 420)
  let size_i = Incr.Var.watch size_v

  (* How often each part of the scene has been built. *)
  let walls_built = ref 0
  let paddle_built = ref 0
  let ball_built = ref 0

  let walls : scene Incr.t =
    Incr.map size_i ~f:(fun (w, h) ->
      incr walls_built; walls_scene ~w ~h)

  (* An integer projection. The default cutoff of every node is
     physical equality, which for an int is equality: an unchanged
     paddle position stops the propagation here. *)
  let paddle_pos : int Incr.t =
    Incr.map snapshot_i ~f:(fun (s, _) -> s.Game.paddle)

  let paddle : scene Incr.t =
    Incr.map2 size_i paddle_pos ~f:(fun (w, h) p ->
      incr paddle_built; paddle_scene ~w ~h p)

  (* A pair is allocated afresh at every tick, so it is never
     physically equal to the previous one. Without an explicit
     cutoff the ball is rebuilt at every tick, even at rest. *)
  let ball_pos : (int * int) Incr.t =
    Incr.map snapshot_i ~f:(fun (s, _) -> s.Game.x, s.Game.y)

  let compare_ball_structurally () =
    Incr.set_cutoff ball_pos (Incr.Cutoff.of_equal ( = ))

  let ball : scene Incr.t =
    Incr.map2 size_i ball_pos ~f:(fun (w, h) xy ->
      incr ball_built; ball_scene ~w ~h xy)

  let game : scene Incr.t =
    Incr.map3 walls paddle ball ~f:(fun w p b -> Group [w; p; b])

  let snapshot_o = Incr.observe snapshot_i
  let scene_o = Incr.observe game

  (* One update step: set the inputs, advance the tick, stabilize.
     Reading an observer afterwards is only a read. *)
  let advance input =
    Incr.Var.set input_v input;
    Incr.Var.set tick_v (Incr.Var.value tick_v + 1);
    Incr.stabilize ();
    Incr.Observer.value_exn snapshot_o

  let scene () =
    Incr.stabilize ();
    Incr.Observer.value_exn scene_o

  let incr_driver : driver =
    {advance;
     close = (fun () ->
       Incr.Observer.disallow_future_use scene_o;
       Incr.Observer.disallow_future_use snapshot_o)}
end
