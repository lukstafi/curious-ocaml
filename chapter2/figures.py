# Diagrams for Chapter 2. Rendered by scripts/render_figures.py, which supplies
# Figure, the colors and math. Text must stay within Latin-1 for the PDF fonts.


def cells(f, x, y, n, size=46):
    """A list of n elements as a chain of cells ending in []."""
    for i in range(n):
        f.rect(x + i * (size + 14), y, size, size, PALE, TEAL, 6)
        f.text(x + i * (size + 14) + size / 2, y + 31, 'x', 24, anchor='middle', mono=True)
        f.line([(x + i * (size + 14) + size, y + size / 2),
                (x + (i + 1) * (size + 14), y + size / 2)], TEAL, 2)
    end = x + n * (size + 14)
    f.rect(end, y, size, size, WARM, AMBER, 6)
    f.text(end + size / 2, y + 30, '[]', 20, AMBER, anchor='middle', mono=True)
    return end + size


def list_series():
    f = Figure(2, 'ch2-list-series', 560, 'A list type, one length at a time',
        'Lists of length zero, one, two and three drawn as chains of cells ending '
        'in the empty list. A list of length n holds n independent elements, so '
        'there are x to the power n of them when the element type has x values. '
        'Adding up all lengths gives L = 1 + x + x squared + x cubed and so on, '
        'which is what unfolding the equation L = 1 + x L produces.')
    f.text(40, 84, "type 'a my_list = Empty | Cons of 'a * 'a my_list", 22, mono=True)
    f.text(718, 84, 'reads as', 21, MUTED)
    f.text(822, 84, 'L = 1 + x·L', 24, TEAL, bold=True, mono=True)
    terms = ['1', 'x', 'x²', 'x³']
    words = ['one empty list', 'one choice of element', 'two independent choices',
             'three independent choices']
    for n in range(4):
        y = 118 + n * 84
        f.rect(36, y, 1028, 72, 'white', LINE, 10, 1)
        f.text(58, y + 44, f'length {n}', 21, MUTED)
        cells(f, 190, y + 13, n)
        f.text(520, y + 44, words[n], 21)
        f.text(920, y + 46, terms[n], 30, TEAL, anchor='middle', bold=True, mono=True)
    for n in range(4):  # after the rows, so that the row boxes do not cover them
        f.text(985, 118 + n * 84 + 45, '+', 24, MUTED, anchor='middle', bold=True)
    f.text(920, 470, '...', 24, MUTED, anchor='middle', bold=True)
    f.rect(36, 484, 1028, 56, WARM, AMBER, 10)
    f.text(58, 520, 'Unfold L = 1 + x·L repeatedly:', 22)
    f.text(430, 520, 'L = 1 + x + x² + x³ + ...', 24, mono=True, bold=True)
    return f



def chars(x, size, start, end):
    """The horizontal extent of characters start..end-1 of monospace text at x."""
    return x + 0.6 * size * start, x + 0.6 * size * end


def highlight(f, x, y, size, start, end, fill, stroke):
    """A box behind characters start..end-1; call it before drawing the text."""
    a, b = chars(x, size, start, end)
    f.rect(a - 6, y - size - 2, b - a + 12, size + 14, fill, stroke, 7)


def edge(f, a, b, color=LINE, width=2, gap=0):
    """A tree edge from a to b that stops gap units short of b."""
    d = math.hypot(b[0] - a[0], b[1] - a[1])
    f.line([a, (b[0] - (b[0] - a[0]) * gap / d, b[1] - (b[1] - a[1]) * gap / d)], color, width)


def tip(f, x, y):
    f.text(x, y + 7, 'Tip', 19, MUTED, anchor='middle')


