(* Infix notation for the expressions of Expr: constructors for
   writing them and a printer for reading them back. *)
open Expr

(* $MDX part-begin=constructors *)
let ( !: ) n = Number n
let ( +: ) a b = Binary (Add, a, b)
let ( -: ) a b = Binary (Sub, a, b)
let ( *: ) a b = Binary (Mul, a, b)
let ( /: ) a b = Binary (Div, a, b)
(* $MDX part-end *)

(* $MDX part-begin=printer *)
let symbol = function
  | Add -> "+" | Sub -> "-" | Mul -> "*" | Div -> "/"
let level = function Add | Sub -> 1 | Mul | Div -> 2

let rec show prec e =
  let paren own text =
    if prec > own then "(" ^ text ^ ")" else text in
  match e with
  | Number n -> Printf.sprintf "%g" n
  | Variable v -> v
  | Binary (op, a, b) ->
    let own = level op in
    paren own
      (show own a ^ " " ^ symbol op ^ " " ^ show (own + 1) b)
  | Let (v, value, body) ->
    paren 0
      ("let " ^ v ^ " = " ^ show 0 value ^ " in " ^ show 0 body)

let to_string e = show 0 e
(* $MDX part-end *)

(* $MDX part-begin=pp *)
let pp ppf e = Format.pp_print_string ppf (to_string e)
(* $MDX part-end *)
