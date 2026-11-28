# Diagrams for Chapter 8. Rendered by scripts/render_figures.py, which supplies
# Figure, the colors and math. Text must stay within Latin-1 for the PDF fonts.
#
# The two plots recompute what the chapter's OCaml code computes, with the same
# operations in the same order, so that IEEE doubles give the same values.

EPSILON = 2.0 ** -52          # OCaml's epsilon_float


def mid(f, x, y, s, size=20, color=INK, bold=False, mono=False):
    f.text(x, y, s, size, color, anchor='middle', bold=bold, mono=mono)


def dashed_rect(f, x, y, w, h, color=MUTED):
    f.line([(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)], color, 2, dashed=True)


def cell(f, x, y, head, tail, head_w=56, tail_w=96, h=52, ghost=False, size=19):
    """A list cell: a head value and a delayed tail."""
    if ghost:
        dashed_rect(f, x, y, head_w + tail_w, h)
        f.line([(x + head_w, y), (x + head_w, y + h)], MUTED, 2, dashed=True)
    else:
        f.rect(x, y, head_w, h, PALE, TEAL, 6)
        f.rect(x + head_w, y, tail_w, h, 'white', TEAL, 6)
    color = MUTED if ghost else INK
    mid(f, x + head_w / 2, y + h / 2 + 8, head, 24, color, bold=not ghost, mono=True)
    mid(f, x + head_w + tail_w / 2, y + h / 2 + 7, tail, size, color, mono=True)


# ---------------------------------------------------------------- 7.2 demand

def stream_demand():
    f = Figure(8, 'ch8-stream-demand', 590, 'Three elements cost two tail calls',
        'The stream s_from 0 while stake 3 reads it. The cell with head 0 exists '
        'from the start. Calling its tail thunk builds the cell with head 1, and '
        'calling that cell\'s thunk builds the cell with head 2. The thunk of the '
        'third cell is never called, so a cell with head 3 is never built. '
        'Taking n elements calls at most n minus 1 tails.')
    f.text(40, 84, 'stake 3 (s_from 0) = [0; 1; 2]', 22, mono=True)
    notes = ['built by s_from 0 itself', 'built by the 1st call', 'built by the 2nd call']
    calls = ['1st call', '2nd call']
    for i in range(3):
        x, y = 60 + 215 * i, 120 + 110 * i
        cell(f, x, y, str(i), f'fun () -> s_from {i + 1}', 64, 250, 56, size=20)
        f.text(x + 330, y + 35, notes[i], 20, MUTED)
        if i < 2:
            f.line([(x + 189, y + 56), (x + 245, y + 107)], TEAL, 3, arrow=True)
            f.text(x + 262, y + 90, calls[i], 20, TEAL, bold=True)
    x, y = 60 + 215 * 3, 120 + 110 * 3
    f.line([(60 + 215 * 2 + 189, y - 54), (x + 30, y - 3)], MUTED, 2, arrow=True, dashed=True)
    f.text(x + 47, y - 20, 'never called', 20, MUTED, bold=True)
    cell(f, x, y, '3', 'fun () -> s_from 4', 64, 250, 56, ghost=True, size=20)
    f.text(60, y + 24, 'At the third element n = 1: stake returns', 20)
    f.text(60, y + 52, '[2] and leaves the tail of that cell alone.', 20)
    f.text(40, 556, 'stake n calls at most n - 1 tails: here 2 calls for 3 elements.', 22, bold=True)
    return f


# --------------------------------------------------------------- 7.4 sharing