def tagged(f, x, y, tag, contents, tag_w=84, w=92, h=48):
    """A variant value: a tag cell followed by a contents cell."""
    f.rect(x, y, tag_w, h, WARM, AMBER, 7)
    f.text(x + tag_w / 2, y + h / 2 + 7, tag, 20, AMBER, anchor='middle', mono=True, bold=True)
    f.rect(x + tag_w, y, w, h, 'white', AMBER, 7)
    f.text(x + tag_w + w / 2, y + h / 2 + 7, contents, 20, anchor='middle', mono=True)


def sum_product():
    f = Figure(2, 'ch2-sum-product-count', 560, 'Why a product multiplies and a sum adds',
        'The six values of bool * color are laid out as a grid of two rows and '
        'three columns: (true, Red), (true, Green), (true, Blue), (false, Red), '
        '(false, Green), (false, Blue). The five values of (bool, color) choice '
        'are laid out in one row: Left true, Left false, Right Red, Right Green, '
        'Right Blue, each drawn as a tag with its contents. A pair makes one '
        'choice from each type, so the counts multiply; a variant value makes '
        'one choice from one of the types, so the counts add.')
    f.text(40, 84, 'bool has 2 values; color = Red | Green | Blue has 3.', 21)
    f.rect(36, 104, 1028, 176, 'white', LINE)
    f.text(58, 140, 'bool * color', 22, mono=True, bold=True)
    f.text(240, 140, 'a pair holds one value of each type', 20, MUTED)
    f.text(1042, 141, '2 × 3 = 6', 24, TEAL, anchor='end', mono=True, bold=True)
    for i, b in enumerate(['true', 'false']):
        for j, c in enumerate(['Red', 'Green', 'Blue']):
            x, y = 200 + j * 236, 160 + i * 56
            f.rect(x, y, 220, 44, PALE, TEAL, 7)
            f.text(x + 110, y + 29, f'({b}, {c})', 20, anchor='middle', mono=True)
    f.text(58, 216, '2 rows,', 20, MUTED)
    f.text(58, 242, '3 columns', 20, MUTED)
    f.rect(36, 298, 1028, 170, 'white', LINE)
    f.text(58, 334, '(bool, color) choice', 22, mono=True, bold=True)
    f.text(346, 334, 'a value holds one tag and its contents', 20, MUTED)
    f.text(1042, 335, '2 + 3 = 5', 24, TEAL, anchor='end', mono=True, bold=True)
    for x, tag, v in [(58, 'Left', 'true'), (246, 'Left', 'false'), (478, 'Right', 'Red'),
                      (662, 'Right', 'Green'), (846, 'Right', 'Blue')]:
        tagged(f, x, 354, tag, v)
    f.text(450, 387, '+', 26, MUTED, anchor='middle', bold=True)
    f.text(240, 432, 'the 2 values of bool', 20, MUTED, anchor='middle')
    f.text(750, 432, 'the 3 values of color', 20, MUTED, anchor='middle')
    f.text(40, 504, 'A pair makes one choice from each type, so the counts multiply.', 21)
    f.text(40, 536, 'A variant value makes one choice from one of the types, so the counts add.', 21, bold=True)
    return f


