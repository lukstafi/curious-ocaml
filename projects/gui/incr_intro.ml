(* Section 10.3: Jane Street's Incremental. The assertion runs when
   the module is linked into incr_laws.exe. *)

(* $MDX part-begin=sum *)
module Incr = Incremental.Make ()

let a = Incr.Var.create 10
let b = Incr.Var.create 32
let sum = Incr.map2 (Incr.Var.watch a) (Incr.Var.watch b) ~f:( + )

let obs = Incr.observe sum
let now () =
  Incr.stabilize ();
  Incr.Observer.value_exn obs

let () =
  let s0 = now () in
  Incr.Var.set a 11;
  let s1 = now () in
  assert (s0 = 42 && s1 = 43)
(* $MDX part-end *)
