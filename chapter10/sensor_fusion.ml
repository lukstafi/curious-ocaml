(* Sensor fusion: the model of Chapter 10 under two samplers, next to the
   posterior computed in closed form. *)
open Probability
open Sensor_model

let print_posterior label dist =
  Printf.printf "  %-21s" label;
  List.iter (fun room ->
    let p = Option.value (List.assoc_opt room dist) ~default:0.0 in
    Printf.printf "%s: %.3f  " (show_room room) p) rooms;
  print_newline ()

let test_case name ~observed_x ~observed_y =
  Printf.printf "Reading (%.1f, %.1f), %s:\n" observed_x observed_y name;
  let model () = sensor_fusion ~observed_x ~observed_y in
  print_posterior "Closed form:" (exact_posterior ~observed_x ~observed_y);
  print_posterior "Importance sampling:"
    (GImportance.infer ~samples:50_000 model);
  print_posterior "Particle filter:" (GParticleFilter.infer ~n:20_000 model);
  print_newline ()

let () =
  Random.init 2024;
  print_endline "=== Sensor fusion with typed probabilistic effects ===\n";
  test_case "near the living room" ~observed_x:4.8 ~observed_y:0.2;
  test_case "near the kitchen" ~observed_x:0.1 ~observed_y:(-0.3);
  test_case "between bedroom and bathroom" ~observed_x:2.5 ~observed_y:5.1;
  test_case "center of the house" ~observed_x:2.5 ~observed_y:2.5
