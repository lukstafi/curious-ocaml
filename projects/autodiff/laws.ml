(* Laws of forward-mode automatic differentiation.

   Below, a ~ b means |a - b| <= 1e-9 * (1 + |b|).

   Domains. Expressions are generated in the variables x and y from
   literals, +, -, * and Let (binding s, t, or x itself, so that the
   variable of differentiation can be shadowed).
   - Polynomial domain: literals -2 .. 3, nesting depth at most 3, points
     with integer coordinates -3 .. 3. Every number that occurs is an
     integer far below 2^53, so float arithmetic is exact.
   - Rational domain: literals 0.5, 1, 2, and in addition quotients whose
     denominator has the form 1 + q * q, so that no division is by a
     number below 1; nesting depth at most 3; points with coordinates
     drawn from [-2, 2].

   1. The rules, one at a time, on dual numbers.
   2. Value: the first component of [eval_dual] equals [Expr.eval], on both
      domains, exactly (it is computed by the same [apply]).
   3. Agreement with the symbolic derivative: [diff p e v] and
      [eval p (deriv e v)] are equal on the polynomial domain and ~ on the
      rational domain, for v = x, y and a variable w that does not occur.
      The two apply the same rules in the same order, but compiled code
      may round differently: on arm64 the native compiler fuses a
      multiplication and an addition of [apply_dual] into one instruction.
   4. Independent evidence on the rational domain at depth 2: [diff] agrees
      with the central difference (f (x + h) - f (x - h)) / (2 h),
      h = 1e-5, within 1e-4 * (1 + |derivative|).
   5. Linearity and the product rule, on the rational domain:
        diff p (c * e + f) v ~ c * diff p e v + diff p f v
        diff p (e * f) v ~ eval p e * diff p f v + diff p e v * eval p f
   6. Let is handled by the environment, not by [expand]: a Let has the
      dual number of its body in the environment extended with the dual
      number of its bound expression; the result is ~ that of the expanded
      expression; an expression whose expansion would have 2^201 - 1 nodes
      is differentiated at once.
   7. The cost formulas quoted in Chapter 6.
   8. Floats: a zero denominator gives infinities or NaN, not an error. *)
open Expressions.Expr
open Expressions.Notation
open Expressions.Symbolic
open Autodiff

let random = Random.State.make [|2026; 64|]
let pick xs = List.nth xs (Random.State.int random (List.length xs))
let x = Variable "x" and y = Variable "y"

let close a b = abs_float (a -. b) <= 1e-9 *. (1. +. abs_float b)

let rec generate ~literals ~quotients scope depth =
  let sub scope = generate ~literals ~quotients scope (depth - 1) in
  let atom () =
    if Random.State.bool random then Variable (pick scope)
    else !:(pick literals) in
  if depth = 0 then atom ()
  else match Random.State.int random 8 with
    | 0 -> atom ()
    | 1 | 2 ->
      let v = pick ["s"; "t"; "x"] in
      let value = sub scope in
      Let (v, value, sub (v :: scope))
    | 3 when quotients ->
      let q = sub scope in
      sub scope /: (!:1. +: q *: q)
    | _ ->
      let a = sub scope in
      Binary (pick [Add; Sub; Mul], a, sub scope)

let polynomial () =
  generate ~literals:[-2.; -1.; 0.; 1.; 2.; 3.] ~quotients:false
    ["x"; "y"] 3
let rational depth =
  generate ~literals:[0.5; 1.; 2.] ~quotients:true ["x"; "y"] depth

let dual value tangent = {value; tangent}

(* 1. The rules. *)
let () =
  let a = dual 3. 5. and b = dual 2. 7. in
  assert (constant 4. = dual 4. 0.);
  assert (apply_dual Add a b = dual 5. 12.);
  assert (apply_dual Sub a b = dual 1. (-2.));
  assert (apply_dual Mul a b = dual 6. (3. *. 7. +. 5. *. 2.));
  assert (apply_dual Div a b
          = dual 1.5 ((5. *. 2. -. 3. *. 7.) /. 4.));
  let p = seed ["x", 1.; "y", 2.] "x" in
  assert (p = ["x", dual 1. 1.; "y", dual 2. 0.]);
  assert (eval_dual p !:5. = dual 5. 0.);
  assert (eval_dual p x = dual 1. 1.);
  assert (eval_dual p y = dual 2. 0.);
  assert (try ignore (eval_dual p (Variable "w")); false
          with Unbound v -> v = "w")

(* 2, 3 on the polynomial domain: exact. *)
let () =
  for _ = 1 to 2000 do
    let e = polynomial () in
    for i = -3 to 3 do
      let p =
        ["x", float_of_int i; "y", float_of_int (pick [-3; 0; 2])] in
      List.iter (fun v ->
          let r = eval_dual (seed p v) e in
          assert (r.value = eval p e);
          assert (r.tangent = eval p (deriv e v));
          assert (diff p e v = r.tangent))
        ["x"; "y"; "w"]
    done
  done

(* 2, 3, 5, 6 on the rational domain: to rounding. *)
let coordinate () = Random.State.float random 4. -. 2.

