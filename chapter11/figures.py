# Diagrams for Chapter 11. Rendered by scripts/render_figures.py, which supplies
# Figure, the colors and math. Every value drawn here is established by an
# executed block of chapter11/README.md; keep the two in step.


def mono_w(s, size):
    """Estimated width of monospace text."""
    return 0.6 * size * len(s)


def label_box(f, cx, cy, w, h, label, fill='white', stroke=LINE, size=20,
              width=2, bold=False, color=INK):
    """A box centered at (cx, cy) with one centered monospace label."""
    f.rect(cx - w / 2, cy - h / 2, w, h, fill, stroke, 8, width)
    f.text(cx, cy + size * 0.34, label, size, color, anchor='middle', mono=True,
           bold=bold)


def edge(f, a, b, color=LINE, width=2, gap_a=0, gap_b=0, arrow=False):
    """A straight edge from a to b, shortened by the gaps at either end."""
    d = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
    f.line([(a[0] + ux * gap_a, a[1] + uy * gap_a),
            (b[0] - ux * gap_b, b[1] - uy * gap_b)], color, width, arrow)


# ---------------------------------------------------------------- 11.1 zipper

def zipper_location():
    f = Figure(11, 'ch11-zipper-location', 640,
        'A location: the focused subtree and the way back',
        'Left: the tree with root 4, whose left child 2 has children 1 and 3 and '
        'whose right child is 5. Going left and then right focuses the subtree 3. '
        'Right: the same tree pinned at 3. Below the pin hangs the parent 2 with '
        'its other child 1, and below that the old root 4 with its other child 5. '
        'This hanging chain is the context list [(Left_br, 2, leaf 1); '
        '(Right_br, 4, leaf 5)], nearest step first.')
    f.text(40, 84, 'desc_right (desc_left {sub = t; ctx = []})', 22, mono=True)

    # Left panel: the tree as usually drawn.
    f.rect(36, 106, 480, 400)
    f.text(58, 140, 'The tree t, rooted at 4', 23, bold=True)
    n4, n2, n5, n1, n3 = (276, 205), (186, 305), (366, 305), (116, 405), (256, 405)
    edge(f, n4, n2, TEAL, 4, 27, 27)
    edge(f, n2, n3, TEAL, 4, 27, 34)
    edge(f, n4, n5, LINE, 2, 27, 27)
    edge(f, n2, n1, LINE, 2, 27, 27)
    f.rect(n3[0] - 36, n3[1] - 36, 72, 72, WARM, AMBER, 12, 3)
    for (x, y), s in [(n4, '4'), (n2, '2'), (n5, '5'), (n1, '1'), (n3, '3')]:
        f.circle(x, y, 25, s)
    f.text(n3[0] + 46, n3[1] + 7, 'focus', 21, AMBER, bold=True)
    f.text(58, 482, 'Thick edges: the path from the focus to the root.', 19, MUTED)

    # Right panel: pinned at the focus.
    f.rect(546, 106, 518, 400)
    f.text(568, 140, 'The same tree, pinned at the focus', 23, bold=True)
    p3, p2, p1, p4, p5 = (700, 200), (700, 295), (620, 380), (790, 380), (870, 460)
    edge(f, p3, p2, TEAL, 4, 34, 27)
    edge(f, p2, p4, TEAL, 4, 27, 27)
    edge(f, p2, p1, LINE, 2, 27, 27)
    edge(f, p4, p5, LINE, 2, 27, 27)
    f.rect(p3[0] - 36, p3[1] - 36, 72, 72, WARM, AMBER, 12, 3)
    for (x, y), s in [(p3, '3'), (p2, '2'), (p1, '1'), (p4, '4'), (p5, '5')]:
        f.circle(x, y, 25, s)
    f.text(p3[0] + 50, p3[1] + 7, 'sub', 21, AMBER, bold=True, mono=True)
    f.text(p2[0] + 40, p2[1] - 2, 'step 1: parent 2,', 20)
    f.text(p2[0] + 40, p2[1] + 24, 'left sibling 1', 20)
    f.text(p4[0] + 40, p4[1] - 2, 'step 2: parent 4,', 20)
    f.text(p4[0] + 40, p4[1] + 24, 'right sibling 5', 20)

    f.rect(36, 528, 1028, 88, WARM, AMBER)
    f.text(58, 564, '{sub = leaf 3;', 22, mono=True, bold=True)
    f.text(58, 596, ' ctx = [(Left_br, 2, leaf 1); (Right_br, 4, leaf 5)]}', 22,
           mono=True, bold=True)
    f.text(1042, 564, 'nearest step first', 20, MUTED, anchor='end')
    return f


