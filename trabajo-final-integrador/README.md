# Trabajo Final Integrador · Global Insights Analytics → MercaHogar

**Pregunta de negocio:** ¿qué tiendas, categorías y canales debe priorizar MercaHogar en 2025 para proteger el margen y reducir los quiebres de stock?

**Tablero publicado:** https://julianbeltran-hsj.github.io/Despliegues-visualizaci-n-data/trabajo-final-integrador/
**Informe (PDF):** [`informe/Informe_Final_Integrador_MercaHogar.pdf`](informe/Informe_Final_Integrador_MercaHogar.pdf)

Autores: Gloria Mariana Borja · Julián Camilo Beltrán

## Respuesta corta

Las ventas netas subieron 6,3 % en 2024, pero el crecimiento real (descontando 5,20 % de inflación) fue de 1,0 %. El margen bruto cayó de 22,2 % a 20,4 % por el descuento online (8 % → 13 %) y por Tecnología (11,9 % → 6,3 %). Bogotá Sur y Barranquilla tuvieron 9 a 11 días al mes sin producto en Alimentos y Aseo y quedaron $956 M bajo la meta del segundo semestre. Prioridades 2025: abastecimiento en esas dos tiendas, tope al descuento online y costos de Tecnología.

## Fuentes integradas (5)

| Fuente | Tipo | Archivo |
|---|---|---|
| Ventas diarias del POS y e-commerce | Base SQL (SQLite) | `fuentes/ventas_pos.db` |
| Metas 2024 e inventario con quiebres | Excel | `fuentes/metas_inventario.xlsx` |
| Inflación de Colombia | API pública (Banco Mundial, respaldo DANE) | `etl/api_inflacion.py`, `fuentes/api_inflacion_respaldo.json` |
| Reseñas de clientes | Texto no estructurado | `fuentes/resenas_clientes.json` |
| Flujo de transacciones de un día | Tiempo real (JSONL) | `fuentes/stream_hoy.jsonl` |

Los datos de MercaHogar son simulados (`generador/generar_fuentes.py`, semilla fija). La inflación es real.

**Modelo de datos:** diagrama del modelo estrella en [`modelo/README.md`](modelo/README.md).

## Estructura

```
trabajo-final-integrador/
├── index.html + data.json     tablero web (D3.js)
├── generador/                 crea las fuentes simuladas
├── fuentes/                   las 5 fuentes crudas
├── etl/                       extracción, limpieza, sentimiento y modelo estrella
├── modelo/                    tablas CSV del modelo estrella, diagrama (README) y log de calidad
└── informe/                   informe final en PDF y guion del video
```

## Cómo reproducir

```bash
pip install pandas numpy openpyxl
python generador/generar_fuentes.py   # opcional: regenera las fuentes
python etl/etl_mercahogar.py          # genera modelo/ y data.json
python -m http.server                 # abre http://localhost:8000
```

## Herramientas

Python (pandas, sqlite3) para el ETL y el modelo · D3.js para el tablero · GitHub Pages para la publicación
