(* What the Signal engine promises, checked on seeded random
   updates. Section 11.3 states the four laws; each block below is
   one of them. *)
let rng = Random.State.make [|2026; 11|]
let pick n = Random.State.int rng n

(* A node that counts its runs and can check its arguments. *)
let counted ?(check = fun _ _ -> ()) f a b =
  let runs = ref 0 in
  runs,
  Signal.map2 (fun x y -> incr runs; check x y; f x y) a b

(* Law 1, no glitches: when a node's function runs, its arguments
   are the values its dependencies have for the current inputs.
   The graph is the diamond b = a + 1, c = a + b, d = b * c, and
   Chapter 11's u = v / w + x * y + z. *)
let () =
  let set_a, a = Signal.var 0 in
  let current = ref 0 in
  let b = Signal.map (fun a -> assert (a = !current); a + 1) a in
  let _, c =
    counted ~check:(fun a b ->
      assert (a = !current && b = a + 1)) ( + ) a b in
  let _, d =
    counted ~check:(fun b c ->
      assert (b = !current + 1 && c = 2 * !current + 1))
      ( * ) b c in
  for _ = 1 to 500 do
    current := pick 6; set_a !current;
    if pick 3 > 0 then
      assert (Signal.sample d
              = (!current + 1) * (2 * !current + 1))
  done

let () =
  let vars = Array.init 5 (fun i -> Signal.var (i + 1)) in
  let now = Array.init 5 (fun i -> i + 1) in
  let get i = snd vars.(i) in
  let v, w, x, y, z = get 0, get 1, get 2, get 3, get 4 in
  let _, n0 =
    counted ~check:(fun a b -> assert (a = now.(0) && b = now.(1)))
      ( / ) v w in
  let _, n1 =
    counted ~check:(fun a b -> assert (a = now.(2) && b = now.(3)))
      ( * ) x y in
  let _, n2 =
    counted ~check:(fun a b ->
      assert (a = now.(0) / now.(1) && b = now.(2) * now.(3)))
      ( + ) n0 n1 in
  let _, u = counted ( + ) n2 z in
  for _ = 1 to 500 do
    (* Change several inputs before one sample. *)
    for _ = 0 to pick 3 do
      let i = pick 5 and value = 1 + pick 4 in
      now.(i) <- value; (fst vars.(i)) value
    done;
    assert (Signal.sample u
            = now.(0) / now.(1) + now.(2) * now.(3) + now.(4))
  done

(* Law 2, at most once: one sample runs each function at most once,
   and only if one of its dependencies was recomputed or set to a
   different value. A shared node with two dependents runs once. *)
let () =
  let set_a, a = Signal.var 0 and set_k, k = Signal.var 0 in
  let shared_runs, shared = counted (fun a () -> a * a) a
      (Signal.return ()) in
  let left_runs, left = counted ( + ) shared k in
  let right_runs, right = counted ( - ) shared k in
  let top_runs, top = counted (fun l r -> (l, r)) left right in
  let all = [shared_runs; left_runs; right_runs; top_runs] in
  let reset () = List.iter (fun r -> r := 0) all in
  let counts () = List.map (fun r -> !r) all in
  ignore (Signal.sample top);
  assert (counts () = [1; 1; 1; 1]);
  let va = ref 0 and vk = ref 0 in
  for _ = 1 to 500 do
    reset ();
    let na = pick 3 and nk = pick 3 in
    let a_changed = na <> !va and k_changed = nk <> !vk in
    va := na; vk := nk; set_a na; set_k nk;
    assert (Signal.sample top = (na * na + nk, na * na - nk));
    let below = a_changed || k_changed in
    assert (counts ()
            = List.map Bool.to_int
                [a_changed; below; below; below]);
    (* A second sample of the same inputs runs nothing. *)
    reset (); ignore (Signal.sample top);
    assert (counts () = [0; 0; 0; 0])
  done

(* Law 3, reachability: a bind node asks only the subgraph chosen
   by the current value. Inputs of the other subgraph may change
   freely: nothing runs, and a function that would fail is not
   called. A subgraph left behind is dropped: changes to its inputs
   no longer reach the bind node or what depends on it. *)
let () =
  let set_x, x = Signal.var 5 in
  let divisions = ref 0 in
  let is_zero = Signal.map (fun x -> x = 0) x in
  let quotient =
    Signal.map (fun x -> incr divisions; 100 / x) x in
  let y =
    Signal.bind is_zero (fun zero ->
      if zero then Signal.return 0 else quotient) in
  for _ = 1 to 200 do
    let value = pick 4 in
    let before = !divisions in
    set_x value;
    assert (Signal.sample y
            = if value = 0 then 0 else 100 / value);
    if value = 0 then assert (!divisions = before)
  done

let () =
  let set_use_a, use_a = Signal.var true in
  let set_a, a = Signal.var 0 and set_b, b = Signal.var 0 in
  let a_runs, branch_a = counted (fun a () -> a + 1) a
      (Signal.return ()) in
  let b_runs, branch_b = counted (fun b () -> b * 2) b
      (Signal.return ()) in
  let chosen =
    Signal.bind use_a (fun use ->
      if use then branch_a else branch_b) in
  let top_runs, top = counted (fun c () -> c) chosen
      (Signal.return ()) in
  let va = ref 0 and vb = ref 0 and active_a = ref true in
  ignore (Signal.sample top);
  for _ = 1 to 500 do
    let a0 = !a_runs and b0 = !b_runs and t0 = !top_runs in
    let old = if !active_a then !va + 1 else !vb * 2 in
    let was_a = !active_a in
    let changed = pick 3 in
    (match changed with
     | 0 -> va := pick 3; set_a !va
     | 1 -> vb := pick 3; set_b !vb
     | _ -> active_a := pick 2 = 0; set_use_a !active_a);
    let expected = if !active_a then !va + 1 else !vb * 2 in
    assert (Signal.sample top = expected);
    (* The branch that is not chosen is never run. *)
    if !active_a then assert (!b_runs = b0)
    else assert (!a_runs = a0);
    (* Each function runs at most once per sample. *)
    assert (!a_runs - a0 <= 1 && !b_runs - b0 <= 1);
    assert (!top_runs - t0 <= 1);
    (* What depends on the bind runs when the chosen value
       moved. *)
    if expected <> old then assert (!top_runs = t0 + 1);
    (* A change to the branch left behind reaches nothing. *)
    if changed = (if was_a then 1 else 0) then
      assert (!top_runs = t0 && !a_runs = a0 && !b_runs = b0)
  done

(* Law 4, cutoff: what depends on a cutoff node runs exactly when
   the value differs from the previous one under the given
   equality, whatever its dependency did. *)
let () =
  let check equal =
    let set_a, a = Signal.var 0 in
    let source_runs, source = counted (fun a () -> a) a
        (Signal.return ()) in
    let cut = Signal.cutoff ~equal source in
    let below_runs, below = counted (fun c () -> c) cut
        (Signal.return ()) in
    let kept = ref (Signal.sample below) in
    assert (!below_runs = 1);
    for _ = 1 to 500 do
      let s0 = !source_runs and b0 = !below_runs in
      let value = pick 40 in
      set_a value;
      let seen = Signal.sample below in
      if equal !kept value then begin
        (* Stopped: nothing below ran, the old value stands. *)
        assert (!below_runs = b0 && seen = !kept)
      end else begin
        assert (!below_runs = b0 + 1 && seen = value);
        kept := value
      end;
      (* The dependency itself is not shielded by the cutoff. *)
      assert (!source_runs - s0 <= 1)
    done in
  check ( = );
  check (fun a b -> a / 10 = b / 10);       (* same ten *)
  check (fun _ _ -> false);                 (* never equal *)
  check (fun _ _ -> true)                   (* always equal *)

(* The default equality is structural: a freshly allocated pair
   with
   the same components does not pass. *)
let () =
  let set_a, a = Signal.var 0 in
  let pair = Signal.cutoff (Signal.map (fun a -> (a / 2, 0)) a) in
  let runs, below =
    counted (fun p () -> p) pair (Signal.return ()) in
  ignore (Signal.sample below);
  set_a 1; ignore (Signal.sample below);
  assert (!runs = 1);
  set_a 2; assert (Signal.sample below = (1, 0));
  assert (!runs = 2)
