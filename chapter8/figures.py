# Diagrams for Chapter 8. Rendered by scripts/render_figures.py, which supplies
# Figure, the colors and math. Every value drawn here is asserted or printed by
# an executed block of chapter8/README.md.


def mono_w(s, size):
    return 0.6 * size * len(s)


def chip(f, cx, y, s, size=20, fill='white', stroke=LINE, h=42, pad=14,
         color=INK, bold=False, w=None):
    """A rounded box with centered monospace text; returns its left and right."""
    w = w if w is not None else mono_w(s, size) + 2 * pad
    f.rect(cx - w / 2, y, w, h, fill, stroke, 8)
    f.text(cx, y + h / 2 + size * 0.34, s, size, color, anchor='middle',
           mono=True, bold=bold)
    return cx - w / 2, cx + w / 2


def guard_filter():
    f = Figure(8, 'ch8-guard-filter', 500, 'A guard is a list with one element or none',
        'The computation let* i = from_to 2 22 in let* () = guard (i mod 3 = 0) '
        'in return (i * 2) is laid out with one column per value of i. For i = '
        '3, 6, 9 and 21 the guard is the one-element list [()], so the rest of '
        'the computation runs once and gives [6], [12], [18] and [42]. For the '
        'other values the guard is the empty list, so the rest does not run '
        'and that column contributes nothing. Concatenating the columns gives '
        '[6; 12; 18; 24; 30; 36; 42].')
    f.text(40, 84, 'let* i = from_to 2 22 in', 20, mono=True)
    f.text(40, 112, 'let* () = guard (i mod 3 = 0) in', 20, mono=True)
    f.text(40, 140, 'return (i * 2)', 20, mono=True)
    f.text(1060, 84, 'one column for each i', 20, MUTED, anchor='end')
    values = [2, 3, 4, 5, 6, 7, 8, 9, None, 21, 22]
    x0, cw = 232, 76
    rows = [(176, 'i'), (236, 'the guard is'), (296, 'the rest gives')]
    for y, label in rows:
        f.text(40, y + 28, label, 20, MUTED)
    for k, v in enumerate(values):
        cx = x0 + k * cw + cw / 2
        if v is None:
            for y, _ in rows:
                f.text(cx, y + 28, '...', 22, MUTED, anchor='middle', bold=True)
            continue
        keep = v % 3 == 0
        fill, stroke = (PALE, TEAL) if keep else ('white', LINE)
        chip(f, cx, 176, str(v), 20, fill, stroke, w=64, bold=keep)
        chip(f, cx, 236, '[()]' if keep else '[]', 19, fill, stroke, w=64)
        if keep:
            chip(f, cx, 296, f'[{v * 2}]', 19, fill, stroke, w=64, bold=True)
            f.line([(cx, 278), (cx, 294)], TEAL, 2, True)
        else:
            chip(f, cx, 296, '[]', 19, 'white', LINE, w=64, color=MUTED)
    f.text(40, 384, 'Empty columns vanish when the results are concatenated:', 21)
    f.rect(36, 404, 1028, 64, WARM, AMBER, 10)
    f.text(58, 444, 'multiples', 21, mono=True, bold=True)
    f.text(190, 444, '=', 21, mono=True)
    f.text(224, 444, '[6; 12; 18; 24; 30; 36; 42]', 22, mono=True, bold=True)
    return f


