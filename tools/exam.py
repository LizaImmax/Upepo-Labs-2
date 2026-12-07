"""Render tools/exam_questions.py into each lab between
<!-- exam:start --> and <!-- exam:end -->. Re-run after editing questions:
    python3 tools/exam.py
Options are shuffled with a fixed seed so answers spread across A–D but
the page is identical on every run."""
import html, pathlib, random, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from exam_questions import EXAMS  # noqa: E402

LETTERS = "ABCD"
MARK = re.compile(r"<!-- exam:start -->.*?<!-- exam:end -->", re.S)


def render(page, exam, questions):
    quiz_id = page.removesuffix(".html")
    out = [
        "<!-- exam:start -->",
        '<section class="lab-detail-section exam-practice" id="exam-practice">',
        '<div class="section-heading"><p class="eyebrow">Exam Practice</p><h2>Scenario Questions, Exam Style</h2></div>',
        f'<p class="hero-text">Five questions in the style of <strong>{exam}</strong>, set in this lab\'s story. '
        "Choose an answer to see the explanation. These are original practice questions written by Upepo Labs, "
        "not real exam items.</p>",
        f'<div class="quiz" data-quiz="{quiz_id}">',
    ]
    for i, (stem, options, answer, why) in enumerate(questions, 1):
        rng = random.Random(f"{page}-{i}")
        order = list(range(4))
        rng.shuffle(order)
        correct = LETTERS[order.index(LETTERS.index(answer))]
        out.append(f'<div class="quiz-q" data-answer="{correct}">')
        out.append(f'<p class="quiz-stem"><span class="quiz-num">Q{i}</span> {stem}</p>')
        out.append('<div class="quiz-options">')
        for pos, src in enumerate(order):
            letter = LETTERS[pos]
            out.append(f'<button class="quiz-option" type="button" data-option="{letter}">'
                       f'<span class="quiz-letter">{letter}</span><span>{options[src]}</span></button>')
        out.append("</div>")
        out.append(f'<div class="quiz-explain" hidden><strong>Answer: {correct}.</strong> {why}</div>')
        out.append("</div>")
    out += [
        '<div class="quiz-footer"><p class="quiz-score" data-quiz-score aria-live="polite">Answer all five to see your score.</p>'
        '<button class="button button-secondary" type="button" data-quiz-reset>Try again</button></div>',
        "</div>",
        "</section>",
        "<!-- exam:end -->",
    ]
    return "\n".join(out)


for page, (exam, questions) in EXAMS.items():
    path = ROOT / page
    text = path.read_text()
    if not MARK.search(text):
        sys.exit(f"{page}: missing exam markers")
    path.write_text(MARK.sub(lambda m: render(page, exam, questions), text, count=1))
    print("exam questions written:", page)
