"""Replace the old 'Explain It Like I'm 5' section with a professional
Executive Brief, and add exam-practice markers before Portfolio Export.
Safe to re-run: it only touches labs that still have the old section."""
import re, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
TAIL = (" Use plain business language and no acronyms: say what risk is now "
        "handled, what it costs, and what still needs a human decision. "
        "This is the skill interviewers test when they ask you to explain a "
        "technical choice to a business stakeholder.")
PROMPTS = {
 "lab-4.html": "Write 3–4 sentences for Pamoja's executive director, who wants to know donors won't see a broken page the next time the foundation is on the news.",
 "lab-5.html": "Write 3–4 sentences for Pamoja's board explaining the access guardrails you added after the deleted bucket. Frame it around process, not blame: Baraka will read this too.",
 "lab-6.html": "Write 3–4 sentences the radio presenter's producer could read before 200,000 listeners hear Pamoja's web address: what happens when traffic arrives all at once, and what happens when it leaves.",
 "lab-7.html": "Write 3–4 sentences for GlobalGive's due-diligence committee answering one question: can Pamoja prove who changed what, and will they know within minutes if something critical breaks?",
 "lab-8.html": "Write 3–4 sentences for Pamoja's donor-relations lead to send the London donor who complained, explaining why the site is now fast for supporters abroad and what it costs the foundation.",
 "lab-9.html": "Write 3–4 sentences for Asha's accountant: what now happens automatically each morning, how much uncollected money it is chasing, and what it costs to run.",
 "lab-10.html": "Write 3–4 sentences for Amani to share with Kawa's investors after the 18-hour outage: the two kinds of disaster you tested, how long recovery took for each, and the monthly cost of the protection.",
 "azure-lab-1.html": "Write 3–4 sentences for the firm's managing partner: what now happens when someone saves over or deletes the wrong file, how quickly it can be recovered, and what it costs.",
 "azure-lab-2.html": "Write 3–4 sentences for the clinic director explaining why the shared login is gone, how staff now sign in, and how this lowers the risk of a patient-data incident.",
 "azure-lab-3.html": "Write 3–4 sentences for the school's head teacher to share with the parent association: why the results site will stay up at 6pm this year, and what the extra capacity costs.",
 "azure-lab-4.html": "Write 3–4 sentences for the operations manager: what would happen now if the booking clerk made the same mistake again, and how the business is protected.",
 "azure-lab-5.html": "Write 3–4 sentences for Kodi Pay's investors explaining why a USD 3,140 surprise bill can't happen again: what is watched, who is alerted, and what limits are in place.",
 "gcp-lab-1.html": "Write 3–4 sentences for Nyokabi to share with her business partner: why the page won't crash at midnight, and what it costs on a normal day versus a launch day.",
 "gcp-lab-2.html": "Write 3–4 sentences for the co-operative's chairperson to read at the farmers' meeting: where the price comes from, how often it updates, and why it can be trusted more than a forwarded screenshot.",
 "gcp-lab-3.html": "Write 3–4 sentences for Haraka Eats' investors: why the app no longer crashes at lunchtime, and why the bill goes down at night.",
 "gcp-lab-4.html": "Write 3–4 sentences for Maji Bora's board: why the three staff reports disagreed, and why the new numbers can be trusted.",
 "gcp-lab-5.html": "Write 3–4 sentences for Adaeze's investors explaining least privilege with a business analogy (keys to a shop, a hotel, an office building) and what risk it removes.",
}
OLD = re.compile(r'<section class="lab-detail-section">\s*<div class="section-heading"><p class="eyebrow">Explain It Like I\'m 5</p>.*?</section>', re.S)
PORTFOLIO = re.compile(r'(<section class="lab-detail-section">\s*<div class="section-heading"><p class="eyebrow">Portfolio Export</p>)')

def section(prompt):
    return ('<section class="lab-detail-section">\n'
            '<div class="section-heading"><p class="eyebrow">Executive Brief</p><h2>Explain It to a Non-Technical Stakeholder</h2></div>\n'
            f'<div class="info-card"><p>{prompt}{TAIL}</p></div>\n'
            '<label class="doc-card"><span>Your executive brief</span>\n'
            '<textarea data-doc-title="Executive Brief"></textarea></label>\n'
            '</section>')

for name, prompt in PROMPTS.items():
    p = ROOT / name
    s = p.read_text()
    s, n = OLD.subn(lambda m: section(prompt), s)
    if "<!-- exam:start -->" not in s:
        s, k = PORTFOLIO.subn(r'<!-- exam:start --><!-- exam:end -->\n\n\1', s, count=1)
        assert k == 1, name
    p.write_text(s)
    print(name, "brief replaced" if n else "unchanged")
