# Diagrams for Chapter 12. Rendered by scripts/render_figures.py, which supplies
# Figure, the colors and math. Every value drawn here is asserted or printed by
# an executed block of chapter12/README.md.


def mono_w(s, size):
    """Estimated width of monospace text."""
    return 0.6 * size * len(s)


def node(f, cx, cy, label, size=21, fill='white', stroke=LINE, h=46, pad=14,
         bold=False, width=2):
    """A value or a type in a rounded box centred at (cx, cy); returns its width."""
    w = mono_w(label, size) + 2 * pad
    f.rect(cx - w / 2, cy - h / 2, w, h, fill, stroke, 8, width)
    f.text(cx, cy + size * 0.33, label, size, anchor='middle', mono=True, bold=bold)
    return w


def arrow(f, a, b, color=INK, width=2.5, dashed=False):
    f.line([a, b], color, width, True, dashed)


def loop(f, cx, cy, r, angle, length, color=INK, width=2.5):
    """An arrow from a circle of radius r at (cx, cy) back to itself."""
    def at(d, t): return (cx + d * math.cos(t), cy + d * math.sin(t))
    start, end = at(r + 3, angle - 0.55), at(r + 5, angle + 0.55)
    tip = at(r + length, angle)
    f.curve(start, at(r + length, angle - 0.55), tip, color, width)
    f.curve(tip, at(r + length, angle + 0.55), end, color, width, True)


def cells(f, x, y, values, focus=None, size=56):
    """A row of list cells; the cell at index focus is highlighted."""
    for i, v in enumerate(values):
        hot = i == focus
        f.rect(x + i * (size + 8), y, size, size, WARM if hot else PALE,
               AMBER if hot else TEAL, 7, 3 if hot else 2)
        f.text(x + i * (size + 8) + size / 2, y + size / 2 + 8, v, 23,
               anchor='middle', mono=True, bold=hot)


def three_categories():
    f = Figure(12, 'ch12-three-categories', 706, 'Three categories from this book',
        'Three rows. First, types and functions: string_of_int goes from int to '
        'string, String.length goes from string to int, and a dashed arrow from '
        'the first int to the last is their composite. Second, the natural '
        'numbers 0, 1, 2, 3 ordered by less-or-equal, with an arrow for each '
        'single step: an arrow zero_le_two from '
        '0 to 2, an arrow two_le_three from 2 to 3, and their composite from 0 '
        'to 3, which is the only arrow between those two objects. Third, the '
        'monoid of strings: a single object with the arrows "ab" and "c" drawn '
        'as loops; composing them is concatenation and gives "abc", and the '
        'empty string is the identity.')
    f.text(40, 84, 'Objects, arrows between them, and a composite for arrows that meet.', 21)
    # Row 1: types and functions
    y0 = 104
    f.rect(36, y0, 1028, 172, 'white', LINE)
    f.text(58, y0 + 34, 'Types and functions', 22, bold=True)
    f.text(300, y0 + 34, 'arrows are functions, equal when they agree at every argument', 19, MUTED)
    cy = y0 + 82
    w1 = node(f, 250, cy, 'int'); w2 = node(f, 560, cy, 'string'); w3 = node(f, 870, cy, 'int')
    arrow(f, (250 + w1 / 2 + 6, cy), (560 - w2 / 2 - 6, cy), TEAL, 3)
    arrow(f, (560 + w2 / 2 + 6, cy), (870 - w3 / 2 - 6, cy), TEAL, 3)
    f.text(405, cy - 12, 'string_of_int', 19, anchor='middle', mono=True)
    f.text(715, cy - 12, 'String.length', 19, anchor='middle', mono=True)
    f.curve((262, cy + 27), (560, cy + 78), (858, cy + 27), INK, 2, True, True)
    f.text(560, cy + 80, 'their composite, from int to int', 19, anchor='middle')
    # Row 2: a poset
    y0 = 288
    f.rect(36, y0, 1028, 216, 'white', LINE)
    f.text(58, y0 + 34, 'A poset: natural numbers with ≤', 22, bold=True)
    f.text(430, y0 + 34, 'at most one arrow between two objects', 19, MUTED)
    cy = y0 + 128
    xs = [250, 456, 663, 870]
    f.curve((262, cy - 26), (560, cy - 118), (858, cy - 26), INK, 2, True, True)
    f.text(560, cy - 38, 'leq_trans zero_le_two two_le_three', 19, anchor='middle', mono=True)
    f.curve((262, cy + 26), (456, cy + 84), (651, cy + 26), TEAL, 3, True)
    f.text(456, cy + 76, 'zero_le_two', 19, anchor='middle', mono=True)
    arrow(f, (663 + 28, cy), (870 - 28, cy), TEAL, 3)
    f.text(766, cy + 30, 'two_le_three', 19, anchor='middle', mono=True)
    arrow(f, (250 + 28, cy), (456 - 28, cy), MUTED, 2)
    arrow(f, (456 + 28, cy), (663 - 28, cy), MUTED, 2)
    for i, x in enumerate(xs): f.circle(x, cy, 22, str(i))
    # Row 3: a monoid
    y0 = 516
    f.rect(36, y0, 1028, 170, 'white', LINE)
    f.text(58, y0 + 34, 'A monoid: strings with ^', 22, bold=True)
    f.text(340, y0 + 34, 'one object; every string is an arrow from it to itself', 19, MUTED)
    cy = y0 + 106
    loop(f, 300, cy, 16, math.pi, 78, TEAL, 3)
    loop(f, 300, cy, 16, 0, 78, TEAL, 3)
    f.circle(300, cy, 16, None, PALE, TEAL)
    f.text(194, cy + 7, '"ab"', 21, anchor='end', mono=True)
    f.text(406, cy + 7, '"c"', 21, mono=True)
    f.text(540, cy - 6, 'composite:', 20)
    f.text(650, cy - 6, '"ab" ^ "c" = "abc"', 21, mono=True, bold=True)
    f.text(540, cy + 28, 'identity:', 20)
    f.text(650, cy + 28, '""', 21, mono=True, bold=True)
    return f


