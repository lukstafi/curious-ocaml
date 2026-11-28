(* Tests of the red-black map: invariants after every operation
   (exhaustively on small inputs, and on random sequences), the
   map laws of Chapter 4, Section 4.12, and the height bound. *)

open Maps
open Red_black

let int_keys = List.init 8 (fun i -> i)    (* 0..7 *)

(* In-order bindings and height, for comparing with references. *)
let rec bindings acc = function
  | E | EE -> acc
  | T (_, a, y, b) -> bindings (y :: bindings acc b) a
let bindings t = bindings [] t

let rec height = function
  | E | EE -> 0
  | T (_, a, _, b) -> 1 + max (height a) (height b)

let height_ok t =
  let n = List.length (bindings t) in
  float_of_int (height t)
  <= 2. *. Float.log2 (float_of_int (n + 1)) +. 1e-9

(* A tree agrees with the reference set of keys [ks], each key k
   bound to [string_of_int k]. *)
let agrees ks t =
  check_red_black t;
  List.iter (fun k ->
    let present = List.mem k ks in
    assert (member k t = present);
    assert ((try Some (find k t) with Not_found -> None)
            = (if present then Some (string_of_int k) else None)))
    int_keys

let add_k k t = add k (string_of_int k) t

(* All permutations of a list. *)
let rec permutations = function
  | [] -> [ [] ]
  | l ->
      List.concat_map (fun x ->
        List.map (fun p -> x :: p)
          (permutations (List.filter (( <> ) x) l))) l

(* 1. Exhaustive, by histories: every insertion order of the keys
   1..6, followed by every deletion order of every subset. *)
let exhaustive_histories n =
  let keys = List.init n (fun i -> i + 1) in
  let count = ref 0 in
  let rec deletions present t =
    incr count;
    List.iter (fun k ->
      let present = List.filter (( <> ) k) present in
      let t = remove k t in
      agrees present t;
      deletions present t) present in
  List.iter (fun order ->
    let t, _ =
      List.fold_left (fun (t, present) k ->
        let t = add_k k t and present = k :: present in
        agrees present t; (t, present)) (E, []) order in
    agrees keys (remove 0 t);              (* Absent keys. *)
    agrees keys (remove (n + 1) t);
    deletions keys t) (permutations keys);
  !count

(* 2. Exhaustive, by shapes: every valid red-black tree over the
   keys 1..n, and every [add] and [remove] of a key 0..n+1. Every
   tree that the operations can reach is among them, so this
   covers all histories that stay within n keys. *)
let rec trees lo hi bh red_ok =
  if lo = hi then (if bh = 0 then [ E ] else [])
  else
    List.concat_map (fun k ->
      let y = (k, string_of_int k) in
      let node color bh' red_ok' =
        List.concat_map (fun a ->
          List.map (fun b -> T (color, a, y, b))
            (trees (k + 1) hi bh' red_ok'))
          (trees lo k bh' red_ok') in
      (if bh >= 1 then node B (bh - 1) true else [])
      @ (if red_ok then node R bh false else []))
      (List.init (hi - lo) (fun i -> lo + i))

let all_trees n =
  List.concat_map (fun bh -> trees 1 (n + 1) bh false)
    (List.init (n + 1) (fun bh -> bh))

let exhaustive_shapes max_n =
  let count = ref 0 in
  for n = 0 to max_n do
    let keys = List.init n (fun i -> i + 1) in
    List.iter (fun t ->
      incr count;
      agrees keys t;
      for k = 0 to n + 1 do
        agrees (List.filter (( <> ) k) keys) (remove k t);
        agrees (List.sort_uniq compare (k :: keys)) (add_k k t)
      done) (all_trees n)
  done;
  !count

(* 3. Seeded random sequences against Stdlib.Map. *)
module IntMap = Map.Make (Int)

let random_run seed steps range =
  let rng = Random.State.make [| seed |] in
  let rec go i t r =
    if i < steps then begin
      let k = Random.State.int rng range in
      let t, r =
        match Random.State.int rng 10 with
        | 0 | 1 | 2 | 3 | 4 ->
            let v = string_of_int (Random.State.bits rng) in
            add k v t, IntMap.add k v r
        | 5 | 6 | 7 -> remove k t, IntMap.remove k r
        | _ ->
            assert ((try Some (find k t) with Not_found -> None)
                    = IntMap.find_opt k r);
            t, r in
      check_red_black t;
      assert (member k t = IntMap.mem k r);
      assert (bindings t = IntMap.bindings r);
      assert (height_ok t);
      go (i + 1) t r
    end in
  go 0 E IntMap.empty

