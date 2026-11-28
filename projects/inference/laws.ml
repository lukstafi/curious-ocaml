open Inference

let failures = ref 0
let check name ok =
  if not ok then begin
    incr failures;
    Printf.printf "FAILED: %s\n" name
  end

let expect_type src ty =
  let e = parse src in
  (match infer e with
   | Ok t when t = ty -> ()
   | Ok t -> check (src ^ " : got " ^ t) false
   | Error m -> check (src ^ " : error " ^ m) false);
  check (src ^ " (direct)") (infer_direct e = Ok ty)

let expect_error ?(generalize = true) src msg =
  let e = parse src in
  check (src ^ " should fail with " ^ msg)
    (infer ~generalize e = Error msg);
  check (src ^ " should fail (direct)")
    (Result.is_error (infer_direct ~generalize e))

(* Section 4.1: the worked derivation of twice. *)
let () =
  expect_type "fun f -> fun x -> f (f x)"
    "('a -> 'a) -> 'a -> 'a";
  expect_type "fun f x -> f (f x)" "('a -> 'a) -> 'a -> 'a";
  (* not 1: a clash between int and bool. *)
  expect_error "not 1"
    "type int does not unify with bool";
  (* fun x -> x x: the occurs check. *)
  expect_error "fun x -> x x"
    "the type variable 'a occurs inside 'a -> 'b"

(* Section 4.1: let-polymorphism, and why fun is different. *)
let () =
  let src = "let id = fun x -> x in (id 1, id true)" in
  expect_type src "int * bool";
  expect_error ~generalize:false src
    "type bool does not unify with int";
  expect_error "(fun id -> (id 1, id true)) (fun x -> x)"
    "type bool does not unify with int";
  (* Unknowns of the environment are not generalized. *)
  expect_type "fun x -> let y = x in y + 1" "int -> int";
  check "env unknown stays shared"
    (Result.is_error
       (infer (parse "fun x -> let y = x in (y 1, y true)")));
  expect_type "let f = fun x -> fun y -> x in (f 1 true, f [] 2)"
    "int * 'a list"

(* Section 4.3: the identity function and its constraint. *)
let () =
  let id = parse "fun x -> x" in
  check "constraint of fun x -> x"
    (show_constraint id
     = Ok "exists 'b 'c. ('b = 'c /\\ 'b -> 'c = 'a)");
  check "solution of fun x -> x"
    (show_solution id = Ok "'a := 'b -> 'b; 'c := 'b");
  expect_type "fun x -> x" "'a -> 'a";
  (* let id = fun x -> x in id 1: each use gets a copy of C. *)
  let e = parse "let id = fun x -> x in id 1" in
  check "constraint of let id"
    (show_constraint e
     = Ok ("(exists 'b. exists 'c 'd. ('c = 'd /\\ \
            'c -> 'd = 'b)) /\\ (exists 'e. \
            ((exists 'f 'g 'h. ('g = 'h /\\ \
            'g -> 'h = 'f /\\ 'f = 'e -> 'a)) /\\ int = 'e))"));
  check "solution of let id"
    (show_solution e
     = Ok "'a := int; 'b := 'c -> 'c; 'd := 'c; 'e := int; \
           'f := int -> int; 'g := int; 'h := int");
  (* The worked derivation of Section 4.1, as a constraint. *)
  check "solution of twice"
    (show_solution (parse "fun f -> fun x -> f (f x)")
     = Ok "'a := ('d -> 'd) -> 'd -> 'd; 'b := 'd -> 'd; \
           'c := 'd -> 'd; 'e := 'd; 'f := 'd; 'g := 'd");
  expect_type "let id = fun x -> x in id 1" "int";
  (* Constructors: x :: tl, pairs, constants. *)
  expect_type "fun x -> fun tl -> x :: tl"
    "'a -> 'a list -> 'a list";
  expect_type "1 :: []" "int list";
  expect_type "fun p -> (snd p, fst p)" "'a * 'b -> 'b * 'a";
  expect_error "1 :: true :: []"
    "type bool does not unify with int";
  expect_type "if true then [] else 1 :: []" "int list";
  check "constant" (show_constraint (Int 1) = Ok "int = 'a")

(* Recursion: let rec, monomorphic inside its definition. *)
let () =
  expect_type
    "let rec f = fun x -> if x = 0 then 0 else f x in f"
    "int -> int";
  expect_type "let rec loop = fun x -> loop x in loop"
    "'a -> 'b";
  expect_type
    "let rec f = fun x -> fun y -> f y x in f" "'a -> 'a -> 'b";
  (* Polymorphic recursion is not inferred (Section 4.4). *)
  expect_error
    "let rec f = fun x -> (f 1, f true) in f"
    "type bool does not unify with int";
  expect_error "y" "unbound variable y"

(* Principal types do not depend on the names of bound
   variables. *)