def pipeline_graph():
    f = Figure(12, 'ch12-pipeline-graph', 620, 'A pipeline is a path through the typed graph',
        'A graph whose nodes are the types string, string list and int. The '
        'edge Parse goes from string to string list, Filter is a loop on string '
        'list, Count goes from string list to int, and Show goes from int back '
        'to string. The path my_pipeline follows Parse, then Count, then Show, '
        'and does not use Filter. Below the graph the same path is run on a '
        'value: "the quick brown fox" becomes the list of its four words, then '
        'the number 4, then the string "4". A last line notes that Parse '
        'followed directly by Show is rejected, because Parse ends at string '
        'list and Show starts at int.')
    f.text(40, 84, 'my_pipeline = Cons (Parse, Cons (Count, Cons (Show, Nil)))', 21, mono=True)
    y = 236
    xs, xl, xi = 170, 550, 930
    ws = node(f, xs, y, 'string', 22, PALE, TEAL, 52)
    wl = node(f, xl, y, 'string list', 22, PALE, TEAL, 52)
    wi = node(f, xi, y, 'int', 22, PALE, TEAL, 52)
    arrow(f, (xs + ws / 2 + 6, y), (xl - wl / 2 - 6, y), TEAL, 4)
    arrow(f, (xl + wl / 2 + 6, y), (xi - wi / 2 - 6, y), TEAL, 4)
    f.text(346, y - 14, '1  Parse', 21, anchor='middle', bold=True)
    f.text(768, y - 14, '2  Count', 21, anchor='middle', bold=True)
    f.curve((xi, y + 32), (xl, y + 150), (xs + 10, y + 34), TEAL, 4, True)
    f.text(xl, y + 122, '3  Show', 21, anchor='middle', bold=True)
    # Filter: a dashed loop above string list
    f.curve((xl - 22, y - 30), (xl - 70, y - 118), (xl, y - 112), MUTED, 2.5, False, True)
    f.curve((xl, y - 112), (xl + 70, y - 118), (xl + 22, y - 32), MUTED, 2.5, True, True)
    f.text(xl + 62, y - 92, 'Filter', 21, MUTED, bold=True)
    f.text(xl + 62, y - 66, 'not on this path', 19, MUTED)
    # the same path on a value
    f.text(40, 416, 'The same path on a value:', 21)
    v = 470
    a = node(f, xs, v, '"the quick brown fox"', 19, 'white', LINE, 44, 12)
    xw = 596
    b = node(f, xw, v, '["the"; "quick"; "brown"; "fox"]', 19, 'white', LINE, 44, 12)
    c = node(f, xi, v, '4', 21, 'white', LINE, 44, 18)
    arrow(f, (xs + a / 2 + 4, v), (xw - b / 2 - 4, v), TEAL, 3)
    arrow(f, (xw + b / 2 + 4, v), (xi - c / 2 - 4, v), TEAL, 3)
    f.text((xs + a / 2 + xw - b / 2) / 2, v - 12, 'Parse', 19, anchor='middle')
    f.text((xw + b / 2 + xi - c / 2) / 2, v - 12, 'Count', 19, anchor='middle')
    d = node(f, xs, v + 74, '"4"', 21, WARM, AMBER, 44, 18)
    f.curve((xi, v + 26), (xl, v + 110), (xs + d / 2 + 6, v + 74), TEAL, 3, True)
    f.text(xl, v + 62, 'Show', 19, anchor='middle')
    f.text(40, 596, 'Cons (Parse, Cons (Show, Nil)) is rejected: Parse ends at string list, Show starts at int.', 20)
    return f


