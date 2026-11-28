# Diagrams for Chapter 9. Rendered by scripts/render_figures.py, which supplies
# Figure, the colors and math. Every value drawn here is established by an
# executed block of chapter9/README.md.


def dashed_box(f, x, y, w, h, color=MUTED):
    """The outline of a box in dashes (rect has no dashed stroke)."""
    f.line([(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)],
           color, 2, dashed=True)


def frame(f, x, y, w, caption, code, fill='white', stroke=LINE, h=74, size=19):
    """One stack frame: a muted caption above a line of code."""
    f.rect(x, y, w, h, fill, stroke, 8)
    f.text(x + 14, y + 27, caption, 19, MUTED)
    f.text(x + 14, y + 57, code, size, mono=True, bold=True)


def perform_continue():
    f = Figure(9, 'ch9-perform-continue', 600,
        'perform hands the rest of the computation to the handler',
        'Three snapshots of the call stack while answer () runs greeting () '
        'under a handler for Ask. First, greeting has a pending concatenation '
        '"Hello, " ^ hole and performs Ask; control goes to the handler frame '
        'below it. Second, the frame of greeting has been taken off the stack '
        'and is the value k; the handler branch effect Ask, k runs. Third, '
        'continue k "reader" puts the frame back with the hole filled, the '
        'concatenation finishes, and "Hello, reader" is returned to the '
        'value branch of the handler.')
    f.text(40, 84, 'answer () runs greeting () under a handler for Ask. '
                   'The stack grows upwards.', 21)
    heads = ['1. greeting performs Ask', '2. The handler owns k',
             '3. continue k "reader"']
    for i, head in enumerate(heads):
        x = 36 + i * 349
        f.rect(x, 108, 330, 398, 'white', LINE)
        f.text(x + 16, 142, head, 22, bold=True)
    # Panel 1: perform Ask on top of the pending concatenation.
    x = 36 + 20
    f.rect(x + 50, 166, 170, 44, WARM, AMBER, 8)
    f.text(x + 135, 195, 'perform Ask', 20, AMBER, anchor='middle', mono=True, bold=True)
    frame(f, x, 222, 270, 'greeting, waiting for a string', '"Hello, " ^ [ ]')
    frame(f, x, 308, 270, 'handler in answer', 'match greeting () with', PALE, TEAL)
    f.line([(x + 220, 188), (x + 292, 188), (x + 292, 345), (x + 274, 345)], AMBER, 3, True)
    f.text(x, 420, 'Control goes down the stack', 20)
    f.text(x, 448, 'to the nearest handler with', 20)
    f.text(x, 476, 'a case for Ask.', 20)
    # Panel 2: the frame of greeting is detached and named k.
    x = 36 + 349 + 20
    f.text(x, 196, 'k =', 22, TEAL, bold=True, mono=True)
    frame(f, x + 50, 166, 240, 'taken off the stack', '"Hello, " ^ [ ]', WARM, WARM)
    dashed_box(f, x + 50, 166, 240, 74, AMBER)
    frame(f, x, 308, 270, 'handler in answer, running', '| effect Ask, k ->', PALE, TEAL)
    f.text(x, 420, 'The frames of greeting are', 20)
    f.text(x, 448, 'now a value. The handler', 20)
    f.text(x, 476, 'decides what to do with it.', 20)
    # Panel 3: the frame is back, with the hole filled.
    x = 36 + 2 * 349 + 20
    frame(f, x, 222, 270, 'greeting, resumed', '"Hello, " ^ "reader"')
    frame(f, x, 308, 270, 'handler in answer', '| text -> text', PALE, TEAL)
    f.curve((x + 270, 259), (x + 318, 302), (x + 274, 345), TEAL, 3, True)
    f.text(x, 420, 'k is put back; the hole gets', 20)
    f.text(x, 448, '"reader". The value branch', 20)
    f.text(x, 476, 'receives "Hello, reader".', 20)
    f.rect(36, 524, 1028, 54, WARM, AMBER, 10)
    f.text(56, 559, 'The frames are moved, not copied: a continuation can be '
                    'resumed only once.', 22, bold=True)
    return f


