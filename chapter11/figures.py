# Diagrams for Chapter 11. Rendered by scripts/render_figures.py, which
# supplies Figure, the colors and math.


def dashed_rect(f, x, y, w, h, color=MUTED, width=2):
    """A rectangle outline drawn with dashes (rect has no dashed stroke)."""
    f.line([(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)],
           color, width, dashed=True)


def cell(f, x, y, w, h, label, fill='white', stroke=LINE, color=INK,
         size=20, bold=False, mono=True):
    """A box with one centered label."""
    f.rect(x, y, w, h, fill, stroke, 7)
    f.text(x + w / 2, y + h / 2 + size * 0.35, label, size, color,
           anchor='middle', bold=bold, mono=mono)


# --- 11.1: the table of kinds and operations -----------------------------

KINDS = ['Var', 'Abs', 'App', 'Num', 'Add', 'Mult']
OPS = ['eval', 'freevars']


def extension_grid():
    f = Figure(11, 'ch11-extension-grid', 664,
        'One table of code, sliced two ways',
        'Two copies of a table whose rows are the kinds of expression Var, '
        'Abs, App, Num, Add and Mult and whose columns are the operations '
        'eval and freevars. In the left copy, a variant type with functions, '
        'each column is one slice of code. A new operation string_of is one '
        'new slice, but a new kind Neg cuts across every existing column, so '
        'each function has to be edited. In the right copy, classes with '
        'methods, each row is one slice. A new kind Neg is one new slice, but '
        'a new operation string_of cuts across every existing row, so each '
        'class has to be edited. The expression problem asks for both a new '
        'row and a new column as new slices.')
    f.text(40, 84, 'Rows are kinds of expression, columns are operations, '
           'and every cell is a piece of code.', 21)
    cw, rh = 118, 40
    for left, by_column in [(36, True), (564, False)]:
        f.rect(left, 106, 500, 476)
        f.text(left + 20, 140, 'A variant type with functions' if by_column
               else 'Classes with methods', 22, bold=True)
        f.text(left + 20, 168, 'one slice of code per column' if by_column
               else 'one slice of code per row', 19, MUTED)
        gx, gy = left + 92, 214
        for j, op in enumerate(OPS + ['string_of']):
            f.text(gx + j * cw + cw / 2, gy - 12, op, 19,
                   AMBER if (j == 2 and not by_column) else INK,
                   anchor='middle', mono=True, bold=(j == 2))
        for i, kind in enumerate(KINDS + ['Neg']):
            f.text(left + 22, gy + i * rh + 27, kind, 20,
                   AMBER if (i == 6 and by_column) else INK,
                   mono=True, bold=(i == 6))
        # The existing slices.
        if by_column:
            for j in range(2):
                f.rect(gx + j * cw + 5, gy + 3, cw - 10, 6 * rh - 6, PALE, TEAL, 9)
                for i in range(1, 6):
                    f.line([(gx + j * cw + 14, gy + i * rh),
                            (gx + (j + 1) * cw - 14, gy + i * rh)], LINE, 1)
        else:
            for i in range(6):
                f.rect(gx + 5, gy + i * rh + 4, 2 * cw - 10, rh - 8, PALE, TEAL, 9)
                f.line([(gx + cw, gy + i * rh + 10),
                        (gx + cw, gy + (i + 1) * rh - 10)], LINE, 1)
        # The new slice (drawn as one piece) and the cut (cell by cell).
        if by_column:
            f.rect(gx + 2 * cw + 5, gy + 3, cw - 10, 7 * rh - 6, 'white', TEAL, 9, 3)
            f.text(gx + 2.5 * cw, gy + 3.5 * rh + 7, 'new', 21, TEAL,
                   anchor='middle', bold=True)
            for j in range(2):
                cell(f, gx + j * cw + 5, gy + 6 * rh + 4, cw - 10, rh - 8,
                     'edit', WARM, AMBER, AMBER, 19, True, False)
        else:
            f.rect(gx + 5, gy + 6 * rh + 4, 3 * cw - 10, rh - 8, 'white', TEAL, 9, 3)
            f.text(gx + 1.5 * cw, gy + 6 * rh + 27, 'new', 21, TEAL,
                   anchor='middle', bold=True)
            for i in range(6):
                cell(f, gx + 2 * cw + 5, gy + i * rh + 4, cw - 10, rh - 8,
                     'edit', WARM, AMBER, AMBER, 19, True, False)
        if by_column:
            f.text(left + 20, 530, 'New operation: one new function.', 20, TEAL, bold=True)
            f.text(left + 20, 560, 'New kind: edit the type and every function.', 20, AMBER, bold=True)
        else:
            f.text(left + 20, 530, 'New kind: one new class.', 20, TEAL, bold=True)
            f.text(left + 20, 560, 'New operation: edit every class.', 20, AMBER, bold=True)
    f.text(40, 620, 'The expression problem: add a row and a column, '
           'each as a new slice, with the type checker', 21)
    f.text(40, 648, 'still noticing an empty cell.', 21)
    return f


