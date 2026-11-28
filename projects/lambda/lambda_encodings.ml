(* The encodings of Chapter 5, in the order the chapter introduces
   them. Each encoding is a closed term of Expressions.Lambda. *)
open Expressions.Lambda
open Lambda_terms

(* $MDX part-begin=booleans *)
let c_true = lam2 (fun x _y -> x)   (* select the first argument *)
let c_false = lam2 (fun _x y -> y)  (* select the second *)
(* $MDX part-end *)

(* $MDX part-begin=conjunction *)
(* if x then y else false *)
let c_and = lam2 (fun x y -> x $ y $ c_false)
(* $MDX part-end *)

(* $MDX part-begin=bool_codec *)
let encode_bool b = if b then c_true else c_false
let decode_bool term =
  let result = normal term in
  if result = c_true then true
  else if result = c_false then false
  else invalid_arg "decode_bool: not a boolean"
(* $MDX part-end *)

(* $MDX part-begin=conditional *)
(* The boolean selects the branch. *)
let if_then_else = lam3 (fun b t e -> b $ t $ e)
(* $MDX part-end *)

(* $MDX part-begin=pairs *)
(* We couple things by passing them together. *)
let c_pair = lam3 (fun m n x -> x $ m $ n)
let c_first = lam (fun p -> p $ c_true)
let c_second = lam (fun p -> p $ c_false)
(* $MDX part-end *)

(* $MDX part-begin=pair_numbers *)
(* Start with the identity. *)
let pn0 = lam (fun x -> x)
(* Stack another pair. *)
let pn_succ = lam (fun n -> c_pair $ c_false $ n)

(* Extract the nested number. *)
let pn_pred = lam (fun x -> x $ c_false)
(* Check for the base case. *)
let pn_is_zero = lam (fun x -> x $ c_true)
(* $MDX part-end *)

(* $MDX part-begin=pair_number_codec *)
let rec encode_pnat n =
  if n <= 0 then pn0 else pn_succ $ encode_pnat (n - 1)
let rec decode_pnat term =
  if decode_bool (pn_is_zero $ term) then 0
  else 1 + decode_pnat (pn_pred $ term)
(* $MDX part-end *)

(* $MDX part-begin=church_numerals *)
let cn0 = lam2 (fun _f x -> x)   (* the same term as c_false *)
let cn1 = lam2 (fun f x -> f $ x)
let cn2 = lam2 (fun f x -> f $ (f $ x))
let cn3 = lam2 (fun f x -> f $ (f $ (f $ x)))
(* $MDX part-end *)

(* $MDX part-begin=church_successor *)
let cn_succ = lam3 (fun n f x -> f $ (n $ f $ x))
(* $MDX part-end *)

(* $MDX part-begin=church_codec *)
let church n =
  if n < 0 then invalid_arg "negative numeral";
  let rec times n =
    if n = 0 then Bound 0 else App (Bound 1, times (n - 1)) in
  Lam (Lam (times n))

let decode_cnat term =
  let rec count = function
    | Bound 0 -> 0
    | App (Bound 1, rest) -> 1 + count rest
    | _ -> invalid_arg "decode_cnat: not a numeral" in
  match normal term with
  | Lam (Lam body) -> count body
  | _ -> invalid_arg "decode_cnat: not a numeral"
(* $MDX part-end *)

(* $MDX part-begin=church_arithmetic *)
(* Put n more f in front. *)
let cn_add = lam4 (fun n m f x -> n $ f $ (m $ f $ x))
(* Repeat "m of f" n times. *)
let cn_mult = lam3 (fun n m f -> n $ (m $ f))
(* $MDX part-end *)

(* $MDX part-begin=church_predecessor *)
let cn_pred =
  lam3 (fun n f x ->
    n
      $ lam2 (fun g h -> h $ (g $ f))  (* s: one more link *)
      $ lam (fun _ -> x)               (* z: the start *)
      $ lam (fun u -> u))              (* finally, the identity *)
(* $MDX part-end *)

(* $MDX part-begin=fixpoints *)
let theta =
  let a = lam2 (fun x y -> y $ (x $ x $ y)) in
  a $ a
let y_comb =
  lam (fun f ->
    let w = lam (fun x -> f $ (x $ x)) in
    w $ w)
let fix =
  lam (fun f' ->
    let v = lam2 (fun f x -> f' $ (f $ f) $ x) in
    v $ v)
(* $MDX part-end *)

(* $MDX part-begin=factorial *)
let cn_is_zero = lam (fun n -> n $ lam (fun _ -> c_false) $ c_true)

let fact =
  fix $ lam2 (fun f n ->
    if_then_else $ (cn_is_zero $ n)
      $ cn1
      $ (cn_mult $ n $ (f $ (cn_pred $ n))))
(* $MDX part-end *)

(* $MDX part-begin=lists_and_trees *)
let nil = lam2 (fun _x y -> y)
let cons = lam4 (fun h t x _y -> x $ h $ t)
let addlist =
  fix $ lam2 (fun f l ->
    l $ lam2 (fun h t -> cn_add $ h $ (f $ t)) $ cn0)

let leaf = lam3 (fun n x _y -> x $ n)
let node = lam4 (fun l r _x y -> y $ l $ r)
let addtree =
  fix $ lam2 (fun f t ->
    t $ lam (fun n -> n)
      $ lam2 (fun l r -> cn_add $ (f $ l) $ (f $ r)))
(* $MDX part-end *)

(* $MDX part-begin=scott_numerals *)
let scott_zero = lam2 (fun z _s -> z)
let scott_succ = lam3 (fun n _z s -> s $ n)
let scott_pred = lam (fun n -> n $ scott_zero $ identity)
(* $MDX part-end *)

(* $MDX part-begin=church_lists *)
let ch_nil = lam2 (fun _c n -> n)
let ch_cons = lam4 (fun h t c n -> c $ h $ (t $ c $ n))
let ch_sum = lam (fun l -> l $ cn_add $ cn0)    (* no fix needed *)
(* $MDX part-end *)

(* $MDX part-begin=pair_addition *)
let pn_add =
  fix $ lam3 (fun f m n ->
    if_then_else $ (pn_is_zero $ m)
      $ n
      $ (pn_succ $ (f $ (pn_pred $ m) $ n)))
(* $MDX part-end *)

(* $MDX part-begin=guarded_addition *)
let pn_add_guarded =
  fix $ lam3 (fun f m n ->
    if_then_else $ (pn_is_zero $ m)
      $ lam (fun _ -> n)
      $ lam (fun _ -> pn_succ $ (f $ (pn_pred $ m) $ n))
      $ identity)

let add_by_value m n =
  let term = pn_add_guarded $ encode_pnat m $ encode_pnat n in
  match by_value term with
  | Some value -> decode_pnat value
  | None -> failwith "out of fuel"
(* $MDX part-end *)

(* $MDX part-begin=guarded_factorial *)
let fact_guarded =
  fix $ lam2 (fun f n ->
    if_then_else $ (cn_is_zero $ n)
      $ lam (fun _ -> cn1)
      $ lam (fun _ -> cn_mult $ n $ (f $ (cn_pred $ n)))
      $ identity)
(* $MDX part-end *)
