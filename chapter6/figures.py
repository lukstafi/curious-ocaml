# Diagrams for Chapter 6. Rendered by scripts/render_figures.py, which supplies
# Figure, the colors and math.


def node(f, x, y, label, fill=PALE, stroke=TEAL, r=25, size=22):
    """A tree node: a circle with a monospace label."""
    f.circle(x, y, r, None, fill, stroke)
    f.text(x, y + 7, label, size, anchor='middle', bold=True, mono=True)


def leaf(f, x, y, label, color=INK, bold=False):
    f.text(x, y + 7, label, 22, color, anchor='middle', bold=bold, mono=True)


def edge(f, a, b, color=LINE, width=2, start=0, stop=0, arrow=False):
    """A straight edge from a to b, shortened by start and stop at its ends."""
    d = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
    f.line([(a[0] + ux * start, a[1] + uy * start),
            (b[0] - ux * stop, b[1] - uy * stop)], color, width, arrow)


def map_fold_spine():
    f = Figure(6, 'ch6-map-fold-spine', 600, 'map keeps the spine, fold replaces it',
        'Three trees side by side. The first is the list [a; b; c; d] as a '
        'right-leaning spine of four cons cells ending in the empty list. The '
        'second, map f, has the same spine with elements f a, f b, f c, f d. '
        'The third, fold f accu, has every cons cell replaced by f and the '
        'empty list replaced by accu, which is the expression '
        'f a (f b (f c (f d accu))).')
    panels = [(36, '[a; b; c; d]', '::', ['a', 'b', 'c', 'd'], '[]', False),
              (392, 'map f', '::', ['f a', 'f b', 'f c', 'f d'], '[]', False),
              (748, 'fold f accu', 'f', ['a', 'b', 'c', 'd'], 'accu', True)]
    for left, title, cons, elements, end, folded in panels:
        f.rect(left, 70, 316, 420, 'white', LINE)
        f.text(left + 20, 106, title, 23, bold=True, mono=True)
        pts = [(left + 96 + i * 46, 160 + i * 76) for i in range(5)]
        for i in range(4):
            x, y = pts[i]
            edge(f, pts[i], pts[i + 1], TEAL, 2, 25, 25 if i < 3 else 18)
            edge(f, (x, y), (x - 50, y + 70), LINE, 2, 25, 16)
            changed = (cons == 'f')
            node(f, x, y, cons, WARM if changed else PALE, AMBER if changed else TEAL)
            mapped = elements[i].startswith('f ')
            leaf(f, x - 54, y + 78, elements[i], AMBER if mapped else INK, mapped)
        leaf(f, pts[4][0] + 6, pts[4][1] + 2, end, AMBER if folded else MUTED, folded)
    f.text(40, 530, 'map f changes the elements and keeps every cons cell.', 21)
    f.text(40, 566, 'fold f accu puts f in place of each :: and accu in place of []:', 21)
    f.text(640, 566, 'f a (f b (f c (f d accu)))', 21, mono=True, bold=True)
    return f