# --- 11.2: capture ---------------------------------------------------------

def capture():
    f = Figure(11, 'ch11-capture', 560,
        'Substituting y for x under a binder named y',
        'Three syntax trees. The first is the original, let y = 1 in x + y: '
        'the y of the body is bound by the Let, and x is free. The second is '
        'the result of copying y into the place of x without renaming: the '
        'inserted y is now bound by the same Let, so the expression is '
        '1 + 1 = 2 whatever y means outside. The third is the correct result: '
        "the binder and its occurrence are renamed to y', the inserted y "
        'remains free, and with y = 10 outside the value is 11.')
    f.text(40, 84, "subst \"x\" (Variable \"y\")  applied to  let y = 1 in x + y",
           21, mono=True)
    panels = [
        (36, 'The original', 'y', 'x', 'y', 'x is free; it will be replaced',
         'by the y of an outer scope.'),
        (385, 'Copied without renaming', 'y', 'y', 'y',
         'The new y is captured by the Let:', 'value 2, whatever y is outside.'),
        (734, 'Binder renamed first', "y'", 'y', "y'",
         'The new y stays free:', 'value 11 when y = 10 outside.'),
    ]
    for k, (x0, title, binder, left_leaf, right_leaf, line1, line2) in enumerate(panels):
        f.rect(x0, 108, 330, 432)
        f.text(x0 + 18, 142, title, 22, bold=True)
        root, value, plus = (x0 + 150, 196), (x0 + 70, 290), (x0 + 215, 290)
        la, lb = (x0 + 165, 384), (x0 + 275, 384)
        for a, b in [(root, value), (root, plus), (plus, la), (plus, lb)]:
            f.line([(a[0], a[1] + 20), (b[0], b[1] - 20)], LINE, 2)
        cell(f, root[0] - 52, root[1] - 20, 104, 40, 'Let ' + binder, PALE, TEAL)
        cell(f, value[0] - 26, value[1] - 20, 52, 40, '1')
        cell(f, plus[0] - 26, plus[1] - 20, 52, 40, '+')
        inserted = k > 0
        cell(f, la[0] - 26, la[1] - 20, 52, 40, left_leaf,
             WARM, AMBER, AMBER if True else INK, 20, True)
        cell(f, lb[0] - 26, lb[1] - 20, 52, 40, right_leaf, PALE, TEAL)
        # The bound occurrence points to its binder.
        f.curve((lb[0] + 14, lb[1] - 20), (x0 + 318, 240),
                (root[0] + 54, root[1] + 4), TEAL, 2, True, True)
        f.text(x0 + 312, 318, 'bound', 19, TEAL, anchor='end')
        if k == 1:      # captured: the inserted y points to the same binder
            f.curve((la[0] - 14, la[1] - 20), (x0 + 112, 300),
                    (root[0] - 8, root[1] + 22), AMBER, 3, True, True)
            f.text(x0 + 40, 352, 'captured', 19, AMBER, bold=True)
        else:           # free: points out of the tree
            f.line([(la[0], la[1] + 20), (la[0], la[1] + 50)], AMBER, 2, True, True)
            f.text(la[0], la[1] + 74, 'free' if k == 0 else 'free: the outer y',
                   19, AMBER, anchor='middle', bold=True)
        f.text(x0 + 18, 494, line1, 19)
        f.text(x0 + 18, 520, line2, 19, bold=(k > 0))
    return f


