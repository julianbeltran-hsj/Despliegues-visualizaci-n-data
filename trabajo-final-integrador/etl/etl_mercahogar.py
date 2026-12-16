"""ETL del Trabajo Final Integrador: integra 5 fuentes de MercaHogar en un modelo estrella.

Uso: python etl/etl_mercahogar.py
Salidas:
  modelo/*.csv          tablas del modelo estrella
  modelo/log_etl.json   registro de calidad de datos
  data.json             datos agregados para el tablero web
"""
import json, re, sqlite3, unicodedata
from pathlib import Path
import pandas as pd
from api_inflacion import obtener_inflacion

BASE = Path(__file__).resolve().parents[1]; F = BASE / "fuentes"; M = BASE / "modelo"
M.mkdir(parents=True, exist_ok=True)
log = {}

# ---------- BLOQUE 1 · EXTRAER Y LIMPIAR SQL: ventas diarias ----------
# Lee la base SQLite, quita duplicados y canales vacíos, corrige unidades negativas y normaliza nombres de tienda.
con = sqlite3.connect(F / "ventas_pos.db")
v = pd.read_sql("SELECT * FROM ventas_diarias", con)
tiendas = pd.read_sql("SELECT * FROM tiendas", con)
cats = pd.read_sql("SELECT * FROM categorias", con); con.close()
log["sql_filas_leidas"] = len(v)
cols = [c for c in v.columns if c != "venta_id"]
log["sql_duplicados_eliminados"] = int(v.duplicated(cols).sum()); v = v.drop_duplicates(cols)
log["sql_canal_nulo_eliminado"] = int(v.canal.isna().sum()); v = v.dropna(subset=["canal"])
log["sql_unidades_negativas_corregidas"] = int((v.unidades < 0).sum()); v.loc[v.unidades < 0, "unidades"] = pd.NA
tiendas["nombre"] = tiendas.nombre.str.title().str.strip()
log["tiendas_nombre_normalizado"] = "BARRANQUILLA -> Barranquilla"
v["fecha"] = pd.to_datetime(v.fecha); v["anio"] = v.fecha.dt.year; v["mes"] = v.fecha.dt.month
v["venta_neta"] = v.venta_bruta - v.descuento

# ---------- BLOQUE 2 · EXTRAER EXCEL: metas e inventario ----------
# Lee las dos hojas y convierte el periodo de texto ("2024-07") en año y mes numéricos.
metas = pd.read_excel(F / "metas_inventario.xlsx", sheet_name="metas_2024")
inv = pd.read_excel(F / "metas_inventario.xlsx", sheet_name="inventario_quiebres")
inv[["anio", "mes"]] = inv.periodo.str.split("-", expand=True).astype(int); inv = inv.drop(columns="periodo")

# ---------- BLOQUE 3 · CONSULTAR API: inflación ----------
# Pide la inflación a la API del Banco Mundial; sin conexión usa el respaldo con cifras del DANE.
macro = pd.DataFrame(obtener_inflacion()); log["api_fuente"] = macro.fuente.iloc[0]

# ---------- BLOQUE 4 · TEXTO NO ESTRUCTURADO: reseñas ----------
# Normaliza el texto, cuenta palabras positivas y negativas (sentimiento de -1 a 1) y asigna un tema por palabras clave.
def norm(s): return "".join(ch for ch in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(ch) != "Mn")
POS = ["excelente", "amable", "buen", "buena", "variedad", "recomend", "rapid", "perfecto", "limpia", "ordenada", "volvere", "valieron", "facil", "encontre"]
NEG = ["agotad", "vacio", "mala", "no habia", "demora", "tarde", "incompleto", "pesimo", "caro", "grosero", "lento", "largas", "nadie", "subieron"]
TEMAS = [("Disponibilidad", ["agotad", "vacio", "no habia"]), ("Entrega online", ["entrega", "pedido", "domicilio", "demora"]),
         ("Precio", ["precio", "caro", "promocion"]), ("Atención", ["atencion", "personal", "caja", "atendieron", "filas"])]
res = pd.DataFrame(json.load(open(F / "resenas_clientes.json", encoding="utf-8")))
def sentimiento(t):
    t = norm(t); p = sum(t.count(w) for w in POS); n = sum(t.count(w) for w in NEG)
    return 0.0 if p + n == 0 else (p - n) / (p + n)
