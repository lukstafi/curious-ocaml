(* The sensor-fusion model of Chapter 10, shared by the chapter's
   tests and the sensor_fusion executable. Inference comes from
   projects/probability. *)
open Probability

(* $MDX part-begin=model *)
type room = Kitchen | Living | Bedroom | Bathroom

let rooms = [Kitchen; Living; Bedroom; Bathroom]

let room_center = function
  | Kitchen -> (0.0, 0.0)
  | Living -> (5.0, 0.0)
  | Bedroom -> (0.0, 5.0)
  | Bathroom -> (5.0, 5.0)

let position_sigma = 1.0   (* robot's spread around a center *)
let sensor_sigma = 0.5     (* noise of one sensor reading *)

let sensor_fusion ~observed_x ~observed_y =
  let open GProb in
  (* Prior: the robot is in any room with equal probability. *)
  let room = choose rooms in
  let (cx, cy) = room_center room in
  (* Its true position is scattered around that room's center. *)
  let x = gaussian ~mu:cx ~sigma:position_sigma in
  let y = gaussian ~mu:cy ~sigma:position_sigma in
  (* Each reading is the true coordinate plus sensor noise. *)
  observe (normal_pdf observed_x ~mu:x ~sigma:sensor_sigma);
  observe (normal_pdf observed_y ~mu:y ~sigma:sensor_sigma);
  room
(* $MDX part-end *)

(* $MDX part-begin=exact *)
let exact_posterior ~observed_x ~observed_y =
  let variance = position_sigma ** 2.0 +. sensor_sigma ** 2.0 in
  let sigma = sqrt variance in
  let evidence room =
    let (cx, cy) = room_center room in
    GProb.normal_pdf observed_x ~mu:cx ~sigma
    *. GProb.normal_pdf observed_y ~mu:cy ~sigma in
  let total =
    List.fold_left (fun acc r -> acc +. evidence r) 0.0 rooms in
  List.map (fun r -> (r, evidence r /. total)) rooms
(* $MDX part-end *)

let show_room = function
  | Kitchen -> "Kitchen"
  | Living -> "Living"
  | Bedroom -> "Bedroom"
  | Bathroom -> "Bathroom"
