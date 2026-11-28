(* Laws of symbolic differentiation.

   1. Exact, for polynomials. Domain: expressions in the single
      variable x built from the integers -2 .. 3, +, -, * and Let
      (binding s, t or x itself), of nesting depth at most 3,
      evaluated at the integers -3 .. 3. Every number involved is
      an integer far below 2^53, so float arithmetic is exact, and
      the value of [deriv e "x"] must equal the derivative computed
      on coefficient lists.

   2. Approximate, for quotients. Domain: expressions in x and y
      built from 0.5, 1, 2, +, -, * and quotients whose denominator
      has the form 1 + q * q, so that it is at least 1; nesting
      depth at most 2; the grid x, y in {-1, -0.5, 0.5, 1.5}. There
      [deriv e "x"] agrees with the central difference (f (x + h) -
      f (x - h)) / (2 h), h = 1e-5, within 1e-4 * (1 +
      |derivative|). This is evidence for the quotient rule, not a
      proof; outside such a domain floats can overflow or divide by
      zero.

   3. expand removes every Let and preserves the value wherever all
      variables are bound. (deriv itself may copy a Let that occurs
      inside an operand of a product or quotient; it expands only a
      Let it has to differentiate.) *)
open Expressions.Expr
open Expressions.Notation
open Expressions.Symbolic

let random = Random.State.make [|2026; 33|]
let pick xs =
  List.nth xs (Random.State.int random (List.length xs))
let x = Variable "x" and y = Variable "y"

(* Polynomials in x as coefficient lists, lowest degree first. *)
let rec add p q =
  match p, q with
  | [], r | r, [] -> r
  | a :: p, b :: q -> (a +. b) :: add p q
let scale c = List.map (fun a -> c *. a)
let rec mul p q =
  match p with
  | [] -> []
  | a :: p -> add (scale a q) (0. :: mul p q)
let poly_deriv = function
  | [] -> []
  | _ :: p -> List.mapi (fun i a -> float_of_int (i + 1) *. a) p
let poly_eval p v =
  List.fold_right (fun a acc -> a +. v *. acc) p 0.

(* The polynomial an expression denotes; [env] gives the
   polynomials of the names bound by Let, so shadowing of x is
   handled by lookup order. *)
let rec poly env = function
  | Number n -> [n]
  | Variable v -> List.assoc v env
  | Binary (Add, a, b) -> add (poly env a) (poly env b)
  | Binary (Sub, a, b) ->
    add (poly env a) (scale (-1.) (poly env b))
  | Binary (Mul, a, b) -> mul (poly env a) (poly env b)
  | Binary (Div, _, _) -> invalid_arg "poly: quotient"
  | Let (v, value, body) -> poly ((v, poly env value) :: env) body

let rec polynomial scope depth =
  let atom () =
    if Random.State.bool random then Variable (pick scope)
    else !:(float_of_int (Random.State.int random 6 - 2)) in
  if depth = 0 then atom ()
  else match Random.State.int random 6 with
    | 0 -> atom ()
    | 1 ->
      let v = pick ["s"; "t"; "x"] in
      Let (v, polynomial scope (depth - 1),
           polynomial (v :: scope) (depth - 1))
    | _ ->
      Binary (pick [Add; Sub; Mul], polynomial scope (depth - 1),
              polynomial scope (depth - 1))

let rec let_free = function
  | Number _ | Variable _ -> true
  | Binary (_, a, b) -> let_free a && let_free b
  | Let _ -> false

let () =
  (* The rules, one at a time. *)
  assert (deriv !:5. "x" = !:0.);
  assert (deriv x "x" = !:1.);
  assert (deriv y "x" = !:0.);
  assert (deriv (x +: y) "x" = !:1. +: !:0.);
  assert (deriv (x -: y) "y" = !:0. -: !:1.);
  assert (deriv (!:3. *: x) "x" = !:3. *: !:1. +: !:0. *: x);
  assert (deriv (x /: y) "x"
          = (!:1. *: y -: x *: !:0.) /: (y *: y));
  (* A binding is differentiated through its expansion; the inner x
     of the second example is not the variable of differentiation.
     *)
  let s = Variable "s" in
  let fourth = Let ("s", x *: x, s *: s) in
  assert (expand fourth = x *: x *: (x *: x));
  assert (eval ["x", 2.] (deriv fourth "x") = 32.);
  let shadowed = Let ("x", y *: y, x *: !:3.) in
  assert (eval ["x", 7.; "y", 2.] (deriv shadowed "x") = 0.);
  assert (eval ["x", 7.; "y", 2.] (deriv shadowed "y") = 12.);
  (* Inlining must not capture: the y substituted for s refers to
     the outer y, not to the y bound inside the body. *)
  let capture =
    Let ("s", y, Let ("y", !:10., s +: Variable "y")) in
  assert (eval ["y", 1.] (expand capture) = 11.);
  assert (eval ["y", 1.] (deriv capture "y") = 1.)

let () =
  for _ = 1 to 2000 do
    let e = polynomial ["x"] 3 in
    let p = poly ["x", [0.; 1.]] e in
    let d = deriv e "x" in
    assert (let_free (expand e));
    for i = -3 to 3 do
      let v = float_of_int i in
      assert (eval ["x", v] e = poly_eval p v);
      assert (eval ["x", v] (expand e) = poly_eval p v);
      assert (eval ["x", v] d = poly_eval (poly_deriv p) v)
    done
  done

let () =
  let rec rational depth =
    let atom () = pick [x; y; !:0.5; !:1.; !:2.] in
    if depth = 0 then atom ()
    else match Random.State.int random 6 with
      | 0 -> atom ()
      | 1 | 2 ->
        let q = rational (depth - 1) in
        rational (depth - 1) /: (!:1. +: q *: q)
      | _ ->
        Binary (pick [Add; Sub; Mul], rational (depth - 1),
                rational (depth - 1)) in
  let grid = [-1.; -0.5; 0.5; 1.5] and h = 1e-5 in
  for _ = 1 to 500 do
    let e = rational 2 in
    let dx = deriv e "x" and dy = deriv e "y" in
    List.iter (fun a -> List.iter (fun b ->
        let f a b = eval ["x", a; "y", b] e in
        let close numerical symbolic =
          abs_float (numerical -. symbolic)
          <= 1e-4 *. (1. +. abs_float symbolic) in
        assert (close ((f (a +. h) b -. f (a -. h) b) /. (2. *. h))
                  (eval ["x", a; "y", b] dx));
        assert (close ((f a (b +. h) -. f a (b -. h)) /. (2. *. h))
                  (eval ["x", a; "y", b] dy));
        (* A variable that does not occur has derivative zero. *)
        assert (eval ["x", a; "y", b] (deriv e "w") = 0.))
        grid) grid
  done