def sharing_twice():
    f = Figure(8, 'ch8-sharing-twice', 620, 'Traversed twice: a stream rebuilds, a lazy list remembers',
        'Two panels. In the stream panel, each of two traversals of three elements '
        'calls two tail thunks and builds its own cells with heads 1 and 2: four '
        'calls in all. In the lazy list panel the cells with heads 0, 1 and 2 are '
        'linked through tails that were forced once; the second traversal reads '
        'the stored cells, so there are two forcings in all. The tail of the '
        'third cell is not forced.')
    f.text(40, 84, 'Take three elements twice and count the tails that get computed.', 22)
    # stream panel
    f.rect(36, 104, 1028, 262)
    f.text(58, 138, 'Stream: every call of a tail builds a new cell', 22, bold=True)
    f.text(70, 214, 's', 21, mono=True, bold=True)
    cell(f, 70, 222, '0', 'thunk')
    for row, (y, first, second, label) in enumerate([
            (170, 'call 1', 'call 2', '1st stake 3 s'),
            (282, 'call 3', 'call 4', '2nd stake 3 s')]):
        cell(f, 380, y, '1', 'thunk')
        cell(f, 640, y, '2', 'thunk')
        f.line([(222, 248), (376, y + 26)], TEAL, 3, arrow=True)
        f.line([(532, y + 26), (636, y + 26)], TEAL, 3, arrow=True)
        mid(f, 586, y + 14, second, 19, TEAL, bold=True)
        f.text(815, y + 33, label, 20, mono=True)
    f.text(255, 206, 'call 1', 19, TEAL, bold=True)
    f.text(262, 314, 'call 3', 19, TEAL, bold=True)
    f.text(815, 258, '4 tail calls', 22, TEAL, bold=True)
    # lazy list panel
    f.rect(36, 386, 1028, 204)
    f.text(58, 420, 'Lazy list: a forced tail stores its cell', 22, bold=True)
    f.text(70, 452, 'l', 21, mono=True, bold=True)
    for i, x in enumerate([70, 380, 640]):
        cell(f, x, 460, str(i), 'lazy')
    f.line([(222, 486), (376, 486)], TEAL, 3, arrow=True)
    f.line([(532, 486), (636, 486)], TEAL, 3, arrow=True)
    mid(f, 300, 476, 'force 1', 19, TEAL, bold=True)
    mid(f, 586, 476, 'force 2', 19, TEAL, bold=True)
    f.line([(792, 486), (872, 486)], MUTED, 2, arrow=True, dashed=True)
    dashed_rect(f, 876, 460, 150, 52)
    mid(f, 951, 493, 'not forced', 19, MUTED, mono=True)
    f.text(70, 558, '1st ltake 3 l forces two tails. 2nd ltake 3 l reads the stored cells.', 20)
    f.text(876, 558, '2 forcings', 22, TEAL, bold=True)
    return f


def retention():
    f = Figure(8, 'ch8-retention', 490, 'What a lazy list keeps in memory',
        'The lazy list nats after ltake 5 nats, drawn twice. Five cells with heads '
        '0 to 4 are linked through four forced tails; the tail of the last cell is '
        'an unforced suspension. In the first row the variable nats points at the '
        'first cell, so all five cells are reachable and stay in memory. In the '
        'second row only a variable pointing at the cell with head 3 remains; the '
        'cells with heads 0, 1 and 2 are unreachable and can be collected.')
    f.text(40, 84, 'let nats = l_from 0', 21, mono=True)
    f.text(300, 84, 'after', 21, MUTED)
    f.text(362, 84, 'ltake 5 nats', 21, mono=True)
    f.text(540, 84, 'five cells, four forced tails', 21, MUTED)

    def row(y, first_live):
        for i in range(5):
            x = 190 + 150 * i
            live = i >= first_live
            cell(f, x, y, str(i), 'lazy', 50, 58, 52, ghost=not live)
            if i < 4:
                f.line([(x + 108, y + 26), (x + 146, y + 26)], TEAL if live else MUTED,
                       3 if live else 2, arrow=True, dashed=not live)
        f.line([(898, y + 26), (936, y + 26)], MUTED, 2, arrow=True, dashed=True)
        dashed_rect(f, 940, y, 112, 52)
        mid(f, 996, y + 33, 'unforced', 19, MUTED, mono=True)

    f.rect(40, 126, 96, 52, WARM, AMBER, 6)
    mid(f, 88, 159, 'nats', 20, AMBER, bold=True, mono=True)
    f.line([(136, 152), (186, 152)], AMBER, 3, arrow=True)
    row(126, 0)
    f.text(190, 214, 'All five cells are reachable from nats and stay in memory.', 20)

    f.text(40, 284, 'If only an advanced tail is still held:', 20, bold=True)
    f.rect(617, 252, 96, 46, WARM, AMBER, 6)
    mid(f, 665, 282, 'rest', 20, AMBER, bold=True, mono=True)
    f.line([(665, 298), (665, 328)], AMBER, 3, arrow=True)
    row(332, 3)
    f.text(190, 420, 'unreachable: the collector may reclaim them', 20, MUTED)
    f.text(640, 420, 'still reachable', 20)
    f.text(40, 462, 'A stream keeps no such history, and recomputes instead.', 20, bold=True)
    return f