def square(f, left, cx1, cx2, y1, y2, corners, top, bottom, down1, down2, color):
    """Four value boxes and the four arrows of a square; returns box widths."""
    tl, tr, bl, br = corners
    w = [node(f, cx1, y1, tl), node(f, cx2, y1, tr), node(f, cx1, y2, bl)]
    arrow(f, (cx1 + w[0] / 2 + 6, y1), (cx2 - w[1] / 2 - 6, y1), color, 3)
    arrow(f, (cx1, y1 + 27), (cx1, y2 - 27), color, 3)
    f.text((cx1 + w[0] / 2 + cx2 - w[1] / 2) / 2, y1 - 13, top, 19, anchor='middle', mono=True)
    f.text(cx1 + 12, (y1 + y2) / 2 - 12, down1, 19, mono=True)
    return w


def naturality_squares():
    f = Figure(12, 'ch12-naturality-squares', 520, 'One square commutes, the other does not',
        'Two squares of values. On the left, with f x = x * 2: the list [1; 2; '
        '3] goes right by head_opt to Some 1 and then down by Option.map f to '
        'Some 2; it also goes down by List.map f to [2; 4; 6] and then right '
        'by head_opt to Some 2. Both paths end at Some 2, so the square '
        'commutes. On the right, with constant _ = 0: the list [1; 2] goes '
        'right by dedup to [1; 2] and then down by List.map constant to [0; '
        '0]; it also goes down by List.map constant to [0; 0] and then right '
        'by dedup to [0]. The two paths end at different lists, so dedup is '
        'not natural.')
    for left, good in [(36, True), (564, False)]:
        f.rect(left, 70, 500, 430, 'white', LINE)
    # left panel: head_opt
    f.text(58, 106, 'head_opt, with f x = x * 2', 22, bold=True)
    y1, y2, cx1, cx2 = 190, 370, 126, 440
    w = square(f, 36, cx1, cx2, y1, y2, ['[1; 2; 3]', 'Some 1', '[2; 4; 6]', 'Some 2'],
               'head_opt', 'head_opt', 'List.map f', 'Option.map f', TEAL)
    br = node(f, cx2, y2, 'Some 2', 21, PALE, TEAL, 46, 14, True, 3)
    arrow(f, (cx1 + w[2] / 2 + 6, y2), (cx2 - br / 2 - 6, y2), TEAL, 3)
    arrow(f, (cx2, y1 + 27), (cx2, y2 - 27), TEAL, 3)
    f.text((cx1 + w[2] / 2 + cx2 - br / 2) / 2, y2 - 13, 'head_opt', 19, anchor='middle', mono=True)
    f.text(cx2 - 12, (y1 + y2) / 2 + 22, 'Option.map f', 19, anchor='end', mono=True)
    f.text(58, 462, 'Both paths end at Some 2.', 21, TEAL, bold=True)
    # right panel: dedup
    f.text(586, 106, 'dedup, with constant _ = 0', 22, bold=True)
    cx1, cx2, cx3 = 650, 1000, 862
    w = square(f, 564, cx1, cx2, y1, y2, ['[1; 2]', '[1; 2]', '[0; 0]', ''],
               'dedup', 'dedup', 'List.map constant', '', AMBER)
    b1 = node(f, cx3, y2, '[0]', 21, WARM, AMBER, 46, 14, True, 3)
    b2 = node(f, cx2, y2, '[0; 0]', 21, WARM, AMBER, 46, 14, True, 3)
    arrow(f, (cx1 + w[2] / 2 + 6, y2), (cx3 - b1 / 2 - 6, y2), AMBER, 3)
    arrow(f, (cx2, y1 + 27), (cx2, y2 - 27), AMBER, 3)
    f.text((cx1 + w[2] / 2 + cx3 - b1 / 2) / 2, y2 - 13, 'dedup', 19, anchor='middle', mono=True)
    f.text(cx2 - 12, (y1 + y2) / 2 + 22, 'List.map constant', 19, anchor='end', mono=True)
    f.text((cx3 + b1 / 2 + cx2 - b2 / 2) / 2, y2 + 9, '≠', 26, AMBER, anchor='middle', bold=True)
    f.text(586, 462, 'The paths end at [0] and at [0; 0].', 21, AMBER, bold=True)
    return f