def pattern_binding():
    f = Figure(2, 'ch2-pattern-binding', 530, 'Laying a pattern over a value',
        'The value Some (5, 7) is compared with two patterns in turn. Against '
        'the first pattern, None, the constructors differ, so the clause does '
        'not match. Against the second pattern, Some (x, y), the constructors '
        'agree, the pair lines up with the pair, and the variables take the '
        'components in the same positions: x is bound to 5 and y to 7. The '
        'branch "sum: " ^ string_of_int (x + y) then evaluates to "sum: 12".')
    size, cw = 30, 18
    for left, w, second in [(36, 434, False), (490, 574, True)]:
        f.rect(left, 100, w, 290, 'white', LINE)
        f.text(left + 20, 134, 'Second clause' if second else 'First clause', 22, bold=True)
        f.text(left + 20, 196, 'value', 20, MUTED)
        f.text(left + 20, 336, 'pattern', 20, MUTED)
        x = left + 110
        if second:
            for y, fill, stroke in [(196, PALE, TEAL), (336, WARM, AMBER)]:
                for k in [6, 9]:
                    f.rect(x + k * cw - 2, y - 30, cw + 4, 42, fill, stroke, 6)
        f.text(x, 196, 'Some (5, 7)', size, mono=True, bold=True)
        f.text(x, 336, 'Some (x, y)' if second else 'None', size, mono=True, bold=True)
        f.line([(x + 2 * cw, 212), (x + 2 * cw, 300)], MUTED, 2, False, True)
        if second:
            f.text(x + 2 * cw - 12, 250, 'same', 19, MUTED, anchor='end')
            f.text(x + 2 * cw - 12, 274, 'constructor', 19, MUTED, anchor='end')
            for k in [6.5, 9.5]:
                f.line([(x + k * cw, 214), (x + k * cw, 296)], TEAL, 2, True)
            f.text(x + 238, 250, 'x is bound to 5', 21, bold=True)
            f.text(x + 238, 280, 'y is bound to 7', 21, bold=True)
        else:
            f.text(x + 2 * cw + 16, 250, 'different constructors:', 20, AMBER, bold=True)
            f.text(x + 2 * cw + 16, 276, 'no match, try the next clause', 20)
    f.text(40, 84, 'match Some (5, 7) with  | None -> ...  | Some (x, y) -> ...', 21, mono=True)
    f.rect(36, 408, 1028, 96, WARM, AMBER)
    f.text(58, 442, 'The branch of the matching clause runs with these bindings:', 21)
    f.text(58, 480, '"sum: " ^ string_of_int (x + y)', 21, mono=True)
    f.text(466, 480, 'evaluates to', 21)
    f.text(600, 480, '"sum: 12"', 22, mono=True, bold=True)
    return f


def tree_shapes(n):
    """All binary tree shapes with n nodes: None is Tip, (left, right) a node."""
    if n == 0: return [None]
    return [(l, r) for k in range(n - 1, -1, -1)
            for l in tree_shapes(k) for r in tree_shapes(n - 1 - k)]


def draw_shape(f, t, x0, y0, dx=22, dy=28):
    """Draw a shape with its leftmost Tip at x0 and its root at height y0."""
    slot = [0]
    def go(t, depth):
        if t is None:
            p = (x0 + slot[0] * dx, y0 + depth * dy); slot[0] += 1
            return p, [], [(p, False)]
        (a, ea, na), (b, eb, nb) = go(t[0], depth + 1), go(t[1], depth + 1)
        p = ((a[0] + b[0]) / 2, y0 + depth * dy)
        return p, ea + eb + [(p, a), (p, b)], na + nb + [(p, True)]
    _, edges, nodes = go(t, 0)
    for a, b in edges: f.line([a, b], TEAL, 2)
    for (x, y), is_node in nodes:
        if is_node: f.circle(x, y, 8, None, PALE, TEAL)
        else: f.rect(x - 6, y - 6, 12, 12, WARM, AMBER, 2, 2)


