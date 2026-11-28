# Diagrams for Chapter 5. Rendered by scripts/render_figures.py, which supplies
# Figure, the colors and math. Labels that contain subscript digits are set in
# a plain sans font, so they are never asked to be bold or monospace.


def pill(f, cx, y, s, w, h=42):
    """An equation in an amber box centered at cx."""
    f.rect(cx - w / 2, y, w, h, WARM, AMBER, 10)
    f.text(cx, y + h / 2 + 7, s, 21, anchor='middle')


def expr_node(f, cx, y, expr, typ, w, h=76):
    """A syntax-tree node: the expression and the type asked of it."""
    f.rect(cx - w / 2, y, w, h, 'white', TEAL, 10)
    f.text(cx, y + 31, expr, 22, anchor='middle', bold=True, mono=True)
    f.text(cx, y + 61, typ, 21, TEAL, anchor='middle')


def twice_inference():
    f = Figure(5, 'ch5-twice-inference', 770, 'Collecting equations for twice',
        'The syntax tree of fun f -> fun x -> f (f x). The root is asked to have '
        'type beta0 and contributes beta0 = beta1 -> gamma1, where f : beta1. The '
        'inner function has type gamma1 and contributes gamma1 = beta2 -> gamma2, '
        'where x : beta2. The application f (f x) has type gamma2; its function '
        'part f is asked for gamma3 -> gamma2, giving beta1 = gamma3 -> gamma2, '
        'and its argument f x is asked for gamma3. In f x, f is asked for '
        'gamma4 -> gamma3, giving beta1 = gamma4 -> gamma3, and x is asked for '
        'gamma4, giving beta2 = gamma4. The two equations for beta1 force '
        'gamma2, gamma3 and gamma4 to be one unknown alpha, so beta0 is '
        '(alpha -> alpha) -> alpha -> alpha.')
    f.text(40, 84, 'Each node shows the type asked of it. '
           'Amber boxes are the equations it contributes.', 21)
    # edges first, so that the boxes cover their ends
    for a, b in [((250, 172), (250, 216)), ((250, 292), (250, 336)),
                 ((250, 412), (140, 470)), ((250, 412), (400, 470)),
                 ((400, 546), (300, 616)), ((400, 546), (510, 616)),
                 ((400, 134), (430, 134)), ((400, 254), (430, 254)),
                 ((140, 546), (140, 560)), ((300, 692), (300, 706)),
                 ((510, 692), (510, 706))]:
        f.line([a, b], MUTED, 2)
    expr_node(f, 250, 96, 'fun f -> ...', ': β₀', 300)
    expr_node(f, 250, 216, 'fun x -> ...', ': γ₁', 300)
    expr_node(f, 250, 336, 'f (f x)', ': γ₂', 300)
    expr_node(f, 140, 470, 'f', ': γ₃ → γ₂', 180)
    expr_node(f, 400, 470, 'f x', ': γ₃', 200)
    expr_node(f, 300, 616, 'f', ': γ₄ → γ₃', 180)
    expr_node(f, 510, 616, 'x', ': γ₄', 150)
    pill(f, 530, 113, 'β₀ = β₁ → γ₁', 200)
    pill(f, 530, 233, 'γ₁ = β₂ → γ₂', 200)
    pill(f, 140, 560, 'β₁ = γ₃ → γ₂', 196)
    pill(f, 300, 706, 'β₁ = γ₄ → γ₃', 196)
    pill(f, 510, 706, 'β₂ = γ₄', 140)
    f.text(262, 201, 'below here, f : β₁', 19, MUTED)
    f.text(262, 321, 'below here, x : β₂', 19, MUTED)
    f.text(420, 368, 'the argument f x gets', 19, MUTED)
    f.text(420, 392, 'the fresh unknown γ₃', 19, MUTED)
    f.text(516, 500, 'the argument', 19, MUTED)
    f.text(516, 524, 'x gets γ₄', 19, MUTED)
    f.rect(676, 96, 388, 100, 'white', LINE)
    f.text(696, 130, 'twice is the function', 21)
    f.text(696, 168, 'fun f -> fun x -> f (f x)', 22, bold=True, mono=True)
    f.rect(676, 216, 388, 428, 'white', LINE)
    f.text(696, 252, 'Solving', 23, bold=True)
    for i, (indent, s) in enumerate([
            (0, 'Two equations mention β₁:'), (1, 'γ₃ → γ₂ = γ₄ → γ₃'),
            (0, 'so γ₃ = γ₄ and γ₂ = γ₃.'), (0, 'Call that one unknown α.'),
            (1, 'β₂ = α'), (1, 'β₁ = α → α'), (1, 'γ₁ = β₂ → γ₂ = α → α'),
            (1, 'β₀ = β₁ → γ₁'), (2, '= (α → α) → α → α')]):
        f.text(696 + 26 * indent + (12 if indent == 2 else 0), 292 + 40 * i, s, 21)
    f.rect(676, 662, 388, 86, PALE, TEAL)
    f.text(696, 696, 'OCaml prints α as \'a:', 21)
    f.text(696, 730, "('a -> 'a) -> 'a -> 'a", 22, bold=True, mono=True)
    return f