# ------------------------------------------------------------- 11.2 pull_out

def pull_out_step():
    f = Figure(11, 'ch11-pull-out-step', 600,
        'Associativity rewrites the context, not the focus',
        'Before: the expression 5 + (focus + e1), where focus is (x*y)*(3+y) and '
        'e1 is (7*y)*(3+y). The context of the focus has two steps: the inner '
        'addition with sibling e1 and the outer addition with sibling 5. After '
        'the associativity rule the expression is focus + (e1 + 5) and the '
        'context has one step whose sibling is e1 + 5. The focused subtree is '
        'the same in both pictures; only the two context steps were combined.')
    f.text(40, 84, 'focus = (x*y)*(3+y)      e1 = (7*y)*(3+y)', 22, mono=True)

    def op(x, y):
        f.circle(x, y, 24, '+')

    def sub(cx, cy, s, focus=False):
        label_box(f, cx, cy, 130, 50, s, WARM if focus else 'white',
                  AMBER if focus else LINE, 20, 3 if focus else 2, focus)

    # Before.
    f.rect(36, 106, 470, 400)
    f.text(58, 140, 'Before: 5 + (focus + e1)', 23, bold=True)
    r, i = (236, 195), (336, 285)
    five, fo, e1 = (136, 285), (236, 380), (416, 380)
    edge(f, r, five, LINE, 2, 24, 26)
    edge(f, r, i, TEAL, 4, 24, 24)
    edge(f, i, fo, TEAL, 4, 24, 30)
    edge(f, i, e1, LINE, 2, 24, 30)
    op(*r); op(*i)
    label_box(f, five[0], five[1], 50, 50, '5')
    sub(fo[0], fo[1], 'focus', True)
    sub(e1[0], e1[1], 'e1')
    f.text(r[0] + 36, r[1] - 12, 'step 2', 20, MUTED)
    f.text(i[0] + 36, i[1] - 12, 'step 1', 20, MUTED)
    f.text(58, 450, 'ctx = [(Right_arg, Add, e1);', 19, mono=True)
    f.text(58, 478, '       (Left_arg, Add, Val 5)]', 19, mono=True)

    # Arrow between the panels.
    f.line([(516, 300), (584, 300)], AMBER, 4, True)

    # After.
    f.rect(594, 106, 470, 400)
    f.text(616, 140, 'After: focus + (e1 + 5)', 23, bold=True)
    r2, i2 = (800, 195), (910, 285)
    fo2, e12, five2 = (690, 285), (840, 380), (990, 380)
    f.rect(765, 250, 275, 168, PALE, TEAL, 12, 1)
    edge(f, r2, fo2, TEAL, 4, 24, 30)
    edge(f, r2, i2, LINE, 2, 24, 24)
    edge(f, i2, e12, LINE, 2, 24, 30)
    edge(f, i2, five2, LINE, 2, 24, 26)
    op(*r2); op(*i2)
    sub(fo2[0], fo2[1], 'focus', True)
    sub(e12[0], e12[1], 'e1')
    label_box(f, five2[0], five2[1], 50, 50, '5')
    f.text(r2[0] + 36, r2[1] - 12, 'the only step', 20, MUTED)
    f.text(1030, 278, 'sibling', 20, TEAL, anchor='end', bold=True)
    f.text(616, 450, 'ctx = [(Right_arg, Add,', 19, mono=True)
    f.text(616, 478, '        App (e1, Add, Val 5))]', 19, mono=True)

    f.text(40, 545, 'The focus is not touched. Two context steps become one, '
           'whose sibling is e1 + 5.', 21)
    f.text(40, 577, 'pull_out then moves up once and returns the whole '
           'expression, with x leftmost.', 21)
    return f


# ---------------------------------------------------------------- 11.3 cutoff