def btree_series():
    f = Figure(2, 'ch2-btree-series', 660, 'A tree type, one size at a time',
        'Binary tree shapes with zero, one, two and three nodes: one, one, two '
        'and five of them. A circle is a Node and a small square is a Tip. The '
        'five shapes with three nodes are grouped by how the root splits the '
        'two remaining nodes: two on the left (two shapes), one on each side '
        '(one shape), two on the right (two shapes). Each node holds one int, '
        'so the shapes with n nodes contribute a multiple of x to the power n: '
        'T = 1 + x + 2 x squared + 5 x cubed and so on, which is what unfolding '
        'T = 1 + x T squared produces.')
    f.text(40, 84, 'type btree = Tip | Node of int * btree * btree', 22, mono=True)
    f.text(668, 84, 'reads as', 21, MUTED)
    f.text(772, 84, 'T = 1 + x·T²', 24, TEAL, bold=True, mono=True)
    rows = [(118, 56), (186, 80), (278, 108), (398, 156)]
    words = ['a lone Tip, drawn as a square', 'one Node (a circle) holding two Tips',
             'the second node hangs left or right', None]
    terms = ['1', 'x', '2x²', '5x³']
    for n, (y, h) in enumerate(rows):
        f.rect(36, y, 1028, h, 'white', LINE, 10, 1)
        f.text(58, y + h / 2 + 7, '1 node' if n == 1 else f'{n} nodes', 21, MUTED)
        x = 200
        for i, t in enumerate(tree_shapes(n)):
            draw_shape(f, t, x, y + 24)
            x += n * 22 + (64 if n == 3 and i in (1, 2) else 40)
        if words[n]: f.text(440, y + h / 2 + 7, words[n], 21)
        f.text(920, y + h / 2 + 10, terms[n], 30, TEAL, anchor='middle', bold=True, mono=True)
    y = rows[3][0]
    for x, s in [(286, '2 nodes left'), (469, '1 and 1'), (652, '2 nodes right')]:
        f.text(x, y + 140, s, 19, MUTED, anchor='middle')
    f.text(814, y + 85, '2 + 1 + 2', 21, anchor='middle')
    for n, (y, h) in enumerate(rows):
        f.text(985, y + h / 2 + 8, '+', 24, MUTED, anchor='middle', bold=True)
    f.text(920, 574, '...', 24, MUTED, anchor='middle', bold=True)
    f.rect(36, 586, 1028, 56, WARM, AMBER, 10)
    f.text(58, 622, 'Unfold T = 1 + x·T² repeatedly:', 22)
    f.text(430, 622, 'T = 1 + x + 2x² + 5x³ + ...', 24, mono=True, bold=True)
    return f