def fold_square():
    f = Figure(12, 'ch12-fold-square', 560, 'A fold commutes with the constructors',
        'A square for sum = fold ( + ) 0. Top left is the pair of the element 1 '
        'and the list [2; 3; 4]. Going right, the constructor (::) builds the '
        'list [1; 2; 3; 4], and going down from there sum gives 10. Going down '
        'first, sum is applied to the tail and gives the pair of 1 and 9, and '
        'going right the operation ( + ) of the algebra gives 10 again. A '
        'second, smaller row shows the other constructor: the empty list goes '
        'to 0. These two equations determine sum on every finite list.')
    f.text(40, 84, 'sum = fold ( + ) 0', 22, mono=True, bold=True)
    f.text(300, 84, 'on the list 1 :: [2; 3; 4]', 21)
    y1, y2, cx1, cx2 = 180, 360, 250, 800
    f.text(cx1, y1 - 38, 'an element and a list', 19, MUTED, anchor='middle')
    f.text(cx2, y1 - 38, 'a list', 19, MUTED, anchor='middle')
    f.text(cx1, y2 + 52, 'an element and a result', 19, MUTED, anchor='middle')
    f.text(cx2, y2 + 52, 'a result', 19, MUTED, anchor='middle')
    a = node(f, cx1, y1, '(1, [2; 3; 4])', 22, PALE, TEAL, 50)
    b = node(f, cx2, y1, '[1; 2; 3; 4]', 22, PALE, TEAL, 50)
    c = node(f, cx1, y2, '(1, 9)', 22, WARM, AMBER, 50)
    d = node(f, cx2, y2, '10', 22, WARM, AMBER, 50, 18, True, 3)
    arrow(f, (cx1 + a / 2 + 6, y1), (cx2 - b / 2 - 6, y1), TEAL, 3)
    arrow(f, (cx1 + c / 2 + 6, y2), (cx2 - d / 2 - 6, y2), AMBER, 3)
    arrow(f, (cx1, y1 + 29), (cx1, y2 - 29), INK, 3)
    arrow(f, (cx2, y1 + 29), (cx2, y2 - 29), INK, 3)
    f.text(525, y1 - 14, '(::)', 21, anchor='middle', mono=True, bold=True)
    f.text(525, y1 + 28, 'the constructor', 19, MUTED, anchor='middle')
    f.text(525, y2 - 14, '( + )', 21, anchor='middle', mono=True, bold=True)
    f.text(525, y2 + 28, 'the operation c of the algebra', 19, MUTED, anchor='middle')
    f.text(cx1 + 14, 264, 'sum on the tail:', 19, MUTED)
    f.text(cx1 + 14, 290, 'sum [2; 3; 4] = 9', 19, mono=True)
    f.text(cx2 + 14, 276, 'sum', 21, mono=True, bold=True)
    f.rect(36, 456, 1028, 84, 'white', LINE)
    f.text(58, 506, 'The other constructor:', 21)
    e = node(f, 400, 498, '[]', 22, PALE, TEAL, 46)
    g = node(f, 640, 498, '0', 22, WARM, AMBER, 46, 18)
    arrow(f, (400 + e / 2 + 6, 498), (640 - g / 2 - 6, 498), INK, 3)
    f.text(520, 486, 'sum', 21, anchor='middle', mono=True, bold=True)
    f.text(700, 506, 'the element z of the algebra', 21)
    return f


