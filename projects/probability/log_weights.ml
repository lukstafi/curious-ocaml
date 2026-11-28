(* Likelihood weighting with weights kept as logarithms. It makes
   the same random draws as Probability.GImportance. *)
open Probability

exception Rejected

(* $MDX part-begin=run *)
(* One weighted run; the weight is returned as its logarithm. *)
let run_once : type a. (unit -> a) -> (a * float) option = fun f ->
  let log_weight = ref 0.0 in
  match f () with
  | result -> Some (result, !log_weight)
  | effect (GProb.Choose xs), k ->
      let i = Random.int (List.length xs) in
      Effect.Deep.continue k (List.nth xs i)
  | effect (GProb.Gaussian (mu, sigma)), k ->
      Effect.Deep.continue k (GProb.sample_gaussian ~mu ~sigma)
  | effect (GProb.GObserve w), k ->
      (* log 0.0 is neg_infinity: the run keeps weight zero. *)
      log_weight := !log_weight +. log w;
      Effect.Deep.continue k ()
  | effect GProb.GFail, k -> Effect.Deep.discontinue k Rejected
  | exception Rejected -> None
(* $MDX part-end *)

(* $MDX part-begin=normalize *)
(* Weights relative to the largest one: exp (l -. top) is 1 for the
   best run and cannot overflow. A run becomes 0 here only if it is
   below the best one by a factor smaller than exp (-744.0). *)
let relative logs =
  let top = List.fold_left Float.max neg_infinity logs in
  if top = neg_infinity then List.map (fun _ -> 0.0) logs
  else List.map (fun l -> exp (l -. top)) logs

let normalize weighted =
  let ws = relative (List.map snd weighted) in
  let total = List.fold_left (+.) 0.0 ws in
  if total <= 0.0 then []   (* every run has weight zero *)
  else
    let pairs = List.combine (List.map fst weighted) ws in
    List.sort_uniq compare (List.map fst pairs)
    |> List.map (fun value ->
         let mass = List.fold_left (fun acc (v, w) ->
           if v = value then acc +. w else acc) 0.0 pairs in
         (value, mass /. total))
(* $MDX part-end *)

(* Effective sample size as a fraction of the number of runs. *)
let effective_sample_size logs =
  let ws = relative logs in
  let total = List.fold_left (+.) 0.0 ws in
  let squares =
    List.fold_left (fun acc w -> acc +. w *. w) 0.0 ws in
  if total <= 0.0 then 0.0
  else total *. total /. squares /. float_of_int (List.length ws)

let runs ?(samples = 10_000) f =
  if samples <= 0 then
    invalid_arg "positive sample count required";
  let results = ref [] in
  for _ = 1 to samples do
    match run_once f with
    | None -> ()
    | Some run -> results := run :: !results
  done;
  List.rev !results

let infer ?samples f = normalize (runs ?samples f)