# --- 11.3: tags ------------------------------------------------------------

def tag_layers():
    f = Figure(11, 'ch11-tag-layers', 520,
        'Two tags on every node',
        'The term (fun x -> x) 7 drawn twice. On the left, as a value of the '
        'closed type of Section 11.2, it has four nodes: App, with children '
        'Abs x and Num 7, and Var x below Abs x. On the right, as a value of '
        'type lexpr_t, each of the four nodes is a chain of three '
        'constructors: LExpr_t, then Lambda or Expr, then the node itself, '
        'which is twelve constructors in all.')
    f.text(40, 84, '(fun x -> x) 7', 22, mono=True, bold=True)
    f.text(250, 84, 'as a closed variant, and as a value of the merged type lexpr_t', 21)
    # Plain tree.
    f.rect(36, 106, 330, 330)
    f.text(56, 140, 'type term', 21, mono=True, bold=True)
    nodes = {'App': (200, 190), 'Abs x': (130, 290), 'Num 7': (275, 290), 'Var x': (130, 390)}
    for a, b in [('App', 'Abs x'), ('App', 'Num 7'), ('Abs x', 'Var x')]:
        f.line([(nodes[a][0], nodes[a][1] + 20), (nodes[b][0], nodes[b][1] - 20)], MUTED, 2, True)
    for label, (x, y) in nodes.items():
        cell(f, x - 44, y - 20, 88, 40, label, PALE, TEAL)
    # Tagged tree.
    f.rect(386, 106, 678, 330)
    f.text(406, 140, 'type lexpr_t', 21, mono=True, bold=True)

    def chain(cx, y, tag, node):
        x = cx - 141
        cell(f, x, y - 20, 104, 40, 'LExpr_t', WARM, AMBER, AMBER, 19, True)
        cell(f, x + 104, y - 20, 90, 40, tag, WARM, AMBER, AMBER, 19, True)
        cell(f, x + 194, y - 20, 88, 40, node, PALE, TEAL, INK, 19)

    tagged = {'App': (725, 190, 'Lambda', 'App'), 'Abs': (560, 290, 'Lambda', 'Abs x'),
              'Num': (890, 290, 'Expr', 'Num 7'), 'Var': (560, 390, 'Lambda', 'VarL x')}
    for a, b in [('App', 'Abs'), ('App', 'Num'), ('Abs', 'Var')]:
        f.line([(tagged[a][0] + 97, tagged[a][1] + 20),
                (tagged[b][0] - 89, tagged[b][1] - 20)], MUTED, 2, True)
    for cx, y, tag, node in tagged.values():
        chain(cx, y, tag, node)
    f.text(40, 474, '4 nodes on the left; the same 4 nodes and 8 tags on the right.', 21, bold=True)
    f.text(40, 504, 'Every step of eval3 removes tags with unwrap and puts them back with wrap.', 21)
    return f


# --- 11.7: double dispatch -------------------------------------------------

