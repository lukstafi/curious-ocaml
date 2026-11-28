(* Laws of the term workbench and of the encodings of Chapter 5. *)
open Expressions.Lambda
open Lambda_terms
open Lambda_encodings

let range a b = List.init (b - a + 1) (fun i -> a + i)
let pairs xs ys =
  List.concat_map (fun x -> List.map (fun y -> x, y) ys) xs

(* All well-scoped terms with exactly [size] nodes under [depth]
   binders, whose free variables come from [frees]. *)
let rec terms size depth frees =
  if size = 1 then
    List.init depth (fun k -> Bound k)
    @ List.map (fun x -> Free x) frees
  else
    let bodies = terms (size - 1) (depth + 1) frees in
    let lambdas = List.map (fun b -> Lam b) bodies in
    let applications =
      List.concat_map (fun left ->
          pairs (terms left depth frees)
            (terms (size - 1 - left) depth frees)
          |> List.map (fun (f, x) -> App (f, x)))
        (range 1 (size - 2)) in
    lambdas @ applications
let up_to size frees =
  List.concat_map (fun n -> terms n 0 frees) (range 1 size)

(* The free names collide with the first letters [show] would
   choose, so that the printer has to skip them. *)
let open_terms = up_to 7 ["a"; "c"]
let closed_terms = up_to 10 []

(* Notation: [lam] produces the indices one would write by hand. *)
let () =
  assert (lam (fun x -> x) = identity);
  assert (lam (fun x -> x $ x) = self);
  assert (lam2 (fun x _ -> x) = Lam (Lam (Bound 1)));
  assert (lam2 (fun x y -> x $ y $ x)
          = Lam (Lam (App (App (Bound 1, Bound 0), Bound 1))));
  assert (lam (fun x -> x $ lam (fun _ -> x))
          = Lam (App (Bound 0, Lam (Bound 1))));
  assert (lam3 (fun x y z -> z $ y $ x)
          = Lam (Lam (Lam
              (App (App (Bound 0, Bound 1), Bound 2)))));
  assert (lam4 (fun w _ _ _ -> w)
          = Lam (Lam (Lam (Lam (Bound 3)))));
  (* a closed term used under binders keeps its own indices *)
  assert (lam (fun x -> self $ x)
          = Lam (App (Lam (App (Bound 0, Bound 0)), Bound 0)));
  (* a free variable stays free *)
  assert (lam (fun x -> x $ Free "y")
          = Lam (App (Bound 0, Free "y")));
  assert (List.for_all well_scoped
            [identity; self; omega; discarded; theta; y_comb; fix])

(* Printing and reading back agree. *)
let () =
  assert (List.length open_terms > 1000);
  List.iter (fun t ->
      assert (well_scoped t);
      assert (read (show t) = t))
    (open_terms @ closed_terms);
  (* deeper than the alphabet *)
  let rec nest n = if n = 0 then Bound 0 else Lam (nest (n - 1)) in
  let deep = Lam (App (nest 60, Free "b")) in
  assert (read (show deep) = deep)

(* [show] respects binding: one string per term, and no more. The
   names in the source text do not matter; the binding does. *)
let () =
  let distinct terms =
    let strings = List.map show terms in
    List.length (List.sort_uniq compare strings)
    = List.length terms in
  assert (distinct open_terms);
  assert (distinct closed_terms);
  (* alpha-equivalent texts give one term, printed alike *)
  List.iter (fun (one, other) ->
      assert (read one = read other);
      assert (show (read one) = show (read other)))
    ["fun x -> x", "fun y -> y";
     "fun x y -> y x", "fun p q -> q p";
     "fun x -> x (fun y -> x y)", "fun u -> u (fun x -> u x)";
     "fun f -> f a", "fun g -> g a"];
  (* the same names, bound differently, print differently *)
  List.iter (fun (one, other) ->
      assert (read one <> read other);
      assert (show (read one) <> show (read other)))
    ["fun x y -> x", "fun x y -> y";
     "fun x -> fun x -> x", "fun y -> fun x -> y";
     "fun x -> x a", "fun a -> a a"];
  assert (show (read "fun x -> x a") = "fun b -> b a");
  assert (read "fun x -> x" = read "fun y -> y");
  assert (show (read "fun x y -> y x") = "fun a b -> b a");
  assert (read "fun x y -> x" <> read "fun x y -> y");
  assert (read "fun x -> fun x -> x" = Lam (Lam (Bound 0)));
  assert (read "fun x -> (fun y -> x) x"
          = Lam (App (Lam (Bound 1), Bound 0)));
  assert (read "f (g x) y"
          = App (App (Free "f", App (Free "g", Free "x")),
                 Free "y"));
  assert (show (Lam (App (Bound 0, Free "a"))) = "fun b -> b a");
  assert (show (App (identity, identity))
          = "(fun a -> a) (fun a -> a)");
  assert (show (Lam (Bound 2)) = "fun a -> #1");
  List.iter (fun text ->
      assert (match read text with
        | _ -> false
        | exception Invalid_argument _ -> true))
    [""; "fun -> x"; "(x"; "x)"; "fun x"; "x # y"; "f fun x -> x"]