# ------------------------------------------------------------------ 7.5 scope

def scope_timeline():
    f = Figure(8, 'ch8-scope-timeline', 480, 'The scope closes the file, whatever the consumer does',
        'Six steps from left to right. Inside the scope of Scoped.with_lines: the '
        'file is opened, the consumer reads the line first, reads the line second, '
        'returns its two lines, and the channel is closed by Fun.protect. The third '
        'line of the file is never read. After the scope, calling an escaped tail '
        'raises Invalid_argument instead of reading from the closed channel.')
    f.text(40, 84, 'first_lines 2 filename', 21, mono=True)
    f.text(330, 84, 'on a file with three lines', 21, MUTED)
    f.rect(36, 108, 862, 174, PALE, TEAL)
    f.text(56, 140, 'Scoped.with_lines: the consumer runs inside this scope', 21, TEAL, bold=True)
    mid(f, 979, 140, 'after the scope', 20, AMBER, bold=True)
    steps = [('1  acquire', 'open_in', False), ('2  read', 'Some "first"', False),
             ('3  read', 'Some "second"', False), ('4  consumer', 'returns', None),
             ('5  close', 'Fun.protect', False), ('6  tail ()', 'raises', None)]
    for i, (top, bottom, _) in enumerate(steps):
        x = 50 + 170 * i
        outside = i == 5
        f.rect(x, 160, 158, 100, WARM if outside else 'white', AMBER if outside else TEAL, 8)
        mid(f, x + 79, 196, top, 20, bold=True, mono=(i == 5))
        mid(f, x + 79, 236, bottom, 19, mono=(i in (0, 1, 2, 4)))
    f.text(1058, 306, 'Invalid_argument', 19, AMBER, anchor='end', mono=True, bold=True)
    # the file
    f.text(40, 372, 'the file:', 20, MUTED)
    for i, (word, read) in enumerate([('first', True), ('second', True), ('third', False)]):
        x = 160 + 170 * i
        if read:
            f.rect(x, 342, 150, 46, 'white', TEAL, 6)
            f.line([(129 + 170 * (i + 1), 260), (x + 75, 340)], TEAL, 2, arrow=True, dashed=True)
        else:
            dashed_rect(f, x, 342, 150, 46)
        mid(f, x + 75, 372, word, 20, INK if read else MUTED, mono=True)
    f.text(690, 362, 'third is never read;', 20)
    f.text(690, 390, 'the channel is closed anyway.', 20)
    f.text(40, 446, "Closing is tied to the consumer's exit, not to the end of the file.", 21, bold=True)
    return f


# ------------------------------------------------------------- 7.6 sin / cos