def gadt_node(f, cx, y, code, typ, value, fill=PALE, stroke=TEAL, muted=False, w=240):
    """A typed expression node: constructor, index type, and what eval returns."""
    f.rect(cx - w / 2, y, w, 104, fill, stroke, 10)
    f.text(cx, y + 30, code, 21, anchor='middle', mono=True, bold=True)
    f.text(cx, y + 62, typ, 20, TEAL if not muted else MUTED, anchor='middle', mono=True)
    f.text(cx, y + 92, value, 20, MUTED if muted else INK, anchor='middle')


def gadt_eval_tree():
    f = Figure(9, 'ch9-gadt-eval-tree', 640,
        'Every node of a typed expression carries its result type',
        'The expression If (Less (Number 1., Number 2.), Number 3., Number 4.) '
        'drawn as a tree. The root If has type float exp and eval returns 3. '
        'Its condition Less has type bool exp and eval returns true; the two '
        'children of Less are Number 1. and Number 2., both of type float exp, '
        'with values 1. and 2. The yes-branch Number 3. has type float exp and '
        'eval returns 3. The no-branch Number 4. has type float exp and is not '
        'evaluated because the condition is true. In each branch of eval the '
        'matched constructor determines the type variable a: bool for Less, '
        'float for Number and Add.')
    f.text(40, 84, 'If (Less (Number 1., Number 2.), Number 3., Number 4.)', 20, mono=True)
    f.text(720, 84, 'and what eval returns at each node', 20, MUTED)
    for cx, label in [(900, 'no'), (250, 'condition'), (600, 'yes')]:
        color = LINE if label == 'no' else TEAL
        f.line([(550, 216), (550, 240), (cx, 240), (cx, 272)], color, 2)
        f.text(cx + 12, 264, label, 19, MUTED, mono=True)
    for cx, label in [(160, 'e1'), (420, 'e2')]:
        f.line([(250, 376), (250, 400), (cx, 400), (cx, 432)], AMBER, 2)
        f.text(cx + 12, 424, label, 19, MUTED, mono=True)
    gadt_node(f, 550, 112, 'If (condition, yes, no)', 'float exp', 'eval returns 3.', w=330)
    gadt_node(f, 250, 272, 'Less (e1, e2)', 'bool exp', 'eval returns true', WARM, AMBER)
    gadt_node(f, 600, 272, 'Number 3.', 'float exp', 'eval returns 3.')
    gadt_node(f, 900, 272, 'Number 4.', 'float exp', 'not evaluated', 'white', LINE, True)
    gadt_node(f, 160, 432, 'Number 1.', 'float exp', 'eval returns 1.')
    gadt_node(f, 420, 432, 'Number 2.', 'float exp', 'eval returns 2.')
    f.rect(36, 556, 1028, 64, 'white', LINE, 10)
    f.text(56, 583, 'eval : type a. a exp -> a', 20, mono=True, bold=True)
    f.text(388, 583, 'In the Less branch a = bool; in the Number and Add branches a = float.', 20)
    f.text(56, 609, 'If takes a from its branches: here a = float, although its condition is a bool exp.', 20)
    return f


def queue_cells(f, x, y, names):
    """A queue drawn front first; an empty queue is a muted word."""
    if not names:
        f.text(x, y + 29, 'empty', 19, MUTED)
    for i, name in enumerate(names):
        main = name == 'main'
        f.rect(x + i * 84, y, 76, 42, WARM if main else PALE, AMBER if main else TEAL, 7)
        f.text(x + i * 84 + 38, y + 29, name, 20, anchor='middle', mono=True, bold=True)


