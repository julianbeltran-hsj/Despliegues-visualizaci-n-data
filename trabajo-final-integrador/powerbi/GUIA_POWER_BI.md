# Guía Power BI · segunda herramienta del integrador

El tablero web (D3.js) es la visualización principal. Power BI se usa sobre el **mismo modelo estrella** para cumplir el requisito de dos herramientas complementarias y para mostrar el modelo de datos. Tiempo estimado: 30 a 40 minutos.

## 1. Cargar el modelo

1. Power BI Desktop → **Obtener datos → Texto/CSV**.
2. Carga los archivos de la carpeta `modelo/`: `dim_fecha`, `dim_tienda`, `dim_categoria`, `dim_macro`, `fact_ventas`, `fact_metas`, `fact_inventario`, `fact_resenas`.
3. En Power Query revisa que `fecha` sea tipo Fecha y que los montos sean Número decimal. Cierra y aplica.

## 2. Relaciones (vista Modelo)

| Desde | Hacia | Cardinalidad |
|---|---|---|
| `fact_ventas[fecha]` | `dim_fecha[fecha]` | Varios a uno |
| `fact_ventas[tienda_id]` | `dim_tienda[tienda_id]` | Varios a uno |
| `fact_ventas[categoria_id]` | `dim_categoria[categoria_id]` | Varios a uno |
| `fact_inventario[tienda_id]` | `dim_tienda[tienda_id]` | Varios a uno |
| `fact_inventario[categoria_id]` | `dim_categoria[categoria_id]` | Varios a uno |
| `fact_metas[tienda_id]` | `dim_tienda[tienda_id]` | Varios a uno |
| `fact_resenas[tienda_id]` | `dim_tienda[tienda_id]` | Varios a uno |

Toma una captura de esta vista para el informe y el video.

## 3. Medidas DAX

```DAX
Ventas netas (M) = DIVIDE(SUM(fact_ventas[venta_neta]), 1000000)

Margen bruto % =
DIVIDE(SUM(fact_ventas[venta_neta]) - SUM(fact_ventas[costo]), SUM(fact_ventas[venta_neta]))

Ventas 2023 (M) = CALCULATE([Ventas netas (M)], dim_fecha[anio] = 2023)
Ventas 2024 (M) = CALCULATE([Ventas netas (M)], dim_fecha[anio] = 2024)
Crecimiento nominal % = DIVIDE([Ventas 2024 (M)], [Ventas 2023 (M)]) - 1

Inflación 2024 = CALCULATE(MAX(dim_macro[inflacion_pct]), dim_macro[anio] = 2024) / 100
Crecimiento real % = DIVIDE(1 + [Crecimiento nominal %], 1 + [Inflación 2024]) - 1

Cumplimiento meta % = DIVIDE([Ventas 2024 (M)], SUM(fact_metas[meta_venta_millones]))

Días de quiebre promedio = AVERAGE(fact_inventario[dias_quiebre])

Sentimiento neto =
DIVIDE(COUNTROWS(FILTER(fact_resenas, fact_resenas[polaridad] = "Positiva"))
     - COUNTROWS(FILTER(fact_resenas, fact_resenas[polaridad] = "Negativa")),
       COUNTROWS(fact_resenas))
```

Valores de control (sin filtros): ventas 2024 = 62.905 M, crecimiento nominal = 6,3 %, crecimiento real = 1,0 %, margen 2024 = 20,4 %, cumplimiento de meta = 97,9 %. Si Power BI da lo mismo, el modelo quedó bien.

## 4. Página sugerida (una sola basta)

- Tarjetas: Ventas 2024, Crecimiento real %, Margen bruto %, Cumplimiento meta %.
- Matriz tienda × categoría con `Margen bruto %` y formato condicional de color.
- Gráfico de dispersión: `Días de quiebre promedio` (X) vs `Cumplimiento meta %` (Y), detalle = tienda.
- Segmentadores: tienda, categoría, canal.

## 5. Publicar

Publica en Power BI Service (**Inicio → Publicar**). Si tu organización no permite "Publicar en la web", entrega el archivo `.pbix` en el repositorio y capturas de pantalla en el informe.