def bind_associativity():
    f = Figure(8, 'ch8-bind-associativity', 610, 'Two groupings of the same three steps',
        'With m = [1; 2; 3], f x = [x; x + 10] and g x = [] for even x and '
        '[x + 1] for odd x, the upper panel computes bind (bind m f) g: f is '
        'applied to all of m, giving [1; 11; 2; 12; 3; 13], and then g to all '
        'of that, giving [2; 12; 4; 14]. The lower panel computes bind m (fun '
        'x -> bind (f x) g): each element of m goes through f and then g by '
        'itself, giving [2; 12] for 1, the empty list for 2 and [4; 14] for 3, '
        'which concatenate to the same list [2; 12; 4; 14].')
    f.text(40, 84, 'm = [1; 2; 3]', 20, mono=True)
    f.text(250, 84, 'f x = [x; x + 10]', 20, mono=True)
    f.text(510, 84, 'g x = if x mod 2 = 0 then [] else [x + 1]', 20, mono=True)
    # Upper panel: everything through f, then everything through g.
    f.rect(36, 106, 1028, 150, 'white', LINE)
    f.text(58, 140, 'bind (bind m f) g', 21, mono=True, bold=True)
    f.text(300, 140, 'all of m through f, then the whole result through g', 20, MUTED)
    y = 176
    a = chip(f, 150, y, '[1; 2; 3]', 20, PALE, TEAL)
    b = chip(f, 530, y, '[1; 11; 2; 12; 3; 13]', 20, 'white', LINE)
    c = chip(f, 930, y, '[2; 12; 4; 14]', 20, WARM, AMBER, bold=True)
    f.line([(a[1] + 6, y + 21), (b[0] - 8, y + 21)], TEAL, 2, True)
    f.text((a[1] + b[0]) / 2, y + 12, 'f', 21, TEAL, anchor='middle', mono=True, bold=True)
    f.line([(b[1] + 6, y + 21), (c[0] - 8, y + 21)], TEAL, 2, True)
    f.text((b[1] + c[0]) / 2, y + 12, 'g', 21, TEAL, anchor='middle', mono=True, bold=True)
    # Lower panel: each element through f and g on its own.
    f.rect(36, 274, 1028, 258, 'white', LINE)
    f.text(58, 308, 'bind m (fun x -> bind (f x) g)', 21, mono=True, bold=True)
    f.text(458, 308, 'each x through f and then g, by itself', 20, MUTED)
    rows = [(1, '[1; 11]', '[2; 12]'), (2, '[2; 12]', '[]'), (3, '[3; 13]', '[4; 14]')]
    for k, (x, fx, gx) in enumerate(rows):
        y = 336 + k * 64
        a = chip(f, 150, y, f'x = {x}', 20, PALE, TEAL, w=110)
        b = chip(f, 420, y, fx, 20, 'white', LINE, w=150)
        c = chip(f, 690, y, gx, 20, 'white', LINE if gx == '[]' else AMBER, w=150,
                 color=MUTED if gx == '[]' else INK)
        f.line([(a[1] + 6, y + 21), (b[0] - 8, y + 21)], TEAL, 2, True)
        f.text((a[1] + b[0]) / 2, y + 12, 'f', 21, TEAL, anchor='middle', mono=True, bold=True)
        f.line([(b[1] + 6, y + 21), (c[0] - 8, y + 21)], TEAL, 2, True)
        f.text((b[1] + c[0]) / 2, y + 12, 'g', 21, TEAL, anchor='middle', mono=True, bold=True)
        f.line([(c[1] + 6, y + 21), (838, y + 21), (838, 421)], AMBER, 2)
    f.line([(838, 421), (852, 421)], AMBER, 2, True)
    chip(f, 950, 400, '[2; 12; 4; 14]', 20, WARM, AMBER, bold=True)
    f.text(950, 468, 'concatenated', 19, MUTED, anchor='middle')
    f.text(40, 574, 'Both groupings end in the same list: that is the associativity law.', 22, bold=True)
    return f


def nested_list(f, x, y, groups, fill=PALE, stroke=TEAL):
    """A list of lists drawn as an outer box holding inner boxes; returns its right edge."""
    inner = [mono_w(g, 20) + 24 for g in groups]
    w = sum(inner) + 14 * (len(groups) + 1)
    f.rect(x, y, w, 78, 'white', stroke, 10)
    cx = x + 14
    for g, iw in zip(groups, inner):
        f.rect(cx, y + 17, iw, 44, fill, stroke, 8)
        f.text(cx + iw / 2, y + 46, g, 20, anchor='middle', mono=True)
        cx += iw + 14
    return x + w


