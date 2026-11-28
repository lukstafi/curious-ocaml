(* Chapter 6 prelude: the composition operators are used in the first
   sections of the chapter and defined in its text in the section on
   point-free programming. *)

(* Backward function composition: (f -| g) x = f (g x) *)
let (-|) f g x = f (g x)

(* Forward function composition: (f |- g) x = g (f x) *)
let (|-) f g x = g (f x)