def expression_fold():
    f = Figure(6, 'ch6-expression-fold', 600, 'fold puts an algebra field at every constructor',
        'On the left, the syntax tree of let x = 3 in x + 4: a Let node named x '
        'whose value is Number 3. and whose body is Binary Add with children '
        'Variable x and Number 4. On the right the same tree after fold: Let '
        'became the field binding, Number became number, Binary became binary '
        'and Variable became variable. With the algebra of size, results flow '
        'upward: each leaf gives 1, binary gives 1 + 1 + 1 = 3, and binding '
        'gives 1 + 1 + 3 = 5, the number of nodes.')
    f.text(40, 84, 'example = Let ("x", Number 3., Binary (Add, Variable "x", Number 4.))', 20, mono=True)
    names = [('Let "x"', 'binding "x"'), ('Number 3.', 'number 3.'), ('Binary Add', 'binary Add'),
             ('Variable "x"', 'variable "x"'), ('Number 4.', 'number 4.')]
    results = ['5', '1', '3', '1', '1']
    for left, folded in [(36, False), (566, True)]:
        f.rect(left, 104, 498, 396, 'white', LINE)
        f.text(left + 20, 140, 'fold alg example' if folded else 'example', 22, bold=True, mono=True)
        pos = [(left + 228, 190), (left + 100, 300), (left + 338, 300), (left + 240, 420), (left + 420, 420)]
        widths = [156, 138, 150, 168, 138]
        for parent, child in [(0, 1), (0, 2), (2, 3), (2, 4)]:
            a, b = pos[parent], pos[child]
            if folded:
                f.line([(b[0], b[1] - 24), (a[0] + (b[0] - a[0]) * 0.25, a[1] + 26)], AMBER, 2, True)
            else:
                f.line([(a[0] + (b[0] - a[0]) * 0.25, a[1] + 24), (b[0], b[1] - 24)], TEAL, 2)
        for i, (x, y) in enumerate(pos):
            w = widths[i]
            f.rect(x - w / 2, y - 24, w, 48, WARM if folded else PALE, AMBER if folded else TEAL, 8)
            f.text(x, y + 7, names[i][1 if folded else 0], 20, anchor='middle', mono=True, bold=folded)
            if folded:
                f.text(x + w / 2 + 8 if i in (0, 2) else x, y + 7 if i in (0, 2) else y + 50,
                       '= ' + results[i], 21, AMBER, anchor='start' if i in (0, 2) else 'middle', bold=True)
        if not folded:
            f.text(left + 132, 240, 'value', 19, MUTED, anchor='end')
            f.text(left + 318, 240, 'body', 19, MUTED)
    f.text(40, 538, 'Results flow upward. Shown for the algebra of size:', 21)
    f.text(40, 574, 'a leaf gives 1, binary gives 1 + 1 + 1 = 3, binding gives 1 + 1 + 3 = 5.', 21, bold=True)
    return f


def print2_circuit():
    f = Figure(6, 'ch6-print2-circuit', 470, 'print2 as a circuit',
        'A circuit read from left to right. Two wires enter carrying the '
        "character c and the integer i, for example 'a' and 42. The first wire "
        'passes through a box Char.escaped and the second through a box '
        'string_of_int; the two boxes together are Char.escaped *** '
        'string_of_int and turn the pair into the pair of strings "a" and '
        '"42". Both wires then enter one box, uncurry (^), which outputs '
        '"a42". Composing the two stages with |- and applying curry gives '
        'print2.')
    f.text(40, 84, 'print2 = curry ((Char.escaped *** string_of_int) |- uncurry (^))', 20, mono=True)
    top, bottom = 190, 300
    f.rect(250, 126, 300, 240, 'white', LINE, 14, 2)
    f.text(400, 158, 'Char.escaped *** string_of_int', 19, MUTED, anchor='middle')
    for y, name, value, box, out in [(top, 'c', "'a'", 'Char.escaped', '"a"'),
                                     (bottom, 'i', '42', 'string_of_int', '"42"')]:
        f.text(60, y - 12, name, 22, anchor='middle', bold=True, mono=True)
        f.text(60, y + 28, value, 20, MUTED, anchor='middle', mono=True)
        f.line([(84, y), (272, y)], TEAL, 2, True)
        f.rect(276, y - 28, 248, 56, PALE, TEAL, 8)
        f.text(400, y + 7, box, 21, anchor='middle', mono=True, bold=True)
        f.text(606, y - 12, out, 20, MUTED, anchor='middle', mono=True)
    f.line([(524, top), (680, top), (740, 232)], TEAL, 2, True)
    f.line([(524, bottom), (680, bottom), (740, 258)], TEAL, 2, True)
    f.rect(744, 211, 170, 68, WARM, AMBER, 8)
    f.text(829, 252, 'uncurry (^)', 21, anchor='middle', mono=True, bold=True)
    f.line([(914, 245), (976, 245)], AMBER, 2, True)
    f.text(988, 252, '"a42"', 21, mono=True, bold=True)
    for x, label in [(170, "('a', 42)"), (640, '("a", "42")')]:
        f.line([(x, 128), (x, 364)], MUTED, 2, False, True)
        f.text(x, 392, label, 20, anchor='middle', mono=True)
    f.text(40, 436, 'A dashed cut across the wires is a tuple of intermediate values. '
           'Forward composition joins the two stages.', 21)
    return f


