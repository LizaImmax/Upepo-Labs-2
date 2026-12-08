BASE = "https://upepo-labs-2.immaxliza.workers.dev/assets/labs/ai/clinic-inbox"
LAB = {
"provider": "ai", "num": 1,
"title": "The Clinic Inbox Nobody Can Keep Up With",
"description": "A free scenario-based AI lab: train a text classifier that triages patient messages with Python and scikit-learn, clean messy labels, see why accuracy misleads, and tune the model so urgent messages are almost never missed.",
"eyebrow": "Free • AI &amp; Machine Learning • Text Classification",
"hero": "A busy clinic gets hundreds of WhatsApp messages a day, and last month an urgent one sat unread for three hours. Train a model that sorts the inbox, measure it honestly, and tune it so the messages that matter most are almost never missed.",
"maps_to": "Microsoft Azure AI Fundamentals (AI-900), AWS Certified AI Practitioner and Google Cloud Generative AI Leader: supervised learning, training and test data, precision, recall and responsible AI",
"time": "60–75 Minutes", "cost_meta": "Free: Python and scikit-learn on your computer, a GitHub Codespace or Google Colab", "level": "Foundational",
"builds_on": "Nothing: this is the first AI lab. You don't need any maths beyond percentages; the tools do the calculations.",
"prep": [
 "Python 3.10 or newer, on your computer or in a free <a href=\"https://github.com/codespaces\" target=\"_blank\" rel=\"noopener\">GitHub Codespace</a>. Google Colab also works: put <code>!</code> before shell commands",
 "A text editor (VS Code is ideal)",
 "💰 Cost: <strong>free</strong>. Everything runs on your own machine with open-source libraries; no cloud account or AI subscription is needed",
 "About 1 hour 15 minutes",
],
"before_start": ("Set Up Python and Download the Inbox", """<pre>mkdir -p ~/afya &amp;&amp; cd ~/afya
python3 -m venv .venv &amp;&amp; source .venv/bin/activate
pip install --quiet scikit-learn pandas joblib
for f in messages.csv explore.py baseline.py train.py threshold.py triage.py; do
  curl -fsSLO """ + BASE + """/$f
done
ls</pre>
<div class="info-card"><p>💡 On Windows without WSL, activate the environment with <code>.venv\\Scripts\\activate</code> and download the files from the links in your browser. The data is <strong>synthetic</strong>: written for this lab, with no real patients in it.</p></div>"""),
"context": ("What a Text Classifier Is", [
 "A <strong>classifier</strong> learns to put things into categories from examples someone has already labelled. Show it hundreds of messages a receptionist marked <em>urgent</em>, <em>routine</em> or <em>admin</em>, and it learns which words and phrases go with each. This is <strong>supervised learning</strong>, the most common kind of machine learning in business.",
 "Large language models are powerful, but for a narrow, repetitive decision a small classifier is often the better tool: it runs instantly on a laptop, costs nothing per message, keeps patient data on the clinic's own machine, and can be measured exactly. The hard parts are the same either way: clean data, honest measurement, and deciding what kind of mistake you can live with.",
]),
"scenario": ("Afya Bora's Three-Hour Delay", [
 "Afya Bora is a busy outpatient clinic in Kisumu. Patients send WhatsApp messages to book appointments, ask about bills and, sometimes, describe emergencies. Two receptionists read about 400 messages a day, oldest first.",
 "Last month a mother wrote at 07:40 that her baby was very hot and wouldn't feed. The message was answered at 10:50. The baby recovered, but the clinic's medical director, Dr. Rehema Atieno, was shaken.",
 "Dr. Atieno's request: <em>\"I'm not asking a computer to diagnose anyone. I want urgent-sounding messages moved to the top so a nurse sees them first. It must almost never miss an urgent one, and I need to understand how often it's wrong.\"</em>",
]),
"mission": ("Train, Measure, Tune for Safety", "Explore three weeks of labelled clinic messages, fix the messy labels and duplicate messages that spoil the first model, show why accuracy is the wrong score, train a classifier, then tune it with class weights, a lower urgent threshold and a red-flag word list so it catches almost every urgent message, and package it as a triage tool."),
"decide": [
 "Which mistake is worse here: calling a routine message urgent, or missing an urgent one?",
 "Why can a model be 96% accurate and still be dangerous?",
 "How do you test a model on messages it has never seen?",
 "What should the model decide, and what must stay with a person?",
],
"services": ("Tools and Ideas", [
 "<strong>pandas</strong>: loads and cleans tables of data in Python.",
 "<strong>scikit-learn</strong>: the standard open-source library for classic machine learning.",
 "<strong>TF-IDF</strong>: turns each message into numbers based on which words and word pairs it contains, weighting rare, telling words more than common ones.",
 "<strong>Logistic regression</strong>: a simple, fast classifier that gives a probability for each category.",
 "<strong>Train/test split</strong>: the model learns from 75% of the messages and is scored on the 25% it never saw.",
 "<strong>Precision and recall</strong>: of the messages flagged urgent, how many really were (precision); of the truly urgent messages, how many were flagged (recall).",
], "The same workflow runs on Azure Machine Learning, Amazon SageMaker and Google Vertex AI, which add hosting and monitoring. Cloud language services (Azure AI Language, Amazon Comprehend, Vertex AI) can also train custom text classifiers without code, at a per-message price."),
"glossary": [
 "<strong>Label</strong>: the correct answer attached to an example (urgent, routine, admin)",
 "<strong>Feature</strong>: a number describing the input that the model uses, such as how much a word appears",
 "<strong>Baseline</strong>: the simplest possible approach, to check a model is better than doing nothing clever",
 "<strong>Class imbalance</strong>: when one category is much rarer than the others, as urgent messages are",
 "<strong>Confusion matrix</strong>: a table of true categories against predicted ones, showing exactly which mistakes happen",
 "<strong>Threshold</strong>: the probability above which the model's answer counts as yes",
 "<strong>Data leakage</strong>: test data accidentally seen during training, which makes scores look better than they are",
],
"architecture": """ messages.csv (638 labelled WhatsApp messages, synthetic)
   │
   ├─ clean.py: fix label spelling, drop resent duplicates → clean.csv (560)
   │
   ├─ train/test split (75% / 25%, same mix of categories in each)
   │
   ├─ TfidfVectorizer (words + word pairs) → LogisticRegression (class_weight=balanced)
   │        │
   │        └─ triage-model.joblib
   │
   └─ triage.py: red-flag words OR P(urgent) ≥ 0.3 → URGENT (nurse calls back)
                 otherwise → routine / admin queue""",
"before_build": ("Rules, a Classifier, or a Large Language Model?", """<table>
<thead><tr><th></th><th>Keyword rules</th><th>Small classifier</th><th>Large language model API</th></tr></thead>
<tbody>
<tr><td>Handles new phrasing</td><td>Poorly</td><td>Fairly well</td><td>Very well</td></tr>
<tr><td>Cost per message</td><td>$0</td><td>$0</td><td>A fraction of a cent</td></tr>
<tr><td>Patient data leaves the clinic</td><td>No</td><td>No</td><td>Yes, unless self-hosted</td></tr>
<tr><td>Easy to measure exactly</td><td>Yes</td><td>Yes</td><td>Harder (answers can vary)</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> for one narrow, high-volume decision, start small and measurable. You'll combine a classifier with a few rules, which together beat either alone.</p></div>""",
 "Explain to Dr. Atieno, without jargon, what \"training a model\" means and why you'll test it on messages it hasn't seen."),
"blocks": [
{"title": "Explore the Inbox", "short": "Explore",
 "why": "Before training anything, look at the data. You'll see how messages are written (English, Swahili, greetings, names), when they arrive, and roughly what the labels look like.",
 "do": """<ol>
<li>Read <code>explore.py</code>, then run it:</li>
</ol>
<pre>cat explore.py
python explore.py</pre>
<ol start="2">
<li>Open <code>messages.csv</code> in your editor and read twenty messages yourself. Would you have labelled each one the same way?</li>
</ol>""",
 "expected": "<pre>638 messages from 01 Oct to 22 Oct\nAverage length: 70 characters\nBusiest hours: [7, 8, 9]\n…message…                                                         label\nHello, my grandmother has bleeding since yesterday and can't breathe well. …  urgent\nCan I get the bill for my mother's admission                                  admin</pre>",
 "check": "The script reports 638 messages and the busiest hours are early morning, before the receptionists catch up.",
 "evidence": [("doc", "Block 1 - First look", "Write down three things you noticed about the messages, including one that might make a model's job harder.")]},
{"title": "Train a First Model (and Clean the Data It Exposes)", "short": "Clean",
 "why": "Training straight away on the raw file is the quickest way to find out what's wrong with it. The report below lists more categories than the clinic has. This is the deliberate debug moment.",
 "do": """<ol>
<li>Read <code>train.py</code> (the comments explain each step), then train on the raw file:</li>
</ol>
<pre>python train.py messages.csv | head -16</pre>""",
 "expected": "<pre>              precision    recall  f1-score   support\n       Admin       0.00      0.00      0.00         4\n     Routine       0.00      0.00      0.00         5\n      URGENT       0.00      0.00      0.00         1\n      Urgent       0.00      0.00      0.00         2\n       admin       0.92      1.00      0.96        45\n     routine       0.82      1.00      0.90        68\n    routine        0.00      0.00      0.00         6\n      urgent       0.89      0.89      0.89        28\n     urgent        0.00      0.00      0.00         1</pre>",
 "check": "The report shows nine categories, including <code>URGENT</code>, <code>Urgent</code> and <code>urgent </code> with a trailing space. Fix the data below.",
 "extra": """<div class="debug-card"><strong>🔍 Debug: three receptionists, three spellings</strong>
<p>To a computer, <code>Urgent</code>, <code>URGENT</code> and <code>urgent </code> are different labels, so the model splits the urgent examples into four small groups. There's a second, hidden problem: patients resend the same message when nobody answers, so identical messages can land in both the training and test sets, which flatters the score (data leakage). Fix both:</p>
<pre>cat &gt; clean.py &lt;&lt;'EOF'
import pandas as pd
df = pd.read_csv("messages.csv")
df["label"] = df["label"].str.strip().str.lower()
before = len(df)
df = df.drop_duplicates(subset="message")
print(f"Removed {before - len(df)} duplicate messages")
print(df["label"].value_counts())
df.to_csv("clean.csv", index=False)
EOF
python clean.py</pre>
<p>You should see <code>Removed 78 duplicate messages</code> and exactly three labels: routine 288, admin 152, urgent 120.</p></div>""",
 "evidence": [("doc", "Block 2 - Dirty data", "What two problems did you fix, and why would each one have made the model look better or worse than it really is?")]},
{"title": "The Accuracy Trap", "short": "Accuracy",
 "why": "Accuracy is the percentage of messages labelled correctly, and it hides what matters here. First see what a \"model\" that ignores the message scores, then train the real one and look past accuracy to the urgent row.",
 "do": """<ol>
<li>Run a baseline that always guesses the most common label:</li>
</ol>
<pre>python baseline.py</pre>
<ol start="2">
<li>Train the real model on the clean data:</li>
</ol>
<pre>python train.py clean.csv</pre>""",
 "expected": "<pre>Always guesses: routine\nAccuracy:      0.51\nUrgent recall: 0.00\n\n      urgent       1.00      0.83      0.91        30\n    accuracy                           0.96       140\nRows = true label, columns = predicted: ['urgent', 'routine', 'admin']\n[[25  4  1]\n [ 0 72  0]\n [ 0  0 38]]\nUrgent messages the model missed (5):\n - He was in a boda boda accident and his leg looks bent\n - Mum not making sense since lunch, keeps falling asleep\n - I think I am having a miscarriage\n - …</pre>",
 "check": "The model is 96% accurate, but urgent recall is 0.83: it missed 5 of the 30 urgent test messages.",
 "manager": "Dr. Atieno hears \"96% accurate\" and is pleased. Show her the five missed messages. Accuracy counts a missed emergency the same as a mislabelled billing question; she cares about the first far more.",
 "evidence": [("doc", "Block 3 - Beyond accuracy", "Explain, using the confusion matrix, why 96% accuracy isn't good enough for this clinic."), ("shot", "block-3", "the classification report and the list of missed urgent messages")]},
{"title": "Make Urgent Messages Count More", "short": "Weights",
 "why": "Urgent messages are only about a fifth of the data, so the model learns less from them. <code>class_weight=\"balanced\"</code> makes each urgent example count more during training, pushing the model to take them seriously.",
 "do": """<ol>
<li>Retrain with balanced class weights and compare the urgent row and the confusion matrix with Block 3:</li>
</ol>
<pre>python train.py clean.csv --balanced</pre>""",
 "expected": "<pre>      urgent       0.97      0.93      0.95        30\n    accuracy                           0.98       140\n[[28  1  1]\n [ 1 71  0]\n [ 0  0 38]]\nUrgent messages the model missed (2):\n - I think I am having a miscarriage\n - Waters broke at 33 weeks, what do we do</pre>",
 "check": "Urgent recall rises from 0.83 to 0.93, with only two urgent messages missed. This model is saved as <code>triage-model.joblib</code>.",
 "evidence": [("doc", "Block 4 - The two misses", "Look at the two messages still missed. Why might a word-based model struggle with them?")]},
{"title": "Tune the Urgent Threshold", "short": "Threshold",
 "why": "By default a message is urgent only if that's the most likely category. For safety you can flag it urgent whenever the chance is above a lower threshold, accepting a few false alarms. The threshold is chosen on training data only (with cross-validation), so the test set stays an honest final exam.",
 "do": """<ol>
<li>Read <code>threshold.py</code>, then run it:</li>
</ol>
<pre>python threshold.py</pre>""",
 "expected": "<pre>threshold  urgent recall  flagged as urgent\n   0.5         0.92            83\n   0.4         0.97            88\n   0.3         0.98            98\n   0.2         0.99            148\n   0.15        1.00            209\n   0.1         1.00            329\n\nOn the test set with threshold 0.3:\n  urgent caught: 29 of 30\n  false alarms:  1 of 110 non-urgent messages\n  still missed: I think I am having a miscarriage</pre>",
 "check": "At 0.3 the model catches 29 of 30 urgent test messages with a single false alarm.",
 "manager": "This is a decision for Dr. Atieno, not for you: going from 0.3 to 0.15 catches slightly more, but flags twice as many messages and the nurses start ignoring the flag. Show her the table and let her choose.",
 "evidence": [("doc", "Block 5 - Choosing the threshold", "Which threshold would you recommend to Dr. Atieno, and what is the cost of going lower?")]},
{"title": "Add a Safety Net and Package the Tool", "short": "Triage tool",
 "why": "No model is perfect, so add a short list of red-flag phrases that always mean urgent, whatever the model says. Rules catch the rare cases the model has never seen; the model catches the countless phrasings rules would miss.",
 "do": """<ol>
<li>Read <code>triage.py</code>, then try it on messages it has never seen, including your own:</li>
</ol>
<pre>python triage.py \\
  "My daughter has a fever since yesterday and is very weak and not drinking" \\
  "Do you accept SHA cover?" \\
  "I think I am having a miscarriage" \\
  "Can I book a check up for my son on Friday" \\
  "Mzee ameanguka na hawezi kuongea"</pre>""",
 "expected": "<pre>URGENT  -&gt; nurse calls back within 15 minutes (model 81% urgent): My daughter has a fever …\nADMIN   -&gt; normal queue (7% urgent): Do you accept SHA cover?\nURGENT  -&gt; nurse calls back within 15 minutes (red-flag word 'miscarriage'): I think I am having a miscarriage\nROUTINE -&gt; normal queue (8% urgent): Can I book a check up for my son on Friday\nURGENT  -&gt; nurse calls back within 15 minutes (model 32% urgent): Mzee ameanguka na hawezi kuongea</pre>",
 "check": "Every urgent message is flagged and each line says <em>why</em> (the model's percentage or the red-flag word).",
 "extra": """<div class="info-card"><p>💡 <strong>Responsible AI.</strong> The tool only reorders the inbox; a nurse still reads every message, and the clinic should tell patients to call or come in for emergencies. Every week, check a sample of messages the model called routine, add misses to the training data and retrain. Showing <em>why</em> each message was flagged lets staff spot when it's wrong.</p></div>""",
 "evidence": [("doc", "Block 6 - Your own tests", "Write three new messages that try to trick the triage tool. What happened, and what would you change?"), ("shot", "block-6", "triage.py flagging your test messages")]},
],
"cost": {
 "rows": [("Python, pandas, scikit-learn", "Open source, runs locally", "$0.00"), ("GitHub Codespace or Google Colab (optional)", "About 1 hour", "$0.00 (within the free allowance)")],
 "note": "The finished model runs in milliseconds on any computer the clinic already owns. A cloud language API would cost a fraction of a cent per message (a few dollars a month at 400 messages a day) and would send patient messages outside the clinic. That's a decision to make deliberately, with the data protection rules in mind.",
 "prompt": "Estimate how many minutes a day the receptionists spend finding urgent messages now, and what moving them to the top is worth to the clinic and its patients."},
"debrief": [
 "Why did the raw data produce nine categories, and how would you stop it happening again?",
 "Why can't accuracy alone tell you whether this model is safe?",
 "Why was the threshold chosen on training data and not on the test set?",
 "What could make the model get worse over time, and how would the clinic notice?",
],
"brief": "Explain to Dr. Atieno, in four or five sentences, what the tool does, how often it misses urgent messages and raises false alarms, what still depends on staff, and how it should be monitored.",
"arch_so_far": """ messages.csv → clean.py → clean.csv (560 messages, 3 labels)
 train.py --balanced → triage-model.joblib (TF-IDF + logistic regression)
 threshold.py → P(urgent) ≥ 0.3: 29/30 urgent caught, 1 false alarm on the test set
 triage.py → red-flag words OR threshold → URGENT, otherwise routine / admin""",
"learned": "You learned how supervised text classification works, how to find and fix inconsistent labels and duplicate rows, why accuracy misleads with rare categories, how to read precision, recall and a confusion matrix, how class weights and thresholds trade false alarms for fewer misses, and why rules and human review still matter.",
"write_before": ("Your Consultant Summary", "Summarise for Dr. Atieno what you built, the numbers that describe how well it works, the choice she must make about the threshold, and how to keep it safe over time.", "the training data is three weeks of messages labelled by receptionists, not clinicians; before relying on it, a nurse should review the labels and the model should be retested on new months."),
"stretch": ("Try a Different Model", "<p>In <code>train.py</code>, replace <code>LogisticRegression(...)</code> with <code>LinearSVC(class_weight=\"balanced\")</code> from <code>sklearn.svm</code>, or <code>MultinomialNB()</code> from <code>sklearn.naive_bayes</code>, and compare the urgent row. Which is better here, and why might you still prefer logistic regression for this clinic? (Hint: <code>threshold.py</code> needs probabilities.)</p>"),
"cleanup": (["Leave the virtual environment: <code>deactivate</code>", "Delete the folder if you're finished: <code>rm -rf ~/afya</code>", "If you used a Codespace, stop it"], "Nothing to check: no cloud resources were created.", "Keep <code>train.py</code> and <code>threshold.py</code>: the same pattern works for any text-sorting problem."),
"next": ("AI Lab 2: The Support Assistant That Must Not Make Things Up", "An internet provider wants a chatbot for its policies, but a demo invented a refund rule. You'll build a retrieval-augmented assistant with a free local model that cites its sources and refuses when it doesn't know.", "ai-lab-2.html", "Continue to AI Lab 2 →"),
}