def signal_cutoff():
    f = Figure(11, 'ch11-signal-cutoff', 706,
        'A cutoff stops a change that changes nothing',
        'Two copies of the dependency graph of u = v / w + x * y + z, with w = 2, '
        'x = 2, y = 3, z = 2. Left, without a cutoff: v changes from 6 to 7, n0 '
        'is recomputed and is still 3, and yet n2 and u are recomputed too, '
        'giving 9 and 11 again. Right, with a cutoff node above n0: v changes '
        'from 7 to 6, n0 is recomputed and is still 3, the cutoff compares 3 '
        'with 3 and keeps its revision, and the nodes above it are not '
        'recomputed.')
    f.text(40, 84, 'v changes, but n0 = v / w is 3 before and after.', 21)
    f.text(1060, 84, 'Thick boxes and arrows: the function ran again.', 19,
           MUTED, anchor='end')

    def panel(x0, title, names, v_now, v_was, ran, cut):
        f.rect(x0, 106, 505, 470)
        f.text(x0 + 22, 140, title, 22, bold=True, mono=True)
        pos = {'u': (330, 190), 'n2': (250, 270), 'z': (420, 270),
               'n0': (130, 430), 'n1': (350, 430),
               'v': (75, 515), 'w': (185, 515), 'x': (295, 515), 'y': (405, 515)}
        pos = {k: (x0 + x, y) for k, (x, y) in pos.items()}
        cpos = (x0 + 190, 350)
        deps = [('u', 'n2'), ('u', 'z'), ('n2', 'n1'), ('n0', 'v'), ('n0', 'w'),
                ('n1', 'x'), ('n1', 'y')]
        for a, b in deps:
            hot = a in ran and (b in ran or b == 'v')
            edge(f, pos[b], pos[a], AMBER if hot else LINE, 4 if hot else 2,
                 24, 24, hot)
        if cut:
            edge(f, pos['n0'], cpos, AMBER, 4, 24, 24, True)
            edge(f, cpos, pos['n2'], LINE, 2, 24, 24)
        else:
            edge(f, pos['n0'], pos['n2'], AMBER, 4, 24, 24, True)
        values = {'u': 11, 'n2': 9, 'z': 2, 'n0': 3, 'n1': 6, 'v': v_now,
                  'w': 2, 'x': 2, 'y': 3}
        for k, (x, y) in pos.items():
            hot = k in ran
            name = names.get(k, k)
            label_box(f, x, y, 102 if len(name) > 2 else 92, 44,
                      f'{name} = {values[k]}', WARM if hot else 'white',
                      AMBER if hot else LINE, 20, 4 if hot else 2, hot)
        f.text(pos['v'][0], pos['v'][1] + 46, f'was {v_was}', 19, AMBER,
               anchor='middle', bold=True)
        if cut:
            label_box(f, cpos[0], cpos[1], 120, 44, 'cutoff', PALE, TEAL, 20, 3,
                      True)

    panel(36, 'set_v 7; Signal.sample u', {}, 7, 6, {'n0', 'n2', 'u'}, False)
    panel(559, "set_v 6; Signal.sample u'", {'u': "u'", 'n2': "n2'"}, 6, 7,
          {'n0'}, True)

    f.text(58, 612, 'recomputed () =', 20)
    f.text(58, 642, '["n0"; "n2"; "u"]', 22, mono=True, bold=True)
    f.text(581, 612, 'recomputed () =', 20)
    f.text(581, 642, '["n0"]', 22, mono=True, bold=True)
    f.text(58, 682, 'Right: the cutoff compares 3 with 3, keeps its revision, '
           'and the wave stops there.', 20, TEAL, bold=True)
    return f


# ------------------------------------------------- 11.4 semi-naive evaluation