def exprs_tree():
    f = Figure(6, 'ch6-exprs-tree', 680, 'Backtracking in exprs [1; 2; 3]',
        'A tree of choices. The root exprs [1; 2; 3] branches on the two '
        'splits, ([1; 2], [3]) and ([1], [2; 3]). The first split branches on '
        'the four expressions for its left part, (1+2), (1-2), (1*2) and '
        '(1/2), each paired with 3; the second pairs 1 with (2+3), (2-3), '
        '(2*3) and (2/3). Each of the eight pairs branches on the four '
        'operators; the leaves under the first pair are ((1+2)+3), ((1+2)-3), '
        '((1+2)*3) and ((1+2)/3), which eval maps to Some 6, None, Some 9 and '
        'Some 1. In all there are 32 leaves.')
    f.text(40, 84, 'For each split (ls, rs), for each l from ls and each r from rs, for each operator.', 21)
    root = (550, 132)
    f.rect(430, 108, 240, 48, PALE, TEAL, 8)
    f.text(550, 139, 'exprs [1; 2; 3]', 21, anchor='middle', mono=True, bold=True)
    splits = [(292, '([1; 2], [3])'), (808, '([1], [2; 3])')]
    pairs = [['(1+2), 3', '(1-2), 3', '(1*2), 3', '(1/2), 3'],
             ['1, (2+3)', '1, (2-3)', '1, (2*3)', '1, (2/3)']]
    for s, (sx, label) in enumerate(splits):
        f.line([(root[0] + (sx - root[0]) * 0.3, 156), (sx, 212)], TEAL, 2, True)
        f.rect(sx - 110, 216, 220, 46, 'white', TEAL, 8)
        f.text(sx, 246, label, 20, anchor='middle', mono=True)
        for k, pair in enumerate(pairs[s]):
            px = sx - 192 + k * 128
            f.line([(sx + (px - sx) * 0.3, 262), (px, 320)], TEAL, 2, True)
            first = (s == 0 and k == 0)
            f.rect(px - 58, 324, 116, 46 if first else 74, PALE if first else 'white',
                   TEAL if first else LINE, 8)
            f.text(px, 354, pair, 19, anchor='middle', mono=True, bold=first)
            if not first:
                f.text(px, 384, '4 leaves', 19, MUTED, anchor='middle')
    px = 292 - 192
    leaves = [('((1+2)+3)', 'Some 6'), ('((1+2)-3)', 'None'), ('((1+2)*3)', 'Some 9'), ('((1+2)/3)', 'Some 1')]
    f.line([(px, 370), (px, 418)], TEAL, 2)
    for k, (e, v) in enumerate(leaves):
        lx = 112 + k * 150
        f.line([(px, 418), (lx, 496)], TEAL, 2, True)
        ok = v != 'None'
        f.rect(lx - 68, 500, 136, 82, WARM if ok else 'white', AMBER if ok else LINE, 8)
        f.text(lx, 530, e, 20, anchor='middle', mono=True, bold=True)
        f.text(lx, 564, v, 20, AMBER if ok else MUTED, anchor='middle', mono=True)
    f.text(700, 530, 'combine tries + - * / on each pair:', 21)
    f.text(700, 564, '8 pairs × 4 operators = 32 leaves.', 21, bold=True)
    f.text(40, 628, 'Under each leaf: its eval. A leaf with None breaks a rule and is dropped by guard;', 21)
    f.text(40, 658, 'the fused solver never builds on a subexpression such as (1-2), which has no value.', 21)
    return f


def hexagon(f, cx, cy, r, fill, stroke, width=2):
    """A cell as draw_honeycomb draws it: corner i at angle i*60 degrees, (sin, cos)."""
    f.polygon([(cx + r * math.sin(i * math.pi / 3), cy + r * math.cos(i * math.pi / 3))
               for i in range(6)], fill, stroke, width)


def cell_center(x0, y0, r, x, y):
    """The center of cell (x, y), with the dx and dy of the chapter's draw_honeycomb."""
    dx = math.sqrt(3) / 2 * r + 1
    dy = 3 / 2 * r + 2
    return x0 + x * dx, y0 + y * dy