def threads_queue():
    f = Figure(9, 'ch9-threads-queue', 690,
        'The ready queue decides the order',
        'The A/B program on the Threads scheduler, one row per job taken from '
        'the ready queue. At the start the queue holds main. Main forks A and '
        'B and parks itself on the promise of A; the queue is A, B. A logs A1 '
        'and yields; the queue is B, A. B logs B1 and yields; the queue is A, '
        'B. A logs A2 and finishes, and its promise moves main into the queue: '
        'B, main. B logs B2 and finishes; the queue is main. Main resumes, '
        'finds the promise of B done, and returns; the queue is empty. The '
        'logged events in order are A1, B1, A2, B2.')
    f.text(40, 84, 'run takes the job at the front; yields and wake-ups join '
                   'at the back.', 21)
    cols = [(52, 'Job taken'), (176, 'What it does'), (598, 'Logs'),
            (682, 'Ready queue afterwards'), (930, 'Parked on A')]
    for x, head in cols:
        f.text(x, 126, head, 20, bold=True)
    rows = [('', 'run forks the main thread', '', ['main'], []),
            ('main', 'forks A, forks B, awaits A', '', ['A', 'B'], ['main']),
            ('A', 'logs, then yields', 'A1', ['B', 'A'], ['main']),
            ('B', 'logs, then yields', 'B1', ['A', 'B'], ['main']),
            ('A', 'logs, finishes: A\'s promise wakes main', 'A2', ['B', 'main'], []),
            ('B', 'logs, finishes', 'B2', ['main'], []),
            ('main', 'B is already done; main returns', '', [], [])]
    for i, (job, what, logged, queue, parked) in enumerate(rows):
        y = 144 + i * 66
        f.rect(36, y, 1028, 58, 'white' if i % 2 else PAPER, LINE, 8, 1)
        if job:
            queue_cells(f, 52, y + 8, [job])
        else:
            f.text(52, y + 37, 'start', 19, MUTED)
        f.text(176, y + 37, what, 20)
        if logged:
            f.text(600, y + 38, logged, 22, AMBER, mono=True, bold=True)
        queue_cells(f, 682, y + 8, queue)
        if parked:
            queue_cells(f, 930, y + 8, parked)
        else:
            f.text(930, y + 37, '-', 19, MUTED)
    f.rect(36, 616, 1028, 54, WARM, AMBER, 10)
    f.text(56, 651, 'Read the Logs column downwards: A1, B1, A2, B2, '
                    'the asserted trace.', 22, bold=True)
    return f


def state_box(f, x, y, title, lines, fill, stroke):
    f.rect(x, y, 230, 104, fill, stroke)
    f.text(x + 115, y + 34, title, 24, anchor='middle', bold=True, mono=True)
    for i, s in enumerate(lines):
        f.text(x + 115, y + 64 + 25 * i, s, 19, MUTED if fill == 'white' else INK, anchor='middle')


def task_states():
    f = Figure(9, 'ch9-task-states', 640,
        'The life of a task',
        'A state machine with four states. New: the function has not been '
        'called. Running: the task is executing. Paused: the task holds the '
        'closures resume and abort, which consume its continuation. Finished: '
        'the result is Ok or Error. Transitions: New to Running when drive '
        'takes the task from the queue for its first turn. Running to Paused '
        'at a yield or at an await of an unfinished task. Paused to Running '
        'when drive resumes it or when stop aborts it with Cancelled; in both '
        'cases the state is set to Running before the continuation is '
        'consumed. Running to Finished when the function returns or raises. '
        'New to Finished when the task is cancelled before its first turn, '
        'with Error Cancelled and without calling its function.')
    f.curve((175, 196), (550, 50), (925, 190), AMBER, 3, True, True)
    f.rect(292, 96, 516, 34, PAPER, PAPER, 0, 0)
    f.text(550, 120, 'cancelled before its first turn: f is never called', 20,
           AMBER, anchor='middle', bold=True)
    state_box(f, 60, 196, 'New f', ['created, queued,', 'f not yet called'], 'white', LINE)
    state_box(f, 435, 196, 'Running', ['executing', '(no stored continuation)'], 'white', TEAL)
    state_box(f, 810, 196, 'Finished r', ['r is Ok () or', 'Error exn'], 'white', LINE)
    state_box(f, 435, 440, 'Paused s', ['s holds resume and abort,', 'the two uses of k'], PALE, TEAL)
    f.line([(290, 248), (425, 248)], TEAL, 3, True)
    f.text(358, 236, 'first turn', 19, anchor='middle')
    f.text(358, 274, 'drive starts f', 19, MUTED, anchor='middle')
    f.line([(665, 248), (800, 248)], TEAL, 3, True)
    f.text(733, 236, 'f returns', 19, anchor='middle')
    f.text(733, 274, 'or raises', 19, MUTED, anchor='middle')
    f.line([(500, 300), (500, 430)], TEAL, 3, True)
    f.text(484, 352, 'yield, or await of', 20, anchor='end')
    f.text(484, 380, 'an unfinished task', 20, anchor='end')
    f.line([(600, 440), (600, 310)], AMBER, 3, True)
    f.text(618, 338, 'state becomes Running first, then', 20, AMBER, bold=True)
    f.text(618, 368, 'drive calls resume: continue k', 20)
    f.text(618, 396, 'or stop calls abort: discontinue k', 20)
    f.text(618, 424, '(cancel, failure, end of run)', 19, MUTED)
    f.rect(36, 566, 1028, 56, WARM, AMBER, 10)
    f.text(56, 601, 'Only a Paused task owns a continuation, and both ways out '
                    'empty the slot before using it.', 22, bold=True)
    return f


