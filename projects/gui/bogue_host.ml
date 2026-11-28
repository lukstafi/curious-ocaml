(* Section 10.10: drawing scenes with Bogue and hosting a driver in
   a window. [bogue_board] builds the window's contents without
   opening it, so bogue_laws.ml can render it off screen. *)
open Display

(* $MDX part-begin=draw *)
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
(* $MDX part-end *)

(* $MDX part-begin=host *)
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
(* $MDX part-end *)