def iso_cases():
    f = Figure(2, 'ch2-iso-cases', 680, 'Which trees does each match cover?',
        'A table with one row for each of the five shapes of a btree: Tip, and '
        'a Node whose left and right children are each a Tip or a Node. The '
        'first attempt has clauses for Tip, for Node (x, Tip, Tip), for Node '
        '(x, Node (y, t1, t2), Tip) and for Node (x, Node (y, t1, t2), t3), '
        'and no clause for a node with a Tip on the left and a Node on the '
        'right. The function step1r has three clauses: Tip; Node (x, t1, Tip), '
        'which covers both shapes with a Tip on the right; and Node (x, t1, '
        'Node (y, t2, t3)), which covers both shapes with a Node on the right. '
        'They correspond to the three terms of T = 1 + x T + x squared T cubed.')
    f.text(40, 84, 'Five shapes: Tip, or a Node whose two children are each a Tip or a Node.', 21)
    f.text(46, 120, 'Shape of the tree', 20, MUTED, bold=True)
    f.text(256, 120, 'First attempt: one large match', 20, MUTED, bold=True)
    f.text(674, 120, 'step1r: look at the right child only', 20, MUTED, bold=True)
    shapes = [None, ('Tip', 'Tip'), ('Node', 'Tip'), ('Tip', 'Node'), ('Node', 'Node')]
    first = ['Tip', 'Node (x, Tip, Tip)', 'Node (x, Node (y, t1, t2), Tip)', None,
             'Node (x, Node (y, t1, t2), t3)']
    for i in range(5):
        y = 134 + i * 96
        f.rect(36, y, 190, 86, 'white', LINE, 10, 1)
        if shapes[i] is None:
            f.text(131, y + 50, 'Tip', 21, anchor='middle')
        else:
            for dx, kid in zip([-50, 50], shapes[i]):
                edge(f, (131, y + 24), (131 + dx, y + 62), LINE, 2, 14)
                if kid == 'Tip': tip(f, 131 + dx, y + 64)
                else:
                    f.rect(131 + dx - 32, y + 50, 64, 28, PALE, TEAL, 7)
                    f.text(131 + dx, y + 71, 'Node', 19, anchor='middle')
            f.circle(131, y + 24, 16, None, 'white', TEAL)
            f.text(131, y + 30, 'x', 20, anchor='middle', mono=True, bold=True)
        if first[i]:
            f.rect(240, y, 404, 86, 'white', LINE, 10, 1)
            f.text(256, y + 38, first[i], 19, mono=True)
            f.text(256, y + 66, f'clause {i + 1 if i < 3 else 4}', 19, MUTED)
        else:
            f.rect(240, y, 404, 86, WARM, AMBER, 10)
            f.text(256, y + 38, 'no clause matches this shape', 21, AMBER, bold=True)
            f.text(256, y + 66, 'Warning 8: not exhaustive', 19)
    groups = [(0, 1, 'Tip', '1', None),
              (1, 2, 'Node (x, t1, Tip)', 'x·T', 'step2r then asks whether t1 is a Tip.'),
              (3, 2, 'Node (x, t1, Node (y, t2, t3))', 'x²·T³', 'The left child t1 may be any tree.')]
    for start, count, clause, term, note in groups:
        y, h = 134 + start * 96, count * 96 - 10
        f.rect(658, y, 406, h, PALE, TEAL, 10)
        mid = y + h / 2
        if note is None:
            f.text(674, mid + 7, clause, 19, mono=True)
        else:
            f.text(674, mid - 24, clause, 19, mono=True)
            f.text(674, mid + 12, 'covers both rows; its term is', 19, MUTED)
            f.text(674, mid + 40, note, 19, MUTED)
        f.text(1046, mid + (7 if note is None else 14), term, 24, TEAL, anchor='end', mono=True, bold=True)
    f.text(40, 640, 'Three clauses, one for each term of', 21)
    f.text(392, 640, 'T = 1 + x·T + x²·T³', 22, mono=True, bold=True)
    f.text(40, 668, 'Splitting on one child at a time leaves no shape out.', 21, bold=True)
    return f


def ymd_contexts():
    f = Figure(2, 'ch2-ymd-contexts', 500, 'Three ways to leave one field out',
        'The record with year 2012, month 2 and day 14 gives three one-hole '
        'contexts. Year (2, 14) is the record with the year missing; filling '
        'the hole with 7 gives year 7, month 2, day 14. Month (2012, 14) has '
        'the month missing; filling it gives year 2012, month 7, day 14. Day '
        '(2012, 2) has the day missing; filling it gives year 2012, month 2, '
        'day 7. Each context holds two ints and there are three contexts, '
        'matching the derivative 3 x squared of x cubed.')
    f.text(40, 84, 'ymd_deriv { year = 2012; month = 2; day = 14 }', 21, mono=True)
    f.text(630, 84, 'gives three contexts.', 21)
    f.text(40, 126, 'Context', 20, MUTED, bold=True)
    f.text(330, 126, 'The record with a hole', 20, MUTED, bold=True)
    f.text(744, 126, 'ymd_integr 7', 20, MUTED, mono=True, bold=True)
    f.text(898, 126, 'fills the hole', 20, MUTED, bold=True)
    for x0 in [330, 744]:
        for j, name in enumerate(['year', 'month', 'day']):
            f.text(x0 + j * 104 + 48, 154, name, 19, MUTED, anchor='middle', mono=True)
    values = ['2012', '2', '14']
    for i, name in enumerate(['Year (2, 14)', 'Month (2012, 14)', 'Day (2012, 2)']):
        y = 166 + i * 70
        f.text(40, y + 34, name, 21, mono=True, bold=True)
        for x0, filled in [(330, False), (744, True)]:
            for j in range(3):
                x = x0 + j * 104
                if j != i:
                    f.rect(x, y, 96, 52, PALE, TEAL, 7)
                    f.text(x + 48, y + 34, values[j], 21, anchor='middle', mono=True)
                else:
                    f.rect(x, y, 96, 52, WARM, AMBER, 7, 3)
                    f.text(x + 48, y + 34, '7' if filled else 'hole', 21 if filled else 19,
                           AMBER, anchor='middle', mono=filled, bold=True)
        f.line([(646, y + 26), (734, y + 26)], TEAL, 2, True)
    f.rect(36, 392, 1028, 88, 'white', LINE)
    f.text(58, 426, 'Each context keeps the two other ints, and the hole can be in three places:', 21)
    f.text(58, 460, 'x·x + x·x + x·x = 3x²', 22, mono=True, bold=True)
    f.text(350, 460, 'which is the derivative of D = x³.', 21)
    return f


