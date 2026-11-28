(* What the Datalog engine promises, checked on the examples and
   on seeded random programs. The printed counts are compared
   with laws.expected, so the chapter can quote them. *)
open Datalog
open Syntax

let rng = Random.State.make [| 2026; 11; 28 |]
let pick n = Random.State.int rng n
let choose xs = List.nth xs (pick (List.length xs))

(* ---------- Random programs ---------- *)

(* Given predicates e/2 and f/1, derived predicates p/2 and q/1. *)
let arity = [ "e", 2; "f", 1; "p", 2; "q", 1 ]
let constants = [ "a"; "b"; "c"; "d" ]
let variables = [ "X"; "Y"; "Z"; "W" ]

let random_atom preds =
  let pred = choose preds in
  let args =
    List.init (List.assoc pred arity) (fun _ ->
      if pick 8 = 0 then Const (choose constants)
      else Var (choose variables)) in
  { pred; args }

let random_rule () =
  let body =
    List.init (1 + pick 3)
      (fun _ -> random_atom [ "e"; "f"; "p"; "q" ])
  in
  let in_body = List.sort_uniq compare (Syntax.vars body) in
  let head = random_atom [ "p"; "q" ] in
  (* Range restriction: head variables are taken from the body. *)
  let fix = function
    | Var _ when in_body <> [] && pick 8 > 0 ->
        Var (choose in_body)
    | _ -> Const (choose constants) in
  { head = { head with args = List.map fix head.args }; body }

let random_fact () =
  let pred =
    choose (if pick 5 = 0 then [ "p"; "q" ] else [ "e"; "f" ]) in
  Engine.rule_of_fact
    (pred, List.init (List.assoc pred arity)
             (fun _ -> choose constants))

let random_facts () =
  List.init (3 + pick 15) (fun _ -> random_fact ())

let random_program () =
  List.sort_uniq compare
    (List.init (1 + pick 4) (fun _ -> random_rule ())
     @ random_facts ())

(* ---------- Helpers ---------- *)

let db_eq a b = Db.equal a b
let saturate p = fst (Engine.naive p)
let evaluators =
  [ "naive", (fun ?observe p -> Engine.naive ?observe p);
    "semi_naive_simple",
      (fun ?observe p -> Engine.semi_naive_simple ?observe p);
    "semi_naive",
      (fun ?observe p -> Engine.semi_naive ?observe p) ]

let normal (r, s) = r, List.sort compare s
let tests = 400
let programs = List.init tests (fun _ -> random_program ())

(* ---------- Agreement, fixpoint, idempotence, monotony ----- *)

let () =
  List.iter
    (fun p ->
      assert (Syntax.check p = Ok ());
      let db, _ = Engine.naive p in
      let simple, _ = Engine.semi_naive_simple p in
      let semi, _ = Engine.semi_naive p in
      assert (db_eq db simple && db_eq db semi);
      (* A fixpoint of step that contains the given facts. *)
      assert (db_eq (Engine.step p db) db);
      assert (Db.subset (Engine.facts p) db);
      (* Idempotent: saturating the result changes nothing. *)
      let again = p @ List.map Engine.rule_of_fact (Db.facts db) in
      assert (db_eq (saturate again) db);
      (* Monotone: more facts, at least as many consequences. *)
      let more = p @ random_facts () in
      assert (Db.subset db (saturate more)))
    programs

(* ---------- Least: every fact has a derivation ---------- *)

(* The first firing that produces a fact is its reason. Its
   premises must be given or have been produced in an earlier
   round; every fact of the result must have a reason. *)
let check_derivations base evaluate =
  let first = Hashtbl.create 64 in
  let observe n ((r, s) as inst) =
    let h = Engine.head_of inst in
    if not (Db.mem h base || Hashtbl.mem first h) then
      Hashtbl.add first h (n, r, s) in
  let db, _ = evaluate observe in
  let earlier n g =
    Db.mem g base
    || (match Hashtbl.find_opt first g with
        | Some (m, _, _) -> m < n
        | None -> false) in
  List.iter
    (fun f ->
      if not (Db.mem f base) then begin
        let n, r, s = Hashtbl.find first f in
        List.iter
          (fun atom -> assert (earlier n (Engine.ground s atom)))
          r.body
      end)
    (Db.facts db);
  Hashtbl.iter (fun f _ -> assert (Db.mem f db)) first

