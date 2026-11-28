(* Chapter 6's picture of a Honey Islands solution in a window:

     dune exec projects/gui/honey_window.exe

   The task is the one the chapter draws; the solution is the first
   one found by the project's solver. *)
let () =
  let w = 800 and h = 800 in
  let task = Honey_shapes.task0 in
  match Honey.optimized task with
  | [] -> failwith "no solution"
  | eaten :: _ ->
    Honey_screen.draw_to_screen ~w ~h
      (Honey_shapes.draw_honeycomb ~w ~h 2 task eaten)