def lift_join():
    f = Figure(8, 'ch8-lift-join', 430, 'Boxes inside boxes: lift, then join',
        'Three stages for the list monad with f x = [x; 10 * x]. The list '
        '[1; 2] is a box holding 1 and 2. lift f replaces each element by the '
        'box f returns for it, giving a box of boxes [[1; 10]; [2; 20]]. join '
        'removes one layer of boxes and gives [1; 10; 2; 20]. The result is '
        'still a box: no step takes a value out of the monad.')
    f.text(40, 84, 'f x = [x; 10 * x]', 20, mono=True)
    f.text(300, 84, 'f takes a plain value and returns a box, here a list', 20, MUTED)
    y = 150
    labels = [(140, 'a box of values'), (505, 'a box of boxes'), (905, 'one box again')]
    for cx, s in labels:
        f.text(cx, 132, s, 20, MUTED, anchor='middle')
    # Stage 1: [1; 2]
    f.rect(60, y, 160, 78, 'white', TEAL, 10)
    for k, v in enumerate(['1', '2']):
        f.rect(74 + k * 70, y + 17, 62, 44, PALE, TEAL, 8)
        f.text(105 + k * 70, y + 46, v, 20, anchor='middle', mono=True)
    # Stage 2: [[1; 10]; [2; 20]]
    right2 = nested_list(f, 360, y, ['[1; 10]', '[2; 20]'])
    # Stage 3: [1; 10; 2; 20]
    f.rect(770, y, 282, 78, 'white', AMBER, 10)
    for k, v in enumerate(['1', '10', '2', '20']):
        f.rect(784 + k * 66, y + 17, 56, 44, WARM, AMBER, 8)
        f.text(812 + k * 66, y + 46, v, 20, anchor='middle', mono=True)
    f.line([(228, y + 39), (350, y + 39)], TEAL, 2, True)
    f.text(289, y + 26, 'lift f', 21, TEAL, anchor='middle', mono=True, bold=True)
    f.line([(right2 + 8, y + 39), (760, y + 39)], TEAL, 2, True)
    f.text((right2 + 768) / 2, y + 26, 'join', 21, TEAL, anchor='middle', mono=True, bold=True)
    f.text(140, y + 112, '[1; 2]', 20, anchor='middle', mono=True)
    f.text((360 + right2) / 2, y + 112, '[[1; 10]; [2; 20]]', 20, anchor='middle', mono=True)
    f.text(911, y + 112, '[1; 10; 2; 20]', 20, anchor='middle', mono=True)
    f.rect(36, 310, 1028, 88, WARM, AMBER, 10)
    f.text(58, 345, 'lift f changes what is inside the box; join flattens two layers into one.', 21)
    f.text(58, 378, 'Neither step takes a value out of the box.', 21, bold=True)
    return f


def lazy_box(f, x, y, w, h, label='lazy'):
    """A suspension: a dashed outline with a small label on its upper edge."""
    f.line([(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)], AMBER, 2, dashed=True)
    f.rect(x + 12, y - 13, 0.6 * 18 * len(label) + 14, 26, PAPER, PAPER, 4, 1)
    f.text(x + 19, y + 6, label, 18, AMBER, mono=True, bold=True)


