# Actividad 1 · EDA de CineView Analytics (Unidad 2)

Análisis exploratorio y visualización analítica de los hábitos de consumo de una plataforma de streaming ficticia.

**Tablero publicado:** https://julianbeltran-hsj.github.io/Despliegues-visualizaci-n-data/actividad-1-cineview-eda/

## Contenido

| Carpeta / archivo | Descripción |
|---|---|
| `Entrega_Actividad_Unidad2_CineView.pdf` | Documento de entrega con el resumen explicativo |
| `index.html` | Tablero interactivo (D3.js): KPIs, filtros, histogramas, mapas de calor, barras apiladas, dispersión, IC 95 % y conclusiones |
| `datos/streaming_data.xlsx` | Dataset original (50 visualizaciones, 2023) |
| `datos/streaming_limpio.csv` | Dataset limpio con variables derivadas |
| `datos/log_limpieza.json` | Registro de la limpieza: nulos, duplicados, outliers IQR, correlaciones |
| `codigo/eda_cineview.py` | Script de limpieza y EDA en Python (pandas) |

## Cómo reproducir

```bash
pip install pandas openpyxl
python codigo/eda_cineview.py datos/streaming_data.xlsx datos/
```

## Hallazgos principales

1. Mobile es el dispositivo con menor satisfacción (3,79 vs. 4,20 del resto).
2. Sci-Fi (3,54) y Documental (3,79) son los géneros peor valorados; Romance (4,43) y Comedia (4,34) los mejores.
3. La duración casi no explica la calificación (r = 0,18).
4. Calificación y satisfacción son redundantes (r = 0,98).
5. El segmento de 46 a 55 años es el menos satisfecho (3,76).
6. Limitación: n = 50; los hallazgos son hipótesis a validar con más datos.

Autores: Gloria Mariana Borja · Julián Camilo Beltrán