def visitor_dispatch():
    f = Figure(11, 'ch11-visitor-dispatch', 640,
        'The data selects the branch',
        'A sequence diagram for evaluating fun x -> y with the visitor '
        'eval_lambda. Four participants: the function eval1, the abs object, '
        'the visitor, and the var object for y. eval1 sends accept visitor to '
        'the abs object. The abs object answers by calling visitAbs self on '
        'the visitor. The visitor renames x and sends accept self to the '
        'body, the var object. The var object calls visitVar self on the '
        'visitor, which stores y as the result. Back in visitAbs the visitor '
        "stores fun x' -> y as the result, and eval1 reads it.")
    f.text(40, 84, 'eval1 (new_abs "x" (new_var "y")) []', 21, mono=True)
    xs = [140, 410, 690, 960]
    heads = [('eval1', 'the caller'), ('abs object', 'fun x -> y'),
             ('visitor', 'eval_lambda'), ('var object', 'y')]
    for x, (a, b) in zip(xs, heads):
        f.line([(x, 170), (x, 566)], MUTED, 2, dashed=True)
        f.rect(x - 105, 104, 210, 66, PALE if a == 'visitor' else 'white',
               TEAL if a == 'visitor' else LINE)
        f.text(x, 131, a, 21, anchor='middle', bold=True)
        f.text(x, 157, b, 19, MUTED, anchor='middle', mono=True)

    def message(i, j, y, label, n, color=TEAL):
        f.line([(xs[i], y), (xs[j], y)], color, 3, True)
        mid = (xs[i] + xs[j]) / 2
        f.text(mid, y - 10, label, 20, anchor='middle', mono=True, bold=True)
        f.circle(min(xs[i], xs[j]) + 22 if i < j else max(xs[i], xs[j]) - 22,
                 y - 16, 13, None, 'white', color)
        f.text(min(xs[i], xs[j]) + 22 if i < j else max(xs[i], xs[j]) - 22,
               y - 9, n, 19, color, anchor='middle', bold=True)

    def note(x, y, s):
        f.rect(x - 150, y - 24, 300, 36, WARM, AMBER, 7, 1)
        f.text(x, y, s, 19, anchor='middle', mono=True)

    message(0, 1, 220, 'accept visitor', 1)
    message(1, 2, 272, 'visitAbs self', 2, AMBER)
    note(xs[2], 316, 'rename x to x\'')
    message(2, 3, 372, 'accept self', 3)
    message(3, 2, 424, 'visitVar self', 4, AMBER)
    note(xs[2], 468, 'result := y')
    note(xs[2], 514, "result := fun x' -> y")
    f.line([(xs[2], 550), (xs[0], 550)], MUTED, 2, True, True)
    f.text((xs[0] + xs[1]) / 2, 540, '!result', 20, MUTED, anchor='middle', mono=True)
    f.text(40, 602, 'Each object answers accept by calling the visit method of '
           'its own kind (2 and 4):', 21)
    f.text(40, 630, 'a match in which the data, not the function, chooses the branch.', 21, bold=True)
    return f


# --- 11.9: the knot --------------------------------------------------------

