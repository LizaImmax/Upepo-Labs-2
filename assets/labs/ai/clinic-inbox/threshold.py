"""Chooses the probability above which a message is flagged urgent.
The threshold is picked on training data (cross-validation), then checked
once on the test set."""
import pandas as pd
from sklearn.base import clone
from sklearn.model_selection import cross_val_predict, train_test_split
import joblib

df = pd.read_csv("clean.csv")
X_train, X_test, y_train, y_test = train_test_split(
    df["message"], df["label"], test_size=0.25, stratify=df["label"], random_state=7)
model = joblib.load("triage-model.joblib")
urgent_col = list(model.classes_).index("urgent")

# Choose the threshold on the TRAINING data only, using cross-validation.
cv_proba = cross_val_predict(clone(model), X_train, y_train, cv=5, method="predict_proba")[:, urgent_col]
is_urgent = (y_train == "urgent").to_numpy()
print("threshold  urgent recall  flagged as urgent")
for t in [0.5, 0.4, 0.3, 0.2, 0.15, 0.1]:
    flagged = cv_proba >= t
    print(f"   {t:<6}      {flagged[is_urgent].mean():.2f}            {flagged.sum()}")

T = 0.3
test_proba = model.predict_proba(X_test)[:, urgent_col]
flag = test_proba >= T
true_urgent = (y_test == "urgent").to_numpy()
print(f"\nOn the test set with threshold {T}:")
print(f"  urgent caught: {(flag & true_urgent).sum()} of {true_urgent.sum()}")
print(f"  false alarms:  {(flag & ~true_urgent).sum()} of {(~true_urgent).sum()} non-urgent messages")
for m in X_test[true_urgent & ~flag]:
    print("  still missed:", m)
