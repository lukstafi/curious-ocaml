# Diagrams for Chapter 1. Rendered by scripts/render_figures.py, which supplies
# Figure, the colors and math. Text must stay within Latin-1 for the PDF fonts.


def chars(x, size, start, end):
    """The horizontal extent of characters start..end-1 of monospace text at x."""
    return x + 0.6 * size * start, x + 0.6 * size * end


def underline(f, x, y, size, start, end, color):
    a, b = chars(x, size, start, end)
    f.line([(a, y + 7), (b, y + 7)], color, 3)


def highlight(f, x, y, size, start, end, fill, stroke):
    """A box behind characters start..end-1; call it before drawing the text."""
    a, b = chars(x, size, start, end)
    f.rect(a - 7, y - size - 4, b - a + 14, size + 16, fill, stroke, 7)


def first_session():
    f = Figure(1, 'ch1-first-session', 520, 'The toplevel reads first.ml one phrase at a time',
        'The three phrases of first.ml in order. For let double x = x + x the '
        'toplevel answers val double : int -> int = <fun>; for let answer = '
        'double 3 it answers val answer : int = 6; the assertion prints nothing. '
        'An arrow runs from the use of double in the second phrase to its '
        'definition in the first, and from the use of answer in the third '
        'phrase to its definition in the second: a phrase can use only names '
        'defined above it.')
    f.text(40, 84, 'At the prompt,', 21)
    f.text(190, 84, '#use "first.ml";;', 22, mono=True, bold=True)
    f.text(432, 84, 'processes the file from top to bottom.', 21)
    f.text(58, 126, 'Phrase in first.ml', 20, MUTED, bold=True)
    f.text(470, 126, 'The toplevel answers', 20, MUTED, bold=True)
    f.text(864, 126, 'Names defined', 20, MUTED, bold=True)
    phrases = ['let double x = x + x', 'let answer = double 3',
               'let () = assert (answer = 6)']
    answers = ['val double : int -> int = <fun>', 'val answer : int = 6', None]
    names = [['double'], ['double', 'answer'], ['double', 'answer']]
    x, size = 58, 22
    for i in range(3):
        y = 142 + i * 98
        f.rect(36, y, 1028, 70, 'white', LINE, 10, 1)
        f.text(x, y + 44, phrases[i], size, mono=True)
        if answers[i]:
            f.text(470, y + 44, answers[i], 20, TEAL, mono=True)
        else:
            f.text(470, y + 44, 'nothing: the assertion holds', 20, MUTED)
        for j, name in enumerate(names[i]):
            new = j == i
            f.rect(864 + j * 98, y + 17, 90, 36, PALE if new else 'white',
                   TEAL if new else LINE, 7, 2 if new else 1)
            f.text(909 + j * 98, y + 42, name, 19, anchor='middle', mono=True)
    for i, (use, name_end) in enumerate([(13, 19), (17, 23)]):
        top, below = 142 + i * 98, 142 + (i + 1) * 98
        underline(f, x, top + 44, size, 4, 10, TEAL)
        a, b = chars(x, size, use, name_end)
        target = sum(chars(x, size, 4, 10)) / 2
        f.line([((a + b) / 2, below + 24), (target, top + 57)], TEAL, 2, True)
    f.text(40, 462, 'Each phrase is type-checked and evaluated before the next one is read.', 21)
    f.text(40, 494, 'So a phrase can use only the names defined above it, as the arrows show.', 21, bold=True)
    return f


def let_scope():
    f = Figure(1, 'ch1-let-scope', 500, 'Two bindings of outer, two scopes',
        'The three lines let outer = 10, let inner = let outer = 3 in double '
        'outer, and let () = assert (inner = 6 && outer = 10). A large region '
        'covering the second and third lines is the scope of the top-level '
        'outer, which is 10. A small box around double outer is the scope of '
        'the local outer, which is 3, so inner is double 3 = 6. The use of '
        'outer on the third line lies outside the small box and means 10.')
    x, size = 70, 24
    f.text(40, 84, 'The boxes show where each binding of outer is visible.', 21)
    f.text(x, 134, 'let outer = 10', size, mono=True)
    underline(f, x, 134, size, 4, 9, TEAL)
    f.text(310, 134, 'a top-level binding: visible in the rest of the file', 20, MUTED)
    f.rect(40, 160, 1024, 236, PALE, TEAL)
    f.text(60, 192, 'Scope of the top-level outer: here outer means 10, unless a nearer binding hides it.', 20, TEAL, bold=True)
    highlight(f, x, 276, size, 29, 41, WARM, AMBER)
    f.text(x, 276, 'let inner = let outer = 3 in double outer', size, mono=True)
    underline(f, x, 276, size, 16, 21, AMBER)
    use = sum(chars(x, size, 36, 41)) / 2
    binder = sum(chars(x, size, 16, 21)) / 2
    f.curve((use, 246), ((use + binder) / 2, 196), (binder, 252), AMBER, 2, True)
    f.line([(668, 268), (688, 268)], AMBER, 2)
    f.text(696, 262, 'scope of the local outer:', 20, AMBER, bold=True)
    f.text(696, 288, 'here outer means 3,', 20)
    f.text(696, 314, 'so inner = double 3 = 6', 20)
    f.text(x, 362, 'let () = assert (inner = 6 && outer = 10)', size, mono=True)
    underline(f, x, 362, size, 30, 35, TEAL)
    f.text(696, 362, 'outside the small box:', 20, TEAL, bold=True)
    f.text(696, 386, 'outer means 10 again', 20)
    f.text(40, 436, 'A local binding ends where its body ends.', 21, bold=True)
    f.text(40, 468, 'Inside the body it hides the outer binding; it never changes it.', 21)
    return f