(* 4. Height after larger workloads. *)
let height_workloads () =
  let n = 4095 in
  let up = List.init n (fun i -> i) in
  let t = List.fold_left (fun t k -> add_k k t) E up in
  check_red_black t; assert (height_ok t);
  let down =
    List.fold_left (fun t k -> add_k k t) E (List.rev up) in
  check_red_black down; assert (height_ok down);
  (* Remove every other key, then the lower half. *)
  let t = List.fold_left (fun t k ->
    if k mod 2 = 0 then remove k t else t) t up in
  check_red_black t; assert (height_ok t);
  let t = List.fold_left (fun t k ->
    if k < n / 2 then remove k t else t) t up in
  check_red_black t; assert (height_ok t);
  assert (List.length (bindings t) = n / 4 + 1)

(* 5. The map laws, copied from Chapter 4, Section 4.12. *)
open Map_sig

module Map_laws (M : MAP) = struct
  let keys = [0; 1; 2; 3; 4; 5; 6; 7]
  let find_opt k m = try Some (M.find k m) with Not_found -> None
  let observe m = List.map (fun k -> find_opt k m) keys

  let check m =                   (* The axioms, for one map m. *)
    List.iter (fun k ->
      assert (M.member k m = (find_opt k m <> None));
      let added = M.add k "new" (M.add k "old" m) in
      assert (M.member k added);
      assert (find_opt k added = Some "new");
      assert (not (M.member k (M.remove k added)));
      assert (find_opt k (M.remove k added) = None);
      List.iter (fun j ->
        if j <> k then begin      (* Other keys are undisturbed. *)
          assert (M.member j (M.add k "new" m) = M.member j m);
          assert (M.member j (M.remove k m) = M.member j m);
          assert (find_opt j (M.add k "new" m) = find_opt j m);
          assert (find_opt j (M.remove k m) = find_opt j m)
        end) keys) keys

  let run () =
    assert (observe M.empty = List.map (fun _ -> None) keys);
    List.iter (fun k -> assert (not (M.member k M.empty))) keys;
    assert (observe (M.remove 1 M.empty) = observe M.empty);
    let rec histories depth m = (* Maps built in <= depth steps. *)
      check m;
      if depth > 0 then
        List.iter (fun k ->
          histories (depth - 1) (M.add k (string_of_int k) m);
          histories (depth - 1) (M.remove k m)) [1; 2; 3] in
    histories 3 M.empty
end

module Red_black_laws = Map_laws (Red_black_map)

(* 6. The lecture's deletion, transcribed as given (bubble and
   the extended balance), fails; this pins down the defect. *)
type variant = Given | Leaves | Fixed

