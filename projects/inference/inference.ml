(* Type inference by solving equations: Chapter 4, Sections
   4.1 and 4.3.  [infer] follows the constraints of Section 4.3,
   [infer_direct] the solve-as-you-go method of Section 4.1. *)

(* $MDX part-begin=types *)
type typ =
  | TVar of int                  (* An unknown, alpha_n. *)
  | TCon of string * typ list    (* int, bool, list, ->, * *)

let int_t = TCon ("int", [])
let bool_t = TCon ("bool", [])
let ( @-> ) a b = TCon ("->", [a; b])  (* Right-associative. *)
let list_t a = TCon ("list", [a])
let pair_t a b = TCon ("*", [a; b])
(* $MDX part-end *)

(* Fresh unknowns are numbered from 0 within one inference. *)
let counter = ref 0
let reset () = counter := 0
let fresh_var () = let v = !counter in incr counter; v

(* Printing.  A namer numbers variables in order of first
   appearance; number 0 prints as 'a, 1 as 'b, and so on. *)
let make_namer () =
  let seen = ref [] in
  fun v ->
    match List.assoc_opt v !seen with
    | Some i -> i
    | None ->
        let i = List.length !seen in
        seen := (v, i) :: !seen; i

let var_name i =
  if i < 26 then Printf.sprintf "'%c" (Char.chr (97 + i))
  else Printf.sprintf "'t%d" i

(* Levels: 0 anywhere, 1 left of an arrow, 2 inside a pair
   or before a postfix constructor such as list. *)
let rec show_at name level t =
  let paren b s = if b then "(" ^ s ^ ")" else s in
  match t with
  | TVar v -> var_name (name v)
  | TCon ("->", [a; b]) ->
      let sa = show_at name 1 a in
      let sb = show_at name 0 b in
      paren (level >= 1) (sa ^ " -> " ^ sb)
  | TCon ("*", [a; b]) ->
      let sa = show_at name 2 a in
      let sb = show_at name 2 b in
      paren (level >= 2) (sa ^ " * " ^ sb)
  | TCon (c, []) -> c
  | TCon (c, [a]) -> show_at name 2 a ^ " " ^ c
  | TCon (c, args) ->
      let args = List.map (show_at name 0) args in
      "(" ^ String.concat ", " args ^ ") " ^ c

let show_type_with name t = show_at name 0 t
let show_type t = show_type_with (make_namer ()) t

(* Several types printed with one naming. *)
let show_types ts =
  let name = make_namer () in
  List.map (show_type_with name) ts

(* $MDX part-begin=substitution *)
type subst = (int * typ) list    (* [alpha_1 := tau_1; ...] *)

let rec apply s t =
  match t with
  | TVar v ->
      (match List.assoc_opt v s with Some u -> u | None -> t)
  | TCon (c, ts) -> TCon (c, List.map (apply s) ts)

let rec occurs v t =
  match t with
  | TVar w -> v = w
  | TCon (_, ts) -> List.exists (occurs v) ts

(* Extend an idempotent s with v := t, where t is already
   substituted and v not in it: the result stays idempotent. *)
let bind v t s =
  (v, t) :: List.map (fun (w, u) -> (w, apply [v, t] u)) s
(* $MDX part-end *)

(* Free variables in order of first appearance. *)
let free_vars t =
  let rec go acc t =
    match t with
    | TVar v -> if List.mem v acc then acc else v :: acc
    | TCon (_, ts) -> List.fold_left go acc ts in
  List.rev (go [] t)

(* $MDX part-begin=unify *)
type error =
  | Clash of typ * typ    (* Different type constructors. *)
  | Occurs of int * typ   (* The unknown occurs in the type. *)
  | Unbound of string     (* A name not in the environment. *)

let rec unify s t1 t2 =
  match apply s t1, apply s t2 with
  | TVar a, TVar b when a = b -> Ok s
  | t, TVar v | TVar v, t ->            (* A solution for v. *)
      if occurs v t then Error (Occurs (v, t))
      else Ok (bind v t s)
  | TCon (f, ts1), TCon (g, ts2) ->
      if f <> g || List.length ts1 <> List.length ts2
      then Error (Clash (TCon (f, ts1), TCon (g, ts2)))
      else unify_all s ts1 ts2        (* Argument-wise. *)

and unify_all s ts1 ts2 =
  match ts1, ts2 with
  | t1 :: r1, t2 :: r2 ->
      (match unify s t1 t2 with
       | Ok s -> unify_all s r1 r2
       | Error e -> Error e)
  | _ -> Ok s