def lazy_lists():
    f = Figure(8, 'ch8-odd-even-lazy-lists', 690, 'How much of a lazy list exists before we ask',
        'An odd lazy list of type llist is a cell LCons holding the first '
        'element and a suspended tail, so its first element is computed as '
        'soon as the list exists. An even lazy list of type lazy_list is a '
        'suspension around the whole list, so nothing is computed until it is '
        'forced. A table gives the counted bind steps for the Countdown puzzle '
        '[1; 3; 7; 10; 25] with target 100. The plain list and the odd lazy '
        'list both spend all 74208 steps while the list of solutions is built, '
        'and taking solutions afterwards costs 0 steps. The even lazy list '
        'spends 0 steps to build, 616 to produce the first solution and '
        '73592 more for the other eight, 74208 in total.')
    # Left: odd lazy list.
    f.rect(36, 72, 506, 250, 'white', LINE)
    f.text(58, 106, 'Odd lazy list', 23, bold=True)
    f.text(240, 106, "'a llist", 20, MUTED, mono=True)
    f.rect(80, 160, 110, 54, PALE, TEAL, 8)
    f.text(135, 194, 'LCons', 20, anchor='middle', mono=True, bold=True)
    f.rect(190, 160, 76, 54, PALE, TEAL, 8)
    f.text(228, 194, 'a', 20, anchor='middle', mono=True)
    f.rect(266, 160, 76, 54, 'white', TEAL, 8)
    f.line([(304, 187), (372, 187)], TEAL, 2, True)
    lazy_box(f, 380, 152, 138, 70)
    f.text(449, 194, 'the tail', 19, MUTED, anchor='middle')
    f.text(58, 262, 'The first cell is a value: the first element', 20)
    f.text(58, 290, 'is computed as soon as the list exists.', 20)
    # Right: even lazy list.
    f.rect(558, 72, 506, 250, 'white', LINE)
    f.text(580, 106, 'Even lazy list', 23, bold=True)
    f.text(772, 106, "'a lazy_list", 20, MUTED, mono=True)
    lazy_box(f, 596, 146, 444, 84)
    f.rect(618, 162, 130, 54, 'white', LINE, 8)
    f.text(683, 196, 'LazCons', 20, MUTED, anchor='middle', mono=True)
    f.rect(748, 162, 66, 54, 'white', LINE, 8)
    f.text(781, 196, 'a', 20, MUTED, anchor='middle', mono=True)
    f.rect(814, 162, 66, 54, 'white', LINE, 8)
    f.text(960, 196, 'or LazNil', 20, MUTED, anchor='middle', mono=True)
    f.text(580, 262, 'The whole list is a suspension: nothing is', 20)
    f.text(580, 290, 'computed, not even whether it is empty.', 20)
    # Table of counted steps.
    f.text(40, 366, 'Countdown from [1; 3; 7; 10; 25] to 100, nine solutions: bind steps spent', 21)
    cols = [(470, 'building the list'), (700, 'then the first solution'), (940, 'then all nine')]
    for cx, s in cols:
        f.text(cx, 408, s, 20, MUTED, anchor='middle')
    rows = [('plain list', 'ListM', ['74,208', '0', '0'], False),
            ('odd lazy list', 'llist', ['74,208', '0', '0'], False),
            ('even lazy list', 'lazy_list', ['0', '616', '73,592'], True)]
    for k, (name, ty, cells, good) in enumerate(rows):
        y = 424 + k * 62
        f.rect(36, y, 1028, 52, PALE if good else 'white', TEAL if good else LINE, 8, 2 if good else 1)
        f.text(58, y + 33, name, 21, bold=True)
        f.text(220, y + 33, ty, 19, MUTED, mono=True)
        for (cx, _), v in zip(cols, cells):
            f.text(cx, y + 34, v, 22, anchor='middle', mono=True, bold=(v not in ('0',)))
    f.text(40, 646, 'The total is 74,208 steps in every row. Only the even lazy list lets us stop', 21)
    f.text(40, 674, 'after 616 of them.', 21)
    return f