def datalog_rounds():
    f = Figure(11, 'ch11-datalog-rounds', 716,
        'What each round fires: naive against semi-naive',
        'The ten paths of the chain of four edges n0 to n4, in columns grouped '
        'by the number of edges they span: four paths span one edge, three '
        'span two, two span three and one spans four. Each path is the '
        'conclusion of exactly one rule instance of reach_linear. Top: the '
        'five rounds of naive evaluation. Round k fires the instances of all '
        'paths that span at most k edges; those that span exactly k are new '
        'and the others are derived again. The rounds fire 4, 7, 9, 10 and 10 '
        'instances, 40 in all. Bottom: the five rounds of semi-naive '
        'evaluation. Round k fires only the instances of the paths that span '
        'exactly k edges, all of them new: 4, 3, 2, 1 and 0 instances, 10 in '
        'all. Both evaluations find 4, 3, 2, 1 and 0 new facts.')
    f.text(40, 84, 'reach_linear on chain 4: ten paths, one rule instance each',
           21)
    f.text(1064, 84, '0→2 stands for path(n0, n2)', 19, MUTED, anchor='end')

    cw, ch, pitch = 66, 30, 70
    groups = [(1, 160), (2, 450), (3, 670), (4, 820)]
    cols = []                       # (x, span, label)
    for span, gx in groups:
        for i in range(5 - span):
            cols.append((gx + i * pitch, span, f'{i}→{i + span}'))
    captions = {1: 'span one edge', 2: 'span two', 3: 'three', 4: 'four'}
    for span, gx in groups:
        width = (5 - span) * pitch - (pitch - cw)
        f.text(gx + width / 2, 118, captions[span], 19, MUTED, anchor='middle')
    for x, _, label in cols:
        f.text(x + cw / 2, 146, label, 19, anchor='middle', mono=True,
               bold=True)

    def block(y0, title, total, fires_old):
        f.text(40, y0, title, 22, bold=True)
        f.text(1064, y0, total, 22, anchor='end', bold=True)
        for k in range(1, 6):
            y = y0 + 16 + (k - 1) * 40
            f.text(40, y + 22, f'round {k}', 20)
            fired = new = 0
            for x, span, _ in cols:
                if span == k:
                    f.rect(x, y, cw, ch, WARM, AMBER, 6, 3)
                    f.text(x + cw / 2, y + 21, 'new', 19, anchor='middle',
                           bold=True)
                    fired += 1; new += 1
                elif span < k and fires_old:
                    f.rect(x, y, cw, ch, 'white', LINE, 6, 2)
                    f.text(x + cw / 2, y + 21, 'again', 19, MUTED,
                           anchor='middle')
                    fired += 1
            f.text(904, y + 22, f'{fired} fired, {new} new', 19)

    block(192, 'Naive rounds', '40 firings', True)
    block(436, 'Semi-naive rounds', '10 firings', False)

    f.rect(40, 660, cw, ch, WARM, AMBER, 6, 3)
    f.text(40 + cw / 2, 681, 'new', 19, anchor='middle', bold=True)
    f.text(118, 682, 'fired, and the fact is new', 19)
    f.rect(420, 660, cw, ch, 'white', LINE, 6, 2)
    f.text(420 + cw / 2, 681, 'again', 19, MUTED, anchor='middle')
    f.text(498, 682, 'fired, but the fact was derived in an earlier round', 19)
    return f