let () =
  List.iter
    (fun p ->
      List.iter
        (fun (_, ev) ->
          check_derivations (Engine.facts p)
            (fun observe -> ev ?observe:(Some observe) p))
        evaluators)
    programs

(* ---------- Firings ---------- *)

let instances evaluate p =
  let fired = ref [] in
  let observe _ inst = fired := normal inst :: !fired in
  let _, stats = evaluate ?observe:(Some observe) p in
  assert (List.length !fired = stats.Engine.firings);
  !fired, stats

let () =
  List.iter
    (fun p ->
      let semi, s = instances Engine.semi_naive p in
      let _, simple = Engine.semi_naive_simple p in
      let _, naive = Engine.naive p in
      (* Each instance at most once over the whole run. *)
      assert (List.length (List.sort_uniq compare semi)
              = List.length semi);
      assert (s.firings <= simple.firings);
      assert (s.firings <= naive.firings);
      (* All three take the same number of rounds and derive the
         same facts in each: they differ only in the firings. *)
      assert (s.rounds = naive.rounds && s.rounds = simple.rounds);
      assert (s.derived = naive.derived
              && s.derived = simple.derived))
    programs

let show_derived (s : Engine.stats) =
  Printf.printf "  rounds %d, new facts per round [%s]\n" s.rounds
    (String.concat "; " (List.map string_of_int s.derived))

let show_firings name (s : Engine.stats) =
  Printf.printf "  %-19s firings %5d\n" name s.firings

let () =
  List.iter
    (fun (form, rules, instances) ->
      List.iter
        (fun n ->
          let p = rules @ Examples.chain n in
          Printf.printf "%s on chain %d:\n" form n;
          List.iteri
            (fun i (name, ev) ->
              let db, s = ev ?observe:None p in
              assert (Db.cardinal (Db.diff db (Engine.facts p))
                      = n * (n + 1) / 2);
              if i = 0 then show_derived s;
              show_firings name s)
            evaluators;
          (* Non-overlapping semi-naive fires every instance once:
             one per path in the linear form, and one per edge
             and per triple i < j < k in the doubly recursive. *)
          let s = snd (Engine.semi_naive p) in
          assert (s.firings = instances n))
        [ 5; 10; 20 ])
    [ "reach_linear", Examples.reach_linear,
      (fun n -> n * (n + 1) / 2);
      "reach_double", Examples.reach_double,
      (fun n -> n + (n + 1) * n * (n - 1) / 6) ]

(* ---------- Incremental addition ---------- *)

let () =
  List.iter
    (fun p ->
      let given = List.filter (fun r -> r.body = []) p in
      let rules = Engine.rules p in
      let keep = List.filter (fun _ -> pick 2 = 0) given in
      let added =
        List.map
          (fun r -> Engine.ground [] r.head)
          (List.filter (fun r -> not (List.mem r keep)) given
           @ random_facts ()) in
      let before, _ = Engine.semi_naive (rules @ keep) in
      let after, inc = Engine.extend rules before added in
      let all =
        rules @ keep @ List.map Engine.rule_of_fact added in
      assert (db_eq after (saturate all));
      (* extend fires only instances that use a new fact. *)
      let _, scratch = Engine.semi_naive all in
      assert (inc.firings <= scratch.firings);
      (* For extend, the saturated database counts as given. *)
      check_derivations (Db.union before (Db.of_list added))
        (fun observe -> Engine.extend ~observe rules before added))
    programs