def state_and_choice():
    f = Figure(8, 'ch8-state-and-choice', 600, 'Does the second branch see the first branch\'s update?',
        'One choice point with two branches is run from state 0 under two '
        'meanings of state. With branch-local state each branch receives its '
        'own copy of the state 0: the first branch puts 1 and fails, and its '
        'state is dropped with it; the second branch gets 0, so the result is '
        'the single answer 0 with state 0. With one shared reference the first '
        'branch sets the counter to 1 and fails, and the second branch then '
        'reads 1, so the result is the list [1].')
    for left, shared in [(36, False), (558, True)]:
        f.rect(left, 72, 506, 448, 'white', LINE)
        f.text(left + 22, 106, 'Shared state' if shared else 'Branch-local state', 23, bold=True)
        f.text(left + 22, 136, 'one reference for all branches' if shared
               else 'int -> (\'a * int) list', 19, MUTED, mono=not shared)
        cx = left + 253
        chip(f, cx, 160, 'counter = 0' if shared else 'state 0', 20, PALE, TEAL, w=170)
        lx, rx = left + 135, left + 371
        f.line([(cx - 50, 204), (lx, 246)], TEAL, 2, True)
        f.line([(cx + 50, 204), (rx, 246)], TEAL, 2, True)
        f.text(left + 150, 226, 'runs first' if shared else 'first: gets 0', 19,
               MUTED, anchor='end')
        f.text(left + 356, 226, 'runs second' if shared else 'second: gets 0', 19,
               MUTED, anchor='start')
        # First branch: update, then fail.
        chip(f, lx, 252, 'counter := 1' if shared else 'put 1', 20, 'white', LINE, w=190)
        f.line([(lx, 296), (lx, 320)], LINE, 2, True)
        chip(f, lx, 326, 'counter = 1' if shared else 'state 1', 20, WARM, AMBER, w=190)
        f.line([(lx, 370), (lx, 394)], LINE, 2, True)
        chip(f, lx, 400, '[]' if shared else 'fail', 20, 'white', LINE, w=190, color=MUTED)
        # Second branch: read.
        chip(f, rx, 252, '!counter' if shared else 'get', 20, 'white', LINE, w=190)
        f.line([(rx, 296), (rx, 320)], LINE, 2, True)
        if shared:
            chip(f, rx, 326, 'reads 1', 20, WARM, AMBER, w=190, bold=True)
            f.line([(lx + 99, 348), (rx - 99, 348)], AMBER, 2, True, dashed=True)
        else:
            chip(f, rx, 326, 'reads 0', 20, PALE, TEAL, w=190, bold=True)
        f.line([(rx, 370), (rx, 394)], LINE, 2, True)
        chip(f, rx, 400, '[1]' if shared else '[(0, 0)]', 20, 'white', LINE, w=190)
        f.text(left + 22, 478, 'The update outlives the failed branch.' if shared
               else 'The update is dropped with its branch.', 20)
        f.text(left + 22, 504, 'Result:', 20, MUTED)
        f.text(left + 100, 504, '[1]' if shared else '[(0, 0)]', 21, mono=True, bold=True)
    f.text(40, 560, 'A backtracking solver whose state is a partial solution needs the left meaning:', 21)
    f.text(40, 588, 'store -> (\'a * store) list, which is StateT over lists.', 21, bold=True)
    return f


def door(f, x, y, name, kind):
    """kind: 'car-pick', 'car', 'goat-pick', 'goat-open', 'goat-either'."""
    opened = kind in ('goat-open', 'goat-either')
    car = kind.startswith('car')
    fill = WARM if car else ('white' if opened else PALE)
    stroke = AMBER if car else (LINE if opened else TEAL)
    f.rect(x, y, 104, 96, fill, stroke, 8, 3 if car else 2)
    f.text(x + 52, y + 28, name, 21, anchor='middle', bold=True, mono=True)
    f.text(x + 52, y + 58, 'car' if car else 'goat', 21, AMBER if car else MUTED,
           anchor='middle', bold=car)
    note = {'car-pick': 'picked', 'goat-pick': 'picked', 'car': 'closed',
            'goat-open': 'opened', 'goat-either': 'opened?'}[kind]
    f.text(x + 52, y + 84, note, 18, INK if 'pick' in kind else MUTED, anchor='middle',
           bold='pick' in kind)