def kleisli_compose():
    f = Figure(12, 'ch12-kleisli-compose', 500, 'Composing two functions that return lists',
        'The Kleisli composite of around and divisors applied to 5. First '
        'around 5 gives the two results 4 and 6. Then divisors is applied to '
        'each: divisors 4 is [1; 2; 4] and divisors 6 is [1; 2; 3; 6]. Finally '
        'bind concatenates the two lists in order, so K.compose divisors '
        'around 5 is [1; 2; 4; 1; 2; 3; 6].')
    f.text(40, 84, 'K.compose divisors around 5:', 21, mono=True, bold=True)
    f.text(410, 84, 'run around, then divisors on each result, then concatenate.', 21)
    ya, yb, ym = 170, 300, 235
    w5 = node(f, 110, ym, '5', 23, PALE, TEAL, 50, 20)
    w4 = node(f, 400, ya, '4', 23, 'white', TEAL, 50, 20)
    w6 = node(f, 400, yb, '6', 23, 'white', TEAL, 50, 20)
    la = node(f, 730, ya, '[1; 2; 4]', 22, 'white', AMBER, 50)
    lb = node(f, 730, yb, '[1; 2; 3; 6]', 22, 'white', AMBER, 50)
    arrow(f, (110 + w5 / 2 + 6, ym - 8), (400 - w4 / 2 - 6, ya + 6), TEAL, 3)
    arrow(f, (110 + w5 / 2 + 6, ym + 8), (400 - w6 / 2 - 6, yb - 6), TEAL, 3)
    f.text(190, ym - 58, 'around', 21, mono=True, bold=True)
    f.text(58, yb + 56, 'around 5 = [4; 6]', 19, MUTED, mono=True)
    arrow(f, (400 + w4 / 2 + 6, ya), (730 - la / 2 - 6, ya), AMBER, 3)
    arrow(f, (400 + w6 / 2 + 6, yb), (730 - lb / 2 - 6, yb), AMBER, 3)
    f.text(530, ya - 14, 'divisors', 21, anchor='middle', mono=True, bold=True)
    f.text(530, yb - 14, 'divisors', 21, anchor='middle', mono=True, bold=True)
    f.line([(730 + la / 2 + 4, ya), (960, ya), (960, 392)], INK, 2.5, True)
    f.line([(730 + lb / 2 + 4, yb), (960, yb)], INK, 2.5)
    f.text(972, ym + 7, 'bind', 21, mono=True, bold=True)
    f.rect(36, 398, 1028, 80, WARM, AMBER)
    f.text(58, 446, '[1; 2; 4] @ [1; 2; 3; 6]', 22, mono=True)
    f.text(400, 446, '=', 22, mono=True)
    f.text(440, 446, '[1; 2; 4; 1; 2; 3; 6]', 23, mono=True, bold=True)
    f.text(1042, 446, 'the composite at 5', 20, MUTED, anchor='end')
    return f


