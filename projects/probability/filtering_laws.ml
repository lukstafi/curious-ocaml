(* Laws for the filtering library: the particle filter against the
   exact forward algorithm on the corridor model, likelihood
   weighting on the same model, effective sample sizes, log-domain
   weights, and the cost of resampling when it is not needed. All
   sampling runs use fixed seeds; tolerances are stated next to
   each assertion. *)
open Probability
open Filtering

let probability value dist =
  Option.value (List.assoc_opt value dist) ~default:0.0

(* The largest difference over all values. *)
let max_error estimate exact =
  List.fold_left (fun acc (v, p) ->
    Float.max acc (abs_float (probability v estimate -. p)))
    0.0 exact

let exact readings =
  Hmm.forward Hmm.corridor readings
  |> Array.to_list |> List.mapi (fun cell p -> (cell, p))

let corridor readings = Hmm.model Hmm.corridor readings

let close ?(tolerance = 1e-9) x y = abs_float (x -. y) < tolerance

(* The forward algorithm. *)
let () =
  (* No readings: the uniform start. *)
  List.iter (fun (_, p) -> assert (close p (1.0 /. 6.0)))
    (exact []);
  (* It agrees with enumeration of the model on a short prefix. *)
  List.iter (fun k ->
    let readings = Hmm.prefix k Hmm.readings in
    let enumerated = Enumerate.infer (corridor readings) in
    List.iter (fun (cell, p) ->
      assert (close (probability cell enumerated) p))
      (exact readings))
    [1; 2; 4];
  (* The answer after forty readings, used by the chapter. *)
  let final = exact Hmm.readings in
  assert (close ~tolerance:5e-5 (probability 0 final) 0.7108);
  assert (close ~tolerance:5e-5 (probability 4 final) 0.1020);
  List.iter (fun (_, p) -> assert (p >= 0.0)) final;
  assert (close (List.fold_left (fun a (_, p) -> a +. p) 0.0 final)
            1.0)

(* Tracked.run is GParticleFilter.infer with measurements. *)
let () =
  let model = corridor Hmm.readings in
  List.iter (fun resample_threshold ->
    Random.init 7;
    let ours = (Tracked.run ~n:300 ~resample_threshold model) in
    Random.init 7;
    let original =
      GParticleFilter.infer ~n:300 ~resample_threshold model in
    assert (List.length ours.posterior = List.length original);
    List.iter (fun (cell, p) ->
      let q = probability cell original in
      assert (close ~tolerance:1e-12 q p))
      ours.posterior)
    [0.0; 0.5; 1.0]

(* Filter against weighting, 1000 particles, seeds 1 to 10. The
   filter is within 0.1 of the exact answer on every seed and 0.04
   on average; weighting is worse on every seed and off by more
   than 0.3 on average. The filter's effective sample size,
   measured before each resampling, never falls below 15% of the
   particles; weighting ends below 0.5%. *)
let () =
  let model = corridor Hmm.readings in
  let reference = exact Hmm.readings in
  let seeds = List.init 10 (fun i -> i + 1) in
  let errors = List.map (fun seed ->
    Random.init seed;
    let filter = Tracked.run ~n:1000 model in
    Random.init seed;
    let weighting =
      Tracked.run ~n:1000 ~resample_threshold:0.0 model in
    let e_filter = max_error filter.posterior reference in
    let e_weighting = max_error weighting.posterior reference in
    assert (e_filter < 0.1);
    assert (e_weighting > e_filter);
    List.iter (fun e -> assert (e >= 0.15))
      (Tracked.ess_by_time filter);
    let last = List.nth (Tracked.ess_by_time weighting) 40 in
    assert (last < 0.005);
    assert (weighting.resamplings = 0);
    assert (filter.resamplings > 20);
    (e_filter, e_weighting)) seeds in
  let mean f =
    List.fold_left (fun a x -> a +. f x) 0.0 errors /. 10.0 in
  assert (mean fst < 0.04);
  assert (mean snd > 0.3)

(* The run drawn in chapter10/figures.py (ch10-ess-over-time) and
   printed in Section 10.16: seed 2024, 1000 particles, effective
   number of particles after t = 0 .. 40 readings, to one
   decimal. *)
let filter_ess_2024 = [|
  1000.0; 325.8; 351.1; 487.1; 410.1; 507.1; 187.2; 306.8; 295.3;
  291.4; 346.9; 297.2; 308.4; 318.5; 453.7; 417.8; 403.9; 400.1;
  400.9; 294.8; 295.6; 428.6; 341.3; 346.9; 349.7; 310.9; 336.7;
  486.3; 407.0; 394.1; 361.7; 705.7; 297.4; 301.5; 445.0; 586.7;
  659.8; 234.6; 359.5; 290.9; 338.7 |]
let weighting_ess_2024 = [|
  1000.0; 325.8; 104.0; 45.9; 15.7; 7.6; 14.3; 4.8; 5.6; 8.7; 2.9;
  4.0; 5.6; 10.2; 5.1; 2.7; 3.2; 4.1; 2.3; 2.4; 2.4; 3.0; 3.3; 5.2;
  2.6; 3.4; 4.2; 5.9; 2.2; 2.8; 4.4; 5.3; 2.0; 2.3; 3.4; 1.4; 1.5;
  2.1; 3.6; 5.0; 6.4 |]

