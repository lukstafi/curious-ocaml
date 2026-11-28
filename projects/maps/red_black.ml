(* Red-black trees as maps, with deletion (Chapter 4, Sections
   4.13 and 4.14). Insertion is Okasaki's; deletion follows Matt
   Might's "double black" method, corrected (see README.md). *)

(* $MDX part-begin=type *)
type color =
  | R | B                       (* The colors of a valid tree. *)
  | BB | NB                     (* Double and negative black: *)
                                (* only during removal. *)
type ('a, 'b) t =
  | E                           (* Empty, counts as black. *)
  | EE                          (* Double black empty. *)
  | T of color * ('a, 'b) t * ('a * 'b) * ('a, 'b) t
(* $MDX part-end *)

let empty = E

(* $MDX part-begin=member *)
let rec member k m =   (* Like in unbalanced binary search tree. *)
  match m with
  | E | EE -> false
  | T (_, _, (k2, _), _) when k = k2 -> true
  | T (_, a, (k2, _), _) when k < k2 -> member k a
  | T (_, _, _, b) -> member k b
(* $MDX part-end *)

(* $MDX part-begin=find *)
let rec find k m =
  match m with
  | E | EE -> raise Not_found
  | T (_, _, (k2, v), _) when k = k2 -> v
  | T (_, a, (k2, _), _) when k < k2 -> find k a
  | T (_, _, _, b) -> find k b
(* $MDX part-end *)

(* $MDX part-begin=balance *)
let balance = function               (* Restoring invariants. *)
  | B, T (R, T (R,a,x,b), y, c), z, d  (* In the figure: left, *)
  | B, T (R, a, x, T (R,b,y,c)), z, d  (* top, *)
  | B, a, x, T (R, T (R,b,y,c), z, d)  (* bottom, *)
  | B, a, x, T (R, b, y, T (R,c,z,d))  (* right, *)
      -> T (R, T (B,a,x,b), y, T (B,c,z,d))    (* center tree. *)
  | color, a, x, b ->                  (* Red-red violation is *)
      T (color, a, x, b)               (* allowed for now. *)
(* $MDX part-end *)

(* $MDX part-begin=add *)
let add k v m =
  (* Like in unbalanced binary search tree,
     but fix violation above created node. *)
  let rec ins = function
    | E -> T (R, E, (k, v), E)
    | T (color, a, ((k2, _) as y), b) ->
        if k < k2 then balance (color, ins a, y, b)
        else if k > k2 then balance (color, a, y, ins b)
        else T (color, a, (k, v), b)   (* Replace the value. *)
    | EE -> failwith "add: impossible"
  in
  (* We could still have red-red violation at root,
     fixed by coloring it black. *)
  match ins m with
  | T (_, a, y, b) -> T (B, a, y, b)
  | E | EE -> failwith "add: impossible"
(* $MDX part-end *)

(* $MDX part-begin=colors *)
let blacker = function               (* One black more. *)
  | NB -> R | R -> B | B -> BB
  | BB -> failwith "blacker: impossible"

let redder = function                (* One black less. *)
  | BB -> B | B -> R | R -> NB
  | NB -> failwith "redder: impossible"

let redder_tree = function           (* The same, for a tree. *)
  | EE -> E
  | T (color, a, x, b) -> T (redder color, a, x, b)
  | E -> failwith "redder_tree: impossible"

let is_double = function
  | EE | T (BB, _, _, _) -> true
  | E | T _ -> false
(* $MDX part-end *)

(* $MDX part-begin=rebalance *)
let rebalance = function     (* balance, extended for removal. *)
  | BB, T (R, T (R,a,x,b), y, c), z, d   (* Double black *)
  | BB, T (R, a, x, T (R,b,y,c)), z, d   (* above red-red: *)
  | BB, a, x, T (R, T (R,b,y,c), z, d)   (* left, top, *)
  | BB, a, x, T (R, b, y, T (R,c,z,d))   (* bottom, right, *)
      -> T (B, T (B,a,x,b), y, T (B,c,z,d))   (* black center. *)
  | BB, a, x, T (NB, T (B,b,y,c), z, (T (B,_,_,_) as d)) ->
      (* Negative right: *)
      T (B, T (B,a,x,b), y, balance (B, c, z, redder_tree d))
  | BB, T (NB, (T (B,_,_,_) as a), x, T (B,b,y,c)), z, d ->
      (* Negative left: *)
      T (B, balance (B, redder_tree a, x, b), y, T (B,c,z,d))
  | t -> balance t                       (* As for insertion. *)
(* $MDX part-end *)

(* $MDX part-begin=bubble *)
let bubble (color, a, x, b) =
  if is_double a || is_double b then  (* A double black child: *)
    rebalance (blacker color,         (* one black more above, *)
               redder_tree a, x,      (* one black less in *)
               redder_tree b)         (* both children. *)
  else T (color, a, x, b)             (* Nothing to bubble. *)
(* $MDX part-end *)

(* $MDX part-begin=remove_root *)
let rec remove_root = function   (* Remove the root element. *)
  | T (R, E, _, E) -> E                  (* Red leaf. *)
  | T (B, E, _, E) -> EE                 (* Black leaf. *)
  | T (B, T (R, a, y, b), _, E)          (* Black node with *)
  | T (B, E, _, T (R, a, y, b)) ->       (* one red child. *)
      T (B, a, y, b)
  | T (color, (T _ as a), _, (T _ as b)) ->  (* Two children: *)
      let y, a = split_rightmost a in    (* take the largest *)
      bubble (color, a, y, b)            (* element on the left. *)
  | _ -> failwith "remove_root: impossible"
(* $MDX part-end *)

(* $MDX part-begin=split_rightmost *)
and split_rightmost = function
  | T (_, _, y, E) as m ->               (* The largest node: *)
      y, remove_root m                   (* remove it. *)
  | T (color, a, x, b) ->
      let y, b = split_rightmost b in
      y, bubble (color, a, x, b)
  | E | EE -> raise Not_found
(* $MDX part-end *)

(* $MDX part-begin=remove *)
let remove k m =
  (* Like in unbalanced binary search tree,
     but bubble a double black up the path. *)
  let rec del = function
    | E -> E                             (* k is not present. *)
    | T (_, _, (k2, _), _) as m when k = k2 -> remove_root m
    | T (color, a, ((k2, _) as x), b) when k < k2 ->
        bubble (color, del a, x, b)
    | T (color, a, x, b) -> bubble (color, a, x, del b)
    | EE -> failwith "remove: impossible"
  in
  (* A double black can reach the root:
     coloring it black removes one black from every path. *)
  match del m with
  | T (_, a, x, b) -> T (B, a, x, b)
  | E | EE -> E
(* $MDX part-end *)

(* $MDX part-begin=check *)
let check_red_black tree =
  let is_red = function T (R, _, _, _) -> true | _ -> false in
  (* The black height of a subtree, keys between lo and hi. *)
  let rec black_height lo hi = function
    | E -> 0
    | EE -> assert false               (* Only during removal. *)
    | T (color, left, (x, _), right) ->
        assert (color = R || color = B);
        assert (match lo with None -> true | Some l -> l < x);
        assert (match hi with None -> true | Some h -> x < h);
        assert (color = B || not (is_red left || is_red right));
        let a = black_height lo (Some x) left in
        let b = black_height (Some x) hi right in
        assert (a = b);
        if color = B then a + 1 else a in
  assert (not (is_red tree));
  ignore (black_height None None tree)
(* $MDX part-end *)