def rounding_adjoints():
    f = Figure(12, 'ch12-rounding-adjoints', 640, 'Rounding 3.7: which side is adjoint to the embedding?',
        'Two parallel number lines, the real numbers above and the integers '
        'below. The integers 3 and 4 are sent straight up to 3.0 and 4.0 by '
        'embed. The real number 3.7 is sent down and to the right to 4 by '
        'ceiling, and down and to the left to 3 by floor_int. Below, the '
        'inequalities for x = 3.7: ceiling 3.7 is at most n exactly when 3.7 '
        'is at most embed n, false for n = 3 and true for n = 4, so ceiling '
        'is the left adjoint. Dually embed n is at most 3.7 exactly when n is '
        'at most floor_int 3.7, true for n = 3 and false for n = 4, so '
        'floor_int is the right adjoint. Using floor on the left fails: '
        'floor_int 3.7 is at most 3, but 3.7 is not at most 3.0.')
    yr, yz, x3, x4 = 170, 346, 300, 800
    xr = x3 + 0.7 * (x4 - x3)
    f.text(58, yr - 34, 'real numbers', 20, MUTED)
    f.text(58, yz + 50, 'integers', 20, MUTED)
    f.line([(110, yr), (990, yr)], INK, 2.5)
    f.line([(110, yz), (990, yz)], LINE, 2.5, False, True)
    for x, label in [(x3, '3'), (x4, '4')]:
        arrow(f, (x, yz - 20), (x, yr + 12), MUTED, 2.5, True)
        f.line([(x, yr - 9), (x, yr + 9)], INK, 2.5)
        f.text(x, yr - 20, label + '.0', 21, anchor='middle', mono=True)
        f.circle(x, yz, 16, None, PALE, TEAL)
        f.text(x, yz + 50, label, 23, anchor='middle', mono=True, bold=True)
    f.text(x3 - 14, 264, 'embed', 19, MUTED, anchor='end', mono=True)
    f.text(x4 + 14, 264, 'embed', 19, MUTED, mono=True)
    arrow(f, (xr + 8, yr + 12), (x4 - 16, yz - 16), TEAL, 3.5)
    arrow(f, (xr - 8, yr + 12), (x3 + 16, yz - 14), AMBER, 3.5)
    f.circle(xr, yr, 9, None, WARM, AMBER)
    f.text(xr, yr - 20, '3.7', 22, anchor='middle', mono=True, bold=True)
    f.text(xr + 34, 252, 'ceiling', 20, TEAL, anchor='end', mono=True, bold=True)
    f.text(xr - 134, 296, 'floor_int', 20, AMBER, mono=True, bold=True)
    f.rect(36, 420, 1028, 200, 'white', LINE)
    f.text(58, 456, 'ceiling is the left adjoint:', 21, TEAL, bold=True)
    f.text(360, 456, 'ceiling x ≤ n  exactly when  x ≤ embed n', 20, mono=True)
    f.text(360, 486, 'n = 3: 4 ≤ 3 and 3.7 ≤ 3.0 are both false.   n = 4: both true.', 20)
    f.text(58, 528, 'floor_int is the right adjoint:', 21, AMBER, bold=True)
    f.text(360, 528, 'embed n ≤ x  exactly when  n ≤ floor_int x', 20, mono=True)
    f.text(360, 558, 'n = 3: 3.0 ≤ 3.7 and 3 ≤ 3 are both true.   n = 4: both false.', 20)
    f.text(58, 598, 'Swapped, it fails:  floor_int 3.7 ≤ 3 is true, but 3.7 ≤ embed 3 is false.', 21, bold=True)
    return f


def concept_lattice():
    f = Figure(12, 'ch12-concept-lattice', 620, 'The six concepts of the animal table',
        'A lattice drawn with larger sets of animals higher up. At the top: '
        'dog, cat, salmon and eagle, which share no attribute. Below it two '
        'concepts: dog, cat and eagle share legs; salmon alone has swims. '
        'Below the legs concept two more: dog and cat share legs and fur; '
        'eagle alone has legs and flies. At the bottom: no animal has all of '
        'legs, flies, swims and fur. Lines join each concept to the concepts '
        'directly below it; the salmon concept is joined only to the top and '
        'the bottom.')
    def concept(cx, y, animals, shared, fill='white', stroke=TEAL):
        f.rect(cx - 160, y, 320, 76, fill, stroke, 10)
        f.text(cx, y + 31, animals, 21, anchor='middle', bold=True)
        f.text(cx, y + 60, shared, 20, MUTED, anchor='middle')
    top, legs, salmon, furry, eagle, bottom = (550, 82), (330, 220), (850, 220), (200, 370), (540, 370), (550, 520)
    for (a, b, dx) in [(top, legs, 0), (top, salmon, 0), (legs, furry, 0), (legs, eagle, 0),
                       (furry, bottom, -90), (eagle, bottom, 0), (salmon, bottom, 100)]:
        f.line([(a[0], a[1] + 76), (b[0] + dx, b[1])], INK, 2.5)
    concept(*top, 'dog, cat, salmon, eagle', 'share nothing', PALE)
    concept(*legs, 'dog, cat, eagle', 'share: legs')
    concept(*salmon, 'salmon', 'has: swims')
    concept(*furry, 'dog, cat', 'share: legs, fur')
    concept(*eagle, 'eagle', 'has: legs, flies')
    concept(*bottom, 'no animal', 'has all of: legs, flies, swims, fur', WARM, AMBER)
    f.text(58, 126, 'higher:', 20, MUTED)
    f.text(58, 152, 'more animals', 20, MUTED)
    f.text(58, 556, 'lower:', 20, MUTED)
    f.text(58, 582, 'more shared attributes', 20, MUTED)
    return f


