(* A workbench for the lambda terms of Expressions.Lambda: writing
   terms with OCaml binders, printing and reading them, running
   them under either strategy, and counting steps. *)
open Expressions.Lambda

(* $MDX part-begin=first_terms *)
let identity = Lam (Bound 0)
let self = Lam (App (Bound 0, Bound 0))
let omega = App (self, self)
let discarded = App (Lam identity, omega)
(* $MDX part-end *)

(* $MDX part-begin=notation *)
(* The deepest nesting of lambdas. *)
let rec height = function
  | Lam body -> 1 + height body
  | App (f, x) -> max (height f) (height x)
  | Bound _ | Free _ -> 0

(* Turn a free name into an index. *)
let rec bind name depth = function
  | Free x when x = name -> Bound depth
  | (Free _ | Bound _) as term -> term
  | Lam body -> Lam (bind name (depth + 1) body)
  | App (f, x) -> App (bind name depth f, bind name depth x)

let lam f =
  let name = "#" ^ string_of_int (height (f (Free "#"))) in
  Lam (bind name 0 (f (Free name)))
let lam2 f = lam (fun x -> lam (fun y -> f x y))
let lam3 f = lam (fun x -> lam2 (f x))
let lam4 f = lam (fun x -> lam3 (f x))

(* Application. It associates to the left and binds as loosely
   as [=]. *)
let ( $ ) f x = App (f, x)
(* $MDX part-end *)

(* $MDX part-begin=show *)
let rec free_names = function
  | Free x -> [x]
  | Bound _ -> []
  | Lam body -> free_names body
  | App (f, x) -> free_names f @ free_names x

let show term =
  let taken = free_names term in
  (* a, b, ..., z, a1, b1, ... *)
  let letter i =
    String.make 1 (Char.chr (97 + i mod 26))
    ^ (if i < 26 then "" else string_of_int (i / 26)) in
  (* the name of binder number k: the k-th letter not taken *)
  let rec name k i =
    if List.mem (letter i) taken then name k (i + 1)
    else if k = 0 then letter i
    else name (k - 1) (i + 1) in
  let paren wrap s = if wrap then "(" ^ s ^ ")" else s in
  (* level 0: no parentheses; 1: function part; 2: argument *)
  let rec go depth level = function
    | Bound k when k >= depth -> "#" ^ string_of_int (k - depth)
    | Bound k -> name (depth - k - 1) 0
    | Free x -> x
    | App (f, x) ->
      paren (level > 1) (go depth 1 f ^ " " ^ go depth 2 x)
    | Lam _ as term ->
      paren (level > 0) ("fun" ^ binders depth term)
  and binders depth = function
    | Lam body -> " " ^ name depth 0 ^ binders (depth + 1) body
    | body -> " -> " ^ go depth 0 body in
  go 0 0 term
(* $MDX part-end *)

(* [read] is the inverse of [show]. It accepts
     term ::= fun x1 ... xn -> term | atom atom ...
     atom ::= x | ( term )
   A name bound by an enclosing [fun] becomes an index, counted
   from the nearest binder; any other name is a free variable. *)
let tokens text =
  let is_name_char = function
    | 'a' .. 'z' | 'A' .. 'Z' | '0' .. '9' | '_' | '\'' -> true
    | _ -> false in
  let n = String.length text in
  let rec name_end j =
    if j < n && is_name_char text.[j] then name_end (j + 1)
    else j in
  let rec scan i =
    if i >= n then []
    else match text.[i] with
      | ' ' | '\n' | '\t' -> scan (i + 1)
      | '(' -> "(" :: scan (i + 1)
      | ')' -> ")" :: scan (i + 1)
      | '-' when i + 1 < n && text.[i + 1] = '>' ->
        "->" :: scan (i + 2)
      | c when is_name_char c ->
        let j = name_end i in
        String.sub text i (j - i) :: scan j
      | c ->
        invalid_arg (Printf.sprintf "read: unexpected %c" c) in
  scan 0

let read text =
  let is_name token =
    not (List.mem token ["("; ")"; "->"; "fun"]) in
  let variable env x =
    let rec find k = function
      | [] -> Free x
      | y :: rest ->
        if x = y then Bound k else find (k + 1) rest in
    find 0 env in
  (* Each function returns a term and the tokens after it. [env]
     lists the enclosing binders, nearest first. *)
  let rec term env = function
    | "fun" :: x :: rest when is_name x ->
      let body, rest = binders (x :: env) rest in
      Lam body, rest
    | "fun" :: _ -> invalid_arg "read: fun needs a parameter"
    | tokens ->
      let head, rest = atom env tokens in
      arguments env head rest
  and binders env = function
    | "->" :: rest -> term env rest
    | x :: rest when is_name x ->
      let body, rest = binders (x :: env) rest in
      Lam body, rest
    | _ -> invalid_arg "read: expected a parameter or ->"
  and arguments env f tokens =
    match tokens with
    | token :: _ when token = "(" || is_name token ->
      let x, rest = atom env tokens in
      arguments env (App (f, x)) rest
    | _ -> f, tokens
  and atom env = function
    | "(" :: rest ->
      (match term env rest with
       | inner, ")" :: rest -> inner, rest
       | _ -> invalid_arg "read: expected )")
    | x :: rest when is_name x -> variable env x, rest
    | _ -> invalid_arg "read: expected a variable or (" in
  match term [] (tokens text) with
  | result, [] -> result
  | _ -> invalid_arg "read: unexpected input after the term"

(* $MDX part-begin=run *)
let normal term =
  match reduce ~fuel:100_000 normal_step term with
  | Done result -> result
  | Limit _ -> failwith "normal: out of fuel"

let by_value term =
  match reduce ~fuel:10_000 value_step term with
  | Done value -> Some value
  | Limit _ -> None

let trace ~fuel step term =
  let rec loop fuel term =
    print_endline (show term);
    if fuel > 0 then Option.iter (loop (fuel - 1)) (step term) in
  loop fuel term
(* $MDX part-end *)

(* $MDX part-begin=count *)
let count step term =
  let rec loop n term =
    match step term with
    | None -> n
    | Some next -> loop (n + 1) next in
  loop 0 term
(* $MDX part-end *)
