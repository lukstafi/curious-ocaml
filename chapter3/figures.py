# Diagrams for Chapter 3. Rendered by scripts/render_figures.py, which supplies
# Figure, the colors and math. Text must stay within Latin-1 for the PDF fonts.
# Every value drawn here is established by an assertion or transcript in
# chapter3/README.md (or, for the two machine states, by DATA['machine']).


def code(f, x, y, s, size=20, color=None, anchor='start', bold=False):
    f.text(x, y, s, size, color or INK, anchor, bold, True)


def code_w(s, size=20):
    """The width of monospace text."""
    return 0.6 * size * len(s)


# --- 3.1 ------------------------------------------------------------------

def stage(f, x, y, w, label):
    f.rect(x, y, w, 56, 'white', TEAL, 8)
    code(f, x + w / 2, y + 36, label, 22, anchor='middle', bold=True)


def value(f, x, y, w, label):
    f.rect(x, y, w, 56, WARM, AMBER, 8)
    code(f, x + w / 2, y + 36, label, 22, anchor='middle', bold=True)


def composition():
    f = Figure(3, 'ch3-composition-pipeline', 540,
        'Composition builds a function; a pipeline applies one',
        'Two stages, the function (+) 1 followed by string_of_int, are drawn '
        'twice. In the upper panel they are enclosed in one box named '
        'describe, of type int -> string: composition joins the stages into a '
        'new function and nothing runs. The same function is written '
        'string_of_int -| (+) 1 with backward composition and '
        '(+) 1 |- string_of_int with forward composition. In the lower panel '
        'the value 3 enters the first stage, 4 passes to the second, and the '
        'string "4" leaves: the pipeline 3 |> (+) 1 |> string_of_int is '
        'already that string.')
    f.text(40, 84, 'Two stages: add one, then convert to a string.', 22)
    # Composition.
    f.rect(36, 104, 1028, 242, 'white', LINE)
    f.text(58, 138, 'Composition', 23, bold=True)
    f.text(210, 138, 'joins the stages into one new function; nothing runs yet', 20, MUTED)
    f.rect(300, 156, 560, 84, PALE, TEAL, 12)
    stage(f, 330, 170, 170, '(+) 1')
    stage(f, 600, 170, 230, 'string_of_int')
    for a, b, label in [(170, 326, 'int'), (500, 596, 'int'), (830, 990, 'string')]:
        f.line([(a, 198), (b, 198)], TEAL, 3, True)
    code(f, 235, 186, 'int', 20, MUTED, 'middle')
    code(f, 548, 186, 'int', 20, MUTED, 'middle')
    code(f, 925, 186, 'string', 20, MUTED, 'middle')
    code(f, 580, 268, 'describe : int -> string', 21, TEAL, 'middle', True)
    code(f, 58, 302, 'string_of_int -| (+) 1', 21, bold=True)
    f.text(356, 302, 'backward: the stage written last runs first', 20)
    code(f, 58, 332, '(+) 1 |- string_of_int', 21, bold=True)
    f.text(356, 332, 'forward: the stages are written in running order', 20)
    # Pipeline.
    f.rect(36, 362, 1028, 154, 'white', LINE)
    f.text(58, 396, 'Pipeline', 23, bold=True)
    f.text(170, 396, 'starts from a value and applies each stage at once', 20, MUTED)
    value(f, 200, 412, 70, '3')
    stage(f, 330, 412, 170, '(+) 1')
    stage(f, 600, 412, 230, 'string_of_int')
    value(f, 930, 412, 80, '"4"')
    for a, b in [(270, 326), (500, 596), (830, 926)]:
        f.line([(a, 440), (b, 440)], AMBER, 3, True)
    code(f, 548, 428, '4', 21, AMBER, 'middle', True)
    code(f, 58, 500, '3 |> (+) 1 |> string_of_int', 21, bold=True)
    f.text(420, 500, 'is the string "4", not a function', 20)
    return f


# --- 3.2 ------------------------------------------------------------------