def monty_hall():
    f = Figure(8, 'ch8-monty-hall', 650, 'Monty Hall: where the car can be',
        'The player has picked door A. Three equally likely rows show the car '
        'behind A, behind B or behind C. If the car is behind A, the host opens '
        'B or C, and switching loses. If the car is behind B, the host must '
        'open C, and switching to B wins. If the car is behind C, the host '
        'must open B, and switching to C wins. Staying wins in one row out of '
        'three, switching in two rows out of three.')
    f.text(40, 84, 'The player picked door A. The host then opens a goat door that is not A.', 21)
    f.text(190, 124, 'the three doors', 20, MUTED)
    f.text(690, 124, 'stay with A', 20, MUTED, anchor='middle')
    f.text(900, 124, 'switch', 20, MUTED, anchor='middle')
    rows = [('car behind A', ['car-pick', 'goat-either', 'goat-either'],
             'host opens B or C', True),
            ('car behind B', ['goat-pick', 'car', 'goat-open'],
             'host must open C', False),
            ('car behind C', ['goat-pick', 'goat-open', 'car'],
             'host must open B', False)]
    for k, (title, kinds, host, stay) in enumerate(rows):
        y = 140 + k * 136
        f.rect(36, y, 1028, 124, 'white', LINE, 10, 1)
        f.text(58, y + 44, title, 21, bold=True)
        f.text(58, y + 74, 'probability 1/3', 19, MUTED)
        f.text(58, y + 102, host, 19, MUTED)
        for j, (name, kind) in enumerate(zip('ABC', kinds)):
            door(f, 250 + j * 118, y + 14, name, kind)
        for cx, win in [(690, stay), (900, not stay)]:
            chip(f, cx, y + 40, 'wins' if win else 'loses', 21,
                 PALE if win else 'white', TEAL if win else LINE, w=130,
                 color=INK if win else MUTED, bold=win)
    f.rect(36, 556, 1028, 66, WARM, AMBER, 10)
    f.text(58, 597, 'Staying wins in 1 row of 3, switching in 2 rows of 3:', 21)
    f.text(600, 597, 'P(win) = 1/3 against 2/3', 22, mono=True, bold=True)
    return f


def node(f, x, y, w, h, title, lines, fill=PALE, stroke=TEAL):
    """A variable of the network; lines are rows of its table, left-aligned as a block."""
    f.rect(x, y, w, h, fill, stroke, 12)
    f.text(x + w / 2, y + 31, title, 22, anchor='middle', bold=True)
    left = x + (w - max([mono_w(s, 19) for s in lines] + [0])) / 2
    for i, s in enumerate(lines):
        f.text(left, y + 60 + 26 * i, s, 19, mono=True)


def burglary_net():
    f = Figure(8, 'ch8-burglary-net', 680, 'The burglary network: who depends on whom',
        'A dependency graph of the burglary model. Burglary, with probability '
        '0.001, and Earthquake, with probability 0.002, have no parents. Alarm '
        'depends on both: its probability is 0.001 with neither, 0.29 with an '
        'earthquake only, 0.94 with a burglary only and 0.95 with both. John '
        'calls depends on Alarm: 0.9 if the alarm rang, 0.05 otherwise. Mary '
        'calls depends on Alarm: 0.7 if it rang, 0.01 otherwise. Radio depends '
        'on Earthquake: when we heard the news it tells us whether there was '
        'one. The program draws the variables from top to bottom and guards '
        'the observed ones: the two calls and the radio.')
    f.text(40, 84, 'An arrow means: the probability of the lower variable depends on the upper one.', 21)
    node(f, 80, 112, 270, 82, 'Burglary', ['P = 0.001'])
    node(f, 470, 112, 270, 82, 'Earthquake', ['P = 0.002'])
    node(f, 150, 256, 520, 172, 'Alarm', [
        'no burglary, no earthquake  0.001',
        'earthquake only             0.29',
        'burglary only               0.94',
        'both                        0.95'])
    node(f, 60, 498, 330, 112, 'John calls', ['alarm      0.9', 'no alarm   0.05'], WARM, AMBER)
    node(f, 430, 498, 330, 112, 'Mary calls', ['alarm      0.7', 'no alarm   0.01'], WARM, AMBER)
    node(f, 800, 256, 264, 172, 'Radio', [], WARM, AMBER)
    for i, s in enumerate(['None: no news heard', 'Some b: we know', 'whether there was', 'an earthquake']):
        f.text(932, 316 + 26 * i, s, 19, anchor='middle')
    f.line([(215, 194), (300, 250)], TEAL, 3, True)
    f.line([(605, 194), (520, 250)], TEAL, 3, True)
    f.line([(690, 194), (860, 250)], TEAL, 3, True)
    f.line([(300, 428), (240, 492)], TEAL, 3, True)
    f.line([(520, 428), (580, 492)], TEAL, 3, True)
    f.text(800, 524, 'Shaded warm: observed,', 20, MUTED)
    f.text(800, 552, 'so the program guards', 20, MUTED)
    f.text(800, 580, 'these three variables.', 20, MUTED)
    f.text(40, 652, 'The program draws causes before effects: earthquake, burglary, alarm, then the calls.', 21)
    return f