def knot():
    f = Figure(11, 'ch11-recursive-knot', 660,
        'Open recursion, closed by a knot',
        'The functor LEF takes a module X, the completed language, and '
        'contains three functor applications that all receive the same X: '
        'LambdaX = LF (X), LambdaFVX = LFVF (X) and ExprX = EF (X). Each sends '
        'its subterms to X.eval or X.freevars. LEF dispatches on the tags and '
        'produces the operations of the merged language. The recursive '
        'definition module rec LExpr = LEF (LExpr) feeds this result back '
        'into the parameter X.')
    f.text(40, 84, 'Each sub-language is written against X, the language that '
           'exists once the knot is tied.', 21)
    f.rect(190, 110, 560, 400, 'white', TEAL, 14, 3)
    f.text(212, 146, 'LEF (X)', 23, mono=True, bold=True)
    f.text(338, 146, 'the merged language', 20, MUTED)
    f.text(712, 146, 'subterms go to', 19, MUTED, anchor='end')
    inner = [('LambdaX = LF (X)', 'eval of Var, Abs, App', ['X.eval']),
             ('LambdaFVX = LFVF (X)', 'freevars of Var, Abs, App', ['X.freevars']),
             ('ExprX = EF (X)', 'both operations of Num, Add, Mult',
              ['X.eval', 'X.freevars'])]
    for i, (name, what, calls) in enumerate(inner):
        y = 166 + i * 96
        f.rect(250, y, 478, 82, PALE, TEAL)
        f.text(268, y + 30, name, 21, mono=True, bold=True)
        f.text(268, y + 58, what, 19)
        for k, call in enumerate(calls):
            f.text(712, y + (30 + 28 * k if len(calls) > 1 else 46), call, 19,
                   TEAL, anchor='end', mono=True, bold=True)
        f.line([(118, 310), (150, 310), (190, y + 41), (250, y + 41)], AMBER, 2, True)
    f.text(212, 486, 'eval, freevars: dispatch on  #lambda | #expr', 20, mono=True)
    f.circle(90, 310, 28, 'X', WARM, AMBER)
    f.text(90, 366, 'parameter', 19, AMBER, anchor='middle', bold=True)
    f.rect(820, 240, 244, 140, WARM, AMBER)
    f.text(840, 274, 'LExpr', 23, mono=True, bold=True)
    f.text(840, 306, 'exp = LExpr.exp lexpr', 19)
    f.text(840, 334, 'eval, freevars', 19)
    f.text(840, 362, 'the completed language', 19, MUTED)
    f.line([(750, 310), (818, 310)], TEAL, 3, True)
    f.text(785, 298, 'result', 19, TEAL, anchor='middle')
    f.line([(942, 380), (942, 556), (90, 556), (90, 392)], AMBER, 3, True, True)
    f.text(516, 546, 'module rec LExpr = LEF (LExpr)', 22, anchor='middle', mono=True, bold=True)
    f.text(40, 610, 'Compare Section 11.8: there eval_rec was passed to '
           'eval_lambda and the knot was tied by let rec.', 21)
    f.text(40, 638, 'Here the parameter is a module, and one module rec ties '
           'types and functions together.', 21)
    return f


# --- 11.15: lazy results ---------------------------------------------------

def lazy_results():
    f = Figure(11, 'ch11-lazy-results', 600,
        'A parser returns its answers on demand',
        'The parser many digit is run on the text "12" from position 0. Its '
        'result is a lazy list. The first cell is computed: the answer '
        "['1'; '2'] with next position 2. Its tail is suspended and stays "
        'uncomputed when only the first answer is taken. Forcing the tails '
        "one by one gives the remaining alternatives: ['1'] with next "
        'position 1, then the empty list with next position 0, then the end '
        'of the list.')
    f.text(40, 86, 'many digit "12" 0', 22, mono=True, bold=True)
    f.text(300, 86, 'each answer comes with the position where it stopped', 21)
    # The input with its positions.
    for i, ch in enumerate('12'):
        cell(f, 160 + i * 70, 108, 70, 52, ch, 'white', INK, INK, 26, True)
    for i in range(3):
        f.line([(160 + i * 70, 160), (160 + i * 70, 176)], MUTED, 2)
        f.text(160 + i * 70, 198, str(i), 19, MUTED, anchor='middle', mono=True)
    f.text(140, 142, 'text', 19, MUTED, anchor='end')
    f.text(140, 198, 'positions', 19, MUTED, anchor='end')

    def answer(x, y, value, pos, computed=True):
        f.rect(x, y, 250, 84, PALE if computed else 'white', TEAL if computed else LINE)
        f.text(x + 18, y + 34, value, 22, mono=True, bold=True)
        f.text(x + 18, y + 66, 'stopped at position ' + str(pos), 19)

    f.text(40, 246, 'first_parse takes one answer and never looks at the rest:', 21)
    answer(40, 264, "['1'; '2']", 2)
    f.line([(290, 306), (338, 306)], TEAL, 3, True)
    f.rect(340, 264, 330, 84, 'white', PAPER)
    dashed_rect(f, 340, 264, 330, 84, MUTED)
    f.text(358, 298, 'lazy tail', 21, MUTED, bold=True)
    f.text(358, 328, 'suspended, not computed', 19, MUTED)
    f.text(40, 404, 'Forcing the tails, one after another, produces the alternatives:', 21)
    answer(40, 422, "['1'; '2']", 2)
    answer(338, 422, "['1']", 1)
    answer(636, 422, '[]', 0)
    for x in [290, 588, 886]:
        f.line([(x, 464), (x + 46, 464)], TEAL, 3, True)
    cell(f, 934, 436, 100, 56, 'LNil', 'white', LINE, MUTED, 21, True)
    f.text(40, 552, 'The longest repetition comes first. A later parser, such as '
           'end_of_text, rejects an answer', 21)
    f.text(40, 580, 'by producing nothing for it, and only then is the next one computed.', 21)
    return f