def sin_cos_coefficients():
    f = Figure(8, 'ch8-sin-cos-coefficients', 530, 'Two series that build each other',
        'The first six coefficients of sin_series, 0, 1, 0, -1/6, 0, 1/120, above '
        'those of cos_series, 1, 0, -1/2, 0, 1/24, 0. The two constant coefficients '
        'are given. Every other coefficient is computed from the coefficient one '
        'place to the left in the other row: a sine coefficient is the cosine '
        'coefficient divided by its own index, a cosine coefficient is the negated '
        'sine coefficient divided by its own index. No coefficient depends on one '
        'to its right.')
    f.text(40, 84, 'Each coefficient needs one earlier coefficient of the other series.', 21)
    sin = ['0', '1', '0', '-1/6', '0', '1/120']
    cos = ['1', '0', '-1/2', '0', '1/24', '0']
    powers = ['1', 'x', 'x²', 'x³', 'x^4', 'x^5']
    f.text(40, 185, 'sin_series', 20, mono=True)
    f.text(40, 365, 'cos_series', 20, mono=True)
    for k in range(6):
        cx = 245 + 150 * k
        mid(f, cx, 132, powers[k], 20, MUTED, mono=True)
        for y, values in [(150, sin), (330, cos)]:
            given = k == 0
            f.rect(cx - 52, y, 104, 56, WARM if given else 'white', AMBER if given else TEAL, 8)
            mid(f, cx, y + 36, values[k], 22, bold=True, mono=True)
        if k < 5:
            f.line([(cx + 40, 330), (cx + 110, 208)], TEAL, 3, arrow=True)
            f.line([(cx + 40, 206), (cx + 110, 328)], AMBER, 2, arrow=True, dashed=True)
            mid(f, cx + 75, 228, f'÷{k + 1}', 20, bold=True)
    mid(f, 245, 238, 'given', 19, AMBER, bold=True)
    mid(f, 245, 318, 'given', 19, AMBER, bold=True)
    f.line([(60, 424), (120, 424)], TEAL, 3, arrow=True)
    f.text(136, 431, 'divide by the index of the new coefficient: cos_series feeds sin_series', 20)
    f.line([(60, 460), (120, 460)], AMBER, 2, arrow=True, dashed=True)
    f.text(136, 467, 'negate, then divide: sin_series feeds cos_series', 20)
    f.text(40, 506, 'Forcing a tail computes one more box. Nothing depends on a box to its right.', 21, bold=True)
    return f


# ------------------------------------------------------------- 7.7 the plots

def sin_cos_series(n):
    """Coefficients as in the chapter: each from the other series, divided by its index."""
    s, c = [0.0], [1.0]
    for k in range(1, n):
        s_next, c_next = c[k - 1] / float(k), (-s[k - 1]) / float(k)
        s.append(s_next)
        c.append(c_next)
    return s, c


def lhorner(x, coefficients):
    """The chapter's lhorner: stop at the first nonzero coefficient within epsilon."""
    stop = next(i for i, c in enumerate(coefficients) if not (c == 0.0 or abs(c) > EPSILON))
    acc = 0.0
    for c in reversed(coefficients[:stop]):
        acc = c + x * acc
    return acc


def stabilized_value(x, coefficients):
    """The chapter's value: the first partial sum that occurs three times in a row."""
    sums = []
    for k in range(len(coefficients)):
        acc = coefficients[k]
        for c in reversed(coefficients[:k]):
            acc = c + x * acc
        sums.append(acc)
        if len(sums) >= 3 and sums[-1] == sums[-2] == sums[-3]:
            return sums[-3]
    raise ValueError('not stabilized')