def assumption_scope():
    f = Figure(1, 'ch1-assumption-scope', 520, 'An assumption is scoped like a parameter',
        'Two panels side by side. On the left, a proof of a implies (a and a): '
        'a box marks the scope of the assumption a labelled x, which is used '
        'twice to reach a and a; below the box the assumption is discharged and '
        'the conclusion is a implies (a and a). On the right, the program fun x '
        '-> (x, x): a box marks the scope of the parameter x of type a, used '
        'twice in the body (x, x) of type a * a; below the box the function '
        "has type 'a -> 'a * 'a. Corresponding lines are joined: assumption "
        'and parameter, conclusion and body, discharged implication and function.')
    for left, proof in [(36, True), (594, False)]:
        f.text(left + 4, 98, 'A proof of the proposition' if proof else 'A program of the type', 21, bold=True)
        f.text(left + (278 if proof else 232), 98, 'a -> (a and a)' if proof else "'a -> 'a * 'a", 21, mono=True, bold=True)
        f.rect(left, 116, 470, 236, WARM, AMBER)
        f.text(left + 454, 144, 'scope of the assumption x' if proof else 'scope of the parameter x',
               19, AMBER, anchor='end', bold=True)
        if proof:
            f.text(left + 24, 196, '[a]', 26, mono=True, bold=True)
            f.text(left + 72, 182, 'x', 19, mono=True, bold=True)
        else:
            f.text(left + 24, 196, "x : 'a", 24, mono=True, bold=True)
        f.text(left + 454, 196, 'assume a, labelled x' if proof else 'the parameter', 20, MUTED, anchor='end')
        f.line([(left + 46, 212), (left + 46, 288)], INK, 2, False, True)
        f.text(left + 76, 244, 'steps that may use x as often' if proof else 'an expression that may use x', 20, MUTED)
        f.text(left + 76, 270, 'as needed: here, twice' if proof else 'as often as needed: here, twice', 20, MUTED)
        f.text(left + 24, 326, 'a and a' if proof else "(x, x) : 'a * 'a", 24 if proof else 22, mono=True, bold=True)
        f.text(left + 454, 326, 'the conclusion so far' if proof else 'the body', 20, MUTED, anchor='end')
        f.line([(left + 16, 370), (left + 454, 370)], INK, 2)
        if proof:
            f.text(left + 24, 408, 'a -> (a and a)', 24, mono=True, bold=True)
            f.text(left + 454, 408, 'using x', 20, MUTED, anchor='end')
            f.text(left + 4, 446, 'x is discharged: a is no longer assumed.', 20)
        else:
            f.text(left + 24, 408, "fun x -> (x, x) : 'a -> 'a * 'a", 22, mono=True, bold=True)
            f.text(left + 4, 446, 'x is not visible outside the function.', 20)
    for y in [188, 318, 400]:
        f.line([(512, y), (588, y)], MUTED, 2, False, True)
    f.text(40, 494, 'Read across: assumption and parameter, conclusion and body, discharge and fun.', 21, bold=True)
    return f