def factorial_profile():
    f = Figure(3, 'ch3-factorial-pending-work', 500,
        'Pending work during factorial 2',
        'A chart with one column for each of the nineteen lines of the '
        'derivation of fix F 2, numbered 0 to 18. On lines 0 to 4 only the '
        'call fix F 2 is being computed. On lines 5 to 10 the multiplication '
        '2 * ... waits while fix F 1 is computed above it. On lines 11 to 15 '
        'both 2 * ... and 1 * ... wait while fix F 0 is computed. On line 16 '
        'that call has the value 1, on line 17 the inner product is 1 and '
        'only 2 * ... still waits, and line 18 is the result 2. The fix rule '
        'is used to reach lines 1, 7 and 13. The stack of waiting '
        'multiplications grows by one for each recursive call and shrinks '
        'as the values come back.')
    f.text(40, 84, 'One column per line of the derivation of fix F 2; line 0 is the start.', 21)
    x0, cw, base, rh = 56, 52, 342, 58

    def bar(level, first, last, fill, stroke):
        x, y = x0 + first * cw, base - rh - level * (rh + 6)
        f.rect(x + 2, y, (last - first + 1) * cw - 4, rh, fill, stroke, 8)
        return x + 14, y + 37

    f.rect(56, 104, 34, 26, PALE, TEAL, 5)
    f.text(100, 124, 'the call being computed', 20)
    f.rect(370, 104, 34, 26, WARM, AMBER, 5)
    f.text(414, 124, 'a multiplication waiting for that call', 20)
    f.rect(808, 104, 34, 26, 'white', TEAL, 5)
    f.text(852, 124, 'a value coming back', 20)
    for level, first, last, n in [(0, 0, 4, 2), (1, 5, 10, 1), (2, 11, 15, 0)]:
        x, y = bar(level, first, last, PALE, TEAL)
        f.text(x, y, 'computing', 20)
        code(f, x + 100, y, f'fix F {n}', 21, bold=True)
    for level, first, last, n in [(0, 5, 17, 2), (1, 11, 16, 1)]:
        x, y = bar(level, first, last, WARM, AMBER)
        code(f, x, y, f'{n} * ...', 21, AMBER, bold=True)
        f.text(x + 100, y, 'waits for', 20)
        code(f, x + 184, y, f'fix F {n - 1}', 20)
    for level, col, v in [(2, 16, '1'), (1, 17, '1'), (0, 18, '2')]:
        x, y = bar(level, col, col, 'white', TEAL)
        code(f, x0 + col * cw + cw / 2, y, v, 23, TEAL, 'middle', True)
    f.line([(x0, base + 6), (x0 + 19 * cw, base + 6)], MUTED, 2)
    for i in range(19):
        f.text(x0 + i * cw + cw / 2, base + 32, i, 19, MUTED, 'middle')
    for i in [1, 7, 13]:
        f.text(x0 + i * cw + cw / 2, base + 58, 'fix', 19, AMBER, 'middle', True)
    f.text(40, 440, 'The fix rule (lines 1, 7 and 13) unrolls one level of the recursion each time.', 21)
    f.text(40, 472, 'Each multiplication waits from the start of its recursive call until that call has a value.', 21, bold=True)
    return f


# --- 3.3 ------------------------------------------------------------------