let () =
  let model = corridor Hmm.readings in
  let pinned expected report =
    let measured = Array.of_list (Tracked.ess_by_time report) in
    assert (Array.length measured = 41);
    Array.iteri (fun t e ->
      assert (close ~tolerance:0.051 (1000.0 *. measured.(t)) e))
      expected in
  Random.init 2024;
  pinned filter_ess_2024 (Tracked.run ~n:1000 model);
  Random.init 2024;
  pinned weighting_ess_2024
    (Tracked.run ~n:1000 ~resample_threshold:0.0 model)

(* Log-domain weights. Where plain weights do not underflow, the
   two versions make the same draws and agree to rounding. On the
   400 readings every plain weight is zero and GImportance has no
   answer; the log version still gives a distribution, but it rests
   on a single run. *)
let () =
  List.iter (fun readings ->
    let model = corridor readings in
    Random.init 2024;
    let plain = GImportance.infer ~samples:1000 model in
    Random.init 2024;
    let logs = Log_weights.infer ~samples:1000 model in
    assert (plain <> []);
    List.iter (fun (cell, p) ->
      assert (close ~tolerance:1e-9 (probability cell plain) p))
      logs)
    [Hmm.readings; Hmm.prefix 200 Hmm.long_readings];
  let model = corridor Hmm.long_readings in
  Random.init 2024;
  let runs = Log_weights.runs ~samples:1000 model in
  List.iter (fun (_, l) -> assert (exp l = 0.0)) runs;
  Random.init 2024;
  assert (GImportance.infer ~samples:1000 model = []);
  let answer = Log_weights.normalize runs in
  let total = List.fold_left (fun a (_, p) -> a +. p) 0.0 answer in
  assert (close total 1.0);
  let size =
    Log_weights.effective_sample_size (List.map snd runs) in
  assert (size *. 1000.0 < 1.01);
  (* Other seeds pick other runs, and not always the same cell. *)
  let picked seed =
    Random.init seed;
    Log_weights.infer ~samples:1000 model
    |> List.find (fun (_, p) -> p > 0.99) |> fst in
  let cells = List.sort_uniq compare (List.map picked [1; 2; 3]) in
  assert (List.length cells > 1);
  (* The filter, with plain weights, on the same 400 readings. Its
     average weight estimates P(readings), about exp (-438). *)
  let evidence = Hmm.log_evidence Hmm.corridor Hmm.long_readings in
  assert (-440.0 < evidence && evidence < -436.0);
  assert (close (Hmm.log_evidence Hmm.corridor []) 0.0);
  (* Impossible readings have probability zero at any position, not
     an undefined one: the logarithm is minus infinity, not NaN. *)
  let stuck = {
    Hmm.states = 1; moves = (fun _ -> [0]);
    likelihood = (fun _ seen -> if seen then 1.0 else 0.0) } in
  assert (Hmm.log_evidence stuck [true; true] = 0.0);
  List.iter (fun readings ->
    assert (Hmm.log_evidence stuck readings = neg_infinity))
    [[false]; [false; true]; [true; false]; [true; false; true]];
  assert (try ignore (Hmm.forward stuck [false; true]); false
          with Invalid_argument _ -> true);
  Random.init 2024;
  let filtered = Tracked.run ~n:200 model in
  assert (max_error filtered.posterior (exact Hmm.long_readings)
          < 0.15);
  (* Log weights of zero likelihoods. *)
  let impossible () = GProb.observe 0.0; true in
  assert (Log_weights.infer ~samples:10 impossible = []);
  assert (Log_weights.effective_sample_size [neg_infinity] = 0.0)

(* The cost side, on the two-outcome model with posterior 0.8. The
   one observation comes after the first draw and before the last,
   and no evidence follows it. Resampling there (threshold 0.8)
   cannot help and only adds noise: over 200 seeds, the spread of
   the estimate grows by more than half. The default threshold 0.5
   does not resample, since the effective size is about 0.735. *)
let observed () =
  let b = GProb.choose [false; true] in
  GProb.observe (if b then 0.8 else 0.2);
  ignore (GProb.choose [0; 1]);
  b

let spread ~n resample_threshold =
  let estimates = List.init 200 (fun s ->
    Random.init (1000 + s);
    let r = Tracked.run ~n ~resample_threshold observed in
    (r.resamplings, probability true r.posterior)) in
  let ps = List.map snd estimates in
  let mean = List.fold_left (+.) 0.0 ps /. 200.0 in
  let var = List.fold_left (fun a p -> a +. (p -. mean) ** 2.0)
      0.0 ps /. 200.0 in
  (List.map fst estimates, mean, sqrt var)

let () =
  let (never, m0, sd0) = spread ~n:1000 0.0 in
  let (default, _, sd5) = spread ~n:1000 0.5 in
  let (once, m8, sd8) = spread ~n:1000 0.8 in
  List.iter (fun r -> assert (r = 0)) (never @ default);
  List.iter (fun r -> assert (r = 1)) once;
  assert (sd5 = sd0);
  assert (close ~tolerance:0.003 m0 0.8);
  assert (close ~tolerance:0.003 m8 0.8);
  assert (sd8 > 1.5 *. sd0)
