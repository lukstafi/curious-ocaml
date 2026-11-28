(* Example programs in concrete syntax. A program is rules and
   facts together; ( @ ) puts a set of rules on a set of facts. *)

let parse = Syntax.parse

(* $MDX part-begin=reach *)
let reach_linear = parse {|
  path(X, Y) :- edge(X, Y).
  path(X, Z) :- edge(X, Y), path(Y, Z).     % one step, then a path
|}

let graph = parse {|
  edge(a, b). edge(b, c). edge(c, a).        % a triangle
  edge(c, d).                                % and an exit to d
|}
(* $MDX part-end *)

(* $MDX part-begin=reach_double *)
let reach_double = parse {|
  path(X, Y) :- edge(X, Y).
  path(X, Z) :- path(X, Y), path(Y, Z).     % a path, then a path
|}
(* $MDX part-end *)

(* $MDX part-begin=chains *)
let node i = "n" ^ string_of_int i

(* Edges n0 -> n1 -> ... -> n(n), or around a cycle of n nodes. *)
let edges pairs =
  parse (String.concat ""
    (List.map (fun (i, j) ->
       Printf.sprintf "edge(%s, %s).\n" (node i) (node j)) pairs))

let chain n = edges (List.init n (fun i -> i, i + 1))
let cycle n = edges (List.init n (fun i -> i, (i + 1) mod n))
(* $MDX part-end *)

(* $MDX part-begin=same_generation *)
let same_generation = parse {|
  % parent(P, C): P is a parent of C.
  sg(X, Y) :- parent(P, X), parent(P, Y).          % siblings
  sg(X, Y) :- parent(P, X), sg(P, Q), parent(Q, Y). % cousins
  parent(ann, bob). parent(ann, cat).
  parent(bob, dan). parent(cat, eve). parent(cat, fay).
  parent(dan, gus). parent(eve, hal).
|}
(* $MDX part-end *)

(* $MDX part-begin=points_to *)
(* Andersen's points-to analysis: pt(V, H) says that variable V
   may point to the object allocated at site H, hpt(G, F, H) that
   field F of object G may point to H. *)
let points_to = parse {|
  pt(V, H) :- new(V, H).                           % v = new h
  pt(V, H) :- assign(V, W), pt(W, H).              % v = w
  pt(V, H) :- load(V, W, F), pt(W, G), hpt(G, F, H). % v = w.f
  hpt(G, F, H) :- store(V, F, W), pt(V, G), pt(W, H). % v.f = w
  % The program, one statement per line.
  new(a, h1).                                      % a = new h1
  new(b, h2).                                      % b = new h2
  assign(c, a).                                    % c = a
  store(c, f, b).                                  % c.f = b
  load(d, a, f).                                   % d = a.f
  new(e, h3).                                      % e = new h3
  assign(a, e).                                    % a = e
  store(e, g, d).                                  % e.g = d
  load(x, c, g).                                   % x = c.g
  assign(y, x).                                    % y = x
|}
(* $MDX part-end *)