(* The two strategies agree: when call-by-value reaches a value and
   normal order reaches a normal form, the value has that normal
   form. Call-by-value never finishes where normal order loops
   forever on the way to the outermost lambda. *)
let () =
  let compared = ref 0 and loops = ref 0 in
  List.iter (fun t ->
      match reduce ~fuel:60 value_step t,
            reduce ~fuel:300 normal_step t with
      | Done value, Done result ->
        incr compared;
        assert (reduce ~fuel:300 normal_step value = Done result)
      | Done value, Limit _ ->
        (* the value is a function whose body has no normal form *)
        incr loops;
        assert (match value with Lam _ -> true | _ -> false)
      | Limit _, _ -> incr loops)
    closed_terms;
  assert (!compared > 10_000 && !loops > 0);
  (* the standard examples *)
  assert (normal discarded = identity);
  assert (by_value discarded = None);
  assert (by_value omega = None)

(* Booleans, the conditional and pairs. *)
let () =
  let bools = [true; false] in
  List.iter (fun (x, y) ->
      let x' = encode_bool x and y' = encode_bool y in
      assert (decode_bool (c_and $ x' $ y') = (x && y));
      assert (normal (if_then_else $ x' $ Free "t" $ Free "e")
              = Free (if x then "t" else "e"));
      assert (decode_bool (c_first $ (c_pair $ x' $ y')) = x);
      assert (decode_bool (c_second $ (c_pair $ x' $ y')) = y))
    (pairs bools bools);
  assert (decode_bool c_true && not (decode_bool c_false));
  assert (match decode_bool identity with
    | _ -> false
    | exception Invalid_argument _ -> true)

(* Pair-encoded numbers. *)
let () =
  List.iter (fun n ->
      let n' = encode_pnat n in
      assert (decode_pnat n' = n);
      assert (decode_bool (pn_is_zero $ n') = (n = 0));
      assert (decode_pnat (pn_succ $ n') = n + 1);
      if n > 0 then assert (decode_pnat (pn_pred $ n') = n - 1))
    (range 0 6);
  assert (normal (pn_pred $ pn0) = c_false);
  List.iter (fun (m, n) ->
      let sum = pn_add $ encode_pnat m $ encode_pnat n in
      assert (decode_pnat sum = m + n);
      assert (add_by_value m n = m + n))
    (pairs (range 0 3) (range 0 3));
  assert (add_by_value 3 7 = 10);
  (* unguarded, the recursion does not stop under call-by-value *)
  assert (by_value (pn_add $ encode_pnat 3 $ encode_pnat 3) = None)

(* Church numerals and their arithmetic. *)
let () =
  assert ([cn0; cn1; cn2; cn3] = List.map church (range 0 3));
  assert (cn0 = c_false);
  List.iter (fun n ->
      let n' = church n in
      assert (well_scoped n');
      assert (decode_cnat n' = n);
      assert (normal (cn_succ $ n') = church (n + 1));
      assert (decode_cnat (cn_pred $ n') = max 0 (n - 1));
      assert (decode_bool (cn_is_zero $ n') = (n = 0)))
    (range 0 8);
  List.iter (fun (m, n) ->
      let m' = church m and n' = church n in
      assert (normal (cn_add $ m' $ n') = church (m + n));
      assert (normal (cn_mult $ m' $ n') = church (m * n));
      (* evaluated by value first, the results are the same *)
      match by_value (cn_add $ m' $ n'),
            by_value (cn_mult $ m' $ n') with
      | Some sum, Some product ->
        assert (decode_cnat sum = m + n);
        assert (decode_cnat product = m * n)
      | _ -> assert false)
    (pairs (range 0 5) (range 0 5));
  assert (match decode_cnat c_true with
    | _ -> false
    | exception Invalid_argument _ -> true)

(* The fixpoint combinators and the factorial. *)
let () =
  let ignore_self = lam2 (fun _ n -> n) in
  let finishes step combinator =
    reduce ~fuel:1000 step (combinator $ ignore_self $ identity)
    = Done identity in
  let all = [theta; y_comb; fix] in
  assert (List.for_all (finishes normal_step) all);
  assert (not (finishes value_step theta));
  assert (not (finishes value_step y_comb));
  assert (finishes value_step fix);
  let factorial n = List.fold_left ( * ) 1 (range 1 n) in
  List.iter (fun n ->
      assert (decode_cnat (fact $ church n) = factorial n);
      match by_value (fact_guarded $ church n) with
      | Some value -> assert (decode_cnat value = factorial n)
      | None -> assert false)
    (range 0 3);
  (* with either other combinator, under normal order *)
  let body =
    lam2 (fun f n ->
      if_then_else $ (cn_is_zero $ n)
        $ cn1
        $ (cn_mult $ n $ (f $ (cn_pred $ n)))) in
  assert (fact = (fix $ body));
  assert (decode_cnat (theta $ body $ cn3) = 6);
  assert (decode_cnat (y_comb $ body $ cn3) = 6);
  assert (by_value (fact $ cn3) = None)

(* Scott lists and trees, Scott numerals, Church lists. *)
let () =
  let scott_list ns =
    List.fold_right (fun n rest -> cons $ church n $ rest)
      ns nil in
  let church_list ns =
    List.fold_right (fun n rest -> ch_cons $ church n $ rest)
      ns ch_nil in
  List.iter (fun ns ->
      let sum = List.fold_left ( + ) 0 ns in
      assert (decode_cnat (addlist $ scott_list ns) = sum);
      assert (decode_cnat (ch_sum $ church_list ns) = sum);
      match by_value (addlist $ scott_list ns) with
      | Some value -> assert (decode_cnat value = sum)
      | None -> assert false)
    [[]; [0]; [4]; [1; 2; 7]; [3; 0; 2; 1]];
  let subtree = node $ (leaf $ cn3) $ (leaf $ church 7) in
  let tree = node $ subtree $ (leaf $ cn1) in
  assert (decode_cnat (addtree $ (leaf $ cn2)) = 2);
  assert (decode_cnat (addtree $ subtree) = 10);
  assert (decode_cnat (addtree $ tree) = 11);
  (match by_value (addtree $ tree) with
   | Some value -> assert (decode_cnat value = 11)
   | None -> assert false);
  let rec scott n =
    if n = 0 then scott_zero else scott_succ $ scott (n - 1) in
  assert (scott_succ = Lam (Lam (Lam (App (Bound 0, Bound 2)))));
  assert (scott_zero = c_true);
  assert (normal (scott_pred $ scott_zero) = scott_zero);
  List.iter (fun n ->
      let n' = scott n in
      assert (normal (scott_pred $ (scott_succ $ n')) = normal n'))
    (range 0 5)

(* The step counts quoted in Chapter 5. *)
let () =
  let twice_used = lam (fun x -> x $ x) $ (identity $ identity) in
  assert (count normal_step twice_used = 4);
  assert (count value_step twice_used = 3);
  assert (count normal_step (fact $ cn3) = 710);
  assert (count value_step (fact_guarded $ cn3) = 121);
  (match by_value (fact_guarded $ cn3) with
   | Some value ->
     assert (count normal_step value = 178);
     assert (count value_step (fact_guarded $ cn3)
             + count normal_step value = 299)
   | None -> assert false);
  (* Section 5.8: Theta F reaches F (Theta F) in two steps; by
     value, Y F unfolds one F per step and fix F stops after two
     steps at a function *)
  let big_f = Free "F" in
  assert (reduce ~fuel:2 normal_step (theta $ big_f)
          = Limit (big_f $ (theta $ big_f)));
  let ignore_self = lam2 (fun _ n -> n) in
  let w = lam (fun x -> ignore_self $ (x $ x)) in
  assert (reduce ~fuel:2 value_step (y_comb $ ignore_self)
          = Limit (ignore_self $ (w $ w)));
  assert (count value_step (fix $ ignore_self) = 2);
  (* Section 5.9: the Scott predecessor takes the same number of
     steps on every successor; the Church one grows with n *)
  let rec scott n =
    if n = 0 then scott_zero else scott_succ $ scott (n - 1) in
  let scott_steps n =
    count normal_step (scott_pred $ normal (scott n)) in
  let church_steps n =
    count normal_step (cn_pred $ church n) in
  List.iter (fun n ->
      assert (scott_steps n = scott_steps 1);
      assert (church_steps (n + 1) > church_steps n))
    (range 1 8);
  (* [count] and [reduce] count the same steps *)
  assert (reduce ~fuel:709 normal_step (fact $ cn3)
          <> Done (church 6));
  assert (reduce ~fuel:710 normal_step (fact $ cn3)
          = Done (church 6))

(* [trace] prints one term per line and stops with the fuel or
   with the reduction. Dune compares the output with
   laws.expected. *)
let () =
  trace ~fuel:1 value_step discarded;
  trace ~fuel:5 normal_step discarded
