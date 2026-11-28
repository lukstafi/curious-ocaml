(* Loaded by mdx into every environment of the chapter.

   The name supply of Section 11.2.  Precondition: the names _1, _2, ...
   are reserved; terms and environments given to the evaluators must not
   contain them as free variables. *)

let gensym = let n = ref 0 in fun () -> incr n; "_" ^ string_of_int !n