def exception_unwinding():
    f = Figure(3, 'ch3-exception-unwinding', 650,
        'A raise discards the pending work',
        'A chart with one row for each of the nine states, numbered 0 to 8, '
        'of the derivation of try total basket with Unknown _ -> -1, where '
        'basket is tea, milk, kiwi, tea. Each row lists the layers of the '
        'expression from the outermost on the left to the part being '
        'evaluated on the right. The handler try ... with Unknown _ -> -1 '
        'waits in rows 0 to 7. In row 0 total of the whole basket is '
        'computed. From row 1 the addition 3 + ... waits while total of '
        'milk, kiwi, tea is computed; from row 2 the addition 2 + ... waits '
        'while total of kiwi, tea is computed; in rows 3 and 4 the layer '
        'let p = ... in p + total ["tea"] waits, first for the call '
        'price "kiwi" prices and then with raise (Unknown "kiwi") in its '
        'place. In row 5 the let is gone and the raise sits under 2 + ...; '
        'in row 6 that addition is gone; in row 7 the addition 3 + ... is '
        'gone and the raise is directly inside the try. Row 8 is the value '
        '-1 given by the handler. No addition is performed and the last '
        'item of the basket is never looked up.')
    f.text(40, 84, 'Each row is one state of', 20)
    code(f, 264, 84, 'try total basket with Unknown _ -> -1', 20, bold=True)
    f.text(712, 84, ', outermost layer on the left.', 20)
    for x, fill, stroke, label in [(56, PALE, TEAL, 'being computed'),
                                   (270, WARM, AMBER, 'waiting'),
                                   (414, 'white', AMBER, 'a raise on its way out'),
                                   (708, 'white', TEAL, 'the value of the try')]:
        f.rect(x, 104, 34, 26, fill, stroke, 5)
        f.text(x + 44, 124, label, 20)
    cols = [(56, 200), (264, 124), (396, 124), (528, 250), (786, 278)]
    y0, rh, right = 146, 46, 1064
    raised = 'raise (Unknown "kiwi")'

    def waiting(level, first, last, lines, note=True):
        x, w = cols[level]
        y = y0 + first * rh + 3
        f.rect(x, y, w, (last - first + 1) * rh - 6, WARM, AMBER, 8)
        for j, s in enumerate(lines):
            code(f, x + 12, y + 27 + rh * j, s, 19, bold=True)
        if note:
            f.text(x + 12, y + 27 + rh * len(lines), 'waits', 19, MUTED)

    def current(level, row, s, fill, stroke, note=None, wide=True):
        x, w = cols[level]
        y = y0 + row * rh + 3
        f.rect(x, y, right - x if wide else w, rh - 6, fill, stroke, 8)
        code(f, x + 12, y + 27, s, 19, bold=True)
        if note:
            nx = x + 28 + code_w(s, 19) if wide else x + w + 16
            f.text(nx, y + 27, note, 19, MUTED)

    for i in range(9):
        f.text(46, y0 + i * rh + 30, i, 19, MUTED, 'end')
    waiting(0, 0, 7, ['try ... with', 'Unknown _ -> -1'])
    waiting(1, 1, 6, ['3 + ...'])
    waiting(2, 2, 5, ['2 + ...'])
    waiting(3, 3, 4, ['let p = ... in', 'p + total ["tea"]'], False)
    current(1, 0, 'total ["tea"; "milk"; "kiwi"; "tea"]', PALE, TEAL)
    current(2, 1, 'total ["milk"; "kiwi"; "tea"]', PALE, TEAL)
    current(3, 2, 'total ["kiwi"; "tea"]', PALE, TEAL)
    current(4, 3, 'price "kiwi" prices', PALE, TEAL)
    current(4, 4, raised, 'white', AMBER)
    current(3, 5, raised, 'white', AMBER, 'the let is discarded')
    current(2, 6, raised, 'white', AMBER, '2 + ... is discarded, not performed')
    current(1, 7, raised, 'white', AMBER, '3 + ... is discarded, not performed')
    current(0, 8, '-1', 'white', TEAL, 'the handler matches, and its branch is the value', False)
    f.text(40, 596, 'Each waiting layer ends when the raise reaches it. Nothing is added, and the last item', 21, bold=True)
    f.text(40, 624, 'of the basket is never looked up. The raise stops at the innermost try around it.', 21, bold=True)
    return f


