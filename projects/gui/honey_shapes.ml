(* Chapter 6's draw_honeycomb for the task type of projects/honey,
   so that a compiled program can compute the picture of a board.
   The body is the chapter's, and Chapter 6 checks that the two
   functions return the same polygons. *)
open Honey

let draw_honeycomb ~w ~h n t eaten =
  let i2f = float_of_int in
  let nx = i2f (4 * n + 2) in
  let ny = i2f (3 * n + 2) in
  let radius = min (i2f w /. nx) (i2f h /. ny) in
  let x0 = w / 2 and y0 = h / 2 in
  (* dx, dy: the distance between (x,y) and (x+1,y+1) *)
  let dx = (sqrt 3. /. 2.) *. radius +. 1. in
  let dy = (3. /. 2.) *. radius +. 2. in
  let draw_cell (x, y) =
    (* A closed polygon: 6 points evenly spaced on a circle *)
    Array.init 7
      (fun i ->
        let phi = i2f i *. Float.pi /. 3. in
        x0 + int_of_float (radius *. sin phi +. i2f x *. dx),
        y0 + int_of_float (radius *. cos phi +. i2f y *. dy)) in
  let paint color cells =
    List.map (fun cell -> draw_cell cell, color) cells in
  let kept =
    List.filter (fun cell -> not (List.mem cell eaten)) t.honey in
  let empty =
    List.filter (fun cell -> not (List.mem cell t.honey))
      (board n) in
  paint (255, 255, 0) kept             (* Yellow: honey *)
  @ paint (50, 0, 50) eaten            (* Purple: eaten *)
  @ paint (0, 0, 0) empty              (* Black: initially empty *)

(* The task of Chapter 6's picture: a board of size 2 with six
   cells empty, to be split into 3 islands of 3 cells. *)
let task0 =
  let empty = [2,0; 1,-1; -3,-1; 2,2; -2,2; -4,0] in
  {honey =
     List.filter (fun cell -> not (List.mem cell empty)) (board 2);
   islands = 3; size = 3}
