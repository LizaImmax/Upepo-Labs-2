"""Afya Bora triage model: TF-IDF features + logistic regression.
Usage: python train.py FILE.csv [--balanced]"""
import sys
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
import joblib

# --balanced makes each example of a rare category count more in training.
weight = "balanced" if "--balanced" in sys.argv else None
df = pd.read_csv(sys.argv[1])

# Keep 25% of the messages aside as an exam the model never studies.
# stratify keeps the same mix of categories in both parts; random_state
# makes the split the same every time, so results can be compared.
X_train, X_test, y_train, y_test = train_test_split(
    df["message"], df["label"], test_size=0.25, stratify=df["label"], random_state=7)

# TF-IDF turns each message into numbers (single words and word pairs);
# logistic regression learns how those numbers relate to each label.
model = make_pipeline(
    TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
    LogisticRegression(max_iter=1000, class_weight=weight))
model.fit(X_train, y_train)

# Score the model on the messages it has never seen.
pred = model.predict(X_test)
print(classification_report(y_test, pred, digits=2, zero_division=0))
labels = ["urgent", "routine", "admin"]
print("Rows = true label, columns = predicted:", labels)
print(confusion_matrix(y_test, pred, labels=labels))

# The mistakes that matter most: urgent messages labelled something else.
missed = X_test[(y_test == "urgent") & (pred != "urgent")]
print(f"\nUrgent messages the model missed ({len(missed)}):")
for m in missed:
    print(" -", m)

joblib.dump(model, "triage-model.joblib")
