(* What a display needs from Chapter 12's game: the driver
   interface, scenes as data, and the pointer-to-move adapter.
   Nothing here uses a GUI library, so the module is part of the
   core build. Chapter 12 opens it and shows the marked parts. *)

type snapshot = Game.state * Game.event list

(* $MDX part-begin=driver *)
type driver =
  {advance : Game.input -> snapshot; close : unit -> unit}
(* $MDX part-end *)

(* $MDX part-begin=scene *)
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
(* $MDX part-end *)

(* $MDX part-begin=toward *)
let toward ~target position =
  if target < position then -1
  else if target > position then 1
  else 0

let () =
  assert (List.map (fun t -> toward ~target:t 5) [2; 5; 9]
          = [-1; 0; 1])
(* $MDX part-end *)