let () =
  for _ = 1 to 2000 do
    let e = rational 3 and f = rational 3 in
    let c = pick [-2.; 0.5; 3.] in
    let p = ["x", coordinate (); "y", coordinate ()] in
    List.iter (fun v ->
        let r = eval_dual (seed p v) e in
        let symbolic = eval p (deriv e v) in
        assert (r.value = eval p e);
        assert (close r.tangent symbolic);
        assert (close (diff p (!:c *: e +: f) v)
                  (c *. diff p e v +. diff p f v));
        assert (close (diff p (e *: f) v)
                  (eval p e *. diff p f v +. diff p e v *. eval p f));
        let expanded = eval_dual (seed p v) (expand e) in
        assert (close r.value expanded.value);
        assert (close r.tangent expanded.tangent))
      ["x"; "y"; "w"]
  done

(* 4. Central differences, as in symbolic_laws. *)
let () =
  let grid = [-1.; -0.5; 0.5; 1.5] and h = 1e-5 in
  for _ = 1 to 500 do
    let e = rational 2 in
    List.iter (fun a -> List.iter (fun b ->
        let p = ["x", a; "y", b] in
        let f a b = eval ["x", a; "y", b] e in
        let near numerical automatic =
          abs_float (numerical -. automatic)
          <= 1e-4 *. (1. +. abs_float automatic) in
        assert (near ((f (a +. h) b -. f (a -. h) b) /. (2. *. h))
                  (diff p e "x"));
        assert (near ((f a (b +. h) -. f a (b -. h)) /. (2. *. h))
                  (diff p e "y")))
        grid) grid
  done

(* 6. Let. *)
let () =
  for _ = 1 to 1000 do
    let value = rational 2 and v = pick ["s"; "x"] in
    let body = generate ~literals:[0.5; 1.; 2.] ~quotients:true
        [v; "x"; "y"] 2 in
    let point = ["x", coordinate (); "y", coordinate ()] in
    let env = seed point (pick ["x"; "y"]) in
    assert (eval_dual env (Let (v, value, body))
            = eval_dual ((v, eval_dual env value) :: env) body)
  done;
  let s = Variable "s" in
  (* Chapter 3's example: s * s with s = x * x is x^4. *)
  let fourth = Let ("s", x *: x, s *: s) in
  assert (eval_dual (seed ["x", 2.] "x") fourth = dual 16. 32.);
  (* The bound x is not the variable of differentiation. *)
  let shadowed = Let ("x", y *: y, x *: !:3.) in
  assert (diff ["x", 7.; "y", 2.] shadowed "x" = 0.);
  assert (diff ["x", 7.; "y", 2.] shadowed "y" = 12.);
  (* No capture: s stands for the outer y. *)
  let capture = Let ("s", y, Let ("y", !:10., s +: y)) in
  assert (eval_dual (seed ["y", 1.] "y") capture = dual 11. 1.);
  (* The binding is visible in the body only. *)
  assert (try ignore (diff ["x", 1.] (Let ("s", x, s) +: s) "x"); false
          with Unbound v -> v = "s");
  (* x^(2^k) at 1 has derivative 2^k; expansion is out of the question. *)
  assert (eval_dual (seed ["x", 1.] "x") (squarings 200)
          = dual 1. (2. ** 200.));
  assert (diff ["x", 2.] (squarings 3) "x" = 8. *. 128.);
  assert (to_string (squarings 2)
          = "let s = x in let s = s * s in let s = s * s in s")

(* 7. Costs. *)
let () =
  for n = 1 to 40 do
    let e = chain n in
    let d = deriv e "x" in
    assert (size e = 2 * n - 1);
    assert (size d = n * n + 3 * n - 3);
    assert (operations d = (n * n + 3 * n - 4) / 2);
    assert (operations e = n - 1);
    assert (dual_operations e = 4 * (n - 1));
    (* n * 2^(n-1), exact in floats *)
    let expected = float_of_int n *. (2. ** float_of_int (n - 1)) in
    assert (diff ["x", 2.] e "x" = expected);
    assert (eval ["x", 2.] d = expected)
  done;
  for k = 0 to 12 do
    let e = squarings k in
    let n = 1 lsl k in
    assert (size e = 4 * k + 3);
    assert (size (expand e) = 2 * n - 1);
    assert (size (deriv e "x") = (2 * k + 2) * n - 1);
    assert (operations e = k);
    assert (dual_operations e = 4 * k);
    assert (diff ["x", 1.] e "x" = float_of_int n)
  done;
  assert (dual_operations ((x +: y) /: (x -: !:1.)) = 2 + 2 + 6);
  assert (operations (Let ("s", x *: x, x +: y)) = 2)

(* 8. Floats. *)
let () =
  let at_zero e = eval_dual (seed ["x", 0.] "x") e in
  assert (at_zero (!:1. /: x) = dual infinity neg_infinity);
  let r = at_zero (x /: x) in
  assert (Float.is_nan r.value && Float.is_nan r.tangent);
  (* The quotient rule squares the denominator, which can underflow
     where the derivative itself, 1 / y, is representable. *)
  assert (diff ["x", 1.; "y", 1e-200] (x /: y) "x" = infinity);
  assert (eval ["x", 1.; "y", 1e-200] (deriv (x /: y) "x") = infinity)
