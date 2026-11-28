(* Core checks, run without any GUI library. *)
open Display

let through (make : unit -> driver) inputs =
  let driver = make () in
  Fun.protect ~finally:driver.close
    (fun () -> List.map driver.advance inputs)

let seeded_traces f =
  let rng = Random.State.make [|2026; 10|] in
  for _ = 1 to 100 do
    f (List.init 30 (fun _ ->
      {Game.move = Random.State.int rng 3 - 1}))
  done

let () =
  (* The project drivers reproduce the reference trace. *)
  let agrees inputs =
    let expected = Game.through_stream inputs in
    through Game_drivers.signal inputs = expected
    && through Game_drivers.effects inputs = expected in
  assert (agrees Game.recorded);
  seeded_traces (fun inputs -> assert (agrees inputs));
  (* Closing the effect driver ends its script, more than once. *)
  let driver = Game_drivers.effects () in
  ignore (driver.advance {Game.move = 0});
  driver.close (); driver.close ();
  assert (try ignore (driver.advance {Game.move = 0}); false
          with Invalid_argument _ -> true);
  (* Scenes are plain data with a bottom-left origin. *)
  assert (paddle_scene ~w:660 ~h:420 5
          = Color ((0, 0, 0), Rect (240, 0, 180, 15)));
  assert (ball_scene ~w:660 ~h:420 (5, 2)
          = Translate (330., 150.,
              Color (red, Circle (0, 0, 20))));
  (match scene_of_state ~w:660 ~h:420 Game.initial with
   | Group [walls; paddle; ball] ->
     assert (walls = walls_scene ~w:660 ~h:420);
     assert (paddle = paddle_scene ~w:660 ~h:420 5);
     assert (ball = ball_scene ~w:660 ~h:420 (5, 2))
   | _ -> assert false);
  (* The picture of Chapter 6's task has one polygon per cell. *)
  let task = Honey_shapes.task0 in
  assert (List.length task.honey = 13);
  (match Honey.optimized task with
   | [] -> assert false
   | eaten :: _ ->
     let shapes =
       Honey_shapes.draw_honeycomb ~w:800 ~h:800 2 task eaten in
     assert (List.length shapes = 19);
     assert (List.for_all (fun (points, _) ->
       Array.length points = 7 && points.(0) = points.(6)
       && Array.for_all (fun (x, y) ->
            0 <= x && x < 800 && 0 <= y && y < 800) points)
       shapes))
