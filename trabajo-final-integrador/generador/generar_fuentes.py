"""Genera las fuentes simuladas de MercaHogar (cliente ficticio de Global Insights Analytics).

Salidas en fuentes/:
  ventas_pos.db        SQLite: ventas diarias del POS y del e-commerce (2023-2024)
  metas_inventario.xlsx Excel: metas de venta 2024 e inventario/quiebres mensuales
  resenas_clientes.json Texto no estructurado: reseñas de clientes 2024
  stream_hoy.jsonl      Flujo de eventos de venta de un día (simulación de tiempo real)
Los datos son simulados. Incluyen a propósito problemas de calidad para el ETL.
"""
import json, sqlite3, random
from pathlib import Path
import numpy as np, pandas as pd

rng = np.random.default_rng(2025); random.seed(2025)
OUT = Path(__file__).resolve().parents[1] / "fuentes"; OUT.mkdir(exist_ok=True)

TIENDAS = [  # id, nombre, ciudad, region, venta base mensual (millones COP)
    (1, "Bogotá Norte", "Bogotá", "Centro", 900), (2, "Bogotá Sur", "Bogotá", "Centro", 650),
    (3, "Medellín Poblado", "Medellín", "Antioquia", 800), (4, "Medellín Centro", "Medellín", "Antioquia", 600),
    (5, "Cali Sur", "Cali", "Pacífico", 620), (6, "Barranquilla", "Barranquilla", "Caribe", 560),
    (7, "Bucaramanga", "Bucaramanga", "Oriente", 450), (8, "Villavicencio", "Villavicencio", "Orinoquía", 380)]
CATS = [  # id, nombre, participación, margen bruto base
    (1, "Alimentos", .34, .22), (2, "Aseo y hogar", .14, .28), (3, "Electrodomésticos", .16, .24),
    (4, "Tecnología", .18, .16), (5, "Ropa", .11, .45), (6, "Juguetes", .07, .38)]
PRECIO_UNIT = {1: 18_000, 2: 15_000, 3: 420_000, 4: 1_350_000, 5: 75_000, 6: 60_000}
ESTAC = {1: .88, 2: .86, 3: .95, 4: .96, 5: 1.02, 6: 1.06, 7: 1.0, 8: .98, 9: .97, 10: 1.02, 11: 1.16, 12: 1.45}
QUIEBRE_CRITICO = {(2, 1), (2, 2), (6, 1), (6, 2)}  # (tienda, categoría) con problema de abastecimiento

# ---------- inventario y quiebres (Excel) ----------
inv = []
for t in TIENDAS:
    for c in CATS:
        for y in (2023, 2024):
            for m in range(1, 13):
                q = rng.poisson(1.2)
                if y == 2024 and m >= 7 and (t[0], c[0]) in QUIEBRE_CRITICO:
                    q = int(rng.integers(8, 15))
                if c[0] in (3, 4) and m in (11, 12):
                    q += int(rng.integers(0, 3))
                inv.append(dict(anio=y, mes=m, tienda_id=t[0], categoria_id=c[0], dias_quiebre=min(q, 30)))
inv = pd.DataFrame(inv)
qmap = inv.set_index(["anio", "mes", "tienda_id", "categoria_id"]).dias_quiebre.to_dict()

# ---------- ventas diarias (SQLite) ----------
rows = []
for d in pd.date_range("2023-01-01", "2024-12-31"):
    y, m, wd = d.year, d.month, d.weekday()
    fin_semana = 1.25 if wd >= 5 else 0.93
    for t in TIENDAS:
        for c in CATS:
            for canal in ("Tienda", "Online"):
                share_online = (.12 if y == 2023 else .15) * (1.3 if c[0] in (3, 4) else 1.0)
                crec = (1.0 if y == 2023 else (1.045 if canal == "Tienda" else 1.28))
                base = t[4] * 1e6 * c[2] * ESTAC[m] / 30.4 * fin_semana * crec
                base *= share_online if canal == "Online" else (1 - share_online)
                if c[0] in (3, 4) and m == 11 and d.day >= 22:
                    base *= 1.9  # Black Friday
                q = qmap[(y, m, t[0], c[0])]
                base *= 1 - 0.65 * q / 30  # ventas perdidas por quiebre
                venta_bruta = max(base * rng.lognormal(0, .18), 0)
                desc = (.04 if canal == "Tienda" else (.08 if y == 2023 else .13)) * rng.uniform(.7, 1.3)
                margen = c[3] - (0.04 if (c[0] == 4 and y == 2024) else 0)
                costo = venta_bruta * (1 - margen) * rng.uniform(.98, 1.02)
                unidades = max(int(round(venta_bruta / PRECIO_UNIT[c[0]] * rng.uniform(.9, 1.1))), 0)
                rows.append((d.strftime("%Y-%m-%d"), t[0], c[0], canal, unidades,
                             round(venta_bruta), round(venta_bruta * desc), round(costo)))
v = pd.DataFrame(rows, columns=["fecha", "tienda_id", "categoria_id", "canal", "unidades", "venta_bruta", "descuento", "costo"])

# problemas de calidad sembrados
dup = v.sample(frac=.003, random_state=1); v = pd.concat([v, dup], ignore_index=True)
v.loc[v.sample(frac=.001, random_state=2).index, "canal"] = None
v.loc[v.sample(frac=.0005, random_state=3).index, "unidades"] = -1
v = v.sample(frac=1, random_state=4).reset_index(drop=True)
v.insert(0, "venta_id", range(1, len(v) + 1))