def delta_join():
    f = Figure(11, 'ch11-delta-join', 636,
        'The change of a join: a product rule with its corner',
        'A rectangle of pairs of path facts for round 3 of reach_double on the '
        'chain of four edges. Columns are the facts for the first atom '
        'path(X, Y): four old ones that span one edge, called A, and three '
        'new ones that span two edges, called delta A. Rows are the same '
        'facts for the second atom path(Y, Z), called B and delta B. A pair '
        'joins when the first path ends where the second starts. A with B '
        'has three joining pairs, concluding the paths 0 to 2, 1 to 3 and 2 '
        'to 4, which round 2 found. Delta A with B has two, concluding 0 to '
        '3 and 1 to 4. A with delta B has two, concluding 0 to 3 and 1 to 4 '
        'again. The corner, delta A with delta B, has one, concluding 0 to '
        '4. A naive round fires all 8. The simple semi-naive round joins '
        'delta A with all of B and all of A with delta B, and fires 6, the '
        'corner twice. The non-overlapping round joins delta A with all of B '
        'and only the old A with delta B, and fires 5.')
    f.text(40, 84, 'Round 3 of reach_double on chain 4: '
           'which pairs of path facts join?', 21)

    cw, ch = 62, 46
    xs = [230 + i * cw for i in range(4)] + [488 + i * cw for i in range(3)]
    ys = [196 + i * ch for i in range(4)] + [390 + i * ch for i in range(3)]
    facts = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 2), (1, 3), (2, 4)]
    x_old, x_new, x_end = xs[0], xs[4], xs[6] + cw
    y_old, y_new, y_end = ys[0], ys[4], ys[6] + ch

    # The four regions.
    f.rect(x_old, y_old, 4 * cw, 4 * ch, 'white', LINE, 4, 2)
    f.rect(x_new, y_old, 3 * cw, 4 * ch, WARM, AMBER, 4, 2)
    f.rect(x_old, y_new, 4 * cw, 3 * ch, WARM, AMBER, 4, 2)
    f.rect(x_new, y_new, 3 * cw, 3 * ch, WARM, AMBER, 4, 5)

    # Headers.
    f.text((x_old + x_end) / 2, 116, 'facts for the first atom, path(X, Y)',
           19, MUTED, anchor='middle')
    f.text(x_old + 2 * cw, 146, 'A: old', 20, anchor='middle', bold=True)
    f.text(x_new + 1.5 * cw, 146, 'ΔA: new', 20, anchor='middle', bold=True)
    for x, (i, j) in zip(xs, facts):
        f.text(x + cw / 2, 180, f'{i}→{j}', 19, anchor='middle', mono=True)
    f.text(40, 146, 'facts for the', 19, MUTED)
    f.text(40, 172, 'second atom,', 19, MUTED)
    f.text(40, 198, 'path(Y, Z)', 19, MUTED)
    f.text(40, y_old + 2 * ch + 20, 'B: old', 20, bold=True)
    f.text(40, y_new + 1.5 * ch + 7, 'ΔB: new', 20, bold=True)
    for y, (i, j) in zip(ys, facts):
        f.text(x_old - 14, y + ch / 2 + 7, f'{i}→{j}', 19, anchor='end',
               mono=True)

    # A pair joins when the first fact ends where the second starts.
    for c, (i, j) in enumerate(facts):
        for r, (k, l) in enumerate(facts):
            if j != k:
                continue
            fresh = c >= 4 or r >= 4
            f.rect(xs[c] + 4, ys[r] + 5, cw - 8, ch - 10,
                   PALE if fresh else 'white', TEAL if fresh else LINE, 6,
                   3 if fresh else 2)
            f.text(xs[c] + cw / 2, ys[r] + ch / 2 + 7, f'{i}→{l}', 19,
                   INK if fresh else MUTED, anchor='middle', mono=True,
                   bold=fresh)

    # Captions in the empty part of each region.
    f.text(x_new - 22, y_old + 30, 'A with B: 3 pairs,', 19, MUTED,
           anchor='end')
    f.text(x_new - 22, y_old + 56, 'fired in round 2', 19, MUTED,
           anchor='end')
    f.text(x_new + 1.5 * cw, y_old + 30, 'ΔA with B:', 19, anchor='middle')
    f.text(x_new + 1.5 * cw, y_old + 56, '2 pairs', 19, anchor='middle',
           bold=True)
    f.text(xs[2] + cw, y_new + 82, 'A with ΔB:', 19, anchor='middle')
    f.text(xs[2] + cw, y_new + 108, '2 pairs', 19, anchor='middle', bold=True)
    f.text(x_new + 1.5 * cw, y_new + 30, 'the corner,', 19, anchor='middle')
    f.text(x_new + 1.5 * cw, y_new + 56, 'ΔA with ΔB: 1', 19, anchor='middle',
           bold=True)

    # The three rounds, counted.
    x = 712
    f.text(x, 150, 'What a round fires for this rule', 21, bold=True)
    f.text(x, 200, 'Naive: all four regions', 20, bold=True)
    f.text(x, 230, '3 + 2 + 2 + 1 = 8', 21, mono=True)
    f.text(x, 290, 'Simple semi-naive:', 20, bold=True)
    f.text(x, 318, 'ΔA with all of B, all of A with ΔB', 19)
    f.text(x, 348, '(2 + 1) + (2 + 1) = 6', 21, mono=True)
    f.text(x, 376, 'the corner is fired twice', 19, MUTED)
    f.text(x, 436, 'Non-overlapping semi-naive:', 20, bold=True)
    f.text(x, 464, 'ΔA with all of B, old A with ΔB', 19)
    f.text(x, 494, '(2 + 1) + 2 = 5', 21, mono=True)
    f.text(x, 522, 'every new pair is fired once', 19, MUTED)

    f.text(40, 578, 'A cell is one rule instance, labelled with the path it '
           'concludes: 0→3 stands for path(n0, n3).', 20)
    f.text(40, 608, 'Shaded: the instances that use a fact of round 2. '
           'They are the change of the join.', 20)
    return f


FIGURES = [zipper_location, pull_out_step, signal_cutoff, datalog_rounds,
           delta_join]
