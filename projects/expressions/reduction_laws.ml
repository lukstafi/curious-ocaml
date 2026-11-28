(* Laws relating the small-step reducer to the big-step evaluator.

   Domain: finite expressions over the numbers -0, 0, 1, -2, 0.5
   and 3, so that divisions produce infinities and NaN as well as
   ordinary results. "The same number" means the same float bit
   pattern, with all NaNs identified. Closed expressions are
   generated with every variable in the scope of a Let; open ones
   may also mention the free names x, y and missing.

   Division by zero is not an error in this language: both
   evaluators use Expr.apply, that is IEEE float division, so on a
   closed expression the normal form is Number v for the infinity
   or NaN v that eval returns. Only an unbound variable stops
   reduction short of a number. *)
open Expressions.Expr
open Expressions.Reduction

let same_float a b =
  Int64.bits_of_float a = Int64.bits_of_float b
  || (Float.is_nan a && Float.is_nan b)

let random = Random.State.make [|2026; 32|]
let pick xs =
  List.nth xs (Random.State.int random (List.length xs))
let numbers = [-0.; 0.; 1.; -2.; 0.5; 3.]

(* [scope] lists the names bound at this point; [free] the names
   that may occur without a binding. *)
let rec generate free scope depth =
  let atom () =
    match scope @ free with
    | names when names <> [] && Random.State.bool random ->
      Variable (pick names)
    | _ -> Number (pick numbers) in
  if depth = 0 then atom ()
  else match Random.State.int random 6 with
    | 0 -> atom ()
    | 1 | 2 ->
      let v = pick ["x"; "y"; "a"] in
      Let (v, generate free scope (depth - 1),
           generate free (v :: scope) (depth - 1))
    | _ ->
      Binary (pick [Add; Sub; Mul; Div],
              generate free scope (depth - 1),
              generate free scope (depth - 1))

let () =
  (* Values and stuck expressions do not move. *)
  assert (reduce (Number 1.) = None);
  assert (reduce (Variable "x") = None);
  assert (reduce (Binary (Add, Variable "x", Number 1.)) = None);
  assert (reduce (Binary (Add, Number 1., Variable "x")) = None);
  (* One step, on the leftmost redex. *)
  let two_redexes =
    Binary (Sub, Binary (Add, Number 1., Number 2.),
            Binary (Mul, Number 3., Number 3.)) in
  assert (reduce two_redexes
          = Some (Binary (Sub, Number 3.,
                          Binary (Mul, Number 3., Number 3.))));
  (* The let rule substitutes for free occurrences only. *)
  let shadow =
    Let ("x", Number 2.,
         Binary (Add, Let ("x", Number 5., Variable "x"),
                 Variable "x")) in
  assert (reduce shadow
          = Some (Binary (Add, Let ("x", Number 5., Variable "x"),
                          Number 2.)));
  assert (normal_form shadow = Number 7.);
  let program =
    Let ("x", Number 3.,
         Binary (Add, Binary (Mul, Variable "x", Number 4.),
                 Number 2.)) in
  assert (List.length (steps program) = 4);
  (* Division by zero reduces to the float eval computes. *)
  let by_zero n = Binary (Div, Number n, Number 0.) in
  assert (normal_form (by_zero 1.) = Number infinity);
  assert (normal_form (by_zero (-2.)) = Number neg_infinity);
  (match normal_form (by_zero 0.) with
   | Number v -> assert (Float.is_nan v)
   | _ -> assert false);
  assert (steps (Number 1.) = [Number 1.])

let () =
  (* Closed expressions: rewriting ends in the number eval
     computes, every intermediate expression has that same value,
     and the derivation ends where normal_form says. *)
  for _ = 1 to 2000 do
    let e = generate [] [] 5 in
    let v = eval [] e in
    (match normal_form e with
     | Number n -> assert (same_float n v)
     | _ -> assert false);
    let derivation = steps e in
    List.iter (fun e' -> assert (same_float (eval [] e') v))
      derivation;
    assert (List.nth derivation (List.length derivation - 1)
            = normal_form e || Float.is_nan v)
  done

let () =
  (* Open expressions: rewriting gets stuck exactly when eval
     raises Unbound, and otherwise the two still agree. *)
  let stuck = ref 0 in
  for _ = 1 to 2000 do
    let e = generate ["x"; "y"; "missing"] [] 4 in
    match eval [] e with
    | v ->
      (match normal_form e with
       | Number n -> assert (same_float n v)
       | _ -> assert false)
    | exception Unbound _ ->
      incr stuck;
      (match normal_form e with
       | Number _ -> assert false
       | residue -> assert (reduce residue = None))
  done;
  assert (!stuck > 100)