(* The pinned example: one more edge at the end of a chain. *)
let () =
  let p = Examples.reach_linear @ Examples.chain 10 in
  let saturated, _ = Engine.semi_naive p in
  let new_edge = "edge", [ "n10"; "n11" ] in
  let extended, inc = Engine.extend p saturated [ new_edge ] in
  let scratch, full =
    Engine.semi_naive
      (Examples.reach_linear @ Examples.chain 11) in
  assert (db_eq extended scratch);
  assert (inc.firings < full.firings);
  print_endline "reach_linear, extend chain 10 by edge(n10, n11):";
  show_derived inc;
  show_firings "extend" inc;
  print_endline "reach_linear on chain 11 from scratch:";
  show_derived full;
  show_firings "semi_naive" full

(* ---------- Parser, printer, range restriction ---------- *)

let examples =
  Examples.[ reach_linear; reach_double; graph; chain 4; cycle 3;
             same_generation; points_to ]

let () =
  List.iter
    (fun p ->
      assert (Syntax.check p = Ok ());
      let text = Syntax.show_program p in
      assert (Syntax.parse text = p);
      assert (Syntax.show_program (Syntax.parse text) = text))
    (examples @ programs);
  let p = Syntax.parse {|
    edge(a, b).       % a fact
    flag.
    path(X, Z) :- edge(X, Y).
  |} in
  assert (List.length p = 3);
  (match Syntax.check p with
   | Ok () -> assert false
   | Error msg ->
       assert (msg = "unsafe rule path(X, Z) :- edge(X, Y).: "
                     ^ "variable Z is not in the body"));
  (* A fact with a variable is unsafe too. *)
  assert (Syntax.check (Syntax.parse "p(X).") <> Ok ());
  List.iter
    (fun bad ->
      match Syntax.parse bad with
      | _ -> assert false
      | exception Syntax.Syntax_error _ -> ())
    [ "p(a"; "p(a) :- ."; "p(a) q(b)."; "p(a) :- q(b)"; "p(#)." ]

(* ---------- The examples' answers ---------- *)

let derived pred p =
  List.filter_map
    (fun (q, args) -> if q = pred then Some args else None)
    (Db.facts (fst (Engine.semi_naive p)))

let () =
  (* Reachability on the triangle with an exit. *)
  List.iter
    (fun rules ->
      let paths = derived "path" (rules @ Examples.graph) in
      let expected =
        List.concat_map
          (fun x ->
            List.map (fun y -> [ x; y ]) [ "a"; "b"; "c"; "d" ])
          [ "a"; "b"; "c" ] in
      assert (paths = expected))
    [ Examples.reach_linear; Examples.reach_double ];
  (* |path| is n (n + 1) / 2 on chain n and n * n on cycle n. *)
  for n = 1 to 12 do
    List.iter
      (fun rules ->
        List.iter
          (fun (_, ev) ->
            let size g = Db.cardinal
              (Db.diff (fst (ev ?observe:None (rules @ g)))
                 (Engine.facts g)) in
            assert (size (Examples.chain n) = n * (n + 1) / 2);
            assert (size (Examples.cycle n) = n * n))
          evaluators)
      [ Examples.reach_linear; Examples.reach_double ]
  done;
  (* Same generation: each generation is one class. *)
  let pairs xs =
    List.concat_map
      (fun x -> List.map (fun y -> [ x; y ]) xs) xs in
  let generations =
    [ [ "bob"; "cat" ]; [ "dan"; "eve"; "fay" ];
      [ "gus"; "hal" ] ] in
  assert (derived "sg" Examples.same_generation
          = List.sort compare (List.concat_map pairs generations));
  (* Points-to sets. *)
  let pt = derived "pt" Examples.points_to in
  let hpt = derived "hpt" Examples.points_to in
  assert (pt = [ [ "a"; "h1" ]; [ "a"; "h3" ]; [ "b"; "h2" ];
                 [ "c"; "h1" ]; [ "c"; "h3" ]; [ "d"; "h2" ];
                 [ "e"; "h3" ]; [ "x"; "h2" ]; [ "y"; "h2" ] ]);
  assert (hpt = [ [ "h1"; "f"; "h2" ]; [ "h3"; "f"; "h2" ];
                  [ "h3"; "g"; "h2" ] ])
