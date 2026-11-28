# Diagrams for Chapter 5. Rendered by scripts/render_figures.py, which supplies
# Figure, the colors and math. Every term and value shown here is established
# by an assertion or a transcript in chapter5/README.md.


def mono(f, x, y, s, size=20, color=None, bold=False, anchor='start'):
    f.text(x, y, s, size, color or INK, anchor, bold, True)


def cw(size):
    """Width of one monospace character."""
    return 0.6 * size


def mark(f, x, y, size, start, end, fill, stroke, pad=2):
    """A box behind characters start..end-1 of monospace text at x; draw it first."""
    f.rect(x + cw(size) * start - pad, y - size - 1,
           cw(size) * (end - start) + 2 * pad, size + 13, fill, stroke, 6)


def down(f, x, y0, y1, color=None, dashed=False):
    f.line([(x, y0), (x, y1)], color or MUTED, 2, True, dashed)


def two_redexes():
    f = Figure(5, 'ch5-two-redexes', 392, 'One term, two redexes, two strategies',
        'The term (λu.I) Ω, where I is λx.x and Ω is (λx.x x) (λx.x x), contains '
        'two redexes: the whole term, and the argument Ω. Normal order reduces '
        'the outer redex and reaches the normal form I in one step, discarding '
        'Ω unevaluated. Call-by-value must reduce the argument first, and Ω '
        'reduces only to Ω, so it returns to the same term forever.')
    mono(f, 40, 84, 'I = λx.x', 22)
    mono(f, 200, 84, 'Ω = (λx.x x) (λx.x x)', 22)
    f.text(520, 84, 'Ω has one redex, and reducing it gives Ω again.', 20, MUTED)
    f.text(550, 138, 'outer redex: the whole term', 20, TEAL, 'middle', True)
    f.rect(410, 150, 280, 100, PALE, TEAL)
    x0 = 550 - cw(36) * 4
    mark(f, x0, 214, 36, 7, 8, WARM, AMBER, 7)
    mono(f, x0, 214, '(λu.I) Ω', 36, bold=True)
    xo = x0 + cw(36) * 7.5
    f.line([(xo, 228), (xo, 276)], AMBER, 2)
    f.text(xo, 300, 'inner redex: Ω itself', 20, AMBER, 'middle', True)
    # normal order, to the left
    f.line([(410, 200), (236, 200)], TEAL, 3, True)
    f.text(323, 186, 'normal order', 20, TEAL, 'middle', True)
    f.text(323, 226, 'outer redex first', 19, MUTED, 'middle')
    f.rect(70, 165, 160, 70, 'white', TEAL)
    mono(f, 150, 212, 'I', 34, bold=True, anchor='middle')
    f.text(150, 262, 'normal form', 20, anchor='middle')
    f.text(150, 288, 'after 1 step', 19, MUTED, 'middle')
    # call-by-value, a loop to the right
    f.line([(690, 178), (880, 178), (880, 226), (698, 226)], AMBER, 3, True)
    f.text(785, 209, 'the same term again', 19, MUTED, 'middle')
    f.text(896, 182, 'call-by-value', 20, AMBER, bold=True)
    f.text(896, 208, 'argument first:', 19)
    mono(f, 896, 234, 'Ω → Ω', 20)
    f.text(40, 356, 'Normal order discards Ω without looking at it. '
           'Call-by-value never gets past it.', 21, bold=True)
    return f


