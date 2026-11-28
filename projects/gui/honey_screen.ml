(* Chapter 6: a list of colored polygons in a Bogue window.
   [screen_board] builds the window's contents without opening it,
   so bogue_laws.ml can render it off screen. *)

(* $MDX part-begin=screen *)
let screen_board ~w ~h curves =
  let open Bogue in
  let area_widget = Widget.sdl_area ~w ~h () in
  let area = Widget.get_sdl_area area_widget in
  (* The area measures w by h in Bogue's units; on a dense display
     its drawing surface has more pixels than that *)
  let pw, ph = Sdl_area.drawing_size area in
  let px (x, y) = x * pw / w, y * ph / h in
  (* Queue drawing commands for when the area is rendered *)
  (* Draw brown background *)
  Sdl_area.fill_rectangle area
    ~color:(Draw.opaque (Draw.find_color "saddlebrown"))
    ~w:pw ~h:ph (0, 0);
  (* Draw each hexagon as connected line segments *)
  List.iter (fun (points, (r, g, b)) ->
    let color = Draw.opaque (r, g, b) in
    let n = Array.length points in
    for i = 0 to n - 2 do
      Sdl_area.draw_line area ~color ~thick:3
        (px points.(i)) (px points.(i + 1))
    done) curves;
  Main.of_layout (Layout.resident area_widget)

let draw_to_screen ~w ~h curves =
  Bogue.Main.run (screen_board ~w ~h curves)
(* $MDX part-end *)