def store_aliasing():
    f = Figure(3, 'ch3-store-aliasing', 560,
        'Two names for one cell',
        'Two panels show the names a, b and c and the store, before and '
        'after the assignment b := 2 in the program let a = ref 1 in '
        'let b = a in let c = ref 1 in b := 2. In both panels arrows lead '
        'from the names a and b to the same cell, at location loc1, and '
        'from the name c to a second cell, at location loc2. Before the '
        'assignment both cells contain 1: reading through a, b or c gives 1, '
        'a == b holds, a = c holds, and a == c does not. After the '
        'assignment, made through the name b, the cell at loc1 contains 2 '
        'and the cell at loc2 still contains 1: reading through a or b gives '
        '2, reading through c gives 1, and a <> c. An assignment through '
        'one name of a cell is seen through every other name of it.')
    code(f, 40, 84, 'let a = ref 1 in let b = a in let c = ref 1 in b := 2; ...', 20, bold=True)
    panels = [(36, False, '1', ['!a = 1    !b = 1    !c = 1', 'a == b    a = c    not (a == c)']),
              (560, True, '2', ['!a = 2    !b = 2    !c = 1', 'a == b    a <> c'])]
    for px, after, v1, facts in panels:
        f.rect(px, 104, 504, 366, 'white', LINE)
        if after:
            f.text(px + 22, 138, 'After', 23, bold=True)
            code(f, px + 94, 138, 'b := 2', 22, bold=True)
        else:
            f.text(px + 22, 138, 'After the three definitions', 23, bold=True)
        f.text(px + 40, 178, 'names', 20, MUTED)
        f.rect(px + 250, 152, 224, 226, PALE, TEAL, 12)
        f.text(px + 268, 182, 'store', 20, TEAL, bold=True)
        for loc, y, v, hot in [('loc1', 222, v1, after), ('loc2', 312, '1', False)]:
            code(f, px + 316, y - 8, loc, 19, MUTED)
            f.rect(px + 316, y, 120, 44, WARM, AMBER, 8, 4 if hot else 2)
            code(f, px + 376, y + 31, v, 23, anchor='middle', bold=True)
        for name, y, ty in [('a', 190, 238), ('b', 254, 250), ('c', 312, 334)]:
            f.rect(px + 40, y, 64, 44, 'white', TEAL, 8)
            code(f, px + 72, y + 30, name, 22, anchor='middle', bold=True)
            hot = after and name == 'b'
            f.line([(px + 104, y + 22), (px + 312, ty)], AMBER if hot else TEAL, 4 if hot else 2, True)
        for j, s in enumerate(facts):
            code(f, px + 40, 424 + 30 * j, s, 20, bold=(j == 0))
    f.text(40, 506, 'a and b hold the same location: what is assigned through one is read through the other.', 21, bold=True)
    f.text(40, 534, 'c holds another location. Equal content (=) is not the same cell (==).', 21)
    return f


# --- 3.4 ------------------------------------------------------------------

def tree_node(f, cx, cy, label, leaf=False):
    w = code_w(label) + 30
    f.rect(cx - w / 2, cy - 22, w, 44, 'white', AMBER if leaf else TEAL, 8)
    code(f, cx, cy + 7, label, 20, anchor='middle', bold=not leaf)