def de_bruijn():
    f = Figure(5, 'ch5-de-bruijn-indices', 624,
        'An index counts the lambdas between a variable and its binder',
        'Two terms, each with an arrow from every variable occurrence to the '
        'lambda that binds it. In λx. λy. x y x both occurrences of x jump over '
        'λy and get index 1, and y jumps over nothing and gets index 0, so the '
        'term is λ. λ. 1 0 1, the value Lam (Lam (App (App (Bound 1, Bound 0), '
        'Bound 1))). In λx. x (λy. x) the first x has index 0 and the second, '
        'under λy, has index 1: Lam (App (Bound 0, Lam (Bound 1))). The same '
        'variable has different indices at different depths, and the names x '
        'and y do not appear in the result.')
    size, x0 = 36, 90
    c = lambda i: x0 + cw(size) * (i + 0.5)
    # first term: λx. λy. x y x
    f.rect(36, 96, 1028, 236, 'white', LINE)
    f.text(130, 128, 'each x jumps over one λ (λy): index 1', 19, TEAL)
    f.curve((c(8), 216), (c(4.5), 148), (c(1), 216), TEAL, 2, True)
    f.curve((c(12), 216), (c(6), 68), (c(0), 216), TEAL, 2, True)
    f.curve((c(10), 262), (c(7), 320), (c(4.5), 262), AMBER, 2, True)
    mono(f, x0, 250, 'λx. λy. x y x', size, bold=True)
    f.text(346, 306, 'y jumps over none: index 0', 19, AMBER)
    f.line([(420, 238), (492, 238)], MUTED, 2, True)
    f.text(520, 150, 'indices instead of names', 20, MUTED)
    mono(f, 520, 196, 'λ. λ. 1 0 1', 34, bold=True)
    mono(f, 520, 242, 'Lam (Lam (App (App (Bound 1, Bound 0),', 20)
    mono(f, 520, 268, '               Bound 1)))', 20)
    # second term: λx. x (λy. x)
    f.rect(36, 348, 1028, 216, 'white', LINE)
    f.text(130, 382, 'the same x: index 0 here, index 1 under λy', 19, TEAL)
    f.curve((c(4), 466), (c(2.5), 424), (c(1), 466), TEAL, 2, True)
    f.curve((c(11), 466), (c(5.5), 352), (c(0), 466), TEAL, 2, True)
    mono(f, x0, 500, 'λx. x (λy. x)', size, bold=True)
    f.text(x0, 540, 'no λ in between: 0        λy in between: 1', 19, MUTED)
    f.line([(420, 488), (492, 488)], MUTED, 2, True)
    f.text(520, 406, 'one variable, two indices', 20, MUTED)
    mono(f, 520, 452, 'λ. 0 (λ. 1)', 34, bold=True)
    mono(f, 520, 498, 'Lam (App (Bound 0, Lam (Bound 1)))', 20)
    f.text(40, 600, 'Renaming x or y on the left changes nothing on the right.', 21,
           bold=True)
    return f


def term_notations():
    f = Figure(5, 'ch5-term-notations', 586, 'Three notations, one term',
        'Two ways to write the term λx y. x (y x) lead to the same value. '
        'With OCaml binders, lam2 (fun x y -> x $ (y $ x)); as text, read '
        '"fun x y -> x (y x)". Both compute the indices and give the data '
        'Lam (Lam (App (Bound 1, App (Bound 0, Bound 1)))). show turns that '
        'data back into text, choosing its own names: "fun a b -> a (b a)". '
        'Reading that text with read gives the same data again. The names x '
        'and y are not stored anywhere.')
    f.text(40, 84, 'Two ways to write it, one way to print it', 21, MUTED)
    # the two ways in
    f.rect(36, 108, 500, 100, 'white', TEAL)
    f.text(56, 140, 'OCaml binders', 20, TEAL, bold=True)
    mono(f, 56, 182, 'lam2 (fun x y -> x $ (y $ x))', 21)
    f.rect(564, 108, 500, 100, 'white', TEAL)
    f.text(584, 140, 'text', 20, TEAL, bold=True)
    mono(f, 584, 182, 'read "fun x y -> x (y x)"', 21)
    down(f, 286, 208, 290, TEAL)
    f.text(300, 258, 'computes the indices', 19, MUTED)
    down(f, 814, 208, 290, TEAL)
    f.text(828, 258, 'computes the indices', 19, MUTED)
    # the data
    f.rect(120, 292, 860, 76, PALE, TEAL)
    mono(f, 550, 340, 'Lam (Lam (App (Bound 1, App (Bound 0, Bound 1))))',
         21, bold=True, anchor='middle')
    # out and back in
    down(f, 400, 368, 452, AMBER)
    mono(f, 386, 418, 'show', 21, AMBER, True, 'end')
    f.text(386, 444, 'invents names', 19, MUTED, 'end')
    f.line([(700, 452), (700, 370)], TEAL, 2, True)
    mono(f, 714, 418, 'read', 21, TEAL, True)
    f.text(714, 444, 'the same term back', 19, MUTED)
    f.rect(300, 454, 500, 64, WARM, AMBER)
    mono(f, 550, 496, '"fun a b -> a (b a)"', 23, bold=True, anchor='middle')
    f.text(40, 560, 'The names x and y are not stored: show picks a and b.',
           21, bold=True)
    return f