(* A most general unifier of a list of equations. *)
let mgu eqs =
  List.fold_left
    (fun acc (t1, t2) ->
      match acc with Ok s -> unify s t1 t2 | e -> e)
    (Ok []) eqs
(* $MDX part-end *)

let show_error e =
  match e with
  | Clash (t1, t2) ->
      (match show_types [t1; t2] with
       | [s1; s2] ->
           Printf.sprintf "type %s does not unify with %s" s1 s2
       | _ -> assert false)
  | Occurs (v, t) ->
      (match show_types [TVar v; t] with
       | [s1; s2] ->
           Printf.sprintf
             "the type variable %s occurs inside %s" s1 s2
       | _ -> assert false)
  | Unbound x -> "unbound variable " ^ x

exception Type_error of error

(* $MDX part-begin=expr *)
type expr =
  | Var of string
  | Int of int
  | Fun of string * expr               (* fun x -> e *)
  | App of expr * expr                 (* e1 e2 *)
  | Ctor of string * expr list         (* K e1 ... en *)
  | If of expr * expr * expr
  | Let of string * expr * expr        (* let x = e1 in e2 *)
  | Letrec of string * expr * expr     (* let rec x = ... *)

(* Sigma: K : forall alphas. tau_1 * ... * tau_n -> result. *)
let sigma : (string * (int list * typ list * typ)) list = [
  "true", ([], [], bool_t);
  "false", ([], [], bool_t);
  "[]", ([-1], [], list_t (TVar (-1)));
  "::", ([-1], [TVar (-1); list_t (TVar (-1))],
         list_t (TVar (-1)));
  ",", ([-1; -2], [TVar (-1); TVar (-2)],
        pair_t (TVar (-1)) (TVar (-2)));
]

(* Primitives, with their parameters (negative numbers,
   never confused with fresh unknowns) and types. *)
let primitives : (string * (int list * typ)) list = [
  "+", ([], int_t @-> int_t @-> int_t);
  "=", ([], int_t @-> int_t @-> bool_t);
  "not", ([], bool_t @-> bool_t);
  "fst", ([-1; -2], pair_t (TVar (-1)) (TVar (-2)) @-> TVar (-1));
  "snd", ([-1; -2], pair_t (TVar (-1)) (TVar (-2)) @-> TVar (-2));
]
(* $MDX part-end *)

(* $MDX part-begin=constraints *)
type constr =
  | True                         (* The empty conjunction. *)
  | Eq of typ * typ              (* tau_1 =. tau_2 *)
  | And of constr * constr       (* C_1 /\ C_2 *)
  | Exists of int list * constr  (* exists alphas. C *)

let conj c1 c2 =
  match c1, c2 with True, c | c, True -> c | _ -> And (c1, c2)
let exists vs c = if vs = [] then c else Exists (vs, c)

(* forall betas [exists alphas. D]. tau_x, D only equations. *)
type scheme = {
  betas : int list;
  alphas : int list;
  d : constr;
  tau_x : typ;
}

(* A function parameter x : alpha has a plain type. *)
let mono a = { betas = []; alphas = []; d = True; tau_x = TVar a }

let rec subst_constr s c =
  match c with
  | True -> True
  | Eq (t1, t2) -> Eq (apply s t1, apply s t2)
  | And (c1, c2) -> And (subst_constr s c1, subst_constr s c2)
  | Exists (vs, c) -> Exists (vs, subst_constr s c)

(* exists alphas. D, D without quantifiers.  Moving every
   exists outwards is safe: all unknowns are distinct. *)
let rec prenex c =
  match c with
  | True | Eq _ -> [], c
  | And (c1, c2) ->
      let a1, d1 = prenex c1 in
      let a2, d2 = prenex c2 in
      a1 @ a2, conj d1 d2
  | Exists (vs, c) ->
      let a, d = prenex c in
      vs @ a, d
(* $MDX part-end *)

(* $MDX part-begin=generate *)
let initial_env =
  List.map
    (fun (x, (ps, t)) ->
      x, { betas = ps; alphas = []; d = True; tau_x = t })
    primitives

let lookup x env =
  match List.assoc_opt x env with
  | Some s -> s
  | None -> raise (Type_error (Unbound x))

let constructor k =
  match List.assoc_opt k sigma with
  | Some c -> c
  | None -> raise (Type_error (Unbound k))

(* Fresh copies vs' of vs, and the substitution vs := vs'. *)
let renaming vs =
  let vs' = List.map (fun _ -> fresh_var ()) vs in
  vs', List.map2 (fun v v' -> v, TVar v') vs vs'