def thread_timeline():
    f = Figure(8, 'ch8-thread-timeline', 520, 'Two cooperative threads take turns',
        'A timeline of the eleven lines printed by the two countdown threads, '
        'in order: A(5), B(4), A(4), B(3), A(3), B(2), A(2), B(1), A(1), B(0), '
        'A(0). Thread A is drawn in the upper lane and thread B in the lower '
        'lane. The first line is printed while thread A is created and the '
        'second while thread B is created; each creation stops at the first '
        'bind, which puts the rest of the thread into the job queue. The '
        'other nine lines are printed while access thread1 runs jobs from the '
        'queue, and because each bind queues the rest of its thread behind '
        'the other thread\'s job, the two threads alternate.')
    f.text(40, 84, 'Every let* queues the rest of its thread behind the other thread\'s job.', 21)
    prints = ['A(5)', 'B(4)', 'A(4)', 'B(3)', 'A(3)', 'B(2)', 'A(2)', 'B(1)', 'A(1)', 'B(0)', 'A(0)']
    x0, cw = 150, 82
    ya, yb = 190, 290
    for y, name in [(ya, 'thread A'), (yb, 'thread B')]:
        f.rect(36, y - 12, 1028, 68, 'white', LINE, 10, 1)
        f.text(52, y + 30, name, 20, MUTED)
    pts = []
    for k, s in enumerate(prints):
        cx = x0 + k * cw + cw / 2
        is_a = s[0] == 'A'
        y = ya if is_a else yb
        pts.append((cx, y, is_a))
    for (x1, y1, a1), (x2, y2, a2) in zip(pts, pts[1:]):
        if a1:
            f.line([(x1 + 10, y1 + 46), (x2 - 10, y2 - 4)], LINE, 2, True)
        else:
            f.line([(x1 + 10, y1 - 2), (x2 - 10, y2 + 48)], LINE, 2, True)
    for (cx, y, is_a), s in zip(pts, prints):
        chip(f, cx, y, s, 19, PALE if is_a else WARM, TEAL if is_a else AMBER, w=70, pad=4)
    # Phases above the lanes.
    def brace(xa, xb, label, lines):
        f.line([(xa, 160), (xa, 150), (xb, 150), (xb, 160)], MUTED, 2)
        f.text((xa + xb) / 2, 138, label, 19, anchor='middle', bold=True)
    brace(x0 + 4, x0 + 2 * cw - 4, 'threads created', [])
    brace(x0 + 2 * cw + 4, x0 + 11 * cw - 4, 'Cooperative.access thread1', [])
    f.rect(36, 388, 1028, 104, WARM, AMBER, 10)
    f.text(58, 423, 'Creating a thread runs it up to its first let*: A(5), then B(4), are printed at once.', 20)
    f.text(58, 451, 'access thread1 then runs the queued jobs in order. Each job prints one line and', 20)
    f.text(58, 479, 'queues the next job of the same thread, so the output alternates.', 20)
    return f


FIGURES = [guard_filter, bind_associativity, lift_join, lazy_lists,
           state_and_choice, monty_hall, burglary_net, thread_timeline]