def pair_numeral():
    f = Figure(5, 'ch5-pair-numeral', 486, 'The pair-encoded number three',
        'encode_pnat 3 drawn as a chain of three pairs. The first component of '
        'each pair is c_false; the second component is the next smaller number; '
        'the chain ends in the identity function λx.x, which is zero. '
        'pn_is_zero applies a number to c_true: a pair answers with its first '
        'component c_false, and zero, being the identity, answers c_true. '
        'pn_pred applies a number to c_false, which selects the second '
        'component, the predecessor; on zero it returns c_false, which is not '
        'a number.')
    mono(f, 40, 84, 'c_pair m n = λx. x m n', 21)
    mono(f, 400, 84, 'pn_succ n = c_pair c_false n', 21)
    mono(f, 830, 84, 'pn0 = λx.x', 21)
    names = ['three', 'two', 'one']
    for i in range(3):
        x = 70 + i * 250
        f.text(x, 150, names[i], 21, bold=True)
        f.rect(x, 164, 130, 58, WARM, AMBER, 8)
        mono(f, x + 65, 200, 'c_false', 20, anchor='middle')
        f.rect(x + 130, 164, 58, 58, 'white', TEAL, 8)
        f.circle(x + 159, 193, 6, None, TEAL, TEAL)
        f.line([(x + 159, 193), (x + 244, 193)], TEAL, 3, True)
    f.text(820, 150, 'zero', 21, bold=True)
    f.rect(820, 164, 150, 58, PALE, TEAL, 8)
    mono(f, 895, 201, 'λx.x', 23, bold=True, anchor='middle')
    f.text(135, 248, 'first component', 19, MUTED, 'middle')
    f.text(260, 248, 'second', 19, MUTED, 'start')
    for x, title, lines in [
            (36, 'pn_is_zero n = n c_true',
             ['A pair hands c_true its two components,',
              'and c_true keeps the first: c_false.',
              'Zero is the identity: it returns c_true.']),
            (564, 'pn_pred n = n c_false',
             ['c_false keeps the second component:',
              'follow one arrow to the right.',
              'On zero the result is c_false: not a number.'])]:
        f.rect(x, 286, 500, 164, 'white', LINE)
        mono(f, x + 20, 322, title, 21, bold=True)
        for k, s in enumerate(lines):
            f.text(x + 20, 360 + 30 * k, s, 20)
    return f


def fbox(f, x, y, fill='white', stroke=None):
    f.rect(x, y, 44, 44, fill, stroke or TEAL, 7)
    mono(f, x + 22, y + 30, 'f', 23, bold=True, anchor='middle')


def run(f, x, y, n):
    """n boxes of f in a row, joined by arrows; returns the right end."""
    for i in range(n):
        fbox(f, x + i * 64, y)
        if i:
            f.line([(x + i * 64 - 20, y + 22), (x + i * 64 - 2, y + 22)], TEAL, 2, True)
    return x + n * 64 - 20


