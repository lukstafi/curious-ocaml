(* The loop of Probability.GParticleFilter.infer with measurements
   added. It makes the same random draws as the original, so under
   one seed both return the same posterior (filtering_laws.ml
   checks this). *)
open Probability
open GParticleFilter

(* $MDX part-begin=report *)
type 'a report = {
  posterior : ('a * float) list;  (* sorted by value *)
  ess : float list;  (* at each pause, before resampling: effective
                        sample size over the active particles,
                        as a fraction of their number *)
  final_ess : float;    (* the same, for the finished particles *)
  resamplings : int;    (* how many pauses resampled *)
}
(* $MDX part-end *)

let sum = Array.fold_left (+.) 0.0

let posterior finished =
  let total =
    List.fold_left (fun acc (_, w) -> acc +. w) 0.0 finished in
  if total <= 0.0 then []
  else
    List.sort_uniq compare (List.map fst finished)
    |> List.map (fun value ->
         let mass = List.fold_left (fun acc (v, w) ->
           if v = value then acc +. w else acc) 0.0 finished in
         (value, mass /. total))

(* $MDX part-begin=run *)
let run ?(n = 1000) ?(resample_threshold = 0.5) f =
  if n <= 0 then invalid_arg "positive particle count required";
  if not (resample_threshold >= 0.0 && resample_threshold <= 1.0)
  then invalid_arg "resampling threshold in [0,1]";
  let traces = Array.make n [] and weights = Array.make n 1.0 in
  let active = Array.make n true and n_active = ref n in
  let finished = ref [] and ess = ref [] and resamplings = ref 0 in
  while !n_active > 0 do
    (* Advance every active particle to its next fresh draw. *)
    for i = 0 to n - 1 do
      if active.(i) then
        match run_one_step f traces.(i) with
        | Done (result, _, w) ->
            finished := (result, weights.(i) *. w) :: !finished;
            active.(i) <- false;
            decr n_active
        | Paused (trace, w) ->
            traces.(i) <- trace;
            weights.(i) <- weights.(i) *. w
        | Failed ->
            active.(i) <- false;
            decr n_active
    done;
    if !n_active > 0 then begin
      let ids =
        List.filter (fun i -> active.(i)) (List.init n Fun.id)
        |> Array.of_list in
      let ws = Array.map (fun i -> weights.(i)) ids in
      let size = effective_sample_size ws in
      ess := size :: !ess;                       (* measurement *)
      if sum ws > 0.0 && size < resample_threshold then begin
        incr resamplings;                        (* measurement *)
        let m = Array.length ids and mass = sum ws in
        let chosen = resample_indices m ws in
        let copies =
          Array.map (fun j -> traces.(ids.(j))) chosen in
        Array.iteri (fun j i ->
          traces.(i) <- copies.(j);
          weights.(i) <- mass /. float_of_int m) ids
      end
    end
  done;
  let final = Array.of_list (List.map snd !finished) in
  { posterior = posterior !finished;
    ess = List.rev !ess;
    final_ess = effective_sample_size final;
    resamplings = !resamplings }
(* $MDX part-end *)

(* $MDX part-begin=by-time *)
(* For Hmm.model: entry t is the effective sample size once t
   observations have been counted. The first pause follows the draw
   of the start state, the second the first move; neither has seen
   an observation, so the first is dropped. *)
let ess_by_time report = List.tl report.ess @ [report.final_ess]
(* $MDX part-end *)