def program_tree():
    f = Figure(3, 'ch3-program-syntax-tree', 590,
        'The syntax tree of program',
        'The expression let x = 3 in x * 4 + 2 as a tree. The root is a Let '
        'node with three children: the name "x", the bound expression '
        'Number 3., and the body. The body is a Binary node with children '
        'Add, a second Binary node, and Number 2.; it stands for x * 4 + 2. '
        'The second Binary node has children Mul, Variable "x" and '
        'Number 4.; it stands for x * 4. A shaded region around the body '
        'marks the scope of x: the bound expression Number 3. lies outside '
        'it.')
    code(f, 40, 84, 'let x = 3 in x * 4 + 2', 22, bold=True)
    f.text(346, 84, 'is the value', 21)
    code(f, 476, 84, 'Let ("x", Number 3., Binary (Add, ...))', 21)
    f.rect(452, 226, 598, 290, PALE, PALE, 16)
    f.text(1030, 258, 'the scope of x: the body', 20, TEAL, 'end', True)
    edges = [((430, 172), (150, 238)), ((430, 172), (370, 238)), ((430, 172), (720, 238)),
             ((720, 282), (500, 348)), ((720, 282), (720, 348)), ((720, 282), (950, 348)),
             ((720, 392), (500, 458)), ((720, 392), (720, 458)), ((720, 392), (950, 458))]
    for a, b in edges:
        f.line([a, b], MUTED, 2)
    f.text(268, 196, 'name', 20, MUTED, 'end')
    f.text(406, 224, 'value', 20, MUTED)
    f.text(592, 196, 'body', 20, MUTED)
    tree_node(f, 430, 150, 'Let')
    tree_node(f, 150, 260, '"x"', True)
    tree_node(f, 370, 260, 'Number 3.', True)
    tree_node(f, 720, 260, 'Binary')
    tree_node(f, 500, 370, 'Add', True)
    tree_node(f, 720, 370, 'Binary')
    tree_node(f, 950, 370, 'Number 2.', True)
    tree_node(f, 500, 480, 'Mul', True)
    tree_node(f, 720, 480, 'Variable "x"', True)
    tree_node(f, 950, 480, 'Number 4.', True)
    code(f, 654, 266, 'x * 4 + 2', 20, MUTED, 'end')
    code(f, 654, 376, 'x * 4', 20, MUTED, 'end')
    f.text(40, 556, 'A constructor is a node and its arguments are its children. The name bound by Let', 21)
    f.text(40, 584, 'is visible in the body only, not in the bound expression.', 21)
    return f


# --- 3.5 ------------------------------------------------------------------

def call_stack():
    f = Figure(3, 'ch3-eval-call-stack', 600,
        'Four calls in progress when eval reaches the leaf 3',
        'On the left, the tree of 3 * x + 2 * y + x * x * y: the root is an '
        'addition of 3 * x + 2 * y and x * x * y. The path from the root '
        'through 3 * x + 2 * y and 3 * x to the leaf 3 is highlighted and '
        'its nodes are numbered 1 to 4. On the right, the call stack at that '
        'moment has four frames with the same numbers, the newest on top: '
        'the call on 3 is running; the call on 3 * x will afterwards '
        'evaluate x and multiply; the call on 3 * x + 2 * y will evaluate '
        '2 * y and add; the call on the whole expression will evaluate '
        'x * x * y and add. The stack is the path from the root to the '
        'current node.')
    f.text(40, 84, 'eval env example, at the trace line', 21)
    code(f, 372, 84, 'eval <-- 3', 21, bold=True)
    pos = {'r': (325, 160), 'l': (180, 260), 'rr': (470, 260), 'll': (100, 360),
           'lr': (260, 360), 'rl': (415, 360), 'ry': (530, 360), 'a': (60, 460),
           'b': (140, 460), 'c': (220, 460), 'd': (300, 460), 'e': (375, 460),
           'g': (455, 460)}
    label = {'r': '+', 'l': '+', 'rr': '*', 'll': '*', 'lr': '*', 'rl': '*', 'ry': 'y',
             'a': '3', 'b': 'x', 'c': '2', 'd': 'y', 'e': 'x', 'g': 'x'}
    path = ['r', 'l', 'll', 'a']
    for a, b in [('r', 'l'), ('r', 'rr'), ('l', 'll'), ('l', 'lr'), ('rr', 'rl'),
                 ('rr', 'ry'), ('ll', 'a'), ('ll', 'b'), ('lr', 'c'), ('lr', 'd'),
                 ('rl', 'e'), ('rl', 'g')]:
        on = a in path and b in path
        f.line([pos[a], pos[b]], AMBER if on else LINE, 5 if on else 2)
    for k, (x, y) in pos.items():
        on = k in path
        f.circle(x, y, 24, label[k], WARM if on else 'white', AMBER if on else LINE)
    for i, k in enumerate(path):
        x, y = pos[k]
        f.text(x - 34, y - 20, i + 1, 21, AMBER, 'end', True)
    f.text(590, 128, 'The call stack, newest frame on top', 21, bold=True)
    frames = [('3', 'running now'),
              ('3 * x', 'afterwards: evaluate x, then multiply'),
              ('3 * x + 2 * y', 'afterwards: evaluate 2 * y, then add'),
              ('3 * x + 2 * y + x * x * y', 'afterwards: evaluate x * x * y, then add')]
    for i, (e, note) in enumerate(frames):
        y = 146 + i * 86
        f.rect(590, y, 474, 78, PALE if i == 0 else WARM, TEAL if i == 0 else AMBER, 8)
        f.text(612, y + 47, 4 - i, 23, TEAL if i == 0 else AMBER, 'middle', True)
        f.text(640, y + 32, 'eval of', 20, MUTED)
        code(f, 712, y + 32, e, 20, bold=True)
        f.text(640, y + 62, note, 20)
    f.text(40, 540, 'The stack is the path from the root to the node being evaluated. A frame goes away', 21)
    f.text(40, 568, 'when its call returns, so the stack is never deeper than the tree is high.', 21, bold=True)
    return f