def lens_focus_context():
    f = Figure(12, 'ch12-lens-focus-context', 560, 'A lens: split into focus and context, then put back',
        'On the left, the list 1 2 3 4 5 with the element 3 in focus. An arrow '
        'labelled split leads down to two boxes: the focus 3, and the context '
        'with before = [2; 1] and after = [4; 5]; an arrow labelled join leads '
        'back up. On the right, get z reads the focus and returns 3, and set '
        '30 z joins the new focus 30 with the unchanged context, giving the '
        'list 1 2 30 4 5. The context has the type of a pair of lists, the '
        'derivative of the list type.')
    f.text(40, 84, 'z = { before = [2; 1]; focus = 3; after = [4; 5] }', 21, mono=True)
    f.text(58, 132, 'the whole: the element 3, located in a list', 20, MUTED)
    cells(f, 58, 146, ['1', '2', '3', '4', '5'], 2)
    arrow(f, (170, 212), (170, 296), INK, 3)
    arrow(f, (270, 296), (270, 212), INK, 3)
    f.text(158, 262, 'split', 21, anchor='end', mono=True, bold=True)
    f.text(282, 262, 'join', 21, mono=True, bold=True)
    f.rect(58, 304, 120, 112, WARM, AMBER, 10, 3)
    f.text(118, 336, 'focus', 20, AMBER, anchor='middle', bold=True)
    f.text(118, 388, '3', 30, anchor='middle', mono=True, bold=True)
    f.rect(200, 304, 300, 112, PALE, TEAL, 10)
    f.text(218, 336, 'context', 20, TEAL, bold=True)
    f.text(218, 368, 'before = [2; 1]', 20, mono=True)
    f.text(218, 398, 'after  = [4; 5]', 20, mono=True)
    f.text(58, 452, 'The context is a pair of lists:', 20, MUTED)
    f.text(58, 478, 'the derivative of the list type.', 20, MUTED)
    # get
    f.rect(580, 110, 484, 126, 'white', LINE)
    f.text(600, 146, 'get reads the focus', 21, bold=True)
    f.text(600, 198, 'get z', 22, mono=True)
    arrow(f, (690, 191), (780, 191), AMBER, 3)
    node(f, 830, 191, '3', 24, WARM, AMBER, 50, 22, True, 3)
    # set
    f.rect(580, 256, 484, 222, 'white', LINE)
    f.text(600, 292, 'set joins a new focus with the old context', 21, bold=True)
    f.text(600, 338, 'set 30 z', 22, mono=True)
    f.text(730, 338, '=', 22, mono=True)
    f.text(766, 338, 'join (30, context)', 22, mono=True)
    arrow(f, (822, 352), (822, 384), INK, 3)
    cells(f, 664, 394, ['1', '2', '30', '4', '5'], 2)
    f.text(40, 530, 'A zipper stores the context so that moving is cheap; a lens shows only get and set.', 21, bold=True)
    return f


FIGURES = [three_categories, pipeline_graph, naturality_squares, fold_square,
           kleisli_compose, rounding_adjoints, concept_lattice, lens_focus_context]