def honeycomb_coordinates():
    f = Figure(6, 'ch6-honeycomb-coordinates', 640, 'Coordinates on the honeycomb',
        'Left: a cell (x,y) and its six neighbors. In the same row are '
        '(x-2,y) and (x+2,y); in the row above, (x-1,y-1) and (x+1,y-1); in '
        'the row below, (x-1,y+1) and (x+1,y+1). Right: the board of size 2 '
        'with all 19 cells labelled. Rows run from y = -2 at the top to y = 2 '
        'at the bottom and hold 3, 4, 5, 4 and 3 cells; the middle row is '
        '(-4,0), (-2,0), (0,0), (2,0), (4,0). The six initially empty cells of '
        'task0 are dark: (-3,-1), (1,-1), (-4,0), (2,0), (-2,2), (2,2). The '
        'four cells of solution0 have a thick outline: (2,-2), (-2,0), (0,0), '
        '(1,1). The nine remaining cells form three islands of three.')
    f.text(40, 84, 'adjacent (x, y)', 22, mono=True, bold=True)
    r = 66
    for (x, y), label in [((0, 0), '(x,y)'), ((2, 0), '(x+2,y)'), ((-2, 0), '(x-2,y)'),
                          ((-1, -1), '(x-1,y-1)'), ((1, -1), '(x+1,y-1)'),
                          ((-1, 1), '(x-1,y+1)'), ((1, 1), '(x+1,y+1)')]:
        cx, cy = cell_center(214, 316, r, x, y)
        center = (x, y) == (0, 0)
        hexagon(f, cx, cy, r, WARM if center else PALE, AMBER if center else TEAL, 3 if center else 2)
        f.text(cx, cy + 7, label, 19, anchor='middle', mono=True, bold=center)
    f.text(214, 560, 'Same row: x changes by 2.', 20, anchor='middle')
    f.text(214, 590, 'Row above or below: x changes by 1.', 20, anchor='middle')
    f.text(470, 84, 'board 2, with task0 and solution0', 22, mono=True, bold=True)
    r = 50
    empty = [(2, 0), (1, -1), (-3, -1), (2, 2), (-2, 2), (-4, 0)]
    eaten = [(0, 0), (-2, 0), (1, 1), (2, -2)]
    cells = [(x, y) for y in range(-2, 3) for x in range(-4, 5)
             if (x - y) % 2 == 0 and abs(x) + abs(y) <= 4]
    late = []
    for (x, y) in cells:
        cx, cy = cell_center(700, 322, r, x, y)
        if (x, y) in empty:
            hexagon(f, cx, cy, r, INK, INK)
            f.text(cx, cy + 7, f'({x},{y})', 19, 'white', anchor='middle', mono=True)
        elif (x, y) in eaten:
            late.append((x, y, cx, cy))
        else:
            hexagon(f, cx, cy, r, PALE, TEAL)
            f.text(cx, cy + 7, f'({x},{y})', 19, anchor='middle', mono=True)
    for x, y, cx, cy in late:  # last, so that the thick outline stays on top
        hexagon(f, cx, cy, r - 3, WARM, AMBER, 6)
        f.text(cx, cy + 7, f'({x},{y})', 19, anchor='middle', mono=True, bold=True)
    for i, y in enumerate(range(-2, 3)):
        _, cy = cell_center(700, 322, r, 0, y)
        f.text(1040, cy + 7, f'y = {y}', 19, MUTED, anchor='end', mono=True)
    lx = 470
    hexagon(f, lx + 14, 572, 14, INK, INK); f.text(lx + 36, 579, 'initially empty', 19)
    hexagon(f, lx + 204, 572, 12, WARM, AMBER, 4); f.text(lx + 226, 579, 'eaten in solution0', 19)
    hexagon(f, lx + 430, 572, 14, PALE, TEAL); f.text(lx + 452, 579, 'honey that stays', 19)
    f.text(lx, 618, 'The honey that stays forms 3 islands of 3 cells.', 20, bold=True)
    return f


