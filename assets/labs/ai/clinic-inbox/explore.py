"""A first look at the Afya Bora inbox."""
import pandas as pd
df = pd.read_csv("messages.csv", parse_dates=["received"])
print(f"{len(df)} messages from {df.received.min():%d %b} to {df.received.max():%d %b}")
print(f"Average length: {df.message.str.len().mean():.0f} characters")
print("Busiest hours:", df.received.dt.hour.value_counts().head(3).index.tolist())
print(df.sample(5, random_state=1)[["message", "label"]].to_string(index=False))