def church_arithmetic():
    f = Figure(5, 'ch5-church-arithmetic', 560, 'Church numerals: adding and multiplying repetitions',
        'Three pipelines that start from x and pass through boxes labelled f. '
        'cn3 f x passes x through three boxes and gives f (f (f x)). '
        'cn_add cn2 cn3 f x is cn2 f (cn3 f x): x passes through the three '
        'boxes of cn3 first and then through two more, five applications in '
        'all. cn_mult cn2 cn3 f x is cn2 (cn3 f) x: the block of three boxes, '
        'cn3 f, is itself repeated twice, six applications in all.')
    mono(f, 40, 84, 'cn3 = λf x. f (f (f x))', 21)
    f.text(360, 84, 'A numeral takes f and x, and applies f to x that many times.', 20, MUTED)
    # cn3
    mono(f, 40, 152, 'cn3 f x', 21, bold=True)
    mono(f, 330, 153, 'x', 23, bold=True)
    f.line([(350, 146), (376, 146)], TEAL, 2, True)
    end = run(f, 380, 124, 3)
    f.line([(end + 6, 146), (end + 40, 146)], TEAL, 2, True)
    mono(f, end + 52, 153, 'f (f (f x))', 21)
    # addition
    f.rect(36, 196, 1028, 148, 'white', LINE)
    mono(f, 56, 256, 'cn_add cn2 cn3 f x', 21, bold=True)
    mono(f, 56, 286, '= cn2 f (cn3 f x)', 19, MUTED)
    f.rect(370, 222, 192, 64, PALE, TEAL, 10)
    f.rect(578, 222, 128, 64, WARM, AMBER, 10)
    mono(f, 330, 261, 'x', 23, bold=True)
    f.line([(350, 254), (376, 254)], TEAL, 2, True)
    end = run(f, 380, 232, 3)
    f.line([(end + 2, 254), (586, 254)], TEAL, 2, True)
    end = run(f, 588, 232, 2)
    f.line([(end + 12, 254), (end + 52, 254)], TEAL, 2, True)
    f.text(end + 66, 261, '5 applications', 21, bold=True)
    f.text(466, 318, 'cn3 f x: three first', 19, TEAL, 'middle')
    f.text(642, 318, 'cn2 f: two more', 19, AMBER, 'middle')
    # multiplication
    f.rect(36, 360, 1028, 148, 'white', LINE)
    mono(f, 56, 420, 'cn_mult cn2 cn3 f x', 21, bold=True)
    mono(f, 56, 450, '= cn2 (cn3 f) x', 19, MUTED)
    f.rect(370, 386, 192, 64, PALE, TEAL, 10)
    f.rect(590, 386, 192, 64, PALE, TEAL, 10)
    mono(f, 330, 425, 'x', 23, bold=True)
    f.line([(350, 418), (376, 418)], TEAL, 2, True)
    end = run(f, 380, 396, 3)
    f.line([(end + 2, 418), (598, 418)], TEAL, 2, True)
    end = run(f, 600, 396, 3)
    f.line([(end + 12, 418), (end + 52, 418)], TEAL, 2, True)
    f.text(end + 66, 425, '6 applications', 21, bold=True)
    f.text(466, 482, 'cn3 f', 19, TEAL, 'middle')
    f.text(686, 482, 'cn3 f again', 19, TEAL, 'middle')
    f.text(40, 540, 'Addition joins two runs of f. Multiplication repeats a whole run.',
           21, bold=True)
    return f