def concat_fold_tree():
    f = Figure(6, 'ch6-concat-fold-tree', 560, 'concat_fold: a fold whose steps branch',
        'A tree for concat_fold (fun x sum -> [sum; sum + x]) 0 [1; 2; 4]. '
        'The root is the starting state 0. At the element 1 it branches to 0 '
        '(skip) and 1 (add). At the element 2 each of those branches again, '
        'giving 0, 2, 1, 3. At the element 4 each branches once more, giving '
        'the leaves 0, 4, 2, 6, 1, 5, 3, 7 from left to right, which is the '
        'list the fold returns.')
    f.text(40, 84, 'concat_fold (fun x sum -> [sum; sum + x]) 0 [1; 2; 4]', 20, mono=True)
    ys = [140, 236, 332, 428]
    levels = [[0]]
    for x in [1, 2, 4]:
        levels.append([v for s in levels[-1] for v in (s, s + x)])
    span = 760
    def xpos(depth, i):
        n = len(levels[depth])
        return 300 + span * (i + 0.5) / n
    for d, x in enumerate([1, 2, 4]):
        f.text(40, ys[d] + 55, f'x = {x}', 21, mono=True, bold=True)
        f.text(128, ys[d] + 55, 'left: skip, right: add', 19, MUTED)
        for i, s in enumerate(levels[d]):
            for j in (0, 1):
                edge(f, (xpos(d, i), ys[d]), (xpos(d + 1, 2 * i + j), ys[d + 1]),
                     AMBER if j else TEAL, 2, 25, 27, True)
    for d, level in enumerate(levels):
        for i, s in enumerate(level):
            last = d == 3
            node(f, xpos(d, i), ys[d], str(s), WARM if last else PALE, AMBER if last else TEAL)
    f.text(40, ys[0] + 7, 'start: 0', 21, mono=True, bold=True)
    f.text(40, ys[3] + 7, 'result', 21, bold=True)
    f.text(40, 504, 'The leaves, read from left to right, are the list returned:', 21)
    f.text(640, 504, '[0; 4; 2; 6; 1; 5; 3; 7]', 21, mono=True, bold=True)
    f.text(40, 538, 'A step that returns [] ends its branch: no leaves grow below it.', 21)
    return f


def mini_board(f, x, y, state):
    """The three-cell board (-4,0), (2,0), (4,0): '?' undecided, 'E' eaten, 'H' honey."""
    r = 17
    for (cx, key) in [(x - 46, 0), (x + 16, 1), (x + 16 + math.sqrt(3) * r + 2, 2)]:
        s = state[key]
        if s == 'E':
            hexagon(f, cx, y, r, INK, INK)
            f.text(cx, y + 7, 'E', 19, 'white', anchor='middle', bold=True)
        elif s == 'H':
            hexagon(f, cx, y, r, WARM, AMBER, 3)
            f.text(cx, y + 7, 'H', 19, anchor='middle', bold=True)
        else:
            hexagon(f, cx, y, r, 'white', LINE)
            f.text(cx, y + 7, '?', 19, MUTED, anchor='middle')