(* [[ env |- e : tau ]]; with ~poly:false, let binds x to a
   plain unknown, as fun does. *)
let rec generate ?(poly = true) env e tau =
  let gen = generate ~poly in
  match e with
  | Var x ->                                  (* Variables. *)
      let sch = lookup x env in
      let vs', r = renaming (sch.betas @ sch.alphas) in
      exists vs'
        (conj (subst_constr r sch.d)
           (Eq (apply r sch.tau_x, tau)))
  | Fun (x, body) ->                          (* Functions. *)
      let a1 = fresh_var () in
      let a2 = fresh_var () in
      let c = gen ((x, mono a1) :: env) body (TVar a2) in
      exists [a1; a2] (conj c (Eq (TVar a1 @-> TVar a2, tau)))
  | App (e1, e2) ->                        (* Applications. *)
      let a = fresh_var () in
      let c1 = gen env e1 (TVar a @-> tau) in
      let c2 = gen env e2 (TVar a) in
      exists [a] (conj c1 c2)
  | Int _ -> Eq (int_t, tau)     (* Constants: K without args. *)
  | Ctor (k, args) ->                      (* Constructors. *)
      let ps, arg_ts, res = constructor k in
      let ps', r = renaming ps in
      let cs = List.map2 (fun e t -> gen env e (apply r t))
          args arg_ts in
      let eq = Eq (apply r res, tau) in
      exists ps' (List.fold_right conj cs eq)
  | If (e0, e1, e2) ->      (* Not in 4.3: both branches tau. *)
      let c0 = gen env e0 bool_t in
      let c1 = gen env e1 tau in
      let c2 = gen env e2 tau in
      conj c0 (conj c1 c2)
  | Let (x, e1, e2) ->                  (* Let-expressions. *)
      let b = fresh_var () in
      let c = gen env e1 (TVar b) in
      let_body ~poly env x b c e2 tau
  | Letrec (x, e1, e2) ->    (* Recursive let-expressions. *)
      let b = fresh_var () in
      let c = gen ((x, mono b) :: env) e1 (TVar b) in
      let_body ~poly env x b c e2 tau

(* (exists b. C) /\ [[ env{x : forall b [C]. b} |- e2 : tau ]] *)
and let_body ~poly env x b c e2 tau =
  if poly then
    let alphas, d = prenex c in
    let sch = { betas = [b]; alphas; d; tau_x = TVar b } in
    conj (exists [b] c) (generate ~poly ((x, sch) :: env) e2 tau)
  else
    exists [b]
      (conj c (generate ~poly ((x, mono b) :: env) e2 tau))
(* $MDX part-end *)

(* $MDX part-begin=solve *)
(* The equations of a constraint, left to right.  Every
   unknown is fresh, so exists only marks a scope. *)
let rec equations c acc =
  match c with
  | True -> acc
  | Eq (t1, t2) -> (t1, t2) :: acc
  | And (c1, c2) -> equations c1 (equations c2 acc)
  | Exists (_, c) -> equations c acc

let solve c = mgu (equations c [])
(* $MDX part-end *)

(* Free unknowns of a constraint, in order of appearance. *)
let free_vars_constr c =
  let rec go bound acc c =
    match c with
    | True -> acc
    | Eq (t1, t2) ->
        let add acc v =
          if List.mem v bound || List.mem v acc then acc
          else v :: acc in
        List.fold_left add acc (free_vars t1 @ free_vars t2)
    | And (c1, c2) -> go bound (go bound acc c1) c2
    | Exists (vs, c) -> go (vs @ bound) acc c in
  List.rev (go [] [] c)

(* Free unknowns are named first, then bound ones in order. *)
let show_constr_with name c =
  List.iter (fun v -> ignore (name v)) (free_vars_constr c);
  let ty t = show_type_with name t in
  let rec conjuncts c =
    match c with And (c1, c2) -> conjuncts c1 @ conjuncts c2
               | c -> [c] in
  let rec show c =
    match c with
    | True -> "true"
    | Eq (t1, t2) -> let s1 = ty t1 in s1 ^ " = " ^ ty t2
    | And _ ->
        let parts = List.map show_conjunct (conjuncts c) in
        String.concat " /\\ " parts
    | Exists (vs, c) ->
        let vs = List.map (fun v -> var_name (name v)) vs in
        let body =
          match c with And _ -> "(" ^ show c ^ ")"
                     | _ -> show c in
        "exists " ^ String.concat " " vs ^ ". " ^ body
  and show_conjunct c =
    match c with Exists _ -> "(" ^ show c ^ ")" | _ -> show c in
  show c