# --- 11.18: dynamic loading ------------------------------------------------

def plugin_loading():
    f = Figure(11, 'ch11-plugin-loading', 640,
        'Who knows whom when a plugin is loaded',
        'Three boxes. plugin_api holds the extensible type term, the registry '
        'of extensions and the operations eval, print and parse. host.exe and '
        'negate_plugin.cmxs are each compiled against plugin_api, shown by '
        'solid arrows; neither is compiled against the other. At run time, '
        'shown by dashed arrows, the host calls Dynlink.loadfile on the '
        'plugin file, and the top-level code of the plugin calls register, '
        'which adds the extension neg to the registry. Before loading, '
        'parsing (neg 3) raises Unknown_form; afterwards '
        '(+ 2 (neg (let x 3 (* x 4)))) evaluates to -10.')
    f.text(40, 84, 'Solid arrows: compiled against.  Dashed arrows: what happens at run time.', 21)
    f.box(330, 108, 440, 132, 'plugin_api', (), PALE, TEAL)
    f.text(348, 170, 'type term = ..   and the core cases', 19)
    f.text(348, 196, 'registry of extensions', 19, bold=True)
    f.text(348, 222, 'eval, print, parse consult the registry', 19)
    f.box(40, 330, 366, 128, 'host.exe', (), 'white', LINE)
    f.text(58, 392, 'linked with plugin_api and Dynlink', 19)
    f.text(58, 418, 'never mentions the plugin', 19)
    f.text(58, 444, 'parse, eval, print', 19, MUTED)
    f.box(694, 330, 370, 128, 'negate_plugin.cmxs', (), 'white', LINE)
    f.text(710, 392, 'type term += Negate of term', 19, mono=True)
    f.text(710, 418, 'register { name = "neg"; ... }', 19, mono=True)
    f.text(710, 444, 'a separately compiled file', 19, MUTED)
    f.line([(235, 330), (420, 242)], INK, 3, True)
    f.text(240, 284, 'compiled against', 19, anchor='middle')
    f.line([(820, 330), (690, 242)], INK, 3, True)
    f.text(700, 300, 'compiled against', 19, anchor='end')
    f.line([(406, 394), (692, 394)], AMBER, 3, True, True)
    f.circle(432, 368, 14, None, 'white', AMBER)
    f.text(432, 375, '1', 19, AMBER, anchor='middle', bold=True)
    f.text(562, 376, 'Dynlink.loadfile', 19, AMBER, anchor='middle', mono=True, bold=True)
    f.curve((960, 330), (980, 170), (772, 190), AMBER, 3, True, True)
    f.circle(1000, 236, 14, None, 'white', AMBER)
    f.text(1000, 243, '2', 19, AMBER, anchor='middle', bold=True)
    f.text(1018, 204, 'register', 19, AMBER, anchor='end', mono=True, bold=True)
    f.rect(40, 500, 500, 108, WARM, AMBER)
    f.text(58, 534, 'Before loading', 21, bold=True)
    f.text(58, 566, 'parse "(neg 3)"', 20, mono=True)
    f.text(58, 594, 'raises Unknown_form "neg"', 20)
    f.rect(564, 500, 500, 108, PALE, TEAL)
    f.text(582, 534, 'After loading', 21, bold=True)
    f.text(582, 566, '(+ 2 (neg (let x 3 (* x 4))))', 20, mono=True)
    f.text(582, 594, 'parses and evaluates to -10', 20)
    return f


# --- 11.12: the verdicts on the same table ---------------------------------