def predecessor_chain():
    f = Figure(5, 'ch5-predecessor-chain', 612, 'Kleene\'s predecessor at work: cn_pred cn3 f x',
        'cn_pred cn3 f x is s (s (s z)) id, drawn as three nested boxes, one '
        'per link s, around a core z. Each link receives an argument h from '
        'outside, passes f to the chain inside it, and applies h to what comes '
        'back. The outer link receives id; the middle and inner links receive '
        'f; z ignores its argument and returns x. Coming back out, the inner '
        'link returns f x, the middle link returns f (f x), and the outer '
        'link applies id and returns f (f x): two applications of f, one fewer '
        'than three.')
    mono(f, 40, 84, 's = λg h. h (g f)', 21, bold=True)
    f.text(280, 84, 'pass f to the inner chain g, then apply h to what comes back', 20)
    mono(f, 40, 114, 'z = λ_. x', 21, bold=True)
    f.text(280, 114, 'ignore the argument', 20)
    mono(f, 560, 114, 'cn3 s z id = s (s (s z)) id', 21)
    y = 362
    boxes = [(150, 140, 800, 372, 'outer link s: its h is id'),
             (264, 210, 572, 256, 'middle link s: its h is f'),
             (378, 280, 344, 160, 'inner link s: its h is f')]
    for i, (x, top, w, h, label) in enumerate(boxes):
        f.rect(x, top, w, h, ['white', PALE, 'white'][i], TEAL)
        f.text(x + 18, top + 32, label, 20, TEAL, bold=True)
    f.rect(480, 327, 140, 70, WARM, AMBER)
    mono(f, 550, 357, 'z', 23, bold=True, anchor='middle')
    f.text(550, 384, 'returns x', 19, anchor='middle')
    # what each link is given
    for x0, x1, label in [(48, 146, 'id'), (166, 260, 'f'), (280, 374, 'f'), (394, 476, 'f')]:
        f.line([(x0, y), (x1, y)], INK, 2, True)
        mono(f, (x0 + x1) / 2, y - 10, label, 21, bold=True, anchor='middle')
    f.text(97, y + 26, 'given', 19, MUTED, 'middle')
    # what each returns
    for x0, x1, label in [(624, 706, 'x'), (726, 820, 'f x'), (840, 934, 'f (f x)'),
                          (954, 1052, 'f (f x)')]:
        f.line([(x0, y), (x1, y)], AMBER, 3, True)
        mono(f, (x0 + x1) / 2, y - 10, label, 19, bold=True, anchor='middle')
    f.text(672, y + 28, 'apply f', 19, MUTED, 'middle')
    f.text(779, y + 28, 'apply f', 19, MUTED, 'middle')
    f.text(893, y + 28, 'apply id', 19, MUTED, 'middle')
    f.text(1003, y + 28, 'result', 19, MUTED, 'middle')
    f.text(40, 552, 'Three links given f would return f (f (f x)). The outer link is given id '
           'instead,', 21)
    f.text(40, 584, 'so one application is missing: f (f x), the numeral two.', 21, bold=True)
    return f


def fixpoint_by_value():
    f = Figure(5, 'ch5-fixpoint-by-value', 590,
        'Call-by-value: Y unfolds forever, fix stops at a function',
        'Two reduction sequences under call-by-value. On the left, Y F reduces '
        'to W W and then to F (W W), where W is λx. F (x x). The argument W W '
        'must become a value before F is applied, but W W reduces to F (W W) '
        'again, giving F (F (W W)) and so on without end; F is never applied. '
        'On the right, fix F reduces to V V and then to λx. F (V V) x, where V '
        'is λf x. F (f f) x. That is a function, hence a value, and evaluation '
        'stops with V V waiting inside it. When an argument v arrives, F is '
        'applied to the value λx. F (V V) x and to v, and the body of F decides '
        'what happens next.')
    for left, head, where in [(36, 'Y F', 'W = λx. F (x x)'),
                              (564, 'fix F', 'V = λf x. F (f f) x')]:
        f.rect(left, 100, 500, 420, 'white', LINE)
        mono(f, left + 20, 138, head, 24, bold=True)
        f.text(left + 130, 138, 'where', 19, MUTED)
        mono(f, left + 190, 138, where, 20)
    # left column
    x, size = 66, 23
    rows = [(196, 'Y F', None), (266, 'W W', None), (336, 'F (W W)', (3, 6)),
            (406, 'F (F (W W))', (6, 9))]
    for y, s, hi in rows:
        if hi: mark(f, x, y, size, hi[0], hi[1], WARM, AMBER)
        mono(f, x, y, s, size, bold=True)
    for y in [208, 278, 348, 418]:
        down(f, x + 20, y, y + 32)
    mono(f, x, 484, '...', size, bold=True)
    f.text(290, 322, 'argument first, but', 19)
    f.text(290, 346, 'W W is not a value', 19)
    f.text(290, 398, 'the same redex again,', 19)
    f.text(290, 422, 'one F further in', 19)
    f.text(290, 484, 'F is never applied.', 20, AMBER, bold=True)
    # right column
    x = 594
    mono(f, x, 196, 'fix F', size, bold=True)
    mono(f, x, 266, 'V V', size, bold=True)
    down(f, x + 20, 208, 240)
    down(f, x + 20, 278, 306)
    f.rect(x - 12, 310, 226, 44, PALE, TEAL, 8, 3)
    mono(f, x, 340, 'λx. F (V V) x', size, bold=True)
    f.text(836, 326, 'a function is a value:', 19)
    f.text(836, 350, 'evaluation stops', 19, TEAL, bold=True)
    f.text(x, 388, 'V V waits inside until an argument v arrives:', 19, MUTED)
    down(f, x + 20, 398, 428, MUTED, True)
    mono(f, x, 456, 'F (λx. F (V V) x) v', size, bold=True)
    f.text(x, 496, 'F is applied to values.', 20, TEAL, bold=True)
    f.text(40, 558, 'The extra λx turns the recursive call into a value. '
           'Y has no such wrapper.', 21, bold=True)
    return f


