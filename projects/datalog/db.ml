(* A database: a finite set of ground facts, kept as a map from
   each predicate name to the set of its argument tuples. A
   predicate without facts is absent from the map, so structural
   comparison of the maps is set comparison. *)

(* $MDX part-begin=db *)
type fact = string * string list   (* ("edge", ["a"; "b"]) *)

module Tuples = Set.Make (struct
  type t = string list
  let compare = compare
end)

module Preds = Map.Make (String)

type t = Tuples.t Preds.t

let empty : t = Preds.empty
let is_empty (db : t) = Preds.is_empty db

let find pred (db : t) =
  Option.value ~default:Tuples.empty (Preds.find_opt pred db)

let tuples pred db = Tuples.elements (find pred db)
let mem (pred, tuple) db = Tuples.mem tuple (find pred db)

let add (pred, tuple) db =
  Preds.add pred (Tuples.add tuple (find pred db)) db

let of_list facts =
  List.fold_left (fun db f -> add f db) empty facts

let union (a : t) (b : t) : t =
  Preds.union (fun _ x y -> Some (Tuples.union x y)) a b

let diff (a : t) (b : t) : t =       (* the facts of a not in b *)
  Preds.filter_map
    (fun pred ts ->
      let d = Tuples.diff ts (find pred b) in
      if Tuples.is_empty d then None else Some d)
    a

let cardinal (db : t) =
  Preds.fold (fun _ ts n -> n + Tuples.cardinal ts) db 0

let facts (db : t) : fact list =   (* by predicate, then tuple *)
  Preds.fold
    (fun pred ts acc ->
      acc @ List.map (fun t -> pred, t) (Tuples.elements ts))
    db []
(* $MDX part-end *)

let equal (a : t) (b : t) = Preds.equal Tuples.equal a b
let subset (a : t) (b : t) = is_empty (diff a b)

let show_fact (pred, tuple) =
  if tuple = [] then pred
  else pred ^ "(" ^ String.concat ", " tuple ^ ")"

let show (db : t) =
  String.concat "\n" (List.map show_fact (facts db))