def seq_binary():
    f = Figure(5, 'ch5-seq-binary', 640,
        'A sequence is a binary number with elements attached',
        'The value example drawn as four rows, one per constructor. One with '
        'chunk size 1 holds element 0. One with chunk size 2 holds the pair '
        '(1,2). Zero with chunk size 4 holds nothing. One with chunk size 8 '
        'holds ((3,4),(5,6)),((7,8),(9,10)), followed by Nil. Bars under the '
        'elements show the nested pairs. Each element equals its index. Read '
        'as binary digits, least significant first, the constructors are '
        '1, 1, 0, 1, so the sequence has 1 + 2 + 0 + 8 = 11 elements.')
    f.text(40, 84, 'example = One (0, One ((1,2), Zero (One ((((3,4),(5,6)), '
           '((7,8),(9,10))), Nil))))', 19, mono=True)
    f.text(58, 126, 'constructor', 20, MUTED)
    f.text(236, 126, 'digit × chunk size', 20, MUTED)
    f.text(470, 126, 'elements (each one equals its index)', 20, MUTED)
    rows = [('One', 1, [0]), ('One', 1, [1, 2]), ('Zero', 0, []),
            ('One', 1, list(range(3, 11)))]
    for level, (ctor, digit, elems) in enumerate(rows):
        y, size = 140 + level * 100, 2 ** level
        f.rect(36, y, 1028, 88, 'white', LINE, 10, 1)
        f.text(58, y + 50, ctor, 24, bold=True, mono=True)
        f.text(250, y + 50, f'{digit} × {size}', 24, mono=True)
        if level == 3:
            f.text(58, y + 76, 'then Nil', 19, MUTED, mono=True)
        if not elems:
            x0, x1 = 470, 470 + 4 * 62 - 6
            f.line([(x0, y + 12), (x1, y + 12), (x1, y + 54), (x0, y + 54),
                    (x0, y + 12)], MUTED, 2, False, True)
            f.text((x0 + x1) / 2, y + 40, 'no chunk of size 4', 20, MUTED,
                   anchor='middle')
            continue
        for i, v in enumerate(elems):
            x = 470 + i * 62
            f.rect(x, y + 12, 56, 42, PALE, TEAL, 6)
            f.text(x + 28, y + 41, v, 22, anchor='middle', mono=True)
        for j in range(level):          # bars: pairs, pairs of pairs, ...
            group = 2 ** (j + 1)
            for g in range(size // group):
                x = 470 + g * group * 62
                f.line([(x + 4, y + 62 + 8 * j),
                        (x + group * 62 - 10, y + 62 + 8 * j)], TEAL, 3)
    f.rect(36, 548, 1028, 64, WARM, AMBER, 10)
    f.text(58, 588, 'Digits, least significant first: 1 1 0 1. '
           'Length: 1 + 2 + 0 + 8 = 11.', 23, bold=True)
    return f


def corner(f, x, y, general, example, w=330, h=112):
    f.rect(x, y, w, h, 'white', TEAL)
    f.text(x + w / 2, y + 42, general, 22, anchor='middle', bold=True, mono=True)
    f.text(x + w / 2, y + 88, example, 30, TEAL, anchor='middle', bold=True, mono=True)


def remainder_square():
    f = Figure(5, 'ch5-remainder-homomorphism', 570,
        'The remainder map commutes with addition',
        'A square of four boxes for p = 5 and h n = n mod p. Top left: two '
        'natural numbers m and n, here 7 and 9. Going right adds them: 16. '
        'Going down from there applies h: 1. Going down first applies h to '
        'both numbers, giving 2 and 4, and going right from there adds them '
        'modulo 5 with add_p: again 1. Both routes end at the same number, '
        'which is what it means for h to be a homomorphism for addition.')
    f.text(40, 84, 'p = 5 and h n = n mod p. Start at the top left and take '
           'either route to the bottom right.', 21)
    corner(f, 90, 112, 'm, n', '7, 9')
    corner(f, 680, 112, 'm + n', '16')
    corner(f, 90, 368, 'h m, h n', '2, 4')
    corner(f, 680, 368, 'add_p (h m) (h n)', '1')
    f.line([(420, 168), (672, 168)], TEAL, 3, True)
    f.line([(420, 424), (672, 424)], TEAL, 3, True)
    f.line([(255, 224), (255, 360)], AMBER, 3, True)
    f.line([(845, 224), (845, 360)], AMBER, 3, True)
    f.text(550, 152, '7 + 9 = 16', 21, anchor='middle', mono=True)
    f.text(550, 196, 'add in N', 20, MUTED, anchor='middle')
    f.text(550, 408, 'add_p 2 4 = 1', 21, anchor='middle', mono=True)
    f.text(550, 452, 'add modulo 5', 20, MUTED, anchor='middle')
    f.text(272, 286, 'h 7 = 2, h 9 = 4', 21, mono=True)
    f.text(272, 314, 'apply h to both', 20, MUTED)
    f.text(828, 286, 'h 16 = 1', 21, anchor='end', mono=True)
    f.text(828, 314, 'apply h', 20, MUTED, anchor='end')
    f.rect(36, 500, 1028, 50, WARM, AMBER, 10)
    f.text(58, 533, 'The same square holds for mul_p: '
           'h (7 * 9) = h 63 = 3 = mul_p 2 4.', 21)
    return f


def key_node(f, x, y, key, fill='white', stroke=TEAL):
    f.circle(x, y, 26, None, fill, stroke)
    f.text(x, y + 8, key, 24, anchor='middle', bold=True, mono=True)


def bst_remove():
    f = Figure(5, 'ch5-bst-remove', 490, 'Removing a node with two subtrees',
        'Two search trees of keys. Before: root 5 with left child 3 and right '
        'child 7; 3 has left child 2 and no right child. The node 3 is the '
        'rightmost node of the left subtree of 5. After remove 5: root 3 with '
        'left child 2 and right child 7. The key 3 has replaced 5 at the root, '
        'and 2, the left child of 3, has taken the place of 3.')
    f.text(40, 84, 'Keys inserted in the order 5, 3, 2, 7; then remove 5. '
           'Values are not shown.', 21)
    for left, title in [(36, 'Before'), (624, 'After remove 5')]:
        f.rect(left, 108, 440, 356, 'white', LINE)
        f.text(left + 22, 144, title, 23, bold=True)
    f.line([(488, 285), (612, 285)], TEAL, 3, True)
    f.text(550, 268, 'remove 5', 21, anchor='middle', mono=True)
    # before
    for a, b in [((256, 196), (166, 276)), ((256, 196), (346, 276)),
                 ((166, 276), (96, 356))]:
        f.line([a, b], MUTED, 2)
    f.line([(166, 276), (222, 340)], MUTED, 2, False, True)
    f.text(232, 364, 'Empty', 19, MUTED, anchor='middle')
    key_node(f, 256, 196, '5', WARM, AMBER)
    key_node(f, 166, 276, '3', PALE, TEAL)
    key_node(f, 346, 276, '7')
    key_node(f, 96, 356, '2', PALE, TEAL)
    f.text(296, 190, 'to be removed', 19, AMBER)
    f.text(58, 412, '3: the rightmost node to the left of 5', 20)
    f.text(58, 442, '2: the left child of 3', 20)
    # after
    for a, b in [((844, 196), (754, 276)), ((844, 196), (934, 276))]:
        f.line([a, b], MUTED, 2)
    key_node(f, 844, 196, '3', PALE, TEAL)
    key_node(f, 754, 276, '2', PALE, TEAL)
    key_node(f, 934, 276, '7')
    f.text(646, 412, '3 has replaced 5 at the root', 20)
    f.text(646, 442, '2 has taken the place of 3', 20)
    return f


def node234(f, cx, y, keys, fills=None, w=42, h=44):
    """A 2-3-4 node as adjacent key cells; returns the child attachment points."""
    x0 = cx - w * len(keys) / 2
    for i, k in enumerate(keys):
        fill, stroke = (fills or {}).get(k, ('white', TEAL))
        f.rect(x0 + i * w, y, w, h, fill, stroke, 5)
        f.text(x0 + i * w + w / 2, y + 30, k, 20, anchor='middle', bold=True, mono=True)
    return [(x0 + i * w, y + h) for i in range(len(keys) + 1)]


def tree234(f, cx, y, root, leaves, fills, gap=24, w=42):
    """A two-level 2-3-4 tree centered at cx."""
    total = sum(len(l) * w for l in leaves) + gap * (len(leaves) - 1)
    width = len(root) * w
    attach = [(cx - width / 2 + i * w, y + 44) for i in range(len(root) + 1)]
    x, centers = cx - total / 2, []
    for l in leaves:
        centers.append(x + len(l) * w / 2)
        x += len(l) * w + gap
    for a, c in zip(attach, centers):
        f.line([a, (c, y + 120)], MUTED, 2)
    node234(f, cx, y, root, fills)
    for l, c in zip(leaves, centers):
        node234(f, c, y + 120, l, fills)


def insert_234():
    f = Figure(5, 'ch5-234-insert', 470, 'Inserting 25 into a 2-3-4 tree',
        'Three stages. First: root with keys 10 and 20 and three children: 5, '
        '17, and the full node 22 24 29. Second: the full node is split; 24 '
        'has moved into the root, which now holds 10 20 24, and 22 and 29 are '
        'separate children. Third: 25 is added to the node of 29, giving '
        '25 29. In all three stages every leaf is at the same depth.')
    f.text(40, 84, '25 belongs between 24 and 29, in a node that is already full.', 21)
    full, up, new = (WARM, AMBER), (WARM, AMBER), (PALE, TEAL)
    panels = [
        ('1. Before', ['10', '20'], [['5'], ['17'], ['22', '24', '29']],
         {'22': full, '24': full, '29': full},
         ['The node for 25 is full:', 'it already has three keys.']),
        ('2. Split the full node', ['10', '20', '24'], [['5'], ['17'], ['22'], ['29']],
         {'24': up}, ['24 moves up into the root;', '22 and 29 become 2-nodes.']),
        ('3. Insert 25', ['10', '20', '24'], [['5'], ['17'], ['22'], ['25', '29']],
         {'25': new}, ['Now 25 fits beside 29.', 'All leaves are still level.']),
    ]
    for i, (title, root, leaves, fills, notes) in enumerate(panels):
        left = 36 + i * 354
        f.rect(left, 108, 320, 336, 'white', LINE)
        f.text(left + 18, 143, title, 22, bold=True)
        tree234(f, left + 160, 172, root, leaves, fills)
        for j, s in enumerate(notes):
            f.text(left + 18, 386 + 28 * j, s, 20)
        if i < 2:
            f.line([(left + 324, 276), (left + 350, 276)], TEAL, 3, True)
    return f


def rb_node(f, x, y, label, black, r=22):
    """Black nodes are dark with a white letter; red nodes are light."""
    if black:
        f.circle(x, y, r, None, INK, INK)
        f.text(x, y + 8, label, 23, 'white', anchor='middle', bold=True, mono=True)
    else:
        f.circle(x, y, r, None, WARM, AMBER)
        f.text(x, y + 8, label, 23, AMBER, anchor='middle', bold=True, mono=True)


def subtree(f, x, y, label):
    f.rect(x - 16, y - 16, 32, 32, 'white', LINE, 6)
    f.text(x, y + 7, label, 20, anchor='middle', mono=True)


def rb_tree(f, tree, x, y, spreads, dy=62):
    """tree is (color, left, key, right) or the name of a subtree."""
    nodes, edges = [], []

    def place(t, x, y, depth):
        nodes.append((t, x, y))
        if isinstance(t, tuple):
            s = spreads[depth]
            for child, cx in ((t[1], x - s), (t[3], x + s)):
                edges.append(((x, y), (cx, y + dy)))
                place(child, cx, y + dy, depth + 1)
    place(tree, x, y, 0)
    for a, b in edges:
        f.line([a, b], MUTED, 2)
    for t, nx, ny in nodes:
        if isinstance(t, tuple):
            rb_node(f, nx, ny, t[2], t[0] == 'B')
        else:
            subtree(f, nx, ny, t)


def legend(f, x, y):
    rb_node(f, x, y, '', True, 15)
    f.text(x + 28, y + 7, 'black node', 20)
    rb_node(f, x, y + 42, '', False, 15)
    f.text(x + 28, y + 49, 'red node', 20)


def red_black_encoding():
    f = Figure(5, 'ch5-234-red-black', 620, 'Each 2-3-4 node becomes a black node with red children',
        'Three columns. A 2-node with key a and subtrees p, q becomes a black '
        'node a with children p and q. A 3-node with keys a, b and subtrees p, '
        'q, r becomes a black node a with left subtree p and a red right child '
        'b, whose children are q and r. A 4-node with keys a, b, c and '
        'subtrees p, q, r, s becomes a black node b with red children a and c; '
        'a has children p and q, and c has children r and s. Every path from '
        'the black node to a subtree passes exactly one black node.')
    f.text(40, 84, 'Above: a node of the 2-3-4 tree with its subtrees. '
           'Below: the same keys in a red-black tree.', 21)
    cols = [('2-node', ['a'], 'pq'), ('3-node', ['a', 'b'], 'pqr'),
            ('4-node', ['a', 'b', 'c'], 'pqrs')]
    trees = [('B', 'p', 'a', 'q'),
             ('B', 'p', 'a', ('R', 'q', 'b', 'r')),
             ('B', ('R', 'p', 'a', 'q'), 'b', ('R', 'r', 'c', 's'))]
    roots = [0, -36, 0]
    for i, ((title, keys, subs), tree) in enumerate(zip(cols, trees)):
        left = 36 + i * 349
        cx = left + 165
        f.rect(left, 108, 330, 420, 'white', LINE)
        f.text(left + 18, 143, title, 23, bold=True)
        n = len(subs)
        xs = [cx + (j - (n - 1) / 2) * 62 for j in range(n)]
        w = 46
        x0 = cx - w * len(keys) / 2
        for j, sx in enumerate(xs):
            f.line([(x0 + j * w, 206), (sx, 252)], MUTED, 2)
        for j, k in enumerate(keys):
            f.rect(x0 + j * w, 162, w, 44, 'white', TEAL, 5)
            f.text(x0 + j * w + w / 2, 192, k, 22, anchor='middle', bold=True, mono=True)
        for sx, s in zip(xs, subs):
            subtree(f, sx, 262, s)
        f.line([(cx, 290), (cx, 318)], TEAL, 3, True)
        rb_tree(f, tree, cx + roots[i], 352, [76, 40] if i else [50])
    rb_node(f, 70, 572, '', True, 15)
    f.text(98, 579, 'black node', 20)
    rb_node(f, 250, 572, '', False, 15)
    f.text(278, 579, 'red node', 20)
    f.text(430, 565, 'From the black node, every path to a subtree', 20)
    f.text(430, 593, 'passes that one black node and at most one red node.', 20)
    return f


def balance_cases():
    f = Figure(5, 'ch5-red-black-balance', 880, 'The four cases of balance and their one result',
        'Five small trees arranged as a cross. Left: black z with red left '
        'child y, which has red left child x; subtrees a, b under x, c under '
        'y, d under z. Top: black z with red left child x, which has red right '
        'child y; subtrees a under x, b and c under y, d under z. Bottom: '
        'black x with red right child z, which has red left child y; subtrees '
        'a under x, b and c under y, d under z. Right: black x with red right '
        'child y, which has red right child z; subtrees a under x, b under y, '
        'c and d under z. An arrow leads from each of them to the center '
        'tree: red y with black children x and z, where x has subtrees a and '
        'b and z has subtrees c and d.')
    f.text(40, 84, 'A black node with a red child and a red grandchild: '
           'four shapes, one repair.', 21)
    spreads = [84, 46, 26]
    cases = {
        'left': ('B', ('R', ('R', 'a', 'x', 'b'), 'y', 'c'), 'z', 'd'),
        'top': ('B', ('R', 'a', 'x', ('R', 'b', 'y', 'c')), 'z', 'd'),
        'bottom': ('B', 'a', 'x', ('R', ('R', 'b', 'y', 'c'), 'z', 'd')),
        'right': ('B', 'a', 'x', ('R', 'b', 'y', ('R', 'c', 'z', 'd'))),
    }
    center = ('R', ('B', 'a', 'x', 'b'), 'y', ('B', 'c', 'z', 'd'))
    f.rect(388, 386, 324, 196, PALE, TEAL)
    rb_tree(f, cases['top'], 550, 150, spreads)
    rb_tree(f, cases['left'], 215, 380, spreads)
    rb_tree(f, cases['right'], 885, 380, spreads)
    rb_tree(f, cases['bottom'], 550, 650, spreads)
    rb_tree(f, center, 550, 425, [84, 46])
    f.line([(550, 356), (550, 380)], TEAL, 3, True)
    f.line([(550, 622), (550, 588)], TEAL, 3, True)
    f.line([(326, 487), (382, 487)], TEAL, 3, True)
    f.line([(774, 487), (718, 487)], TEAL, 3, True)
    f.text(404, 157, 'top', 23, anchor='end', bold=True)
    f.text(215, 342, 'left', 23, anchor='middle', bold=True)
    f.text(885, 342, 'right', 23, anchor='middle', bold=True)
    f.text(404, 657, 'bottom', 23, anchor='end', bold=True)
    f.text(590, 420, 'center', 23, TEAL, bold=True)
    legend(f, 70, 780)
    f.text(740, 780, 'In all five trees x < y < z,', 20)
    f.text(740, 808, 'and a, b, c, d keep their', 20)
    f.text(740, 836, 'left-to-right order.', 20)
    return f


FIGURES = [twice_inference, seq_binary, remainder_square, bst_remove,
           insert_234, red_black_encoding, balance_cases]
