"""Baseline: a "model" that ignores the message and always guesses the most
common label. Any real model must beat this."""
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, recall_score
from sklearn.model_selection import train_test_split
df = pd.read_csv("clean.csv")
X_train, X_test, y_train, y_test = train_test_split(
    df["message"], df["label"], test_size=0.25, stratify=df["label"], random_state=7)
dummy = DummyClassifier(strategy="most_frequent").fit(X_train, y_train)
pred = dummy.predict(X_test)
print("Always guesses:", pred[0])
print(f"Accuracy:      {accuracy_score(y_test, pred):.2f}")
print(f"Urgent recall: {recall_score(y_test, pred, labels=['urgent'], average='macro'):.2f}")
