(* Symbolic differentiation of the expressions of Expr. The rules
   are those of calculus for differentiable real functions with
   nonzero denominators; Expr.eval computes with floats, so
   agreement with a numerical derivative is approximate. See
   symbolic_laws.ml for the tested domain. *)
open Expr
open Notation

(* $MDX part-begin=expand *)
let rec expand = function
  | (Number _ | Variable _) as e -> e
  | Binary (op, a, b) -> Binary (op, expand a, expand b)
  | Let (v, value, body) -> subst v (expand value) (expand body)
(* $MDX part-end *)

(* $MDX part-begin=deriv *)
let rec deriv exp dv =
  match exp with
  | Number _ -> !:0.
  | Variable v -> if v = dv then !:1. else !:0.
  | Binary (Add, f, g) -> deriv f dv +: deriv g dv
  | Binary (Sub, f, g) -> deriv f dv -: deriv g dv
  | Binary (Mul, f, g) -> f *: deriv g dv +: deriv f dv *: g
  | Binary (Div, f, g) ->
    (deriv f dv *: g -: f *: deriv g dv) /: (g *: g)
  | Let _ -> deriv (expand exp) dv
(* $MDX part-end *)