class Plot:
    def __init__(self, f, left, top, right, bottom, x_range, y_range):
        self.f, self.box = f, (left, top, right, bottom)
        self.xr, self.yr = x_range, y_range

    def x(self, v):
        left, _, right, _ = self.box
        return left + (v - self.xr[0]) / (self.xr[1] - self.xr[0]) * (right - left)

    def y(self, v):
        _, top, _, bottom = self.box
        return bottom - (v - self.yr[0]) / (self.yr[1] - self.yr[0]) * (bottom - top)

    def frame(self, x_ticks, y_ticks, x_label):
        f = self.f
        left, top, right, bottom = self.box
        f.rect(left, top, right - left, bottom - top, 'white', LINE, 0)
        for v in x_ticks:
            f.line([(self.x(v), top), (self.x(v), bottom)], LINE, 1)
            mid(f, self.x(v), bottom + 28, f'{v:g}', 19, MUTED)
        for v in y_ticks:
            f.line([(left, self.y(v)), (right, self.y(v))], LINE, 2 if v == 0 else 1)
            f.text(left - 12, self.y(v) + 7, f'{v:g}', 19, MUTED, anchor='end')
        f.text(right, bottom + 56, x_label, 20, MUTED, anchor='end')

    def curve(self, function, color, width, dashed=False, samples=500):
        """Draw function over the x range, cut off where it leaves the top."""
        points, hi = [], self.yr[1]
        previous = None
        for i in range(samples + 1):
            v = self.xr[0] + (self.xr[1] - self.xr[0]) * i / samples
            w = function(v)
            if w > hi:
                if previous is not None and previous[1] <= hi:
                    t = (hi - previous[1]) / (w - previous[1])
                    points.append((self.x(previous[0] + t * (v - previous[0])), self.y(hi)))
                break
            points.append((self.x(v), self.y(w)))
            previous = (v, w)
        self.f.line([(round(a, 2), round(b, 2)) for a, b in points], color, width, dashed=dashed)


def sin_cos_lhorner():
    f = Figure(8, 'ch8-sin-cos-lhorner', 620, 'The stopping rule cuts both series at a fixed degree',
        'A plot for x from 0 to 10. The sine and cosine series summed by lhorner '
        'are drawn as thick curves, the true sine and cosine as dashed curves. '
        'Up to about x = 6 thick and dashed curves coincide. Beyond that the thick '
        'curves rise away from the true ones and leave the top of the picture '
        'near x = 8.3; at x = 10 the sums are 65.4 and 121.8 while the true values '
        'are -0.54 and -0.84.')
    f.text(40, 84, 'Thick: the series summed by lhorner. Dashed: the true sine and cosine.', 21)
    p = Plot(f, 90, 110, 1040, 520, (0.0, 10.0), (-1.5, 3.5))
    p.frame([0, 2, 4, 6, 8, 10], [-1, 0, 1, 2, 3], 'x')
    s, c = sin_cos_series(40)
    p.curve(lambda x: lhorner(x, s), TEAL, 4)
    p.curve(lambda x: lhorner(x, c), AMBER, 4)
    p.curve(math.sin, INK, 2, dashed=True)
    p.curve(math.cos, INK, 2, dashed=True)
    mid(f, p.x(1.75), p.y(1.0) - 14, 'sine series', 20, TEAL, bold=True)
    mid(f, p.x(3.14), p.y(-1.0) + 30, 'cosine series', 20, AMBER, bold=True)
    f.text(p.x(9.45), p.y(0.42), 'sin x', 20)
    f.text(p.x(9.45), p.y(-1.0) + 30, 'cos x', 20)
    at10 = lhorner(10.0, s), lhorner(10.0, c)
    f.text(120, 150, 'The sums stop at x^17 and x^16, whatever x is.', 20)
    f.text(120, 180, f'At x = 10 they are {at10[0]:.1f} and {at10[1]:.1f};', 20)
    f.text(120, 210, f'the true values are {math.sin(10):.2f} and {math.cos(10):.2f}.', 20)
    f.line([(p.x(6), 110), (p.x(6), 520)], MUTED, 2, dashed=True)
    f.text(p.x(6) - 12, 250, 'visibly wrong', 20, MUTED, anchor='end', bold=True)
    f.text(p.x(6) - 12, 276, 'from about x = 6', 20, MUTED, anchor='end', bold=True)
    return f


