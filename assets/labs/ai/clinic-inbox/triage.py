"""Afya Bora triage tool. Usage: python triage.py "message" ["message" ...]
A message is URGENT if it contains a red-flag phrase OR the model gives it
at least THRESHOLD chance of being urgent."""
import sys
import joblib

THRESHOLD = 0.3
RED_FLAGS = ["miscarriage", "waters broke", "accident", "degedege", "unconscious", "not breathing", "swallowed"]

model = joblib.load("triage-model.joblib")
urgent_col = list(model.classes_).index("urgent")
for message in sys.argv[1:]:
    p = model.predict_proba([message])[0]
    p_urgent = p[urgent_col]
    rule = next((w for w in RED_FLAGS if w in message.lower()), None)
    if rule or p_urgent >= THRESHOLD:
        why = f"red-flag word '{rule}'" if rule else f"model {p_urgent:.0%} urgent"
        print(f"URGENT  -> nurse calls back within 15 minutes ({why}): {message}")
    else:
        label = model.classes_[p.argmax()]
        print(f"{label.upper():7} -> normal queue ({p_urgent:.0%} urgent): {message}")