# --- 3.6 ------------------------------------------------------------------

def unfold_frames():
    f = Figure(3, 'ch3-unfold-stack-accumulator', 640,
        'Where the pending conses wait',
        'Two panels. The upper one is a chart of the call stack over time '
        'for unfold 3. The frame of unfold 3 spans the whole computation, '
        'the frame of unfold 2 sits on top of it for a shorter time, then '
        'unfold 1, then unfold 0, which returns the empty list. Each frame '
        'waits for the call above it and conses at its end: 1 :: [] first, '
        'then 2 :: [1], then 3 :: [2; 1], so the result is [3; 2; 1] and '
        'four frames exist at the deepest point. The lower panel shows '
        'unfold_tcall [] 3 as four successive states of a single frame: '
        'acc = [] with n = 3, acc = [3] with n = 2, acc = [2; 3] with n = 1, '
        'and acc = [1; 2; 3] with n = 0, which is returned. The cons happens '
        'before each tail call, so the first element consed, 3, ends at the '
        'back.')
    f.text(40, 84, 'Time runs from left to right in both panels.', 21)
    f.rect(36, 104, 1028, 306, 'white', LINE)
    code(f, 58, 138, 'unfold 3 = [3; 2; 1]', 21, bold=True)
    f.text(330, 138, 'one frame per call; each waits to put its n in front', 20, MUTED)
    x0, cw, rh = 52, 142, 48
    for level, first, last, cons in [(0, 0, 6, '3 :: [2; 1]'), (1, 1, 5, '2 :: [1]'),
                                     (2, 2, 4, '1 :: []'), (3, 3, 3, None)]:
        x, y = x0 + first * cw, 330 - level * (rh + 8)
        w = (last - first + 1) * cw
        f.rect(x + 2, y, w - 4, rh, WARM if cons else PALE, AMBER if cons else TEAL, 8)
        code(f, x + 14, y + 31, f'unfold {3 - level}', 20, bold=True)
        if cons:
            f.rect(x + w - cw + 2, y, cw - 4, rh, PALE, TEAL, 8)
            code(f, x + w - cw / 2, y + 31, cons, 19, anchor='middle', bold=True)
            f.text(x + 126, y + 31, 'waits', 20, MUTED)
    f.text(x0 + 4 * cw + 12, 330 - 3 * (rh + 8) + 31, 'returns []', 20, MUTED)
    f.line([(x0, 392), (x0 + 7 * cw, 392)], MUTED, 2, True)
    f.rect(36, 426, 1028, 190, 'white', LINE)
    code(f, 58, 460, 'unfold_tcall [] 3 = [1; 2; 3]', 21, bold=True)
    f.text(440, 460, 'one frame, reused by every tail call', 20, MUTED)
    states = [('[]', 3), ('[3]', 2), ('[2; 3]', 1), ('[1; 2; 3]', 0)]
    for i, (acc, n) in enumerate(states):
        x = 65 + i * 255
        f.rect(x, 500, 205, 70, PALE, TEAL, 8)
        code(f, x + 14, 528, f'acc = {acc}', 20, bold=True)
        code(f, x + 14, 556, f'n = {n}', 20)
        if i < 3:
            f.line([(x + 205, 535), (x + 251, 535)], TEAL, 3, True)
            code(f, x + 230, 492, f'{n} :: acc', 19, AMBER, 'middle', True)
    f.text(58, 600, 'At n = 0 the accumulator is the result. The element consed first, 3, is at the back.', 20)
    return f