def scott_tree():
    f = Figure(5, 'ch5-scott-tree', 540, 'A Scott-encoded tree and the sum addtree computes',
        'The tree node (node (leaf 3) (leaf 7)) (leaf 1) drawn with its numbers '
        'at the leaves. Beside each inner node is the sum addtree returns '
        'there: 10 for the left subtree and 11 for the whole tree. On the '
        'right are the encodings: leaf n is λx y. x n and gives its number to '
        'the first argument; node l r is λx y. y l r and gives its two '
        'subtrees to the second argument. addtree applies the tree to two '
        'branches: λn. n for a leaf, and λl r. cn_add (addtree l) (addtree r) '
        'for a node. The tree itself selects the branch.')
    mono(f, 40, 84, 'tree = node (node (leaf 3) (leaf 7)) (leaf 1)', 21)
    f.text(640, 84, 'The numbers are Church numerals.', 20, MUTED)
    root, left, right, l3, l7 = (236, 150), (146, 260), (336, 260), (76, 370), (216, 370)
    for a, b in [(root, left), (root, right), (left, l3), (left, l7)]:
        f.line([a, b], MUTED, 2)
    for (x, y) in [root, left]:
        f.rect(x - 44, y - 24, 88, 48, PALE, TEAL, 9)
        mono(f, x, y + 7, 'node', 21, bold=True, anchor='middle')
    for (x, y), n in [(right, 1), (l3, 3), (l7, 7)]:
        f.rect(x - 50, y - 24, 100, 48, 'white', AMBER, 9)
        mono(f, x, y + 7, f'leaf {n}', 21, bold=True, anchor='middle')
    f.text(root[0] + 56, root[1] - 4, 'sum 11', 20, AMBER, bold=True)
    f.text(left[0] - 56, left[1] - 4, 'sum 10', 20, AMBER, 'end', True)
    f.text(40, 436, 'Beside each node: what addtree', 19, MUTED)
    f.text(40, 460, 'returns for that subtree.', 19, MUTED)
    x = 440
    f.rect(x, 108, 624, 92, 'white', LINE)
    mono(f, x + 20, 144, 'leaf n = λx y. x n', 21, bold=True)
    f.text(x + 20, 178, 'gives its number to the first argument', 20)
    f.rect(x, 214, 624, 92, 'white', LINE)
    mono(f, x + 20, 250, 'node l r = λx y. y l r', 21, bold=True)
    f.text(x + 20, 284, 'gives its two subtrees to the second argument', 20)
    f.rect(x, 320, 624, 164, PALE, TEAL)
    mono(f, x + 20, 356, 'addtree t =', 21, bold=True)
    mono(f, x + 20, 388, '  t (λn. n)', 20, bold=True)
    f.text(x + 240, 388, 'for a leaf: its number', 19, MUTED)
    mono(f, x + 20, 420, '    (λl r. cn_add (addtree l) (addtree r))', 20, bold=True)
    f.text(x + 68, 456, 'for a node: add the sums of the two subtrees', 19, MUTED)
    f.text(40, 518, 'The tree selects the branch: using a Scott-encoded value is a '
           'one-level match.', 21, bold=True)
    return f