def lonely_search_tree():
    f = Figure(6, 'ch6-lonely-search-tree', 730, 'find_to_eat on the three-cell board',
        'The search tree for one island of size two on the cells (-4,0), (2,0) '
        'and (4,0). At the root nothing is decided. find_board first decides '
        '(-4,0). If it keeps the honey, the island is the single cell (-4,0), '
        'of size one, and the branch fails. If it eats the cell, find_board '
        'next decides (2,0). Eating (2,0) leaves (4,0), and both of its '
        'branches fail: eating it gives no island, keeping it gives an island '
        'of size one. Keeping (2,0) starts an island whose neighbor (4,0) is '
        'decided by find_island: eating it leaves an island of size one, which '
        'fails; keeping it gives the island (2,0), (4,0) of size two, the only '
        'solution, with eaten = [(-4,0)].')
    f.text(40, 84, 'lonely = {honey = [-4,0; 2,0; 4,0]; islands = 1; size = 2}', 20, mono=True)
    def card(x, y, state, lines, kind='open', w=236):
        fill, stroke = {'open': ('white', LINE), 'fail': ('white', MUTED),
                        'ok': (WARM, AMBER)}[kind]
        h = 62 + 26 * len(lines)
        f.rect(x - w / 2, y, w, h, fill, stroke, 10, 3 if kind == 'ok' else 2)
        mini_board(f, x - 10, y + 30, state)
        for i, s in enumerate(lines):
            f.text(x, y + 76 + 26 * i, s, 19, AMBER if kind == 'ok' else (MUTED if kind == 'fail' else INK),
                   anchor='middle', bold=(kind != 'open'))
        return h
    def branch(a, b, label, side):
        f.line([a, b], TEAL, 2, True)
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        f.text(mx + (-12 if side < 0 else 12), my - 2, label, 19, TEAL,
               anchor='end' if side < 0 else 'start', bold=True)
    # level 0
    card(550, 106, '???', ['find_board decides (-4,0)'], w=280)
    # level 1
    branch((480, 194), (330, 252), 'eat', -1)
    branch((620, 194), (820, 252), 'keep', 1)
    card(330, 256, 'E??', ['find_board decides (2,0)'], w=280)
    card(820, 256, 'H??', ['island {(-4,0)}: size 1', 'fails'], 'fail', 260)
    # level 2
    branch((270, 344), (180, 412), 'eat', -1)
    branch((400, 344), (600, 412), 'keep', 1)
    card(180, 416, 'EE?', ['find_board decides (4,0)'], w=280)
    card(600, 416, 'EH?', ['find_island decides', 'the neighbor (4,0)'], w=280)
    # level 3
    branch((130, 504), (130, 598), 'eat', -1)
    branch((230, 504), (330, 598), 'keep', 1)
    card(130, 602, 'EEE', ['0 islands', 'fails'], 'fail', 176)
    card(330, 602, 'EEH', ['size 1', 'fails'], 'fail', 176)
    branch((560, 530), (540, 598), 'eat', -1)
    branch((660, 530), (820, 598), 'keep', 1)
    card(540, 602, 'EHE', ['size 1', 'fails'], 'fail', 176)
    card(820, 602, 'EHH', ['1 island of size 2', 'eaten = [(-4,0)]'], 'ok', 260)
    f.text(1064, 448, 'E eaten', 19, MUTED, anchor='end')
    f.text(1064, 474, 'H honey kept', 19, MUTED, anchor='end')
    f.text(1064, 500, '? undecided', 19, MUTED, anchor='end')
    return f


def propagation_domains():
    f = Figure(6, 'ch6-propagation-domains', 520, 'Propagation shrinks the domains',
        'A table with four rows and three columns x, y, z; each cell lists the '
        'values 1, 2, 3 with eliminated values crossed out. At the start every '
        'variable may be 1, 2 or 3. After using x < y, x has lost 3 and y has '
        'lost 1. After using y < z, y has also lost 3 and z has lost 1 and 2. '
        'After using x < y again, x has also lost 2. One value is left for '
        'each variable: x = 1, y = 2, z = 3.')
    f.text(40, 84, 'x, y, z range over {1, 2, 3}; constraints x < y and y < z.', 21)
    rows = [('start', {}, {}),
            ('use x < y', {'x': [3], 'y': [1]}, {'x': [3], 'y': [1]}),
            ('use y < z', {'x': [3], 'y': [1, 3], 'z': [1, 2]}, {'y': [3], 'z': [1, 2]}),
            ('use x < y again', {'x': [2, 3], 'y': [1, 3], 'z': [1, 2]}, {'x': [2]})]
    cols = {'x': 470, 'y': 690, 'z': 910}
    for name, cx in cols.items():
        f.text(cx, 128, name, 24, anchor='middle', bold=True, mono=True)
    for i, (label, gone, new) in enumerate(rows):
        y = 146 + i * 84
        f.rect(36, y, 1028, 72, 'white', LINE, 10, 1)
        f.text(58, y + 44, label, 21, bold=(i > 0), mono=(i > 0))
        for name, cx in cols.items():
            for k, v in enumerate([1, 2, 3]):
                vx = cx + (k - 1) * 56
                out = v in gone.get(name, [])
                fresh = v in new.get(name, [])
                if out:
                    f.text(vx, y + 45, str(v), 24, MUTED, anchor='middle', mono=True)
                    f.line([(vx - 16, y + 54), (vx + 16, y + 20)], AMBER if fresh else MUTED, 3 if fresh else 2)
                else:
                    f.circle(vx, y + 36, 21, None, PALE, TEAL)
                    f.text(vx, y + 45, str(v), 24, anchor='middle', mono=True, bold=True)
    f.text(40, 500, 'Every domain is now a single value: x = 1, y = 2, z = 3, found without a guess.', 21, bold=True)
    return f