def context_path():
    f = Figure(2, 'ch2-btree-context-path', 540, 'An element context is a path from the root',
        'On the left, the tree Node (1, Node (2, Tip, Node (3, Tip, Tip)), '
        'sibling), where sibling is Node (4, Tip, Tip), with the element 3 '
        'replaced by a hole. The path from the root goes left at 1 and right '
        'at 2. On the right, the context value in three nested parts, level by '
        'level: Below (LeftBranch, 1, sibling, ...) keeps the value 1 and the '
        'right subtree; Below (RightBranch, 2, Tip, ...) keeps the value 2 and '
        'the left Tip; Here (Tip, Tip) keeps the two children of the hole. '
        'Applying btree_integr 3 to the context returns the original tree.')
    f.text(40, 84, 'deep = Node (1, Node (2, Tip, Node (3, Tip, Tip)), sibling)', 20, mono=True)
    f.text(762, 84, 'with the element 3 taken out', 21)
    n1, n2, n4, hole = (240, 146), (140, 246), (360, 246), (200, 346)
    f.line([(300, 214), (424, 214), (424, 362), (300, 362), (300, 214)], MUTED, 2, False, True)
    f.text(362, 388, 'sibling', 19, MUTED, anchor='middle', mono=True)
    edge(f, n1, n4)
    edge(f, n2, (80, 346), LINE, 2, 16)
    edge(f, n4, (328, 332), LINE, 2, 16); edge(f, n4, (392, 332), LINE, 2, 16)
    edge(f, hole, (160, 446), LINE, 2, 16); edge(f, hole, (240, 446), LINE, 2, 16)
    edge(f, n1, n2, TEAL, 6); edge(f, n2, hole, TEAL, 6)
    f.text(168, 190, 'left', 19, TEAL, anchor='end', bold=True)
    f.text(186, 296, 'right', 19, TEAL, bold=True)
    for (x, y), label in [(n1, '1'), (n2, '2'), (n4, '4')]: f.circle(x, y, 24, label)
    tip(f, 80, 346); tip(f, 328, 332); tip(f, 392, 332); tip(f, 160, 446); tip(f, 240, 446)
    f.rect(164, 324, 72, 44, WARM, AMBER, 8, 3)
    f.text(200, 353, 'hole', 20, AMBER, anchor='middle', bold=True)
    parts = [('Below (LeftBranch, 1, sibling, ...)', 'went left at 1: keeps 1 and the right subtree'),
             ('Below (RightBranch, 2, Tip, ...)', 'went right at 2: keeps 2 and the left Tip'),
             ('Here (Tip, Tip)', 'the hole is here: keeps its two children')]
    for i, (code, note) in enumerate(parts):
        x, y = 480 + i * 34, 108 + i * 100
        f.rect(x, y, 1064 - x, 76, 'white', TEAL if i < 2 else AMBER, 10)
        f.text(x + 18, y + 31, code, 20, mono=True, bold=True)
        f.text(x + 18, y + 60, note, 19, MUTED)
        if i < 2: f.line([(x + 52, y + 76), (x + 52, y + 98)], TEAL, 2, True)
    f.text(480, 426, 'Each ... stands for the next part: the context is nested.', 19, MUTED)
    f.rect(36, 470, 1028, 52, PALE, TEAL)
    f.text(58, 504, 'btree_integr 3 deep_context', 21, mono=True, bold=True)
    f.text(410, 504, 'puts 3 into the hole and returns the tree deep.', 21)
    return f