def guarded_branches():
    f = Figure(5, 'ch5-guarded-branches', 600, 'A conditional under call-by-value, when m is zero',
        'Two versions of the conditional inside pn_add, evaluated by value '
        'when m is zero, so that the condition is c_true. Unguarded, the three '
        'arguments are c_true, n, and pn_succ (f (pn_pred m) n). All arguments '
        'are evaluated before the boolean can select, and the third one calls '
        'f, which meets the same conditional again: evaluation never returns. '
        'Guarded, the branches are λ_. n and λ_. pn_succ (f (pn_pred m) n). '
        'Both are functions and therefore already values; c_true selects the '
        'first, which is applied to the identity and returns n. The function '
        'containing the recursive call is never applied.')
    mono(f, 40, 84, 'if_then_else (pn_is_zero m) then-branch else-branch', 21)
    f.text(720, 84, 'With m zero, the condition is c_true.', 20, MUTED)
    for left, guarded in [(36, False), (564, True)]:
        f.rect(left, 104, 500, 440, 'white', LINE)
        f.text(left + 20, 140, 'Guarded' if guarded else 'Unguarded', 24, bold=True)
        x = left + 20
        # condition
        f.text(x, 178, 'condition', 19, MUTED)
        f.rect(x, 186, 330, 46, 'white', LINE, 8)
        mono(f, x + 14, 216, 'c_true', 20, bold=True)
        # then
        f.text(x, 262, 'then-branch', 19, MUTED)
        f.rect(x, 270, 330, 46, PALE if guarded else 'white', TEAL if guarded else LINE,
               8, 3 if guarded else 2)
        mono(f, x + 14, 300, 'λ_. n' if guarded else 'n', 20, bold=True)
        # else
        f.text(x, 346, 'else-branch', 19, MUTED)
        f.rect(x, 354, 380, 46, PALE if guarded else WARM, TEAL if guarded else AMBER,
               8, 3 if guarded else 2)
        mono(f, x + 14, 384, ('λ_. ' if guarded else '') + 'pn_succ (f (pn_pred m) n)',
             20, bold=True)
        if guarded:
            f.text(x + 346, 290, 'a function:', 19)
            f.text(x + 346, 314, 'a value', 19)
            f.text(x, 428, 'A function too: f is not called.', 19)
            f.line([(x + 180, 232), (x + 180, 266)], TEAL, 3, True)
            f.text(x + 196, 256, 'selects', 19, TEAL, bold=True)
            mono(f, x, 478, '(λ_. n) identity → n', 21, bold=True)
            f.text(x, 520, 'Returns n.', 21, TEAL, bold=True)
        else:
            f.text(x, 428, 'Evaluated before c_true can select:', 19)
            f.text(x, 454, 'f runs the conditional again, with', 19)
            f.text(x, 480, 'another else-branch to evaluate first.', 19)
            f.line([(x + 400, 377), (x + 446, 377), (x + 446, 163), (x + 150, 163)],
                   AMBER, 3, True)
            f.text(x + 436, 150, 'the same conditional again', 19, AMBER, 'end', True)
            f.text(x, 520, 'Never returns.', 21, AMBER, bold=True)
    f.text(40, 578, 'A boolean selects between values. Wrapping a branch in a function '
           'makes it a value.', 21, bold=True)
    return f


FIGURES = [two_redexes, de_bruijn, term_notations, pair_numeral, church_arithmetic,
           predecessor_chain, fixpoint_by_value, scott_tree, guarded_branches]