def pair_edge(f, child, parent, pair, start=24, stop=27, shift=0):
    """An arrow from a child up to its parent, labelled with the dual number it carries."""
    edge(f, child, parent, TEAL, 2, start, stop, True)
    mx, my = (child[0] + parent[0]) / 2, (child[1] + parent[1]) / 2 + shift
    left = child[0] < parent[0]
    f.text(mx - 14 if left else mx + 14, my + 7, pair, 20, AMBER,
           anchor='end' if left else 'start', bold=True, mono=True)


def leaf_box(f, x, y, label, seeded=False):
    f.rect(x - 28, y - 22, 56, 44, WARM if seeded else 'white', AMBER if seeded else LINE, 8)
    f.text(x, y + 7, label, 22, anchor='middle', bold=True, mono=True)


def dual_number_fold():
    f = Figure(6, 'ch6-dual-number-fold', 690, 'A dual number travels up every edge',
        'The syntax tree of 3 * x + 2 * y + x * x * y, folded at x = 1, y = 2 '
        'for the derivative with respect to x. Every edge is labelled with '
        'the pair (value, tangent) of the subexpression below it. The leaves '
        'are seeded: the numbers 3 and 2 carry (3, 0) and (2, 0), each x '
        'carries (1, 1) and each y carries (2, 0). The product 3 * x carries '
        '(3, 3), the product 2 * y carries (4, 0) and their sum (7, 3). The '
        'product x * x carries (1, 2) and x * x * y carries (2, 4). The root '
        'is (9, 7): the value 9 and the derivative 7.')
    f.text(40, 84, 'example = 3 * x + 2 * y + x * x * y', 20, mono=True)
    f.text(40, 114, 'folded at x = 1, y = 2 for the derivative with respect to x; '
           'each edge carries (value, tangent)', 20)
    root, total, xxy = (568, 190), (300, 290), (835, 290)
    three_x, two_y, xx, y2 = (160, 390), (440, 390), (720, 390), (950, 390)
    leaves = [(90, '3', '(3, 0)', three_x), (230, 'x', '(1, 1)', three_x),
              (370, '2', '(2, 0)', two_y), (510, 'y', '(2, 0)', two_y),
              (650, 'x', '(1, 1)', xx), (790, 'x', '(1, 1)', xx)]
    for lx, label, pair, parent in leaves:
        pair_edge(f, (lx, 490), parent, pair, 24, 27)
        leaf_box(f, lx, 490, label, label == 'x')
    pair_edge(f, three_x, total, '(3, 3)', 27, 27, -8)
    pair_edge(f, two_y, total, '(4, 0)', 27, 27, -8)
    pair_edge(f, xx, xxy, '(1, 2)', 27, 27, -8)
    pair_edge(f, y2, xxy, '(2, 0)', 24, 27, -8)
    leaf_box(f, y2[0], y2[1], 'y')
    pair_edge(f, total, root, '(7, 3)', 27, 27, -18)
    pair_edge(f, xxy, root, '(2, 4)', 27, 27, -18)
    for pos, label in [(root, '+'), (total, '+'), (xxy, '*'), (three_x, '*'), (two_y, '*'), (xx, '*')]:
        node(f, pos[0], pos[1], label)
    f.line([(root[0], root[1] - 27), (root[0], root[1] - 52)], TEAL, 2, True)
    f.text(root[0] + 16, root[1] - 36, '(9, 7)', 22, AMBER, bold=True, mono=True)
    f.text(root[0] + 108, root[1] - 36, 'value 9, derivative 7', 20)
    f.text(40, 566, 'Leaves: a number n is (n, 0); x is seeded with (1, 1) and y with (2, 0).', 21)
    f.text(40, 606, 'Sum:', 21, bold=True)
    f.text(140, 606, "(a, a') + (b, b') = (a + b, a' + b')", 20, mono=True)
    f.text(40, 646, 'Product:', 21, bold=True)
    f.text(140, 646, "(a, a') * (b, b') = (a * b, a * b' + a' * b)", 20, mono=True)
    f.text(720, 646, 'for instance 1 * 0 + 2 * 2 = 4', 20, MUTED)
    return f


