(* Forward-mode automatic differentiation of the expressions of
   Expressions.Expr (Chapter 6). The expression is folded with dual numbers
   as results: the value of a subexpression together with its derivative,
   at one point, with respect to one variable. The rules are those of
   Expressions.Symbolic.deriv, applied to floats instead of trees. See
   laws.ml for the tested domain and the tolerance. *)
open Expressions.Expr

(* $MDX part-begin=dual *)
type dual = {value : float; tangent : float}

let constant n = {value = n; tangent = 0.}

let apply_dual op a b =
  let tangent =
    match op with
    | Add -> a.tangent +. b.tangent
    | Sub -> a.tangent -. b.tangent
    | Mul -> a.value *. b.tangent +. a.tangent *. b.value
    | Div ->
      (a.tangent *. b.value -. a.value *. b.tangent)
      /. (b.value *. b.value) in
  {value = apply op a.value b.value; tangent}
(* $MDX part-end *)

(* $MDX part-begin=seed *)
let seed point dv =
  List.map (fun (x, n) ->
    x, {value = n; tangent = if x = dv then 1. else 0.}) point
(* $MDX part-end *)

(* $MDX part-begin=forward *)
let forward = {
  number = (fun n _env -> constant n);
  variable = (fun x env -> lookup env x);
  binary = (fun op a b env ->
    let x = a env in let y = b env in apply_dual op x y);
  binding = (fun x value body env ->
    let v = value env in body ((x, v) :: env));
}

let eval_dual env e = fold forward e env

let diff point e dv = (eval_dual (seed point dv) e).tangent
(* $MDX part-end *)

(* Float operations performed on an expression: by Expr.eval, one per
   Binary node; by eval_dual, the operations of apply_dual. *)
(* $MDX part-begin=cost *)
let operations = fold {
  number = (fun _ -> 0); variable = (fun _ -> 0);
  binary = (fun _ a b -> 1 + a + b);
  binding = (fun _ value body -> value + body);
}

let dual_cost = function Add | Sub -> 2 | Mul -> 4 | Div -> 6

let dual_operations = fold {
  number = (fun _ -> 0); variable = (fun _ -> 0);
  binary = (fun op a b -> dual_cost op + a + b);
  binding = (fun _ value body -> value + body);
}
(* $MDX part-end *)

(* $MDX part-begin=chain *)
(* x * x * ... * x with n factors, nested to the left *)
let rec chain n =
  if n <= 1 then Variable "x"
  else Binary (Mul, chain (n - 1), Variable "x")
(* $MDX part-end *)

(* $MDX part-begin=squarings *)
(* let s = x in let s = s * s in ... in s, with k squarings:
   x to the power 2^k as a straight-line program *)
let squarings k =
  let s = Variable "s" in
  let rec square k =
    if k = 0 then s
    else Let ("s", Binary (Mul, s, s), square (k - 1)) in
  Let ("s", Variable "x", square k)
(* $MDX part-end *)
