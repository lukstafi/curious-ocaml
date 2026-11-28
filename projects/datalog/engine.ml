(* Bottom-up evaluation of Datalog programs: naive, and two forms
   of semi-naive evaluation, which is incremental computation of
   the same fixpoint. laws.ml checks that all three agree. *)

open Syntax

(* $MDX part-begin=matching *)
type subst = (string * string) list    (* [X := a; Y := b; ...] *)

let apply (s : subst) t =
  match t with
  | Var v ->
      (match List.assoc_opt v s with Some c -> Const c | None -> t)
  | Const _ -> t

(* Extend s so that the arguments equal the tuple, or fail. This is
   unification with one side ground: only variables of the atom
   get values, and a bound variable must agree with the fact. *)
let rec match_args s args tuple =
  match args, tuple with
  | [], [] -> Some s
  | arg :: args, c :: tuple ->
      (match apply s arg with
       | Const d -> if c = d then match_args s args tuple else None
       | Var v -> match_args ((v, c) :: s) args tuple)
  | _ -> None                        (* the arities differ *)

let match_atom s atom tuple = match_args s atom.args tuple
(* $MDX part-end *)

(* $MDX part-begin=join *)
(* Every way to extend s so that the atom holds in db. *)
let matches db atom s =
  List.filter_map (match_atom s atom) (Db.tuples atom.pred db)

(* A body whose every atom comes with the database it is matched
   against. Each atom extends each substitution found so far in
   every way its database allows: this is the join. *)
let join (body : (Db.t * atom) list) : subst list =
  List.fold_left
    (fun substs (db, atom) ->
      List.concat_map (matches db atom) substs)
    [ [] ] body

let ground s atom : Db.fact =
  let constant t =
    match apply s t with
    | Const c -> c
    | Var v -> invalid_arg ("unsafe rule: unbound " ^ v) in
  atom.pred, List.map constant atom.args
(* $MDX part-end *)

(* $MDX part-begin=step *)
(* A rule instance: the rule with values for its body variables.
   Each instance found is one firing of the rule. *)
type instance = rule * subst

let head_of ((r, s) : instance) = ground s r.head

(* The instances of a rule whose body atom j is matched against
   the database (choose j). *)
let fire choose r : instance list =
  join (List.mapi (fun j atom -> choose j, atom) r.body)
  |> List.map (fun s -> r, s)

(* The immediate consequences: the heads of all instances of all
   rules whose bodies hold in db. *)
let step (p : program) db =
  let instances = List.concat_map (fire (fun _ -> db)) p in
  Db.of_list (List.map head_of instances)
(* $MDX part-end *)

(* $MDX part-begin=facts *)
(* The given facts of a program, and its proper rules. *)
let facts (p : program) =
  Db.of_list
    (List.filter_map
       (fun r ->
         if r.body = [] then Some (ground [] r.head) else None)
       p)

let rules (p : program) = List.filter (fun r -> r.body <> []) p
(* $MDX part-end *)

let rule_of_fact ((pred, tuple) : Db.fact) =
  { head = { pred; args = List.map (fun c -> Const c) tuple };
    body = [] }

(* $MDX part-begin=naive_round *)
(* A round takes the rules, the full database and the facts that
   are new since the last round, the delta, and returns the
   instances it fires. Naive evaluation ignores the delta. *)
let naive_round rules db _delta =
  List.concat_map (fire (fun _ -> db)) rules
(* $MDX part-end *)

(* $MDX part-begin=variants *)
(* For a rule with k body atoms, k variants: variant i matches
   atom i against the delta, so it finds only instances that use
   a new fact. (choose i j) is the database of atom j in variant
   i. *)
let variants choose r =
  List.concat (List.mapi (fun i _ -> fire (choose i) r) r.body)
(* $MDX part-end *)

(* $MDX part-begin=simple_round *)
(* Simple: every other atom against the full database. An
   instance using two new facts is found by two variants. *)
let simple_round rules db delta =
  List.concat_map
    (variants (fun i j -> if j = i then delta else db))
    rules
(* $MDX part-end *)

(* $MDX part-begin=delta_round *)
(* Non-overlapping: atoms before i against the database without
   the delta, so variant i finds the instances whose first new
   fact is at atom i. Each instance is found once. *)
let delta_round rules db delta =
  let old = Db.diff db delta in
  let choose i j =
    if j < i then old else if j = i then delta else db in
  List.concat_map (variants choose) rules
(* $MDX part-end *)

(* $MDX part-begin=driver *)
type stats = {
  rounds : int;         (* the last round finds nothing new *)
  firings : int;        (* instances fired, old heads included *)
  derived : int list;   (* the number of new facts of each round *)
}

(* Run rounds until one derives nothing new. The first delta is
   given; observe sees each firing with its round number. *)
let run ?(observe = fun _ _ -> ()) round rules db delta =
  let rec loop n db delta firings derived =
    let fired = round rules db delta in
    List.iter (observe n) fired;
    let heads = Db.of_list (List.map head_of fired) in
    let fresh = Db.diff heads db in
    let firings = firings + List.length fired in
    let derived = Db.cardinal fresh :: derived in
    if Db.is_empty fresh then
      db, { rounds = n; firings; derived = List.rev derived }
    else loop (n + 1) (Db.union db fresh) fresh firings derived
  in
  loop 1 db delta 0 []
(* $MDX part-end *)

(* $MDX part-begin=saturate *)
(* From the given facts, which are all new in the first round:
   rules whose bodies use only given predicates fire then, and
   never again under semi-naive evaluation. *)
let saturate_with ?observe round (p : program) =
  let base = facts p in
  run ?observe round (rules p) base base

let naive ?observe p = saturate_with ?observe naive_round p
let semi_naive_simple ?observe p =
  saturate_with ?observe simple_round p
let semi_naive ?observe p = saturate_with ?observe delta_round p
(* $MDX part-end *)

(* $MDX part-begin=extend *)
(* New base facts for a saturated database: the facts not known
   yet are the first delta, and the rounds continue from there. *)
let extend ?observe (p : program) saturated new_facts =
  let fresh = Db.diff (Db.of_list new_facts) saturated in
  let db = Db.union saturated fresh in
  run ?observe delta_round (rules p) db fresh
(* $MDX part-end *)