def tema(t):
    t = norm(t)
    for nombre, kws in TEMAS:
        if any(k in t for k in kws): return nombre
    return "Experiencia general"
res["sentimiento"] = res.texto.map(sentimiento)
res["polaridad"] = pd.cut(res.sentimiento, [-1.01, -0.2, 0.2, 1.01], labels=["Negativa", "Neutra", "Positiva"]).astype(str)
res["tema"] = res.texto.map(tema); res["mes"] = pd.to_datetime(res.fecha).dt.month
log["resenas_acuerdo_texto_vs_estrellas"] = round(float(((res.sentimiento > 0) == (res.calificacion >= 4)).mean()), 3)

# ---------- BLOQUE 5 · TIEMPO REAL: flujo de eventos ----------
# Lee el archivo JSONL línea por línea, como llegarían los eventos desde una cola de mensajes.
ev = pd.read_json(F / "stream_hoy.jsonl", lines=True); ev["ts"] = pd.to_datetime(ev.ts)

# ---------- BLOQUE 6 · MODELO ESTRELLA ----------
# Arma 4 dimensiones y 5 tablas de hechos y las guarda como CSV en modelo/.
dim_tienda = tiendas.rename(columns={"nombre": "tienda"})
dim_categoria = cats.rename(columns={"nombre": "categoria"})
dim_fecha = pd.DataFrame({"fecha": pd.date_range("2023-01-01", "2024-12-31")})
dim_fecha["anio"] = dim_fecha.fecha.dt.year; dim_fecha["mes"] = dim_fecha.fecha.dt.month; dim_fecha["trimestre"] = dim_fecha.fecha.dt.quarter
fact_ventas = v[["fecha", "tienda_id", "categoria_id", "canal", "unidades", "venta_bruta", "descuento", "venta_neta", "costo"]]
for name, df in dict(dim_tienda=dim_tienda, dim_categoria=dim_categoria, dim_fecha=dim_fecha, fact_ventas=fact_ventas,
                     fact_metas=metas, fact_inventario=inv, dim_macro=macro,
                     fact_resenas=res.merge(dim_tienda[["tienda_id", "tienda"]], on="tienda"), fact_stream=ev).items():
    df.to_csv(M / f"{name}.csv", index=False, encoding="utf-8")

# ---------- BLOQUE 7 · DATOS PARA EL TABLERO ----------
# Agrega las ventas diarias a nivel mensual (70.108 -> 2.304 filas) y escribe data.json para el tablero.
tn = dim_tienda.set_index("tienda_id").tienda.to_dict(); cn = dim_categoria.set_index("categoria_id").categoria.to_dict()
mes = v.groupby(["anio", "mes", "tienda_id", "categoria_id", "canal"], as_index=False)[["venta_bruta", "descuento", "venta_neta", "costo"]].sum()
mes["tienda"] = mes.tienda_id.map(tn); mes["categoria"] = mes.categoria_id.map(cn)
for c in ["venta_bruta", "descuento", "venta_neta", "costo"]: mes[c] = (mes[c] / 1e6).round(2)
inv["tienda"] = inv.tienda_id.map(tn); inv["categoria"] = inv.categoria_id.map(cn); metas["tienda"] = metas.tienda_id.map(tn)
web = dict(
    ventas=mes[["anio", "mes", "tienda", "categoria", "canal", "venta_bruta", "descuento", "venta_neta", "costo"]].to_dict("records"),
    quiebres=inv[["anio", "mes", "tienda", "categoria", "dias_quiebre"]].to_dict("records"),
    metas=metas[["mes", "tienda", "meta_venta_millones"]].rename(columns={"meta_venta_millones": "meta"}).to_dict("records"),
    macro=macro.to_dict("records"),
    resenas=res[["resena_id", "mes", "tienda", "canal", "calificacion", "sentimiento", "polaridad", "tema", "texto"]].round(3).to_dict("records"),
    stream=[dict(ts=e.ts.strftime("%H:%M:%S"), tienda=e.tienda, categoria=e.categoria, canal=e.canal, monto=round(e.monto / 1e6, 4)) for e in ev.itertuples()],
)
json.dump(web, open(BASE / "data.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
log["filas_modelo"] = {"fact_ventas": len(fact_ventas), "fact_resenas": len(res), "fact_stream": len(ev), "fact_inventario": len(inv), "fact_metas": len(metas)}
json.dump(log, open(M / "log_etl.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps(log, ensure_ascii=False, indent=1))
