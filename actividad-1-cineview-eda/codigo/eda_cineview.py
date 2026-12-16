"""EDA CineView Analytics - Actividad Unidad 2 (UdeCataluña).
Uso: python eda_cineview.py data/streaming_data.xlsx out/
"""
import sys, json
import pandas as pd

src, out = sys.argv[1], sys.argv[2]
df = pd.read_excel(src) if src.endswith("xlsx") else pd.read_csv(src)
log = {"filas_iniciales": len(df), "nulos": int(df.isna().sum().sum()),
       "duplicados": int(df.duplicated().sum())}

# 1. Limpieza
df["content_title"] = df["content_title"].str.strip().replace({"Sobras del Tiempo": "Sombras del Tiempo"})
log["correccion_titulo"] = "Sobras del Tiempo -> Sombras del Tiempo"
g = df.groupby("content_title")["genre"].nunique()
log["titulos_con_varios_generos"] = g[g > 1].index.tolist()
df["view_date"] = pd.to_datetime(df["view_date"])
df["mes"] = df["view_date"].dt.to_period("M").astype(str)
df["trimestre"] = df["view_date"].dt.to_period("Q").astype(str)
df["rango_edad"] = pd.cut(df["age"], [17, 25, 35, 45, 55, 65],
                          labels=["18-25", "26-35", "36-45", "46-55", "56-65"]).astype(str)
df["insatisfecho"] = (df["rating"] <= 2).astype(int)

# 2. Outliers (IQR)
outl = {}
for c in ["age", "duration_minutes", "rating", "satisfaction"]:
    q1, q3 = df[c].quantile([.25, .75]); iqr = q3 - q1
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    outl[c] = {"q1": q1, "q3": q3, "lim_inf": lo, "lim_sup": hi,
               "n_outliers": int(((df[c] < lo) | (df[c] > hi)).sum())}
log["outliers_iqr"] = outl

# 3. Correlaciones (Pearson)
corr = df[["age", "duration_minutes", "rating", "satisfaction"]].corr().round(3)
log["correlaciones"] = corr.to_dict()

df.to_csv(f"{out}/streaming_limpio.csv", index=False)
json.dump(log, open(f"{out}/log_limpieza.json", "w"), ensure_ascii=False, indent=2, default=float)
print(json.dumps(log, ensure_ascii=False, indent=1, default=float))