db = OUT / "ventas_pos.db"; db.unlink(missing_ok=True)
con = sqlite3.connect(db)
pd.DataFrame([(t[0], t[1].upper() if t[0] == 6 else t[1], t[2], t[3]) for t in TIENDAS],
             columns=["tienda_id", "nombre", "ciudad", "region"]).to_sql("tiendas", con, index=False)
pd.DataFrame([(c[0], c[1]) for c in CATS], columns=["categoria_id", "nombre"]).to_sql("categorias", con, index=False)
v.to_sql("ventas_diarias", con, index=False)
con.execute("CREATE INDEX ix_v_fecha ON ventas_diarias(fecha)"); con.commit(); con.close()

# ---------- metas 2024 (Excel) ----------
v23 = v[v.fecha.str.startswith("2023")].copy(); v23["mes"] = v23.fecha.str[5:7].astype(int)
v23["neta"] = v23.venta_bruta - v23.descuento
metas = (v23.groupby(["tienda_id", "mes"]).neta.sum() * 1.08 / 1e6).round(1).reset_index()
metas = metas.rename(columns={"neta": "meta_venta_millones"}); metas.insert(0, "anio", 2024)
inv_x = inv.copy(); inv_x["periodo"] = inv_x.anio.astype(str) + "-" + inv_x.mes.astype(str).str.zfill(2)
inv_x = inv_x[["periodo", "tienda_id", "categoria_id", "dias_quiebre"]]
with pd.ExcelWriter(OUT / "metas_inventario.xlsx") as xw:
    metas.to_excel(xw, sheet_name="metas_2024", index=False)
    inv_x.to_excel(xw, sheet_name="inventario_quiebres", index=False)

# ---------- reseñas (no estructurado) ----------
POS = ["Excelente atención, el personal fue muy amable", "Buenos precios y mucha variedad", "Encontré todo lo que necesitaba, muy recomendado",
       "La entrega llegó rápido y en perfecto estado", "Tienda limpia y ordenada, volveré", "Muy buena experiencia de compra, rápida y fácil",
       "Las promociones valieron la pena, excelente", "Me atendieron rápido en caja"]
NEG_AGOT = ["No había el producto que buscaba, estaba agotado otra vez", "Los estantes de aseo estaban vacíos, mala experiencia",
            "Fui por arroz y aceite y no había, siempre agotado", "Productos agotados y nadie sabía cuándo llegaban"]
NEG_ENT = ["El pedido online llegó con demora de cuatro días", "La entrega llegó tarde y el producto incompleto", "Pésimo servicio de domicilio, demora y nadie responde"]
NEG_PREC = ["Los precios subieron mucho, está caro", "Muy caro comparado con otros supermercados"]
NEG_AT = ["Mala atención en caja, filas muy largas", "El personal fue grosero y lento"]
res = []; rid = 1
for t in TIENDAS:
    for m in range(1, 13):
        n = int(rng.integers(8, 14))
        q = np.mean([qmap[(2024, m, t[0], cid)] for cid in (1, 2)])
        for _ in range(n):
            canal = "Online" if rng.random() < .3 else "Tienda"
            p_neg = .18 + min(q, 14) * .035 + (.12 if canal == "Online" and m >= 7 else 0)
            if rng.random() < p_neg:
                pool = (NEG_AGOT if (canal == "Tienda" and rng.random() < min(.15 + q * .06, .85)) else
                        NEG_ENT if canal == "Online" and rng.random() < .6 else random.choice([NEG_PREC, NEG_AT]))
                txt, cal = random.choice(pool), int(rng.choice([1, 2, 2, 3]))
            else:
                txt, cal = random.choice(POS), int(rng.choice([4, 5, 5]))
            dia = int(rng.integers(1, 29))
            res.append(dict(resena_id=rid, fecha=f"2024-{m:02d}-{dia:02d}", tienda=t[1], canal=canal, calificacion=cal, texto=txt)); rid += 1
json.dump(res, open(OUT / "resenas_clientes.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---------- flujo de un día (tiempo real simulado) ----------
ev = []; hora_peso = np.array([0]*7 + [2, 4, 6, 7, 8, 9, 8, 7, 7, 8, 10, 11, 9, 6, 3, 0, 0], float); hora_peso /= hora_peso.sum()
for i in range(900):
    h = int(rng.choice(24, p=hora_peso)); mi = int(rng.integers(0, 60)); s = int(rng.integers(0, 60))
    t = TIENDAS[int(rng.choice(8, p=np.array([x[4] for x in TIENDAS]) / sum(x[4] for x in TIENDAS)))]
    c = CATS[int(rng.choice(6, p=[x[2] for x in CATS]))]
    monto = float(np.round(PRECIO_UNIT[c[0]] * rng.lognormal(.6, .5), -2))
    ev.append(dict(ts=f"2024-12-20T{h:02d}:{mi:02d}:{s:02d}", tienda=t[1], categoria=c[1], canal="Online" if rng.random() < .16 else "Tienda", monto=monto))
ev.sort(key=lambda e: e["ts"])
with open(OUT / "stream_hoy.jsonl", "w", encoding="utf-8") as f:
    for e in ev: f.write(json.dumps(e, ensure_ascii=False) + "\n")
print("ventas_diarias:", len(v), "| reseñas:", len(res), "| eventos:", len(ev))
