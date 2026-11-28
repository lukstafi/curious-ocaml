(* The rewrite rules of Chapter 3 for the expressions of Expr: one
   step on the leftmost redex, and its iterations. No printing
   here; see Tracing. *)
open Expr

(* $MDX part-begin=reduce *)
let rec reduce e =
  match e with
  | Number _ | Variable _ -> None
  | Binary (op, Number m, Number n) ->      (* primitive *)
    Some (Number (apply op m n))
  | Binary (op, (Number _ as a), b) ->      (* context: right *)
    in_context (fun b' -> Binary (op, a, b')) b
  | Binary (op, a, b) ->                    (* context: left *)
    in_context (fun a' -> Binary (op, a', b)) a
  | Let (v, (Number _ as value), body) ->   (* let *)
    Some (subst v value body)
  | Let (v, value, body) ->                 (* context: binding *)
    in_context (fun value' -> Let (v, value', body)) value

and in_context rebuild part =
  match reduce part with
  | Some part' -> Some (rebuild part')
  | None -> None
(* $MDX part-end *)

(* $MDX part-begin=normal_form *)
let rec normal_form e =
  match reduce e with Some e' -> normal_form e' | None -> e
(* $MDX part-end *)

(* $MDX part-begin=steps *)
let rec steps e =
  match reduce e with
  | Some e' -> e :: steps e'
  | None -> [e]
(* $MDX part-end *)