# --- 3.7 ------------------------------------------------------------------

def closure_chain():
    f = Figure(3, 'ch3-cps-closure-chain', 610,
        'Continuations form a chain on the heap',
        'On the left, small_tree: node 1 with left child node 2 and right '
        'child node 4; node 2 has a Tip on the left and node 3 on the right; '
        'nodes 3 and 4 have two Tips each. The path from node 1 through '
        'node 2 and node 3 to the left Tip under node 3 is highlighted: '
        'depth_cps is being called on that Tip. On the right, the '
        'continuation k of that call is a chain of three closures. The first '
        'was made at node 3; it is a fun dleft that holds right = Tip. Its k '
        'points to a closure made at node 2, a fun dright that holds '
        'dleft = 0. Its k points to a closure made at node 1, a fun dleft '
        'that holds right = Node (4, Tip, Tip). Its k is the initial '
        'continuation fun d -> d. There is one closure for each unfinished '
        'node on the path.')
    code(f, 40, 84, 'depth_cps small_tree (fun d -> d)', 21, bold=True)
    f.text(462, 84, 'when it reaches the left Tip under node 3', 21)
    pos = {1: (250, 170), 2: (140, 260), 4: (360, 260), 't2': (70, 350), 3: (210, 350),
           't4a': (320, 350), 't4b': (400, 350), 'now': (160, 440), 't3': (260, 440)}
    path = [1, 2, 3, 'now']
    for a, b in [(1, 2), (1, 4), (2, 't2'), (2, 3), (4, 't4a'), (4, 't4b'),
                 (3, 'now'), (3, 't3')]:
        on = a in path and b in path
        (xa, ya), (xb, yb) = pos[a], pos[b]
        d = math.hypot(xb - xa, yb - ya)
        gap = 24 if isinstance(b, int) else 20
        f.line([(xa, ya), (xb - (xb - xa) * gap / d, yb - (yb - ya) * gap / d)],
               AMBER if on else LINE, 5 if on else 2)
    for k, (x, y) in pos.items():
        if isinstance(k, int):
            on = k in path
            f.circle(x, y, 24, k, WARM if on else 'white', AMBER if on else LINE)
        elif k == 'now':
            f.rect(x - 30, y - 18, 60, 36, PALE, TEAL, 8)
            f.text(x, y + 7, 'Tip', 20, TEAL, 'middle', True)
        else:
            f.text(x, y + 7, 'Tip', 19, MUTED, 'middle')
    f.text(160, 486, 'the call in progress:', 20, MUTED, 'middle')
    code(f, 160, 514, 'depth_cps Tip k', 20, anchor='middle', bold=True)
    f.text(36, 386, 'visited:', 19, MUTED)
    f.text(36, 410, 'depth 0', 19, MUTED)
    f.text(500, 128, 'k, the continuation of the call in progress', 21, bold=True)
    boxes = [('fun dleft -> ...', 'made at node 3', 'right = Tip'),
             ('fun dright -> ...', 'made at node 2', 'dleft = 0'),
             ('fun dleft -> ...', 'made at node 1', 'right = Node (4, Tip, Tip)')]
    for i, (fn, made, field) in enumerate(boxes):
        y = 146 + i * 108
        f.rect(500, y, 564, 80, WARM, AMBER, 8)
        code(f, 518, y + 32, fn, 20, bold=True)
        f.text(1046, y + 32, made, 20, MUTED, 'end')
        code(f, 518, y + 62, field, 20)
        f.rect(960, y + 44, 44, 30, 'white', AMBER, 6)
        code(f, 982, y + 66, 'k', 20, anchor='middle', bold=True)
        f.line([(982, y + 74), (982, y + 106)], AMBER, 3, True)
    f.rect(500, 470, 564, 50, 'white', TEAL, 8)
    code(f, 518, 502, 'fun d -> d', 20, bold=True)
    f.text(1046, 502, 'the initial continuation', 20, MUTED, 'end')
    f.text(40, 560, 'One closure for each unfinished node on the path: the chain is as long as the', 21)
    f.text(40, 588, 'stack of depth would be deep. The pending work has moved from the stack to the heap.', 21, bold=True)
    return f


