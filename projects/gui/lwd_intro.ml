(* Section 10.3: Lwd as an incremental engine. The assertion runs
   when the module is linked into lwd_laws.exe. *)

(* $MDX part-begin=sum *)
(* Using Lwd as an incremental engine *)
let a = Lwd.var 10
let b = Lwd.var 32

let sum : int Lwd.t =
  Lwd.map2 (Lwd.get a) (Lwd.get b) ~f:( + )

let root = Lwd.observe sum
let now () = Lwd.quick_sample root

let () =
  let s0 = now () in
  Lwd.set a 11;
  let s1 = now () in
  assert (s0 = 42 && s1 = 43)
(* $MDX part-end *)