def let_dual_sharing():
    f = Figure(6, 'ch6-let-dual-sharing', 640, 'A binding is evaluated once, or copied',
        'Two panels for let s = x * x in s * s at x = 2. Left, the fold with '
        'dual numbers: the bound expression x * x, whose leaves carry (2, 1), '
        'is evaluated once to (4, 4). The binding handler puts s = (4, 4) '
        'into the environment, both uses of s in the body read (4, 4) from '
        'it, and the body s * s gives (16, 32): 2 products of dual numbers, 8 '
        'float operations. Right, expand: the tree x * x * (x * x) of 7 '
        'nodes, in which the bound expression appears twice. Its symbolic '
        'derivative x * x * (x * 1 + 1 * x) + (x * 1 + 1 * x) * (x * x) has '
        '23 nodes and takes 11 operations to evaluate.')
    f.text(40, 84, 'fourth = Let ("s", x *: x, s *: s)', 20, mono=True)
    f.text(500, 84, 'at x = 2, with respect to x', 20)
    # left panel: the fold
    f.rect(36, 104, 520, 420, 'white', LINE)
    f.text(56, 138, 'eval_dual: the environment carries s', 21, bold=True)
    let, value, body = (296, 214), (160, 316), (432, 316)
    f.line([(let[0], let[1] + 24), (let[0], 456)], AMBER, 2, True, True)
    for lx in (110, 210):
        pair_edge(f, (lx, 410), value, '(2, 1)', 24, 27)
        leaf_box(f, lx, 410, 'x', True)
    for lx in (382, 482):
        pair_edge(f, (lx, 410), body, '(4, 4)', 24, 27)
        leaf_box(f, lx, 410, 's')
        f.line([(lx, 460), (lx, 436)], AMBER, 2, True, True)
    pair_edge(f, value, (let[0] - 30, let[1]), '(4, 4)', 27, 26, -6)
    pair_edge(f, body, (let[0] + 30, let[1]), '(16, 32)', 27, 26, -6)
    node(f, value[0], value[1], '*')
    node(f, body[0], body[1], '*')
    f.rect(let[0] - 56, let[1] - 24, 112, 48, PALE, TEAL, 8)
    f.text(let[0], let[1] + 7, 'Let s', 21, anchor='middle', bold=True, mono=True)
    f.line([(let[0], let[1] - 24), (let[0], let[1] - 48)], TEAL, 2, True)
    f.text(let[0] + 16, let[1] - 30, '(16, 32)', 21, AMBER, bold=True, mono=True)
    f.text(56, 323, 'value', 19, MUTED)
    f.text(536, 323, 'body', 19, MUTED, anchor='end')
    f.rect(196, 460, 340, 46, WARM, AMBER, 8)
    f.text(366, 490, 'environment: s = (4, 4)', 20, anchor='middle', bold=True, mono=True)
    # right panel: expand
    f.rect(576, 104, 488, 420, 'white', LINE)
    f.text(596, 138, 'expand fourth: x * x is copied', 21, bold=True)
    top, left, right = (820, 196), (706, 300), (934, 300)
    for (cx, cy) in (left, right):
        f.rect(cx - 96, cy - 40, 192, 152, WARM, AMBER, 12, 2)
    for (cx, cy) in (left, right):
        for lx in (cx - 50, cx + 50):
            edge(f, (cx, cy), (lx, 384), TEAL, 2, 27, 20)
            f.text(lx, 391, 'x', 22, anchor='middle', bold=True, mono=True)
        edge(f, top, (cx, cy), TEAL, 2, 27, 27)
    for pos in (top, left, right):
        node(f, pos[0], pos[1], '*')
    f.text(820, 446, 'x * x * (x * x): 7 nodes', 20, anchor='middle', mono=True)
    f.text(820, 482, 'its derivative: 23 nodes, 11 operations', 20, anchor='middle')
    f.text(820, 510, 'the fold: 2 dual products, 8 operations', 20, anchor='middle')
    f.text(40, 566, 'deriv fourth "x" differentiates the expanded tree, and each copy again:', 21)
    f.text(40, 604, 'x * x * (x * 1 + 1 * x) + (x * 1 + 1 * x) * (x * x)', 20, mono=True, bold=True)
    return f


FIGURES = [map_fold_spine, expression_fold, dual_number_fold, let_dual_sharing,
           print2_circuit, exprs_tree,
           honeycomb_coordinates, concat_fold_tree, lonely_search_tree,
           propagation_domains]