module Lecture (P : sig val bubble : variant end) = struct
  let blacken = function
    | R -> B | B -> BB | NB -> R
    | BB -> failwith "blacken: impossible"
  let whiten = function
    | R -> NB | B -> R | BB -> B
    | NB -> failwith "whiten: impossible"
  let rec balance = function
    | ((B | BB) as col), T (R, T (R,a,x,b), y, c), z, d
    | ((B | BB) as col), T (R, a, x, T (R,b,y,c)), z, d
    | ((B | BB) as col), a, x, T (R, T (R,b,y,c), z, d)
    | ((B | BB) as col), a, x, T (R, b, y, T (R,c,z,d)) ->
        T (whiten col, T (B,a,x,b), y, T (B,c,z,d))
    | BB, T (NB, T (B,a,w,b), x, T (B,c,y,d)), z, e ->
        T (B, balance (B, T (R,a,w,b), x, c), y, T (B,d,z,e))
    | BB, a, x, T (NB, T (B,b,y,c), z, T (B,d,w,e)) ->
        T (B, T (B,a,x,b), y, balance (B, c, z, T (R,d,w,e)))
    | color, a, x, b -> T (color, a, x, b)
  let bubble_given = function
    | c1, T (c2,a,x,b), y, T (c3,c,z,d) when c1 = BB || c2 = BB ->
        balance (blacken c1, T (whiten c2,a,x,b), y,
                 T (whiten c3,c,z,d))
    | c, a, x, b -> T (c, a, x, b)
  let whiten_tree = function
    | EE -> E
    | T (c, a, x, b) -> T (whiten c, a, x, b)
    | E -> failwith "whiten_tree: impossible"
  let bubble_fixed = function     (* Either child, EE included. *)
    | c, a, x, b when is_double a || is_double b ->
        balance (blacken c, whiten_tree a, x, whiten_tree b)
    | c, a, x, b -> T (c, a, x, b)
  let bubble_leaves = function    (* EE included, same guard. *)
    | c, a, x, b when c = BB || is_double a ->
        balance (blacken c, whiten_tree a, x, whiten_tree b)
    | c, a, x, b -> T (c, a, x, b)
  let bubble t =
    match P.bubble with
    | Given -> bubble_given t
    | Leaves -> bubble_leaves t
    | Fixed -> bubble_fixed t
  let rec find_max = function
    | T (_, _, y, E) -> y
    | T (_, _, _, b) -> find_max b
    | _ -> raise Not_found
  let rec delete = function
    | T (R, E, _, E) -> E
    | T (B, E, _, E) -> EE
    | T (B, T (R,a,p,b), _, E)
    | T (B, E, _, T (R,a,p,b)) -> T (B,a,p,b)
    | T (c, (T _ as a), _, (T _ as b)) ->
        bubble (c, remove_max a, find_max a, b)
    | _ -> failwith "delete: impossible"
  and remove_max = function       (* Not in the lecture: Might's *)
    | T (_, _, _, E) as m -> delete m          (* remove-max. *)
    | T (c, a, x, b) -> bubble (c, a, x, remove_max b)
    | _ -> raise Not_found
  let rec remove k = function
    | EE -> failwith "remove: impossible"
    | E -> E
    | T (_, _, (k2, _), _) as m when k = k2 -> delete m
    | T (c, a, ((k2, _) as x), b) when k < k2 ->
        bubble (c, remove k a, x, b)
    | T (c, a, x, b) -> bubble (c, a, x, remove k b)
  let remove k m =                (* "Color the new root black." *)
    match remove k m with
    | T (_, a, x, b) -> T (B, a, x, b)
    | E | EE -> E
end

module Given = Lecture (struct let bubble = Given end)
module Leaves = Lecture (struct let bubble = Leaves end)
module Fixed = Lecture (struct let bubble = Fixed end)

let lecture_fails () =
  let t = List.fold_left (fun t k -> add_k k t) E [1; 2; 3] in
  let b k = T (B, E, (k, string_of_int k), E) in
  assert (t = T (B, b 1, (2, "2"), b 3));
  (* Removing the black leaf 1 leaves EE, which the pattern
     T (c2, ...) of the given bubble does not match. *)
  assert (Given.remove 1 t = T (B, EE, (2, "2"), b 3));
  (* With EE admitted, the left side works, but the guard
     c1 = BB || c2 = BB never looks at the right child. *)
  agrees [2; 3] (Leaves.remove 1 t);
  assert (Leaves.remove 3 t = T (B, b 1, (2, "2"), EE));
  (* Our remove, and the lecture's code with bubble fixed. *)
  agrees [2; 3] (remove 1 t); agrees [1; 2] (remove 3 t);
  for n = 0 to 7 do
    let keys = List.init n (fun i -> i + 1) in
    List.iter (fun t ->
      for k = 0 to n + 1 do
        agrees (List.filter (( <> ) k) keys) (Fixed.remove k t)
      done) (all_trees n)
  done

let () =
  let h = exhaustive_histories 6 in
  assert (h = 720 * 1957);
  (* 5843 valid trees with at most 14 keys, 16 adds and 16
     removes from each. *)
  assert (exhaustive_shapes 14 = 5843);
  for seed = 1 to 5 do
    random_run seed 3000 (if seed mod 2 = 0 then 40 else 400)
  done;
  height_workloads ();
  Red_black_laws.run ();
  lecture_fails ()

