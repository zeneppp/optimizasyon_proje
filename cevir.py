import gzip
from pathlib import Path
import numpy as np
import pandas as pd

p = Path("nrw1379.tsp.gz")
if p.exists():
    metin = gzip.open(p, "rt").read()
else:
    metin = Path("nrw1379.tsp").read_text()

satirlar = []
for s in metin.split("NODE_COORD_SECTION")[1].splitlines():
    parca = s.split()
    if len(parca) == 3:
        satirlar.append([int(parca[0]), int(float(parca[1])), int(float(parca[2]))])

df = pd.DataFrame(satirlar, columns=["city_id", "x", "y"])

# Hocanın verdiği değerlerle kontrol
assert len(df) == 1379
assert df.iloc[0].tolist() == [1, 2918, 6528]
assert df.iloc[1].tolist() == [2, 2925, 6597]
xy = df[["x", "y"]].to_numpy()
fark = xy - np.roll(xy, -1, axis=0)
uzunluk = int(np.floor(np.hypot(fark[:, 0], fark[:, 1]) + 0.5).sum())
print("Sıralı tur:", uzunluk, "(712343 olmalı)")

df.to_csv("nrw1379.csv", index=False)
print("nrw1379.csv hazır")