def chain_reaction():
    f = Figure(8, 'ch8-chain-reaction', 580, 'A decays into B, B decays into C',
        'A plot of the amounts of substances A and B for t from 0 to 15, computed '
        'from the series solution. A starts at 20 and falls off exponentially. B '
        'starts at 5, rises to about 11.3 near t = 2 while A feeds it, and then '
        'decays more slowly than A did.')
    f.text(40, 84, 'n_chain ~nA0:20. ~nB0:5. ~lA:0.5 ~lB:(1. /. 3.)', 21, mono=True)
    f.text(672, 84, 'series values picked by stabilized', 21, MUTED)
    p = Plot(f, 90, 110, 1040, 480, (0.0, 15.0), (0.0, 22.0))
    p.frame([0, 3, 6, 9, 12, 15], [0, 5, 10, 15, 20], 't')
    l_a, l_b = 0.5, 1.0 / 3.0
    a, b = [20.0], [5.0]
    for k in range(1, 120):
        a_next = (-l_a * a[k - 1]) / float(k)
        b_next = (-l_b * b[k - 1] + l_a * a[k - 1]) / float(k)
        a.append(a_next)
        b.append(b_next)
    p.curve(lambda t: stabilized_value(t, a), TEAL, 4, samples=300)
    p.curve(lambda t: stabilized_value(t, b), AMBER, 4, samples=300)
    f.text(p.x(1.25), p.y(16.0), 'A: 20 at t = 0, decays with constant 1/2', 20, TEAL, bold=True)
    f.text(p.x(4.3), p.y(10.3), 'B: 5 at t = 0, fed by A, peaks at about 11.3 near t = 2,', 20, AMBER, bold=True)
    f.text(p.x(4.3), p.y(10.3) + 28, 'then decays with constant 1/3', 20, AMBER, bold=True)
    return f


# ------------------------------------------------------------------ 7.8 links

def dllist_links():
    f = Figure(8, 'ch8-dllist-links', 440, 'Strict links forward, lazy links back',
        'The double-linked list of 1, 2, 3 as three cells between two DLNil ends. '
        'Each cell has a lazy back link, an element and a forward link. Solid '
        'arrows go from each forward link to the next cell. Dashed arrows go from '
        'each lazy back link to the previous cell: the back link of the second '
        'cell is the suspension that produced the first cell.')
    f.text(40, 84, 'dllist_of_list [1; 2; 3]', 21, mono=True)
    xs = [150, 440, 730]
    y = 200
    f.rect(36, y + 6, 84, 48, 'white', LINE, 6)
    mid(f, 78, y + 37, 'DLNil', 19, MUTED, mono=True)
    f.rect(980, y + 6, 84, 48, 'white', LINE, 6)
    mid(f, 1022, y + 37, 'DLNil', 19, MUTED, mono=True)
    for i, x in enumerate(xs):
        f.rect(x, y, 72, 60, WARM, AMBER, 6)
        mid(f, x + 36, y + 37, 'lazy', 19, AMBER, mono=True)
        f.rect(x + 72, y, 72, 60, PALE, TEAL, 6)
        mid(f, x + 108, y + 40, str(i + 1), 26, bold=True, mono=True)
        f.rect(x + 144, y, 72, 60, 'white', TEAL, 6)
        f.circle(x + 180, y + 30, 6, None, TEAL, TEAL)
        target = xs[i + 1] - 4 if i < 2 else 976
        f.line([(x + 180, y + 30), (target, y + 30)], TEAL, 3, arrow=True)
        back = (xs[i - 1] + 108, y - 4) if i > 0 else (78, y + 2)
        f.curve((x + 36, y), ((x + 36 + back[0]) / 2, y - 92), back, AMBER, 2, arrow=True, dashed=True)
    mid(f, 550, 118, 'lazy back links: forced only by dlbackwards', 20, AMBER, bold=True)
    mid(f, 550, 300, 'strict forward links: the rest of the list, built first', 20, TEAL, bold=True)
    f.text(40, 350, 'The back link stored in cell 2 is the suspension that produces cell 1.', 20)
    f.text(40, 378, 'Forcing it later gives that very cell, not a copy.', 20)
    f.text(40, 416, 'No forward step forces a back link, so the construction terminates.', 21, bold=True)
    return f