def plug_frames():
    f = Figure(2, 'ch2-plug-frames', 620, 'plug rebuilds the tree from the hole outwards',
        'Three calls of plug, left to right. The first call has the subtree '
        'Node (3, Tip, Tip) and the frames From_right (2, Tip) and From_left '
        '(1, sibling). Using the first frame puts the subtree to the right of '
        'a new node 2 with a left Tip. Using the second frame puts that tree '
        'to the left of a new root 1 whose right child is sibling. The third '
        'call has no frames left and returns the whole tree. The innermost '
        'frame is first in the list.')
    f.text(40, 84, 'plug (Node (3, Tip, Tip)) [From_right (2, Tip); From_left (1, sibling)]', 20, mono=True)
    frames = ['From_right (2, Tip)', 'From_left (1, sibling)']
    titles = ['First call', 'Second call', 'Third call']
    for i in range(3):
        x = 36 + i * 359
        f.rect(x, 104, 310, 424, 'white', LINE)
        f.text(x + 18, 138, titles[i], 22, bold=True)
        f.text(x + 18, 170, 'subtree', 19, MUTED, mono=True)
        n3, n2, n1 = (x + 190, 316), (x + 122, 246), (x + 182, 176)
        if i == 2:
            edge(f, n1, n2, AMBER, 3); edge(f, n1, (x + 250, 246), AMBER, 3)
        if i >= 1:
            edge(f, n2, n3, AMBER if i == 1 else TEAL, 3)
            edge(f, n2, (x + 62, 316), AMBER if i == 1 else TEAL, 3, 16)
        edge(f, n3, (x + 152, 380), TEAL, 3, 16); edge(f, n3, (x + 228, 380), TEAL, 3, 16)
        if i == 2:
            f.circle(n1[0], n1[1], 22, '1', WARM, AMBER)
            f.rect(x + 206, 229, 92, 34, WARM, AMBER, 7)
            f.text(x + 252, 253, 'sibling', 19, anchor='middle', mono=True)
        if i >= 1:
            f.circle(n2[0], n2[1], 22, '2', WARM if i == 1 else PALE, AMBER if i == 1 else TEAL)
            tip(f, x + 62, 316)
        f.circle(n3[0], n3[1], 22, '3', PALE, TEAL)
        tip(f, x + 152, 380); tip(f, x + 228, 380)
        f.text(x + 18, 424, 'frames', 19, MUTED, mono=True)
        left = frames[i:]
        if not left:
            f.text(x + 18, 462, '[]', 21, mono=True, bold=True)
            f.text(x + 56, 462, 'none left:', 20)
            f.text(x + 18, 492, 'return the subtree', 20)
        for j, frame in enumerate(left):
            f.rect(x + 14, 434 + j * 44, 282, 38, WARM if j == 0 else 'white',
                   AMBER if j == 0 else LINE, 7, 2 if j == 0 else 1)
            f.text(x + 26, 460 + j * 44, frame, 19, mono=True, bold=j == 0)
        if i < 2: f.line([(x + 318, 300), (x + 351, 300)], AMBER, 3, True)
    f.text(40, 566, 'Each call uses the first frame: it adds one node, with the sibling the frame kept.', 21)
    f.text(40, 598, 'The frame nearest the hole comes first, the opposite order to Below.', 21, bold=True)
    return f


FIGURES = [list_series, sum_product, pattern_binding, btree_series, iso_cases,
           ymd_contexts, context_path, plug_frames]