let show_constr c = show_constr_with (make_namer ()) c

(* $MDX part-begin=infer *)
(* [[ initial_env |- e : beta ]] for a fresh beta. *)
let constraint_of ?(generalize = true) e =
  reset ();
  let beta = TVar (fresh_var ()) in
  beta, generate ~poly:generalize initial_env e beta

let infer ?(generalize = true) e =
  match constraint_of ~generalize e with
  | exception Type_error err -> Error (show_error err)
  | beta, c ->
      match solve c with
      | Ok s -> Ok (show_type (apply s beta))
      | Error err -> Error (show_error err)
(* $MDX part-end *)

(* The constraint, printed. *)
let show_constraint ?generalize e =
  match constraint_of ?generalize e with
  | exception Type_error err -> Error (show_error err)
  | _, c -> Ok (show_constr c)

(* The solution, named as in [show_constraint]. *)
let show_solution ?generalize e =
  match constraint_of ?generalize e with
  | exception Type_error err -> Error (show_error err)
  | _, c ->
      let name = make_namer () in
      ignore (show_constr_with name c);
      match solve c with
      | Error err -> Error (show_error err)
      | Ok s ->
          let s = List.sort
              (fun (v, _) (w, _) -> compare (name v) (name w)) s in
          let show_binding (v, t) =
            let sv = var_name (name v) in
            sv ^ " := " ^ show_type_with name t in
          Ok (String.concat "; " (List.map show_binding s))

(* $MDX part-begin=generalize *)
type poly = Forall of int list * typ   (* forall alphas. tau *)

(* Each use gets fresh unknowns in place of the parameters. *)
let instantiate (Forall (ps, t)) =
  let _, r = renaming ps in
  apply r t

(* Leftover unknowns not in the environment become
   parameters. *)
let generalize env_vars t =
  let ps = List.filter (fun v -> not (List.mem v env_vars))
      (free_vars t) in
  Forall (ps, t)
(* $MDX part-end *)

(* $MDX part-begin=direct *)
(* Section 4.1: ask for e : tau in env, extending the
   solution s found so far. *)
let rec walk ~poly env e tau s =
  let unify s t1 t2 =
    match unify s t1 t2 with
    | Ok s -> s
    | Error err -> raise (Type_error err) in
  match e with
  | Var x ->
      (match List.assoc_opt x env with
       | Some sch -> unify s (instantiate sch) tau
       | None -> raise (Type_error (Unbound x)))
  | Int _ -> unify s int_t tau
  | Fun (x, body) ->
      let b = TVar (fresh_var ()) in
      let g = TVar (fresh_var ()) in
      let s = unify s (b @-> g) tau in
      walk ~poly ((x, Forall ([], b)) :: env) body g s
  | App (e1, e2) ->
      let g = TVar (fresh_var ()) in
      let s = walk ~poly env e1 (g @-> tau) s in
      walk ~poly env e2 g s
  | Ctor (k, args) ->
      let ps, arg_ts, res = constructor k in
      let _, r = renaming ps in
      let s = unify s (apply r res) tau in
      List.fold_left2
        (fun s e t -> walk ~poly env e (apply r t) s)
        s args arg_ts
  | If (e0, e1, e2) ->
      let s = walk ~poly env e0 bool_t s in
      let s = walk ~poly env e1 tau s in
      walk ~poly env e2 tau s
  | Let (x, e1, e2) ->
      let b = TVar (fresh_var ()) in
      let s = walk ~poly env e1 b s in     (* Solve e1 first. *)
      walk_body ~poly env x b e2 tau s
  | Letrec (x, e1, e2) ->
      let b = TVar (fresh_var ()) in
      let env1 = (x, Forall ([], b)) :: env in
      let s = walk ~poly env1 e1 b s in
      walk_body ~poly env x b e2 tau s

and walk_body ~poly env x b e2 tau s =
  let env_vars = List.concat_map
      (fun (_, Forall (ps, t)) ->
        List.filter (fun v -> not (List.mem v ps))
          (free_vars (apply s t)))
      env in
  let t = apply s b in
  let sch =
    if poly then generalize env_vars t else Forall ([], t) in
  walk ~poly ((x, sch) :: env) e2 tau s

let infer_direct ?(generalize = true) e =
  reset ();
  let beta = TVar (fresh_var ()) in
  let env =
    List.map (fun (x, (ps, t)) -> x, Forall (ps, t)) primitives in
  match walk ~poly:generalize env e beta [] with
  | s -> Ok (show_type (apply s beta))
  | exception Type_error err -> Error (show_error err)