let rec rename ren e =
  let fresh x = x ^ "_" ^ string_of_int (List.length ren) in
  let look x = try List.assoc x ren with Not_found -> x in
  match e with
  | Var x -> Var (look x)
  | Int _ -> e
  | Fun (x, b) ->
      let x' = fresh x in Fun (x', rename ((x, x') :: ren) b)
  | App (a, b) -> App (rename ren a, rename ren b)
  | Ctor (k, es) -> Ctor (k, List.map (rename ren) es)
  | If (a, b, c) -> If (rename ren a, rename ren b, rename ren c)
  | Let (x, a, b) ->
      let x' = fresh x in
      Let (x', rename ren a, rename ((x, x') :: ren) b)
  | Letrec (x, a, b) ->
      let x' = fresh x in
      let ren' = (x, x') :: ren in
      Letrec (x', rename ren' a, rename ren' b)

let examples = [
  "fun f -> fun x -> f (f x)";
  "let id = fun x -> x in (id 1, id true)";
  "fun x -> let y = x in y + 1";
  "fun x -> fun y -> (y, x)";
  "let k = fun x -> fun y -> x in k k";
  "let rec f = fun x -> fun y -> f y x in f";
  "fun p -> let q = (snd p, fst p) in (fst q, q)";
  "fun x -> x x";
  "fun f -> let g = fun y -> f y in (g 1, g 2)";
]

let () =
  List.iter
    (fun src ->
      let e = parse src in
      check ("renaming: " ^ src)
        (infer e = infer (rename [] e));
      (* The two methods of Sections 4.1 and 4.3 agree. *)
      match infer e, infer_direct e with
      | Ok a, Ok b -> check ("methods agree: " ^ src) (a = b)
      | Error _, Error _ -> ()
      | _ -> check ("methods agree: " ^ src) false)
    examples

(* Unifier laws on generated terms, with a fixed seed. *)
let () = Random.init 2026

let rec gen_type depth =
  if depth = 0 || Random.int 4 = 0 then
    match Random.int 3 with
    | 0 -> int_t
    | 1 -> bool_t
    | _ -> TVar (Random.int 4)
  else
    match Random.int 3 with
    | 0 -> gen_type (depth - 1) @-> gen_type (depth - 1)
    | 1 -> pair_t (gen_type (depth - 1)) (gen_type (depth - 1))
    | _ -> list_t (gen_type (depth - 1))

let rec ground depth =
  if depth = 0 || Random.int 3 = 0 then
    if Random.bool () then int_t else bool_t
  else if Random.bool () then
    ground (depth - 1) @-> ground (depth - 1)
  else list_t (ground (depth - 1))

(* Replace random subterms of a ground term by new unknowns,
   numbered from base; return the term and the replacement. *)
let abstract base g =
  let next = ref base and ren = ref [] in
  let rec go t =
    if Random.int 3 = 0 then begin
      let v = !next in
      incr next; ren := (v, t) :: !ren; TVar v end
    else match t with
      | TCon (c, ts) -> TCon (c, List.map go ts)
      | TVar _ -> t in
  let t = go g in
  t, !ren

let vars_of ts =
  List.sort_uniq compare (List.concat_map free_vars ts)

let idempotent s = List.for_all
    (fun (_, t) -> List.for_all (fun (v, _) -> not (occurs v t)) s)
    s

let () =
  for i = 1 to 500 do
    let name = Printf.sprintf "unifier law, case %d" i in
    let t1 = gen_type 4 and t2 = gen_type 4 in
    (match unify [] t1 t2 with
     | Ok s ->
         check (name ^ ": unifies") (apply s t1 = apply s t2);
         check (name ^ ": idempotent") (idempotent s);
         check (name ^ ": apply twice")
           (apply s (apply s t1) = apply s t1)
     | Error (Clash _ | Occurs _) -> ()
     | Error (Unbound _) -> check name false);
    check (name ^ ": t with itself") (unify [] t1 t1 = Ok []);
    (* A pair with a known unifier: the mgu is more general. *)
    let g = ground 4 in
    let u1, r1 = abstract 0 g and u2, r2 = abstract 100 g in
    let gamma = r1 @ r2 in
    (match mgu [u1, u2] with
     | Ok s ->
         check (name ^ ": mgu unifies") (apply s u1 = apply s u2);
         check (name ^ ": mgu is most general")
           (List.for_all
              (fun v -> apply gamma (apply s (TVar v))
                        = apply gamma (TVar v))
              (vars_of [u1; u2]))
     | Error _ -> check (name ^ ": mgu exists") false)
  done

(* Failure cases fail, naming the offending types. *)
let () =
  for i = 1 to 200 do
    let name = Printf.sprintf "failure law, case %d" i in
    let t = gen_type 3 in
    let v = Random.int 4 in
    let inside = list_t (pair_t (TVar v) t) in
    check (name ^ ": occurs")
      (unify [] (TVar v) inside = Error (Occurs (v, inside)));
    (match unify [] (int_t @-> t) (list_t t) with
     | Error (Clash (TCon ("->", _), TCon ("list", _))) -> ()
     | _ -> check (name ^ ": clash") false);
    check (name ^ ": arity")
      (Result.is_error (unify [] (TCon ("c", [t]))
                          (TCon ("c", [t; t]))))
  done

let () =
  if !failures > 0 then begin
    Printf.printf "%d failures\n" !failures; exit 1 end
