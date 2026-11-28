(* Sections 10.7 and 10.10: the paddle game and its scene as Lwd
   graphs. Chapter 10 shows the two marked parts as top-level
   definitions. Here they form the body of a generative functor,
   left unindented, so that the tests can make as many independent
   games as they need: each [Make ()] has its own variables. *)
open Display

module Make () = struct

(* $MDX part-begin=game *)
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
(* $MDX part-end *)

(* $MDX part-begin=scene *)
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
(* $MDX part-end *)

end
