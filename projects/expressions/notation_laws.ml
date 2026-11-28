(* Laws of the infix printer.

   Domain: expressions whose numbers are nonnegative and print
   exactly with "%g" (here 0, 1, 2, 3, 10, 0.5 and 2.5), and whose
   names are identifiers other than "let" and "in". On this domain
   the printed text determines the tree: reading it back with the
   grammar below, in which the four operators associate to the left
   and * and / bind tighter than + and -, returns the expression
   that was printed. In particular no parenthesis that changes the
   value is ever dropped: the reading of the text evaluates to the
   same float as the printed tree, in an environment that binds
   every name. (Parser.parse reads the s-expression syntax, not
   this notation, hence the reader below.) *)
open Expressions.Expr
open Expressions.Notation

(* An independent reader for the printed notation. *)
type token =
  | Num of float | Id of string | Sym of char | Kw of string

let tokens text =
  let n = String.length text in
  let is_digit_or_dot c = ('0' <= c && c <= '9') || c = '.' in
  let is_letter c =
    ('a' <= c && c <= 'z') || ('A' <= c && c <= 'Z') || c = '_' in
  let is_name c =
    is_letter c || ('0' <= c && c <= '9') || c = '\'' in
  let rec span p i =
    if i < n && p text.[i] then span p (i + 1) else i in
  let rec loop i =
    if i >= n then []
    else match text.[i] with
      | ' ' -> loop (i + 1)
      | c when is_digit_or_dot c ->
        let j = span is_digit_or_dot i in
        Num (float_of_string (String.sub text i (j - i))) :: loop j
      | c when is_letter c ->
        let j = span is_name i in
        let word = String.sub text i (j - i) in
        let token =
          if word = "let" || word = "in" then Kw word
          else Id word in
        token :: loop j
      | c -> Sym c :: loop (i + 1)
  in
  loop 0

let read text =
  let rec expr = function
    | Kw "let" :: Id x :: Sym '=' :: rest ->
      let value, rest = expr rest in
      (match rest with
       | Kw "in" :: rest ->
         let body, rest = expr rest in
         Let (x, value, body), rest
       | _ -> failwith "expected in")
    | toks -> sum toks
  and sum toks =
    let left, rest = product toks in
    sum_tail left rest
  and sum_tail left = function
    | Sym '+' :: rest ->
      let right, rest = product rest in
      sum_tail (Binary (Add, left, right)) rest
    | Sym '-' :: rest ->
      let right, rest = product rest in
      sum_tail (Binary (Sub, left, right)) rest
    | rest -> left, rest
  and product toks =
    let left, rest = atom toks in
    product_tail left rest
  and product_tail left = function
    | Sym '*' :: rest ->
      let right, rest = atom rest in
      product_tail (Binary (Mul, left, right)) rest
    | Sym '/' :: rest ->
      let right, rest = atom rest in
      product_tail (Binary (Div, left, right)) rest
    | rest -> left, rest
  and atom = function
    | Num n :: rest -> Number n, rest
    | Id x :: rest -> Variable x, rest
    | Sym '(' :: rest ->
      (match expr rest with
       | e, Sym ')' :: rest -> e, rest
       | _ -> failwith "expected )")
    | _ -> failwith "expected an atom"
  in
  match expr (tokens text) with
  | e, [] -> e
  | _ -> failwith "trailing input"

let x = Variable "x" and y = Variable "y" and z = Variable "z"

let () =
  (* Parentheses appear exactly where the tree is not the default
     reading. *)
  assert (to_string (x -: y -: z) = "x - y - z");
  assert (to_string (x -: (y -: z)) = "x - (y - z)");
  assert (to_string (x +: (y +: z)) = "x + (y + z)");
  assert (to_string (x *: y /: z) = "x * y / z");
  assert (to_string (x /: (y *: z)) = "x / (y * z)");
  assert (to_string ((x +: y) *: z) = "(x + y) * z");
  assert (to_string (x +: y *: z) = "x + y * z");
  assert (to_string (!:0.5 *: x) = "0.5 * x");
  let binding = Let ("x", !:3., x *: !:4. +: !:2.) in
  assert (to_string binding = "let x = 3 in x * 4 + 2");
  assert (to_string (binding +: x)
          = "(let x = 3 in x * 4 + 2) + x");
  assert (to_string (x +: binding)
          = "x + (let x = 3 in x * 4 + 2)");
  assert (to_string (Let ("y", binding, binding))
          = "let y = let x = 3 in x * 4 + 2 "
            ^ "in let x = 3 in x * 4 + 2");
  assert (Format.asprintf "%a" pp binding = to_string binding);
  (* The constructors build what their symbols say. *)
  assert (!:1. +: x *: y
          = Binary (Add, Number 1., Binary (Mul, x, y)));
  assert (x -: y /: z = Binary (Sub, x, Binary (Div, y, z)))

let () =
  let random = Random.State.make [|2026; 31|] in
  let pick xs =
    List.nth xs (Random.State.int random (List.length xs)) in
  let atoms =
    [!:0.; !:1.; !:2.; !:3.; !:10.; !:0.5; !:2.5; x; y; z;
     Variable "x'"; Variable "total_1"] in
  let rec generate depth =
    if depth = 0 then pick atoms
    else match Random.State.int random 6 with
      | 0 -> pick atoms
      | 1 ->
        Let (pick ["x"; "y"; "s'"], generate (depth - 1),
             generate (depth - 1))
      | _ ->
        Binary (pick [Add; Sub; Mul; Div], generate (depth - 1),
                generate (depth - 1))
  in
  let env =
    ["x", 7.; "y", -3.; "z", 0.25; "x'", 2.; "total_1", 5.;
     "s'", 11.] in
  let same a b =
    Int64.bits_of_float a = Int64.bits_of_float b
    || (Float.is_nan a && Float.is_nan b) in
  for _ = 1 to 2000 do
    let e = generate 5 in
    let back = read (to_string e) in
    assert (back = e);
    assert (same (eval env back) (eval env e))
  done;
  (* Regrouping changes the value, and the printer keeps it apart.
     *)
  let one = !:1. and ten = !:10. in
  let grouped = one -: (ten -: ten) in
  let plain = one -: ten -: ten in
  assert (eval [] grouped <> eval [] plain);
  assert (eval [] (read (to_string grouped)) = eval [] grouped)