def cases_tagged():
    f = Figure(1, 'ch1-cases-tagged', 470, 'A variant value carries a tag, and cases reads it',
        'Two rows. The value Left 3 is drawn as a box with the tag Left and the '
        'contents 3; the tag selects the branch Left a -> f a, which binds a to '
        '3 and computes (+) 1 3, giving 4 of type int. The value Right "four" '
        'has the tag Right and the contents "four"; the tag selects the branch '
        'Right b -> g b, which computes String.length "four", also giving 4 of '
        'type int. Both branches produce the same type, as both cases of a '
        'proof by cases reach the same conclusion.')
    f.text(40, 84, 'cases f g = function Left a -> f a | Right b -> g b', 22, mono=True)
    f.text(40, 114, 'called below with', 20, MUTED)
    f.text(212, 114, 'f = (+) 1', 20, mono=True)
    f.text(338, 114, 'and', 20, MUTED)
    f.text(384, 114, 'g = String.length', 20, mono=True)
    f.text(40, 156, 'A value: tag and contents', 20, MUTED, bold=True)
    f.text(330, 156, 'The branch the tag selects', 20, MUTED, bold=True)
    f.text(640, 156, 'What it computes', 20, MUTED, bold=True)
    f.text(1007, 156, 'Result', 20, MUTED, anchor='middle', bold=True)
    rows = [('Left', '3', 'Left a -> f a', 'binds a to 3', '(+) 1 3'),
            ('Right', '"four"', 'Right b -> g b', 'binds b to "four"', 'String.length "four"')]
    for i, (tag, contents, branch, binds, work) in enumerate(rows):
        y = 172 + i * 104
        f.rect(40, y, 110, 74, WARM, AMBER, 8)
        f.text(95, y + 45, tag, 22, AMBER, anchor='middle', mono=True, bold=True)
        f.rect(150, y, 130, 74, 'white', AMBER, 8)
        f.text(215, y + 45, contents, 22, anchor='middle', mono=True)
        f.line([(284, y + 37), (326, y + 37)], TEAL, 2, True)
        f.rect(330, y, 270, 74, 'white', LINE, 8)
        f.text(346, y + 31, branch, 22, mono=True, bold=True)
        f.text(346, y + 59, binds, 19, MUTED)
        f.line([(604, y + 37), (636, y + 37)], TEAL, 2, True)
        f.rect(640, y, 274, 74, 'white', LINE, 8)
        f.text(656, y + 45, work, 20, mono=True)
        f.line([(918, y + 37), (946, y + 37)], TEAL, 2, True)
        f.rect(950, y, 114, 74, PALE, TEAL, 8)
        f.text(1007, y + 45, '4 : int', 22, anchor='middle', mono=True, bold=True)
    f.text(40, 412, 'A value has one tag, so exactly one branch runs. Both branches give an int:', 21)
    f.text(40, 444, 'the two cases must reach the same conclusion c, whichever one applies.', 21, bold=True)
    return f


def let_rec_scope():
    f = Figure(1, 'ch1-let-rec-scope', 480, 'Where can the defined name be used?',
        'Two definitions with the part where the defined name x is visible '
        'shaded. In let x = e1 in e2 only e2 is shaded; the example is let outer '
        '= 3 in double outer, with double outer shaded. In let rec x = e1 in e2 '
        'both e1 and e2 are shaded; the example is let rec count = function Zero '
        '-> 0 | Succ n -> 1 + count n, where the definition itself is shaded '
        'and uses count.')
    x, size, ex, small = 60, 28, 112, 20
    f.text(40, 84, 'Shaded: the part of the program where the name being defined is visible.', 21)
    for i, rec in enumerate([False, True]):
        y = 108 + i * 164
        f.rect(36, y, 1028, 146, 'white', LINE, 10, 1)
        code = 'let rec x = e1 in e2' if rec else 'let x = e1 in e2'
        shift = 4 if rec else 0
        if rec: highlight(f, x, y + 52, size, 12, 14, PALE, TEAL)
        highlight(f, x, y + 52, size, 14 + shift, 16 + shift, PALE, TEAL)
        f.text(x, y + 52, code, size, mono=True, bold=True)
        underline(f, x, y + 52, size, 4 + shift, 5 + shift, AMBER)
        f.text(470, y + 40, 'x is visible in e1 as well as in e2:' if rec else 'x is visible in e2 only:', 21, bold=True)
        f.text(470, y + 68, 'the definition can refer to itself.' if rec else 'an x inside e1 means an earlier x.', 21)
        f.text(x, y + 116, 'e.g.', small, MUTED)
        if rec:
            example = 'let rec count = function Zero -> 0 | Succ n -> 1 + count n'
            highlight(f, ex, y + 116, small, 16, 58, PALE, TEAL)
            underline(f, ex, y + 116, small, 8, 13, AMBER)
            underline(f, ex, y + 116, small, 51, 56, TEAL)
        else:
            example = 'let outer = 3 in double outer'
            highlight(f, ex, y + 116, small, 17, 29, PALE, TEAL)
            underline(f, ex, y + 116, small, 4, 9, AMBER)
            underline(f, ex, y + 116, small, 24, 29, TEAL)
        f.text(ex, y + 116, example, small, mono=True)
    f.text(40, 462, 'With rec, the name is already in scope inside its own definition: recursion.', 21, bold=True)
    return f


FIGURES = [first_session, let_scope, assumption_scope, cases_tagged, let_rec_scope]
