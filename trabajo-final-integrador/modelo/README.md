# Modelo estrella de MercaHogar

El ETL (`etl/etl_mercahogar.py`) produce este modelo: 4 dimensiones que describen el contexto (cuándo, dónde, qué y en qué entorno económico) y 5 tablas de hechos que registran lo que pasó. `fact_ventas` es el centro de la estrella.

```mermaid
erDiagram
    dim_fecha ||--o{ fact_ventas : "fecha"
    dim_tienda ||--o{ fact_ventas : "tienda_id"
    dim_categoria ||--o{ fact_ventas : "categoria_id"
    dim_tienda ||--o{ fact_inventario : "tienda_id"
    dim_categoria ||--o{ fact_inventario : "categoria_id"
    dim_tienda ||--o{ fact_metas : "tienda_id"
    dim_tienda ||--o{ fact_resenas : "tienda_id"
    dim_tienda ||--o{ fact_stream : "nombre de tienda"
    dim_macro ||--o{ fact_ventas : "anio"

    fact_ventas {
        date fecha FK
        int tienda_id FK
        int categoria_id FK
        string canal "Tienda u Online"
        int unidades
        float venta_bruta "COP"
        float descuento "COP"
        float venta_neta "bruta - descuento"
        float costo "COP"
    }
    dim_fecha {
        date fecha PK
        int anio
        int mes
        int trimestre
    }
    dim_tienda {
        int tienda_id PK
        string tienda
        string ciudad
        string region
    }
    dim_categoria {
        int categoria_id PK
        string categoria
    }
    dim_macro {
        int anio PK
        float inflacion_pct "API Banco Mundial o DANE"
        string fuente
    }
    fact_inventario {
        int anio
        int mes
        int tienda_id FK
        int categoria_id FK
        int dias_quiebre "días sin producto en el mes"
    }
    fact_metas {
        int anio
        int mes
        int tienda_id FK
        float meta_venta_millones
    }
    fact_resenas {
        int resena_id PK
        date fecha
        int tienda_id FK
        string canal
        int calificacion "1 a 5 estrellas"
        string texto "comentario libre"
        float sentimiento "-1 a 1, calculado por el ETL"
        string polaridad "Negativa, Neutra o Positiva"
        string tema "calculado por el ETL"
    }
    fact_stream {
        time ts
        string tienda
        string categoria
        string canal
        float monto
    }
```

## Tablas

| Tabla | Tipo | Origen | Filas | Grano (qué representa una fila) |
|---|---|---|---|---|
| `fact_ventas` | Hechos | Base SQL | 70.108 | Ventas de un día, en una tienda, una categoría y un canal |
| `fact_inventario` | Hechos | Excel, hoja `inventario_quiebres` | 1.152 | Días de quiebre de una categoría en una tienda durante un mes |
| `fact_metas` | Hechos | Excel, hoja `metas_2024` | 96 | Meta de venta de una tienda en un mes de 2024 |
| `fact_resenas` | Hechos | JSON de reseñas (texto libre) | 1.022 | Una reseña de un cliente, con sentimiento y tema calculados |
| `fact_stream` | Hechos | Flujo JSONL | 900 | Una transacción del día simulado en tiempo real |
| `dim_fecha` | Dimensión | Generada por el ETL | 731 | Un día de 2023 o 2024 |
| `dim_tienda` | Dimensión | Base SQL, tabla `tiendas` | 8 | Una tienda |
| `dim_categoria` | Dimensión | Base SQL, tabla `categorias` | 6 | Una categoría de producto |
| `dim_macro` | Dimensión | API de inflación | 2 | La inflación de un año |

## Por qué un modelo estrella

Cada pregunta del tablero se responde filtrando hechos por dimensiones. "Margen de Tecnología en Bogotá Sur en 2024" es `fact_ventas` filtrado por `dim_categoria`, `dim_tienda` y `dim_fecha`. Como todas las tablas de hechos comparten `dim_tienda`, un filtro por tienda afecta a la vez ventas, metas, inventario y reseñas. Eso es lo que hace funcionar el filtrado cruzado del tablero.
