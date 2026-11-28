(* Chapter 8 prelude: definitions from Chapters 6 and 7 that the examples use *)

(* concat_map and the "bind" operator of Chapter 6 *)
let concat_map = List.concat_map
let ( |-> ) x f = concat_map f x

(* Integers from a to b *)
let rec from_to a b = if a > b then [] else a :: from_to (a + 1) b

(* Countdown problem types from Chapter 6, for the opening examples *)
type op = Add | Sub | Mul | Div

let apply op x y =
  match op with
  | Add -> x + y
  | Sub -> x - y
  | Mul -> x * y
  | Div -> x / y

let valid op x y =
  match op with
  | Add -> true
  | Sub -> x > y
  | Mul -> true
  | Div -> x mod y = 0

type expr = Val of int | App of op * expr * expr

let rec eval = function
  | Val n -> if n > 0 then Some n else None
  | App (o, l, r) ->
    Option.bind (eval l) (fun x ->
      Option.bind (eval r) (fun y ->
        if valid o x y then Some (apply o x y) else None))

(* Subsequences *)
let rec subs = function
  | [] -> [[]]
  | x::xs -> let rest = subs xs in rest @ List.map (fun ys -> x::ys) rest

(* Permutations *)
let rec interleave x = function
  | [] -> [[x]]
  | y::ys -> (x::y::ys) :: List.map (fun zs -> y::zs) (interleave x ys)

let rec perms = function
  | [] -> [[]]
  | x::xs -> concat_map (interleave x) (perms xs)

(* Choices: non-empty subsequences with their permutations *)
let choices l = concat_map perms (List.filter ((<>) []) (subs l))

(* Split a list into two non-empty parts *)
let split l =
  let rec aux lhs acc = function
    | [] | [_] -> []
    | [y; z] -> (List.rev (y::lhs), [z])::acc
    | hd::rhs ->
      let lhs = hd::lhs in
      aux lhs ((List.rev lhs, rhs)::acc) rhs in
  aux [] [] l

(* Grouping and map-reduce from Chapter 6, for merging weighted outcomes *)
let collect l =
  match List.sort (fun x y -> compare (fst x) (fst y)) l with
  | [] -> []
  | (k0, v0)::tl ->
    let k0, vs, l = List.fold_left
      (fun (k0, vs, l) (kn, vn) ->
        if k0 = kn then k0, vn::vs, l
        else kn, [vn], (k0, List.rev vs)::l)
      (k0, [v0], []) tl in
    List.rev ((k0, List.rev vs)::l)

let map_reduce mapf redf base l =
  List.map mapf l
  |> collect
  |> List.map (fun (k, vs) -> k, List.fold_right redf vs base)