def cause_node(f, x, y, w, name, code):
    f.rect(x, y, w, 84, PALE, TEAL)
    f.text(x + 18, y + 33, name, 23, bold=True)
    f.text(x + w - 18, y + 33, 'Sample', 20, TEAL, anchor='end', bold=True)
    f.text(x + 18, y + 66, code, 20, mono=True)


def evidence_node(f, x, y, name, prob):
    f.rect(x, y, 480, 158, WARM, AMBER)
    f.text(x + 18, y + 33, name, 23, bold=True)
    f.text(x + 462, y + 33, 'told: yes', 20, AMBER, anchor='end', bold=True)
    f.text(x + 18, y + 66, prob, 19, mono=True)
    f.text(x + 18, y + 104, 'burglary', 19, mono=True, bold=True)
    f.text(x + 206, y + 104, 'Sample, Fail if "no"', 20)
    f.text(x + 18, y + 136, 'burglary_soft', 19, mono=True, bold=True)
    f.text(x + 206, y + 136, 'Observe p', 20)


def burglary_operations():
    f = Figure(9, 'ch9-burglary-operations', 720,
        'Which operation each node of the network performs',
        'The burglary network with the effect operations of the two models. '
        'Earthquake is a Sample, flip 0.002. Burglary is a Sample, flip 0.001. '
        'Alarm is a Sample, flip alarm_prob, where alarm_prob is 0.001 with '
        'neither cause, 0.29 with an earthquake only, 0.94 with a burglary '
        'only and 0.95 with both. The evidence nodes John phones and Mary '
        'phones differ between the models. In burglary each is a Sample with '
        'probability p followed by Fail if the sampled answer is no. In '
        'burglary_soft each is an Observe of p. For John p is 0.9 with the '
        'alarm and 0.05 without; for Mary 0.7 and 0.01. Exact enumeration of '
        'either model gives Safe 0.540, Burglary 0.284, Earthquake 0.175, and '
        'Both below 0.001.')
    f.text(40, 84, 'Both neighbours phoned. The two models share the draws '
                   'and differ at the evidence.', 21)
    cause_node(f, 110, 106, 320, 'Earthquake', 'flip 0.002')
    cause_node(f, 670, 106, 320, 'Burglary', 'flip 0.001')
    f.line([(270, 190), (430, 246)], TEAL, 3, True)
    f.line([(830, 190), (670, 246)], TEAL, 3, True)
    f.rect(300, 250, 500, 150, PALE, TEAL)
    f.text(318, 283, 'Alarm', 23, bold=True)
    f.text(782, 283, 'Sample', 20, TEAL, anchor='end', bold=True)
    f.text(318, 316, 'flip alarm_prob', 20, mono=True)
    for i, (case, p) in enumerate([('neither', '0.001'), ('earthquake only', '0.29'),
                                   ('burglary only', '0.94'), ('both', '0.95')]):
        x, y = 318 + (i % 2) * 250, 350 + (i // 2) * 30
        f.text(x, y, case, 19, MUTED)
        f.text(x + 222, y, p, 19, anchor='end', mono=True, bold=True)
    f.line([(430, 400), (290, 446)], AMBER, 3, True)
    f.line([(670, 400), (810, 446)], AMBER, 3, True)
    evidence_node(f, 50, 452, 'John phones', 'p = if alarm then 0.9 else 0.05')
    evidence_node(f, 570, 452, 'Mary phones', 'p = if alarm then 0.7 else 0.01')
    f.rect(36, 632, 1028, 68, 'white', LINE, 10)
    f.text(56, 660, 'Exact.infer on either model:', 20, bold=True)
    f.text(56, 688, 'Safe 0.540    Burglary 0.284    Earthquake 0.175    Both < 0.001', 20, mono=True)
    return f


def sample_node(f, cx, y, label, fill=PALE, stroke=TEAL, w=118):
    """A point where the model performs Sample and the trace must answer."""
    f.rect(cx - w / 2, y, w, 44, fill, stroke, 8)
    f.text(cx, y + 30, label, 20, anchor='middle', mono=True, bold=True)


def leaf(f, cx, y, wins, p, on):
    f.rect(cx - 50, y, 100, 70, PALE if wins else 'white', TEAL if on else LINE, 8, 4 if on else 2)
    f.text(cx, y + 28, 'win' if wins else 'lose', 20, TEAL if wins else MUTED, anchor='middle', bold=True)
    f.text(cx, y + 56, p, 20, anchor='middle', mono=True)


def drop(f, parent, bar_y, child, label, on=False):
    """An elbow edge from parent down to child; the answer sits beside the drop."""
    (px, py), (cx, cy) = parent, child
    f.line([(px, py), (px, bar_y), (cx, bar_y), (cx, cy)], TEAL if on else LINE, 5 if on else 2)
    f.text(cx + 12, cy - 9, label, 19, INK if on else MUTED, bold=on)


def monty_replay_tree():
    f = Figure(9, 'ch9-monty-replay-tree', 736,
        'A trace names one path through the tree of choices',
        'The tree of choices of monty_hall with switching. The first Sample '
        'picks the prize door A, B or C with probability one third each. Only '
        'the subtree for prize A is drawn in full; the other two have the '
        'same shape. The second Sample picks the chosen door with probability '
        'one third each. If the chosen door is the prize door A, the third '
        'Sample picks the opened door B or C with probability one half, and '
        'both leaves lose with path probability 1/18. If the chosen door is B '
        'or C, the host has one door to open, the third Sample has a single '
        'alternative, and the leaf wins with path probability 1/9. The path '
        'with trace 0, 1, 0, meaning prize A, chosen B, opened C, is '
        'highlighted. Reaching its leaf takes four runs of the model: with '
        'traces empty, 0, and 0, 1, each run stops at a Sample that the trace '
        'cannot answer, and with trace 0, 1, 0 the run returns the leaf true '
        'with likelihood 1. Over the whole tree six leaves lose with 1/18 '
        'each and six win with 1/9 each, so winning has probability 2/3.')
    f.text(40, 84, 'monty_hall ~switch:true. A box is a Sample; an edge is one '
                   'answer: index = door, probability.', 20)
    # Unhighlighted edges first, the highlighted path on top of them.
    drop(f, (560, 152), 184, (720, 218), '1 = B, 1/3')
    drop(f, (560, 152), 184, (910, 218), '2 = C, 1/3')
    drop(f, (330, 262), 300, (150, 340), '0 = A, 1/3')
    drop(f, (330, 262), 300, (510, 340), '2 = C, 1/3')
    drop(f, (150, 384), 414, (92, 452), '0 = B, 1/2')
    drop(f, (150, 384), 414, (208, 452), '1 = C, 1/2')
    drop(f, (510, 384), 414, (510, 452), '0 = B, 1')
    drop(f, (560, 152), 184, (330, 218), '0 = A, 1/3', True)
    drop(f, (330, 262), 300, (330, 340), '1 = B, 1/3', True)
    drop(f, (330, 384), 414, (330, 452), '0 = C, 1', True)
    sample_node(f, 560, 108, 'prize?')
    sample_node(f, 330, 218, 'chosen?')
    sample_node(f, 720, 218, 'chosen?', 'white', LINE)
    sample_node(f, 910, 218, 'chosen?', 'white', LINE)
    f.text(815, 292, 'same shape as the', 19, MUTED, anchor='middle')
    f.text(815, 318, 'subtree for prize A', 19, MUTED, anchor='middle')
    sample_node(f, 150, 340, 'opened?', 'white', LINE)
    sample_node(f, 330, 340, 'opened?')
    sample_node(f, 510, 340, 'opened?', 'white', LINE)
    leaf(f, 92, 452, False, '1/18', False)
    leaf(f, 208, 452, False, '1/18', False)
    leaf(f, 330, 452, True, '1/9', True)
    leaf(f, 510, 452, True, '1/9', False)
    f.text(330, 552, 'trace [0; 1; 0]', 20, TEAL, anchor='middle', mono=True, bold=True)
    # The four runs that reach the highlighted leaf.
    f.rect(600, 360, 464, 216, 'white', LINE)
    f.text(614, 392, 'Four runs of the model reach that leaf', 21, bold=True)
    runs = [('attempt f []', 'Node, 3 weights'),
            ('attempt f [0]', 'Node, 3 weights'),
            ('attempt f [0; 1]', 'Node, 1 weight'),
            ('attempt f [0; 1; 0]', 'Leaf (true, 1.)')]
    for i, (call, outcome) in enumerate(runs):
        y = 430 + i * 38
        f.text(614, y, call, 19, mono=True)
        f.line([(840, y - 6), (862, y - 6)], MUTED, 2, True)
        f.text(872, y, outcome, 19, TEAL if i == 3 else INK, mono=True, bold=i == 3)
    f.rect(36, 598, 1028, 118, WARM, AMBER, 10)
    f.text(56, 632, 'Each run restarts the model and stops at the first Sample '
                    'the trace cannot answer.', 21)
    f.text(56, 664, 'The subtrees for prize B and prize C repeat this one, so '
                    'in all there are', 21)
    f.text(56, 694, '6 losing leaves of 1/18 and 6 winning leaves of 1/9:', 21)
    f.text(646, 695, 'P(win) = 6 × 1/9 = 2/3', 22, mono=True, bold=True)
    return f


def run_cell(f, x, y, top, bottom, fill, stroke, color=INK):
    f.rect(x, y, 142, 60, fill, stroke, 8)
    f.text(x + 71, y + 25, top, 19, color, anchor='middle', bold=True)
    f.text(x + 71, y + 49, bottom, 19, color, anchor='middle')


def weight_bar(f, x, y, weight, label, fill, stroke):
    f.rect(x, y, 230 * weight, 34, fill, stroke, 6)
    f.text(x + 230 * weight + 10, y + 25, label, 19, mono=True)


def particle_replay():
    f = Figure(9, 'ch9-particle-replay', 830,
        'A particle is a trace: replay advances it, resampling copies it',
        'Top: the three runs of one particle of observed_then_draw whose '
        'first flip chose index 0, meaning true. Run 1, with the empty trace, '
        'makes a fresh draw at the first flip and pauses with trace 0 and '
        'weight 1. Run 2, with trace 0, replays the first flip, counts the '
        'observation by multiplying the weight by 0.8, makes a fresh draw at '
        'the second flip, here index 1, and pauses with trace 0, 1 and weight '
        '0.8. Run 3, with trace 0, 1, replays the first flip, passes the '
        'observation without counting it, replays the second flip and '
        'returns true with weight 1 for this stretch. The particle weight '
        'goes 1.0, 0.8, 0.8. Bottom: four active particles with weights 0.8, '
        '0.8, 0.2 and 0.2, total mass 2.0, are resampled. Four traces are '
        'drawn in proportion to weight; in the draw shown, three are copies '
        'of the heavy particles and one of a light particle. Each receives '
        'weight 0.5, so the total mass is still 2.0.')
    f.text(40, 84, 'One particle of observed_then_draw whose first flip drew '
                   'index 0 (true):', 21)
    heads = ['flip 0.5', 'observe 0.8', 'flip 0.5', 'b']
    xs = [216, 366, 516, 666]
    for x, head in zip(xs, heads):
        f.text(x + 71, 122, head, 19, anchor='middle', mono=True, bold=True)
    f.text(826, 122, 'run_one_step returns', 19, bold=True)
    runs = [('Run 1', '[]', 'Paused ([0], 1.)'),
            ('Run 2', '[0]', 'Paused ([0; 1], 0.8)'),
            ('Run 3', '[0; 1]', 'Done (true, 1.)')]
    for i, (name, trace, result) in enumerate(runs):
        y = 136 + i * 76
        f.rect(36, y, 1028, 70, 'white', LINE, 8, 1)
        f.text(52, y + 30, name, 20, bold=True)
        f.text(52, y + 56, 'trace ' + trace, 19, MUTED, mono=True)
        f.text(826, y + 42, result, 19, mono=True, bold=True)
    fresh, replay = (WARM, AMBER), (PALE, TEAL)
    run_cell(f, xs[0], 141, 'fresh draw 0', 'pause', *fresh)
    run_cell(f, xs[0], 217, 'replay 0', 'continue', *replay)
    run_cell(f, xs[1], 217, 'weight × 0.8', 'counted', 'white', TEAL)
    run_cell(f, xs[2], 217, 'fresh draw 1', 'pause', *fresh)
    run_cell(f, xs[0], 293, 'replay 0', 'continue', *replay)
    run_cell(f, xs[1], 293, 'not counted', '(run 2 did)', 'white', LINE, MUTED)
    run_cell(f, xs[2], 293, 'replay 1', 'continue', *replay)
    run_cell(f, xs[3], 293, 'true', 'returned', 'white', TEAL)
    f.text(40, 396, 'Particle weight after each run: 1.0, then 0.8, then 0.8. '
                    'Counting again in run 3 would give 0.64.', 21)
    # Resampling four particles.
    f.rect(36, 420, 1028, 320, 'white', LINE)
    f.text(56, 454, 'Resampling four active particles', 22, bold=True)
    f.text(56, 488, 'before: weights are uneven', 20, MUTED)
    f.text(610, 488, 'after: one possible draw', 20, MUTED)
    before = [(0.8, 'true'), (0.8, 'true'), (0.2, 'false'), (0.2, 'false')]
    after = ['true', 'true', 'true', 'false']
    for i, (w, b) in enumerate(before):
        y = 504 + i * 46
        f.text(56, y + 25, b, 19, mono=True, bold=True)
        weight_bar(f, 130, y, w, f'{w}', PALE if w > 0.5 else 'white', TEAL if w > 0.5 else LINE)
    for i, b in enumerate(after):
        y = 504 + i * 46
        f.text(610, y + 25, b, 19, mono=True, bold=True)
        weight_bar(f, 684, y, 0.5, '0.5', PALE if b == 'true' else 'white', TEAL if b == 'true' else LINE)
    for src, dst in [(0, 0), (0, 1), (1, 2), (2, 3)]:
        f.line([(390, 521 + src * 46), (596, 521 + dst * 46)], TEAL if src < 2 else MUTED, 2, True)
    f.text(244, 667, 'not drawn', 19, MUTED)
    f.text(56, 718, 'mass 0.8 + 0.8 + 0.2 + 0.2 = 2.0', 20, mono=True, bold=True)
    f.text(610, 718, 'mass 4 × 0.5 = 2.0', 20, mono=True, bold=True)
    f.rect(36, 756, 1028, 54, WARM, AMBER, 10)
    f.text(56, 791, 'Copies follow the weights; the total mass of the active '
                    'particles does not change.', 22, bold=True)
    return f


def sensor_rooms():
    f = Figure(9, 'ch9-sensor-rooms', 660,
        'Where the readings fall',
        'A floor plan with four room centers five meters apart: Kitchen at '
        '(0, 0), Living at (5, 0), Bedroom at (0, 5) and Bathroom at (5, 5). '
        'Around each center a circle of radius one meter and a circle of '
        'radius two meters mark one and two standard deviations of the '
        'position of the robot. Four readings are marked. Reading a at (4.8, '
        '0.2) lies inside the inner circle of Living; its exact posterior is '
        'Living above 0.999. Reading b at (0.1, -0.3) lies inside the inner '
        'circle of Kitchen; Kitchen above 0.999. Reading c at (2.5, 5.1) lies '
        'halfway between Bedroom and Bathroom, outside both outer circles; '
        'Bedroom 0.500 and Bathroom 0.500. Reading d at (2.5, 2.5) lies at '
        'the center of the house, far from every room; each room 0.250.')
    f.text(40, 84, 'Circles: one and two standard deviations (1 m, 2 m) of '
                   'the robot around each center.', 21)
    def px(x): return 150 + 50 * x
    def py(y): return 588 - 50 * (y + 2.0)
    f.rect(36, 104, 478, 496, 'white', LINE)
    centers = [('Kitchen', 0, 0), ('Living', 5, 0), ('Bedroom', 0, 5), ('Bathroom', 5, 5)]
    for name, x, y in centers:
        f.circle(px(x), py(y), 100, None, PAPER, LINE)
        f.circle(px(x), py(y), 50, None, PALE, TEAL)
        f.circle(px(x), py(y), 4, None, TEAL, TEAL)
        f.text(px(x), py(y) - 62, name, 20, anchor='middle', bold=True)
    readings = [('a', 4.8, 0.2, -16, -10), ('b', 0.1, -0.3, 14, 20),
                ('c', 2.5, 5.1, 0, -14), ('d', 2.5, 2.5, 0, -14)]
    for label, x, y, dx, dy in readings:
        cx, cy = px(x), py(y)
        f.line([(cx - 8, cy - 8), (cx + 8, cy + 8)], AMBER, 4)
        f.line([(cx - 8, cy + 8), (cx + 8, cy - 8)], AMBER, 4)
        f.text(cx + dx, cy + dy, label, 22, AMBER,
               anchor='middle' if dx == 0 else ('end' if dx < 0 else 'start'), bold=True)
    f.text(548, 134, 'Reading', 20, bold=True)
    f.text(760, 134, 'Exact posterior', 20, bold=True)
    rows = [('a', '(4.8, 0.2)', ['Living > 0.999']),
            ('b', '(0.1, -0.3)', ['Kitchen > 0.999']),
            ('c', '(2.5, 5.1)', ['Bedroom 0.500', 'Bathroom 0.500']),
            ('d', '(2.5, 2.5)', ['0.250 for each room'])]
    y = 150
    for label, at, post in rows:
        h = 30 + 28 * len(post)
        f.rect(536, y, 528, h, 'white', LINE, 8, 1)
        f.text(552, y + 37, label, 22, AMBER, bold=True)
        f.text(584, y + 37, at, 20, mono=True)
        for i, s in enumerate(post):
            f.text(760, y + 37 + 28 * i, s, 20, mono=True, bold=True)
        y += h + 10
    f.rect(536, 452, 528, 148, WARM, AMBER, 10)
    f.text(554, 486, 'a and b lie where the prior expects', 20)
    f.text(554, 514, 'the robot: many particles land near.', 20)
    f.text(554, 552, 'c and d lie 2.5 m or more from every', 20)
    f.text(554, 580, 'center: few particles land near.', 20)
    f.text(40, 636, 'That is why the sampled estimates for c and d are noisy '
                    'and those for a and b are not.', 21, bold=True)
    return f


FIGURES = [perform_continue, gadt_eval_tree, threads_queue, task_states,
           burglary_operations, monty_replay_tree, particle_replay, sensor_rooms]
