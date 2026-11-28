(* Printed traces: the small-step derivation of an expression, and
   the calls and returns of the big-step evaluator. Both write to
   standard output. *)
open Expr
open Notation
open Reduction

(* $MDX part-begin=trace *)
let rec trace e =
  print_endline (to_string e);
  match reduce e with
  | Some e' -> trace e'
  | None -> ()
(* $MDX part-end *)

(* $MDX part-begin=eval_traced *)
let rec eval_traced indent env e =
  Printf.printf "%seval <-- %s\n" indent (to_string e);
  let deeper = indent ^ "  " in
  let result =
    match e with
    | Number n -> n
    | Variable v -> lookup env v
    | Binary (op, a, b) ->
      let m = eval_traced deeper env a in
      let n = eval_traced deeper env b in
      apply op m n
    | Let (v, value, body) ->
      let bound = eval_traced deeper env value in
      eval_traced deeper ((v, bound) :: env) body in
  Printf.printf "%seval --> %g\n" indent result;
  result
(* $MDX part-end *)
