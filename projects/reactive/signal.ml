(* A pull-based incremental engine in its smallest useful form:
   variables, static and dynamic dependencies, and cutoffs.
   Chapter 11 develops it part by part; Chapter 12 builds the
   paddle game on it. signal_laws.ml checks what it promises. *)

(* $MDX part-begin=engine *)
type 'a t = unit -> int * 'a   (* gives (revision, value) *)

let var value =                (* an input and its setter *)
  let value = ref value and revision = ref 0 in
  let set next =
    if next <> !value then (value := next; incr revision) in
  set, (fun () -> !revision, !value)

let return value : 'a t = fun () -> 0, value    (* a constant *)
let sample (signal : 'a t) = snd (signal ())

let map2 f (a : 'a t) (b : 'b t) : 'c t =
  let cached = ref None and revision = ref 0 in
  fun () ->
    let ra, va = a () in
    let rb, vb = b () in
    match !cached with
    | Some (old_a, old_b, value) when old_a = ra && old_b = rb ->
      !revision, value         (* nothing changed: reuse *)
    | _ ->
      let value = f va vb in
      incr revision; cached := Some (ra, rb, value);
      !revision, value

let map f a = map2 (fun x () -> f x) a (return ())
(* $MDX part-end *)

(* $MDX part-begin=cutoff *)
let cutoff ?(equal = ( = )) (a : 'a t) : 'a t =
  let cached = ref None and revision = ref 0 in
  fun () ->
    let _, value = a () in
    match !cached with
    | Some old when equal old value ->
      !revision, old           (* unchanged: keep the revision *)
    | _ ->
      incr revision; cached := Some value;
      !revision, value
(* $MDX part-end *)

(* $MDX part-begin=bind *)
let bind (a : 'a t) (f : 'a -> 'b t) : 'b t =
  let cached = ref None and revision = ref 0 in
  fun () ->
    let ra, va = a () in
    let inner, seen =
      match !cached with
      | Some (old_a, inner, seen) when old_a = ra -> inner, seen
      | _ -> f va, -1          (* choose a subgraph *)
    in
    let ri, value = inner () in
    if ri <> seen then incr revision;
    cached := Some (ra, inner, ri);
    !revision, value
(* $MDX part-end *)