(* $MDX part-end *)

(* A parser for the examples: fun, let, let rec, if, pairs,
   [], ::, + and = at int, application, constants. *)
type token = Id of string | Num of int | Sym of string

let tokenize s =
  let n = String.length s in
  let is_digit c = '0' <= c && c <= '9' in
  let is_id c =
    c = '_' || c = '\'' || is_digit c
    || ('a' <= c && c <= 'z') || ('A' <= c && c <= 'Z') in
  let rec scan p i = if i < n && p s.[i] then scan p (i + 1)
    else i in
  let rec go i acc =
    if i >= n then List.rev acc
    else
      let two = if i + 1 < n then String.sub s i 2 else "" in
      match s.[i] with
      | ' ' | '\n' | '\t' -> go (i + 1) acc
      | c when is_digit c ->
          let j = scan is_digit i in
          let k = int_of_string (String.sub s i (j - i)) in
          go j (Num k :: acc)
      | c when is_id c ->
          let j = scan is_id i in
          go j (Id (String.sub s i (j - i)) :: acc)
      | _ when List.mem two ["->"; "::"; "[]"] ->
          go (i + 2) (Sym two :: acc)
      | c -> go (i + 1) (Sym (String.make 1 c) :: acc) in
  go 0 []

let keywords =
  ["fun"; "let"; "rec"; "in"; "if"; "then"; "else"]

let parse s =
  let toks = ref (tokenize s) in
  let peek () = match !toks with t :: _ -> Some t | [] -> None in
  let next () =
    match !toks with
    | t :: r -> toks := r; t
    | [] -> failwith "parse: unexpected end" in
  let expect t =
    if next () <> t then failwith ("parse: in " ^ s) in
  let ident () =
    match next () with
    | Id x when not (List.mem x keywords) -> x
    | _ -> failwith ("parse: name expected in " ^ s) in
  let starts_atom t =
    match t with
    | Some (Num _ | Sym ("(" | "[]")) -> true
    | Some (Id x) -> not (List.mem x keywords)
    | _ -> false in
  let rec expr () =
    match peek () with
    | Some (Id "fun") ->
        ignore (next ());
        let rec params () =
          if peek () = Some (Sym "->") then (ignore (next ()); [])
          else let x = ident () in x :: params () in
        let xs = params () in
        let body = expr () in
        List.fold_right (fun x e -> Fun (x, e)) xs body
    | Some (Id "let") ->
        ignore (next ());
        let r = peek () = Some (Id "rec") in
        if r then ignore (next ());
        let x = ident () in
        expect (Sym "=");
        let e1 = expr () in
        expect (Id "in");
        let e2 = expr () in
        if r then Letrec (x, e1, e2) else Let (x, e1, e2)
    | Some (Id "if") ->
        ignore (next ());
        let e0 = expr () in
        expect (Id "then");
        let e1 = expr () in
        expect (Id "else");
        let e2 = expr () in
        If (e0, e1, e2)
    | _ -> cmp ()
  and cmp () =
    let a = cons () in
    if peek () = Some (Sym "=") then begin
      ignore (next ());
      let b = cons () in
      App (App (Var "=", a), b) end
    else a
  and cons () =
    let h = sum () in
    if peek () = Some (Sym "::") then begin
      ignore (next ());
      let t = cons () in
      Ctor ("::", [h; t]) end
    else h
  and sum () =
    let rec loop a =
      if peek () = Some (Sym "+") then begin
        ignore (next ());
        let b = app () in
        loop (App (App (Var "+", a), b)) end
      else a in
    loop (app ())
  and app () =
    let rec loop f =
      if starts_atom (peek ()) then
        let a = atom () in loop (App (f, a))
      else f in
    loop (atom ())
  and atom () =
    match next () with
    | Num n -> Int n
    | Id ("true" | "false" as b) -> Ctor (b, [])
    | Id x when not (List.mem x keywords) -> Var x
    | Sym "[]" -> Ctor ("[]", [])
    | Sym "(" ->
        let e = expr () in
        if peek () = Some (Sym ",") then begin
          ignore (next ());
          let e2 = expr () in
          expect (Sym ")");
          Ctor (",", [e; e2]) end
        else (expect (Sym ")"); e)
    | _ -> failwith ("parse: unexpected token in " ^ s) in
  let e = expr () in
  if !toks <> [] then failwith ("parse: trailing input in " ^ s);
  e
