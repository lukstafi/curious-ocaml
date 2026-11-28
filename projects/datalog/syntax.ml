(* Datalog programs as data, with a parser and a printer for the
   usual concrete syntax:
     path(X, Z) :- edge(X, Y), path(Y, Z).
   Variables are capitalized, constants are not, and % starts a
   comment that runs to the end of the line. *)

(* $MDX part-begin=syntax *)
type term = Var of string | Const of string

type atom = { pred : string; args : term list }

type rule = { head : atom; body : atom list }
(* A fact is a rule with an empty body and a ground head. *)

type program = rule list
(* $MDX part-end *)

(* $MDX part-begin=print *)
let show_term = function Var v | Const v -> v

let show_atom a =
  if a.args = [] then a.pred
  else
    a.pred ^ "(" ^ String.concat ", " (List.map show_term a.args)
    ^ ")"

let show_rule r =
  if r.body = [] then show_atom r.head ^ "."
  else
    show_atom r.head ^ " :- "
    ^ String.concat ", " (List.map show_atom r.body)
    ^ "."

let show_program p = String.concat "\n" (List.map show_rule p)
(* $MDX part-end *)

(* Tokens. *)

type token =
  | Lower of string             (* a constant or predicate name *)
  | Upper of string             (* a variable *)
  | Lparen | Rparen | Comma | Dot
  | If                          (* ":-" between head and body *)

exception Syntax_error of string

let is_word_char c =
  match c with
  | 'a' .. 'z' | 'A' .. 'Z' | '0' .. '9' | '_' -> true
  | _ -> false

(* $MDX part-begin=tokenize *)
let tokenize text =
  let n = String.length text in
  let rec go i acc =
    if i >= n then List.rev acc
    else
      match text.[i] with
      | ' ' | '\t' | '\n' | '\r' -> go (i + 1) acc
      | '%' ->                  (* a comment: skip the line *)
          (match String.index_from_opt text i '\n' with
           | Some j -> go j acc
           | None -> List.rev acc)
      | '(' -> go (i + 1) (Lparen :: acc)
      | ')' -> go (i + 1) (Rparen :: acc)
      | ',' -> go (i + 1) (Comma :: acc)
      | '.' -> go (i + 1) (Dot :: acc)
      | ':' when i + 1 < n && text.[i + 1] = '-' ->
          go (i + 2) (If :: acc)
      | c when is_word_char c ->
          let j = ref i in
          while !j < n && is_word_char text.[!j] do incr j done;
          let word = String.sub text i (!j - i) in
          let token =
            match c with
            | 'A' .. 'Z' -> Upper word
            | _ -> Lower word in
          go !j (token :: acc)
      | c ->
          raise (Syntax_error (Printf.sprintf
            "unexpected character %C at %d" c i))
  in
  go 0 []
(* $MDX part-end *)

(* $MDX part-begin=parse *)
(* Each parser takes the remaining tokens and returns what it
   read together with the tokens after it. *)
let error what =
  raise (Syntax_error ("expected " ^ what))

let read_term = function
  | Upper v :: rest -> Var v, rest
  | Lower c :: rest -> Const c, rest
  | _ -> error "a variable or a constant"

let rec read_list item tokens =       (* item, item, ..., item *)
  let x, rest = item tokens in
  match rest with
  | Comma :: rest ->
      let xs, rest = read_list item rest in
      x :: xs, rest
  | _ -> [ x ], rest

let read_atom = function
  | Lower pred :: Lparen :: rest ->
      let args, rest = read_list read_term rest in
      (match rest with
       | Rparen :: rest -> { pred; args }, rest
       | _ -> error "')'")
  | Lower pred :: rest -> { pred; args = [] }, rest
  | _ -> error "a predicate name"

let read_rule tokens =
  let head, rest = read_atom tokens in
  match rest with
  | Dot :: rest -> { head; body = [] }, rest
  | If :: rest ->
      let body, rest = read_list read_atom rest in
      (match rest with
       | Dot :: rest -> { head; body }, rest
       | _ -> error "'.' after the body")
  | _ -> error "'.' or ':-' after the head"

let parse text : program =
  let rec rules = function
    | [] -> []
    | tokens ->
        let r, rest = read_rule tokens in
        r :: rules rest in
  rules (tokenize text)
(* $MDX part-end *)

(* $MDX part-begin=check *)
let vars atoms =
  List.concat_map
    (fun a ->
      List.filter_map
        (function Var v -> Some v | Const _ -> None) a.args)
    atoms

(* Range restriction: every variable of a head occurs in the body
   of its rule, so each derived fact is ground. *)
let check (p : program) =
  let unsafe r =
    List.find_opt
      (fun v -> not (List.mem v (vars r.body))) (vars [ r.head ])
  in
  let rec go = function
    | [] -> Ok ()
    | r :: rest ->
        (match unsafe r with
         | None -> go rest
         | Some v ->
             Error (Printf.sprintf
               "unsafe rule %s: variable %s is not in the body"
               (show_rule r) v)) in
  go p
(* $MDX part-end *)