VERDICTS = [
    # title, case is new code, operation is new code, missed case, last line
    ('Closed variant (11.2)', False, True, 'compile time', 'fine when one team owns it all'),
    ('Tagged variants (11.3)', True, True, 'compile time', 'cost: two tags on every node'),
    ('Extensible variants (11.4)', True, True, 'silent', 'cost: wrong answers go unnoticed'),
    ('Objects (11.6)', True, False, 'compile time', 'cost: helper methods everywhere'),
    ('Visitors (11.7)', True, True, 'compile time', 'cost: heavy; shallow matching'),
    ('Polymorphic variants (11.8)', True, True, 'compile time', 'cost: annotations and knots'),
    ('Recursive modules (11.9)', True, True, 'compile time', 'cost: advanced module types'),
    ('Extensible GADTs (11.10)', True, True, 'exception', 'gain: typed results'),
    ('Tagless-final (11.11)', True, True, 'compile time', 'cost: terms are not data'),
]


def verdict_grid():
    f = Figure(11, 'ch11-verdict-grid', 800,
        'The same table, nine verdicts',
        'Nine small copies of the table of kinds and operations, one for each '
        'technique, each with one new row for a new case and one new column '
        'for a new operation. A plus sign marks cells written as new code, '
        'the letter e marks cells that require editing old code. Closed '
        'variant: the new case needs edits, a missed case is found at compile '
        'time. Tagged variants: both new, compile time. Extensible variants: '
        'both new, a missed case is silent. Objects: the new operation needs '
        'edits, compile time. Visitors: both new, compile time. Polymorphic '
        'variants: both new, compile time. Recursive modules: both new, '
        'compile time. Extensible GADTs: both new, a missed case is an '
        'exception at run time. Tagless-final: both new, compile time.')
    f.text(40, 84, 'Bottom row: a new case.  Right column: a new operation.', 21)
    f.text(640, 84, '+', 22, TEAL, bold=True, mono=True)
    f.text(660, 84, 'new code', 21)
    f.text(790, 84, 'e', 22, AMBER, bold=True, mono=True)
    f.text(810, 84, 'old code edited', 21)
    cw, ch = 28, 24
    for n, (title, case_new, op_new, missed, last) in enumerate(VERDICTS):
        x, y = 36 + (n % 3) * 346, 108 + (n // 3) * 226
        bad = missed != 'compile time'
        f.rect(x, y, 336, 212, 'white', LINE)
        f.text(x + 16, y + 32, title, 20, bold=True)
        gx, gy = x + 14, y + 52
        for i in range(4):
            for j in range(3):
                new_row, new_col = i == 3, j == 2
                if not new_row and not new_col:
                    f.rect(gx + j * cw, gy + i * ch, cw - 3, ch - 3, PAPER, LINE, 4, 1)
                    continue
                is_new = (case_new if new_row and not new_col else
                          op_new if new_col and not new_row else True)
                cell(f, gx + j * cw, gy + i * ch, cw - 3, ch - 3,
                     '+' if is_new else 'e', PALE if is_new else WARM,
                     TEAL if is_new else AMBER, TEAL if is_new else AMBER, 19, True)
        tx = x + 106
        f.text(tx, y + 70, 'case:', 19, MUTED)
        f.text(tx + 96, y + 70, 'new code' if case_new else 'edit', 19,
               TEAL if case_new else AMBER, bold=True)
        f.text(tx, y + 98, 'operation:', 19, MUTED)
        f.text(tx + 96, y + 98, 'new code' if op_new else 'edit', 19,
               TEAL if op_new else AMBER, bold=True)
        f.text(tx, y + 126, 'missed:', 19, MUTED)
        f.text(tx + 96, y + 126, missed, 19, AMBER if bad else TEAL, bold=True)
        f.line([(x + 16, y + 160), (x + 320, y + 160)], LINE, 1)
        f.text(x + 16, y + 190, last, 19)
    return f


FIGURES = [extension_grid, capture, tag_layers, visitor_dispatch, knot,
           lazy_results, verdict_grid, plugin_loading]
