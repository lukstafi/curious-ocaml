# Diagrams for Chapter 10. Rendered by scripts/render_figures.py, which supplies
# Figure, the colors and math. Every value drawn here is established by an
# executed block of chapter10/README.md; keep the two in step.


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


# ---------------------------------------------------------------- 10.1 zipper

def zipper_location():
    f = Figure(10, 'ch10-zipper-location', 640,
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


# ------------------------------------------------------------- 10.2 pull_out

def pull_out_step():
    f = Figure(10, 'ch10-pull-out-step', 600,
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


# ---------------------------------------------------------------- 10.3 cutoff

def signal_cutoff():
    f = Figure(10, 'ch10-signal-cutoff', 706,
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


# ------------------------------------------------------- 10.4 events/behaviors

def events_behaviors():
    f = Figure(10, 'ch10-events-behaviors', 600,
        'An event occurs at instants; a behavior has a value at every time',
        'A time axis from 0 to 5. The event clicks has three occurrences: left '
        'at time 1.0, right at 2.5 and left at 4.0. The behavior last_click, '
        'defined as step "none" clicks, is drawn as a staircase: none before '
        '1.0, left from 1.0, right from 2.5, left again from 4.0. Sampling it at '
        '0.5, 1.0, 3.0 and 4.5 gives none, left, right, left. The event '
        'snapshot clicks seconds occurs at the same instants as clicks and '
        'pairs each click with the time.')
    X0, DX = 130, 170

    def tx(t):
        return X0 + t * DX

    occ = [(1.0, 'left'), (2.5, 'right'), (4.0, 'left')]
    f.text(40, 86, 'clicks : string event', 21, mono=True, bold=True)
    for t, s in occ:
        f.line([(tx(t), 108), (tx(t), 172)], LINE, 1, dashed=True)
        f.line([(tx(t), 208), (tx(t), 392)], LINE, 1, dashed=True)
    for t, s in occ:
        f.circle(tx(t), 128, 9, None, AMBER, AMBER)
        f.text(tx(t) + 18, 135, f'"{s}" at {t}', 20, mono=True)

    f.text(40, 196, 'last_click = step "none" clicks : string behavior', 21,
           mono=True, bold=True)
    level = {'none': 340, 'left': 295, 'right': 250}
    segs = [(0, 1.0, 'none'), (1.0, 2.5, 'left'), (2.5, 4.0, 'right'),
            (4.0, 5.2, 'left')]
    for a, b, s in segs:
        y = level[s]
        f.line([(tx(a), y), (tx(b), y)], TEAL, 5)
        f.text((tx(a) + tx(b)) / 2, y - 12, f'"{s}"', 20, TEAL, anchor='middle',
               mono=True, bold=True)
        if a > 0:
            f.circle(tx(a), y, 7, None, TEAL, TEAL)
        if b < 5.1:
            f.circle(tx(b), y, 7, None, PAPER, TEAL)
    # Samples of the behavior.
    for t, s in [(0.5, 'none'), (1.0, 'left'), (3.0, 'right'), (4.5, 'left')]:
        if t != 1.0:
            f.line([(tx(t), level[s] + 8), (tx(t), 380)], MUTED, 2, dashed=True)
        f.polygon([(tx(t) - 8, 398), (tx(t) + 8, 398), (tx(t), 382)], INK, INK)

    f.line([(tx(0), 380), (tx(5.3), 380)], INK, 2, True)
    for t in range(6):
        f.line([(tx(t), 374), (tx(t), 386)], INK, 2)
        f.text(tx(t), 424, str(t), 20, anchor='middle')
    f.text(1060, 424, 'time', 20, MUTED, anchor='end')

    f.text(40, 470, 'snapshot clicks seconds', 21, mono=True, bold=True)
    for t, s in occ:
        f.circle(tx(t), 500, 9, None, AMBER, AMBER)
        f.text(tx(t) + 18, 507, f'("{s}", {t})', 20, mono=True)

    f.rect(36, 532, 1028, 50, WARM, AMBER)
    f.text(58, 565, 'List.map last_click [0.5; 1.0; 3.0; 4.5] = '
           '["none"; "left"; "right"; "left"]', 20, mono=True, bold=True)
    return f


# ---------------------------------------------------- 10.6 sampled streams

def sampled_streams():
    f = Figure(10, 'ch10-sampled-streams', 690,
        'Three behaviors over one sampled input',
        'Six samples at times 0 to 5. The user actions are: none, mouse to '
        '(30,40), none, a resize, mouse to (50,40), none. The behavior mouse_x '
        'holds 0, 30, 30, 30, 50, 50. The event that mouse_x becomes greater '
        'than 20 occurs once, at time 1. The integral of mouse_x is 0, 0, 30, '
        '60, 90, 140: each sample adds the rectangle that ends at it, and the '
        'height of that rectangle is the value of mouse_x at the sample before.')
    X0, DX = 270, 150

    def tx(t):
        return X0 + t * DX

    f.text(40, 84, 'The scripted samples of Section 10.6, one per unit of time.',
           21)
    rows = [
        ('time', ['0', '1', '2', '3', '4', '5'], False),
        ('user action', ['none', 'mouse (30,40)', 'none', 'resize',
                         'mouse (50,40)', 'none'], False),
        ('mouse_x', ['0', '30', '30', '30', '50', '50'], True),
        ('becomes > 20', ['None', 'Some ()', 'None', 'None', 'None', 'None'],
         True),
        ('integral', ['0', '0', '30', '60', '90', '140'], True),
    ]
    for i, (name, values, mono) in enumerate(rows):
        y = 100 + i * 48
        f.rect(36, y, 1028, 42, PALE if i % 2 == 0 else 'white', PAPER, 6, 1)
        f.text(54, y + 28, name, 20, bold=True, mono=mono and name == 'mouse_x'
               or name == 'integral')
        for t, v in enumerate(values):
            strong = (name == 'becomes > 20' and v != 'None')
            f.text(tx(t), y + 28, v, 20, AMBER if strong else INK,
                   anchor='middle', mono=mono, bold=strong)

    # The integral as accumulated rectangles.
    base, scale = 560, 2.4
    f.text(54, 380, 'integral of mouse_x:', 21, bold=True)
    f.text(54, 408, 'the area so far', 20, MUTED)
    heights = [0, 30, 30, 30, 50]
    for t, h in enumerate(heights):
        if h:
            f.rect(tx(t), base - h * scale, DX, h * scale, WARM, AMBER, 0, 2)
            f.text(tx(t) + DX / 2, base - h * scale / 2 + 7, f'{h} x 1', 20,
                   AMBER, anchor='middle', bold=True)
    # mouse_x as a staircase on top of the bars.
    stair = [(tx(0), base), (tx(1), base), (tx(1), base - 30 * scale),
             (tx(4), base - 30 * scale), (tx(4), base - 50 * scale),
             (tx(5), base - 50 * scale)]
    f.line(stair, TEAL, 5)
    f.text(tx(2) + DX / 2, base - 30 * scale - 14, 'mouse_x', 20, TEAL,
           anchor='middle', mono=True, bold=True)
    f.line([(tx(0) - 20, base), (tx(5) + 40, base)], INK, 2, True)
    sums = [0, 0, 30, 60, 90, 140]
    for t in range(6):
        f.line([(tx(t), base - 6), (tx(t), base + 6)], INK, 2)
        f.text(tx(t), base + 32, f't = {t}', 19, MUTED, anchor='middle')
        f.text(tx(t), base + 62, str(sums[t]), 22, anchor='middle', mono=True,
               bold=True)
    f.text(54, base + 62, 'integral', 20, bold=True, mono=True)
    f.text(40, 664, 'The rectangle ending at sample n has the height of mouse_x '
           'at sample n - 1: integral lags by one sample.', 20)
    return f


# ------------------------------------------------------- 10.6 the wired game

def wired_game():
    f = Figure(10, 'ch10-wired-game', 760,
        'The game as a wiring diagram',
        'Signals of the wired game as boxes. Horizontal axis: xvel feeds an '
        'integral, which gives xpos, which triggers the event wall, which '
        'negates xvel. Vertical axis: yvel feeds an integral, which gives ypos; '
        'ypos triggers ceiling, and arriving at row 0 is combined with whether '
        'the paddle is under the ball to give hit or miss. The events ceiling '
        'and hit merge into ybounce, which negates yvel. The event miss makes '
        'lost true, which stops both integrals. Each feedback loop passes '
        'through an integral, which delays by one sample.')
    W, H = 180, 60
    col = [40, 250, 460, 670, 880]

    def sig(c, y, name, detail, event=False, w=W):
        x = col[c]
        f.rect(x, y, w, H, WARM if event else 'white', AMBER if event else TEAL,
               10, 4 if event else 2)
        f.text(x + w / 2, y + 25, name, 21, anchor='middle', mono=True, bold=True)
        f.text(x + w / 2, y + 49, detail, 19, MUTED if not event else INK,
               anchor='middle')

    def right(c, y):
        f.line([(col[c] + W, y + H / 2), (col[c + 1], y + H / 2)], INK, 2, True)

    f.text(40, 84, 'Thin boxes are behaviors, thick boxes are events.', 21)

    # Horizontal axis.
    yx = 150
    f.line([(col[3] + W / 2, yx), (col[3] + W / 2, yx - 26), (col[0] + W / 2, yx - 26),
            (col[0] + W / 2, yx)], AMBER, 3, True)
    f.text((col[0] + col[3] + W) / 2, yx - 34, 'each wall event negates xvel', 19,
           AMBER, anchor='middle', bold=True)
    sig(0, yx, 'xvel', 'starts at 1')
    sig(1, yx, 'integral', 'one sample late')
    sig(2, yx, 'xpos', '5 + integral')
    sig(3, yx, 'wall', 'xpos hits 0 or 10', True)
    for c in range(3):
        right(c, yx)

    # Paddle row.
    yp = 270
    sig(0, yp, 'move', 'keys a and d', True)
    sig(1, yp, 'paddle', 'from 5, kept in 1..9')
    sig(2, yp, 'under', '|xpos - paddle| ≤ 1')
    right(0, yp); right(1, yp)
    f.line([(col[2] + W / 2, yx + H), (col[2] + W / 2, yp)], INK, 2, True)

    # Arrival row.
    ya = 400
    sig(2, ya, 'arrive', 'ypos becomes 0', True)
    f.line([(col[2] + W / 2, yp + H), (col[2] + W / 2, ya)], INK, 2, True)
    sig(3, ya - 40, 'hit', 'arrive, under', True)
    sig(3, ya + 40, 'miss', 'arrive, not under', True)
    f.line([(col[2] + W, ya + 20), (col[3], ya - 10)], INK, 2, True)
    f.line([(col[2] + W, ya + 40), (col[3], ya + 70)], INK, 2, True)
    sig(4, ya + 40, 'lost', 'after a miss', w=150)
    f.line([(col[3] + W, ya + 70), (col[4], ya + 70)], INK, 2, True)

    # Vertical axis.
    yy = 560
    sig(0, yy, 'yvel', 'starts at -1')
    sig(1, yy, 'integral', 'one sample late')
    sig(2, yy, 'ypos', '2 + integral')
    sig(3, yy, 'ceiling', 'ypos becomes 6', True)
    sig(4, yy, 'ybounce', 'ceiling or hit', True)
    for c in range(4):
        right(c, yy)
    f.line([(col[2] + W / 2, yy), (col[2] + W / 2, ya + H)], INK, 2, True)
    # hit -> ybounce, around the lost box.
    f.line([(col[3] + W, ya - 10), (1052, ya - 10), (1052, yy - 22),
            (col[4] + W - 40, yy - 22), (col[4] + W - 40, yy)], INK, 2, True)
    # ybounce -> yvel.
    f.line([(col[4] + W / 2, yy + H), (col[4] + W / 2, yy + H + 28),
            (col[0] + W / 2, yy + H + 28), (col[0] + W / 2, yy + H)], AMBER, 3, True)
    f.text((col[0] + col[4] + W) / 2, yy + H + 52,
           'each ybounce event negates yvel', 19, AMBER, anchor='middle',
           bold=True)

    f.text(40, 708, 'Once lost is true, both integrals add 0 and the ball '
           'stays where it fell.', 20)
    f.text(40, 738, 'Every loop passes through an integral: tick n of a '
           'position uses velocities up to tick n - 1.', 20)
    return f


# ----------------------------------------------------- 10.7 the update cycle

def tick_update_cycle():
    f = Figure(10, 'ch10-tick-update-cycle', 610,
        'Why the game node depends on the tick',
        'The game node reads two variables, tick and input, and produces the '
        'snapshot. A table follows five host actions. update with move 1 '
        'changes tick from 0 to 1 and input from move 0 to move 1; the next '
        'sample runs the step function, and cost is 1. A second sample in the '
        'same tick returns the cached snapshot, cost still 1. A second update '
        'with move 1 changes tick from 1 to 2 but leaves input unchanged; the '
        'next sample still runs the step function because the tick changed: '
        'cost is 2 and the events are a paddle bounce.')
    # The little graph.
    label_box(f, 150, 110, 150, 46, 'tick', PALE, TEAL, 21, 2, True)
    label_box(f, 150, 172, 150, 46, 'input', PALE, TEAL, 21, 2, True)
    f.rect(390, 100, 330, 82, WARM, AMBER, 10, 3)
    f.text(555, 133, 'game node', 21, anchor='middle', bold=True)
    f.text(555, 163, 'holds the state, runs Game.step', 19, anchor='middle')
    label_box(f, 920, 141, 210, 46, 'snapshot', 'white', LINE, 21, 2, True)
    f.line([(225, 110), (390, 128)], INK, 2, True)
    f.line([(225, 172), (390, 156)], INK, 2, True)
    f.line([(720, 141), (815, 141)], INK, 2, True)
    f.text(40, 148, 'vars', 19, MUTED)

    cols = [36, 330, 520, 760]
    heads = ['host action', 'tick', 'input', 'game node']
    top = 220
    for x, h in zip(cols, heads):
        f.text(x + 14, top + 26, h, 20, MUTED, bold=True)
    rows = [
        ('update {Game.move = 1}', '0 → 1', 'move 0 → 1', '', False),
        ('Signal.sample output', '1', 'move 1', 'runs step: cost () = 1', False),
        ('Signal.sample output', '1', 'move 1', 'cached: cost () = 1', False),
        ('update {Game.move = 1}', '1 → 2', 'move 1, unchanged', '', True),
        ('Signal.sample output', '2', 'move 1', 'runs step: cost () = 2', True),
    ]
    for i, (action, tick, inp, node, mark) in enumerate(rows):
        y = top + 40 + i * 52
        f.rect(36, y, 1028, 46, WARM if mark else ('white' if i % 2 else PALE),
               AMBER if mark else PAPER, 6, 2 if mark else 1)
        f.text(cols[0] + 14, y + 30, action, 19, mono=True)
        f.text(cols[1] + 14, y + 30, tick, 20, bold='→' in tick)
        f.text(cols[2] + 14, y + 30, inp, 20, bold='→' in inp)
        f.text(cols[3] + 14, y + 30, node or 'not sampled yet', 20,
               INK if node else MUTED, bold=node.startswith('runs'))
    f.text(40, 548, 'In the last two rows only the tick changed. It alone makes '
           'the node run, and the ball', 20)
    f.text(40, 578, 'reaches the paddle: the second snapshot has the event '
           '[Paddle].', 20)
    return f


# ------------------------------------------------------ 10.8 a staged script

def staged_script():
    f = Figure(10, 'ch10-staged-script', 500,
        'A staged script takes only the input it is waiting for',
        'The inputs of the test of rounds, left to right: an idle tick, space, '
        'the fourteen recorded ticks, an idle tick, space, an idle tick, space, '
        'an idle tick, the key q, an idle tick. Above them, the function that '
        'is waiting: rounds, play, rounds, play, rounds, and nothing after the '
        'script has returned. rounds skips ticks and play skips keys. Round 1 '
        'renders frames 1 to 14 with one bounce; round 2 renders frames 15 and '
        '16 and is lost at its second tick; q makes the script return the '
        'scores 1 and 0; the last input is never read.')
    f.text(40, 84, 'Top row: the function that is waiting. rounds waits for '
           'space or q, play for a tick.', 21)
    SW, BW, G = 76, 230, 6
    items = [
        ('idle', False, ['skipped']),
        ('space', True, ['starts', 'round 1']),
        ('14 recorded ticks', True, ['frames 1 to 14:', 'one bounce, then lost']),
        ('idle', False, ['skipped']),
        ('space', True, ['starts', 'round 2']),
        ('idle', True, ['frame', '15']),
        ('space', False, ['skipped']),
        ('idle', True, ['frame 16,', 'lost']),
        ('q', True, ['returns', '[1; 0]']),
        ('idle', False, ['never', 'read']),
    ]
    xs, x = [], 40
    for label, used, out in items:
        w = BW if label.startswith('14') else SW
        xs.append((x, w))
        x += w + G
    # Who is waiting.
    bands = [(0, 1, 'rounds'), (2, 2, 'play'), (3, 4, 'rounds'),
             (5, 7, 'play'), (8, 8, 'rounds')]
    for a, b, who in bands:
        x0 = xs[a][0]
        x1 = xs[b][0] + xs[b][1]
        play = who == 'play'
        f.rect(x0, 118, x1 - x0, 42, PALE if play else 'white', TEAL, 8,
               3 if play else 2)
        f.text((x0 + x1) / 2, 146, who, 19, anchor='middle', mono=True,
               bold=True)
    f.text(xs[9][0] + SW / 2, 146, 'done', 19, MUTED, anchor='middle')
    # The inputs.
    for (x, w), (label, used, out) in zip(xs, items):
        f.rect(x, 210, w, 56, WARM if used else PAPER, AMBER if used else LINE,
               8, 3 if used else 1)
        f.text(x + w / 2, 245, label, 19 if w == SW else 20,
               INK if used else MUTED, anchor='middle', mono=True, bold=used)
        for j, s in enumerate(out):
            f.text(x + w / 2, 296 + 24 * j, s, 19, INK if used else MUTED,
                   anchor='middle', bold=used and j == 0 and w != SW)
    f.rect(36, 366, 1028, 104, 'white', LINE)
    f.text(58, 400, 'Thick boxes are the inputs some await accepted. The '
           'others match no pending predicate.', 20)
    f.text(58, 436, 'run_script ... (fun () -> rounds []) = Some [1; 0]', 20,
           mono=True, bold=True)
    f.text(1042, 436, '16 frames rendered', 20, anchor='end', bold=True)
    return f


FIGURES = [zipper_location, pull_out_step, signal_cutoff, events_behaviors,
           sampled_streams, wired_game, tick_update_cycle, staged_script]
