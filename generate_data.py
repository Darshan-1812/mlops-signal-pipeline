import pandas as pd
import numpy as np

np.random.seed(42)
n = 10000

timestamps = pd.date_range("2024-01-01", periods=n, freq="min").strftime("%Y-%m-%d %H%M%S")
close = np.cumsum(np.random.randn(n)) + 100  # realistic price walk

df = pd.DataFrame({
    "timestamp": timestamps,
    "open":   close + np.random.uniform(-0.5, 0.5, n),
    "high":   close + np.random.uniform(0, 1, n),
    "low":    close - np.random.uniform(0, 1, n),
    "close":  close,
    "volume": np.random.randint(1000000, 5000000, n)
})

df.to_csv("data.csv", index=False)
print("Done — 10000 rows written")