# -------------------------------------------------------------- 7.11 elements

def doc_elements():
    f = Figure(8, 'ch8-doc-elements', 690, 'One document, four pipes',
        'The test document drawn as nested groups: an outer group containing the '
        'text Document, a line break and an inner group with First part, a line '
        'break and Second part. Below it, column by column, the nine elements that '
        'gen produces (GBeg, TE, LE, GBeg, TE, LE, TE, GEnd, GEnd), their positions '
        '0, 0, 8, 9, 9, 19, 20, 31, 31 from docpos, the annotations Too_far and '
        'Pos 31 that grends 30 gives the two group beginnings, and the output of '
        'format 30: Document, a newline, First part, a space, Second part.')
    f.text(40, 84, 'test_doc', 21, mono=True, bold=True)
    f.text(152, 84, 'at width 30: the outer group is 31 characters wide, the inner group 22', 21, MUTED)
    widths = [94, 134, 94, 94, 134, 94, 134, 94, 94]
    xs, x = [], 39
    for w in widths:
        xs.append(x)
        x += w + 7
    centre = [a + w / 2 for a, w in zip(xs, widths)]
    # the document as nested groups
    f.rect(xs[0], 104, xs[8] + 94 - xs[0], 104, PALE, TEAL, 10)
    mid(f, centre[0], 163, 'Group', 20, TEAL, bold=True)
    f.rect(xs[3], 116, xs[7] + 94 - xs[3], 80, 'white', TEAL, 10)
    mid(f, centre[3], 163, 'Group', 20, TEAL, bold=True)
    mid(f, centre[7], 163, 'end', 19, MUTED)
    mid(f, centre[8], 163, 'end', 19, MUTED)
    for i, label in [(1, 'Document'), (2, 'Line'), (4, 'First part'), (5, 'Line'), (6, 'Second part')]:
        line = label == 'Line'
        f.rect(xs[i] + 4, 136, widths[i] - 8, 40, WARM if line else 'white', AMBER if line else LINE, 6)
        mid(f, centre[i], 163, label, 19, AMBER if line else INK, mono=True)

    def row(y, name, explanation, cells, marked=()):
        f.text(40, y, name, 20, mono=True, bold=True)
        f.text(40 + 12 * len(name) + 14, y, explanation, 20, MUTED)
        for i, s in enumerate(cells):
            if s is None: continue
            hot = i in marked
            f.rect(xs[i], y + 12, widths[i], 42, WARM if hot else 'white', AMBER if hot else LINE, 6)
            mid(f, centre[i], y + 40, s, 19, bold=hot, mono=True)

    row(244, 'gen', 'the elements, in document order',
        ['GBeg', 'TE', 'LE', 'GBeg', 'TE', 'LE', 'TE', 'GEnd', 'GEnd'])
    row(334, 'docpos', 'each element gets its position in characters',
        ['0', '0', '8', '9', '9', '19', '20', '31', '31'])
    row(424, 'grends 30', 'each GBeg learns where its group ends, or that it is too wide',
        ['Too_far', None, None, 'Pos 31', None, None, None, None, None], marked=(0, 3))
    row(514, 'format 30', 'the strings that are printed',
        [None, 'Document', 'newline', None, 'First part', 'space', 'Second part', None, None],
        marked=(2, 5))
    f.text(40, 628, 'Outer group: 31 - 0 > 30, so it is Too_far and its Line breaks.', 20)
    f.text(40, 658, 'Inner group: it ends at 31 <= 8 + 1 + 30, so it fits and its Line is a space.', 20)
    return f


FIGURES = [stream_demand, sharing_twice, retention, scope_timeline,
           sin_cos_coefficients, sin_cos_lhorner, chain_reaction,
           dllist_links, doc_elements]
