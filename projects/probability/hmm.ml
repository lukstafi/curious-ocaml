(* A finite hidden-Markov model as a typed probabilistic program,
   with the forward algorithm as its exact reference. *)
open Probability

(* $MDX part-begin=spec *)
type 'obs t = {
  states : int;                 (* hidden states: 0 .. states-1 *)
  moves : int -> int list;      (* equally likely next states *)
  likelihood : int -> 'obs -> float;   (* P(reading | state) *)
}
(* $MDX part-end *)

(* $MDX part-begin=model *)
(* The hidden state after the last observation. *)
let model hmm observations () =
  let start = GProb.choose (List.init hmm.states Fun.id) in
  List.fold_left (fun state observation ->
    let state = GProb.choose (hmm.moves state) in
    GProb.observe (hmm.likelihood state observation);
    state) start observations
(* $MDX part-end *)

(* $MDX part-begin=forward *)
(* P(state after the last observation | all observations), exactly.
   The belief is rescaled at every step, so it never underflows. *)
let forward hmm observations =
  let scale belief =
    let total = Array.fold_left (+.) 0.0 belief in
    if total <= 0.0 then invalid_arg "forward: zero likelihood";
    Array.map (fun p -> p /. total) belief in
  let step belief observation =
    let next = Array.make hmm.states 0.0 in
    Array.iteri (fun state p ->                  (* predict *)
      let successors = hmm.moves state in
      let share = p /. float_of_int (List.length successors) in
      List.iter (fun s -> next.(s) <- next.(s) +. share)
        successors)
      belief;
    scale (Array.mapi (fun state p ->            (* update *)
      p *. hmm.likelihood state observation) next) in
  let uniform = 1.0 /. float_of_int hmm.states in
  List.fold_left step (Array.make hmm.states uniform) observations
(* $MDX part-end *)

(* The logarithm of P(all observations): the sum of the logarithms
   of the totals that [forward] divides by. Observations that
   cannot occur together have probability zero: the result is then
   [neg_infinity], where [forward] has no belief to return. *)
let log_evidence hmm observations =
  let step (belief, acc) observation =
    if acc = neg_infinity then (belief, acc) else
    let next = Array.make hmm.states 0.0 in
    Array.iteri (fun state p ->
      let successors = hmm.moves state in
      let share = p /. float_of_int (List.length successors) in
      List.iter (fun s -> next.(s) <- next.(s) +. share)
        successors)
      belief;
    let joint = Array.mapi (fun state p ->
      p *. hmm.likelihood state observation) next in
    let total = Array.fold_left (+.) 0.0 joint in
    if total <= 0.0 then (belief, neg_infinity) else
    (Array.map (fun p -> p /. total) joint, acc +. log total) in
  let uniform = 1.0 /. float_of_int hmm.states in
  snd (List.fold_left step
         (Array.make hmm.states uniform, 0.0) observations)

(* $MDX part-begin=corridor *)
let cells = 6

(* A robot in a circular corridor of six cells. At each step it
   stays (probability 1/2) or moves to a neighbouring cell (1/4
   each). A sensor reports the right cell with probability 0.7 and
   each of the five wrong cells with probability 0.06. *)
let corridor = {
  states = cells;
  moves = (fun cell ->
    let right = (cell + 1) mod cells in
    let left = (cell + cells - 1) mod cells in
    [cell; cell; right; left]);
  likelihood = (fun cell reading ->
    if reading = cell then 0.7 else 0.06);
}

(* Forty steps of the robot, and what the sensor reported. *)
let path =
  [2; 1; 1; 0; 1; 1; 2; 2; 2; 3; 3; 4; 5; 5; 4; 5; 0; 1; 1; 2;
   2; 3; 3; 4; 3; 3; 3; 2; 3; 4; 4; 4; 4; 4; 4; 4; 5; 0; 0; 0]
let readings =
  [2; 1; 1; 0; 0; 1; 2; 3; 0; 1; 3; 4; 5; 5; 4; 5; 0; 5; 1; 2;
   2; 0; 3; 4; 1; 3; 3; 2; 3; 4; 0; 2; 4; 4; 4; 2; 5; 0; 4; 0]
(* $MDX part-end *)

(* $MDX part-begin=long *)
(* Four hundred readings of a robot that circles steadily. *)
let long_readings = List.init 400 (fun t -> (t / 7) mod cells)
(* $MDX part-end *)

(* The first [n] elements of a list. *)
let rec prefix n = function
  | x :: rest when n > 0 -> x :: prefix (n - 1) rest
  | _ -> []