# --- 3.8 ------------------------------------------------------------------

def three_representations():
    f = Figure(3, 'ch3-context-continuation-frame', 664,
        'One pending computation, three representations',
        'A table for the evaluation of (2 + 3) * 4 with three columns: the '
        'context as an expression with a hole, the continuation closure of '
        'eval_cps, and the machine frame. While 2 is evaluated the whole '
        'context is (hole + 3) * 4. Its inner layer hole + 3 is the closure '
        'fun x -> eval_cps [] 3 (...) and the frame Right (Add, 3, []); its '
        'outer layer hole * 4 is the closure fun x -> eval_cps [] 4 (...) '
        'and the frame Right (Mul, 4, []); the end is Fun.id and the empty '
        'list. While 3 is evaluated, after 2 has been returned, the whole '
        'context is (2 + hole) * 4. Its inner layer 2 + hole is the closure '
        'fun y -> k (apply Add 2 y) and the frame Combine (Add, 2); the '
        'outer layer is unchanged. A Right frame holds syntax still to '
        'evaluate, a Combine frame holds a number already computed.')
    f.text(40, 84, 'Evaluating (2 + 3) * 4. Read each block from the innermost layer outwards.', 21)
    cols = [(186, 240), (436, 364), (810, 254)]
    heads = [('context', 'expression with a hole'),
             ('continuation (eval_cps)', 'a function waiting for a number'),
             ('frame (machine)', 'inner layer = top of stack')]
    for (x, w), (h, sub) in zip(cols, heads):
        f.text(x + 12, 124, h, 21, bold=True)
        f.text(x + 12, 150, sub, 19, MUTED)
    blocks = [
        (166, 'While 2 is evaluated', '(hole + 3) * 4',
         [('inner layer', 'hole + 3', 'fun x -> eval_cps [] 3 (...)', 'Right (Add, 3, [])'),
          ('outer layer', 'hole * 4', 'fun x -> eval_cps [] 4 (...)', 'Right (Mul, 4, [])'),
          ('end', 'nothing around', 'Fun.id', '[]')]),
        (390, 'While 3 is evaluated, after 2 has been returned', '(2 + hole) * 4',
         [('inner layer', '2 + hole', 'fun y -> k (apply Add 2 y)', 'Combine (Add, 2)'),
          ('outer layer', 'hole * 4', 'fun x -> eval_cps [] 4 (...)', 'Right (Mul, 4, [])'),
          ('end', 'nothing around', 'Fun.id', '[]')])]
    for y0, title, whole, rows in blocks:
        f.rect(36, y0, 1028, 38, PALE, PALE, 8)
        f.text(52, y0 + 27, title, 21, bold=True)
        f.text(820, y0 + 27, 'whole context:', 20, MUTED, 'end')
        code(f, 832, y0 + 27, whole, 21, bold=True)
        for i, (name, ctx, k, frame) in enumerate(rows):
            y = y0 + 48 + i * 54
            f.text(52, y + 30, name, 20, MUTED)
            end = name == 'end'
            for (x, w), s in zip(cols, [ctx, k, frame]):
                f.rect(x, y, w, 46, 'white' if end else WARM, LINE if end else AMBER, 8)
                if s == 'nothing around':
                    f.text(x + 12, y + 30, s, 20, MUTED)
                else:
                    code(f, x + 12, y + 30, s, 19, bold=not end)
    f.text(40, 634, 'A Right frame still holds syntax to evaluate; a Combine frame holds a number already computed.', 21, bold=True)
    return f


FIGURES = [composition, factorial_profile, exception_unwinding,
           store_aliasing, program_tree, call_stack, unfold_frames,
           closure_chain, three_representations]
