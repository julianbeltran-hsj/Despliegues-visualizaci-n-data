# Guion del video · Trabajo Final Integrador (9 minutos y medio)

Graben la pantalla (OBS, Loom o la grabación de Teams) con dos pestañas abiertas: el repositorio en GitHub y el tablero publicado. Cada bloque indica quién habla, qué se muestra y el texto de apoyo. No hace falta leerlo palabra por palabra.

**Antes de grabar:** quiten los filtros del tablero, abran `etl/etl_mercahogar.py` y `modelo/README.md` en GitHub, y ensayen el clic del bloque 8.

---

## 1. Apertura · Gloria · 0:00 – 0:30

**Pantalla:** encabezado del tablero.

Somos Gloria Borja y Julián Beltrán. Les vamos a mostrar un tablero que responde una pregunta concreta: qué tiendas, categorías y canales debe priorizar MercaHogar en 2025 para proteger el margen y reducir los quiebres de stock. La respuesta corta: las ventas crecieron 6,3 %, pero descontando la inflación solo 1 %; el margen bajó 1,8 puntos, y dos tiendas quedaron lejos de la meta porque se quedaron sin producto.

## 2. La empresa · Gloria · 0:30 – 1:30

**Pantalla:** portada del tablero; luego el filtro de tiendas desplegado.

El caso del curso es Global Insights Analytics, una consultora que trabaja con empresas de varias industrias. Elegimos la industria de retail y creamos un cliente ficticio: MercaHogar, una cadena colombiana de supermercados e hipermercados.

MercaHogar tiene 8 tiendas en 7 ciudades: dos en Bogotá (Norte y Sur), dos en Medellín (Poblado y Centro), y una en Cali, Barranquilla, Bucaramanga y Villavicencio. Vende 6 categorías: Alimentos, Aseo y hogar, Electrodomésticos, Tecnología, Ropa y Juguetes. Tiene dos canales: la tienda física y una tienda online con domicilio. En 2024 vendió cerca de 63 mil millones de pesos.

El problema de la gerencia es que la información está regada. Las ventas están en el sistema de caja, las metas y el inventario en hojas de Excel que maneja planeación, la inflación hay que buscarla afuera, y lo que opinan los clientes está en comentarios de texto libre. Nadie tenía una sola vista para decidir.

## 3. Las fuentes de datos · Julián · 1:30 – 3:00

**Pantalla:** carpeta `fuentes/` en GitHub; luego `generador/generar_fuentes.py`.

Como la empresa es ficticia, sus datos también lo son. Los generamos con este script de Python, que usa una semilla fija: si cualquiera lo corre, obtiene exactamente los mismos datos. El script reproduce comportamientos que tendría una cadena real, como la temporada de diciembre, el Black Friday en tecnología, ventas más altas los fines de semana y problemas de abastecimiento en algunas tiendas. La inflación es el único dato real. Son cinco fuentes, cada una en un formato distinto:

- **Base de datos SQL.** Es el sistema de caja. Una base SQLite con tres tablas: tiendas, categorías y ventas diarias. Cada fila es lo que vendió una tienda en un día, en una categoría y por un canal: unidades, venta bruta, descuento y costo. Son 70.387 filas de 2023 y 2024. A propósito le metimos errores que tiene cualquier sistema real: filas duplicadas, ventas sin canal, unidades negativas y un nombre de tienda escrito en mayúsculas.
- **Excel.** Es el archivo de planeación, con dos hojas. La hoja de metas tiene la meta de venta de cada tienda para cada mes de 2024, fijada en 8 % por encima de lo vendido en 2023. La hoja de inventario dice cuántos días al mes estuvo agotada cada categoría en cada tienda.
- **API pública.** Este script, `etl/api_inflacion.py`, le pide al Banco Mundial la inflación de Colombia. Si no hay internet, usa un archivo de respaldo con las cifras oficiales del DANE: 9,28 % en 2023 y 5,20 % en 2024.
- **Texto no estructurado.** 1.022 reseñas de clientes de 2024 en un archivo JSON. Cada una tiene tienda, canal, estrellas y un comentario libre, por ejemplo "Los estantes de aseo estaban vacíos" o "La entrega llegó rápido". El tono de las reseñas depende de lo que vivió el cliente en esa tienda.
- **Tiempo real.** Un archivo JSONL con 900 transacciones de un solo día, una por línea, con la hora exacta. Simula lo que llegaría segundo a segundo desde las cajas.

## 4. El ETL, bloque por bloque · Julián · 3:00 – 4:50

**Pantalla:** `etl/etl_mercahogar.py` en GitHub. Bajen por el código y señalen cada encabezado `BLOQUE`.

Este es el ETL: extrae las cinco fuentes, las limpia y las integra. Está dividido en siete bloques.

1. **Bloque 1, SQL.** Lee la base de datos y la limpia: elimina 209 filas duplicadas y 70 sin canal, marca como faltantes 35 registros con unidades negativas y corrige "BARRANQUILLA" a "Barranquilla".
2. **Bloque 2, Excel.** Lee las dos hojas. El periodo del inventario venía como texto, "2024-07", y lo separa en año y mes para poder cruzarlo con las ventas.
3. **Bloque 3, API.** Llama a la función que consulta la inflación y la guarda como una tabla más.
4. **Bloque 4, reseñas.** Es el único bloque que trabaja con texto. Quita tildes y mayúsculas, cuenta palabras positivas como "excelente" o "rápida" y negativas como "agotado" o "demora", y calcula un puntaje de sentimiento entre −1 y 1. Después le asigna un tema a cada reseña: disponibilidad, entrega online, precio o atención.
5. **Bloque 5, tiempo real.** Lee el flujo línea por línea, como lo haría un consumidor de una cola de mensajes.
6. **Bloque 6, modelo estrella.** Arma las dimensiones y las tablas de hechos y las guarda como CSV en la carpeta `modelo/`.
7. **Bloque 7, datos del tablero.** Agrega las ventas de diarias a mensuales: pasa de 70 mil filas a 2.304. Así el tablero responde al instante, que es la recomendación de la Unidad 3 de mantener cada interacción por debajo de 100 milisegundos.

**Pantalla:** `modelo/log_etl.json`.

Todo lo que hace la limpieza queda registrado en este archivo, para que se pueda auditar.

## 5. El modelo estrella · Julián · 4:50 – 5:40

**Pantalla:** `modelo/README.md` en GitHub, con el diagrama visible.

Este es el modelo que sale del ETL. Arriba están las cuatro dimensiones, que describen el contexto: la fecha, la tienda, la categoría y la inflación del año. Abajo están las cinco tablas de hechos, que registran lo que pasó: ventas, inventario, metas, reseñas y el flujo en tiempo real.

El centro es la tabla de ventas: cada fila es un día, una tienda, una categoría y un canal. La clave del diseño es que todas las tablas de hechos se conectan con la dimensión de tienda. Por eso, cuando filtramos una tienda en el tablero, se filtran a la vez sus ventas, su meta, su inventario y sus reseñas.

## 6. Ventas e inflación · Gloria · 5:40 – 6:20

**Pantalla:** indicadores y gráfico 1 del tablero.

Ahora sí, los resultados. Primer mensaje: el crecimiento es casi todo inflación. Las ventas subieron 6,3 %, pero con una inflación de 5,2 % el crecimiento real es de 1 %. La línea azul de 2024 va por encima de 2023, pero queda por debajo de la meta en 9 de los 12 meses. La tienda física quedó estancada: todo el crecimiento vino de online.

## 7. Canal online y Tecnología · Gloria · 6:20 – 7:10

**Pantalla:** gráfico 4 (canal) y luego el mapa de calor.

Online creció 50 %, pero comprando ventas: el descuento pasó de 8 % a 13 % de la venta y el margen online cayó de 18,6 % a 13 %. En el mapa de calor, la columna roja es Tecnología: su margen bajó de 11,9 % a 6,3 %, en las ocho tiendas por igual. Que caiga en todas a la vez indica un problema de costo de compra, no de una tienda en particular.

## 8. Quiebres de stock · Julián · 7:10 – 8:05

**Pantalla:** gráfico 3 (dispersión). Hagan clic en Bogotá Sur.

Este gráfico es el centro de la historia. Cada círculo es una tienda. Seis tiendas tienen menos de dos días de quiebre al mes y están cerca de la meta. Bogotá Sur y Barranquilla tuvieron entre 9 y 11 días al mes sin producto en Alimentos y Aseo durante el segundo semestre, y cumplieron 87 % y 91 % de la meta: 956 millones por debajo entre las dos.

Al hacer clic en Bogotá Sur, todo el tablero se filtra para esa tienda: los indicadores, el mapa de calor y las reseñas.

## 9. Lo que dicen los clientes · Gloria · 8:05 – 8:35

**Pantalla:** gráficos 5 y 6 (reseñas).

Los clientes lo confirman con una fuente independiente. El 43 % de las reseñas de esas dos tiendas son negativas, frente al 24 % en el resto, y las quejas por productos agotados solo aparecen en tiendas físicas.

## 10. Tiempo real · Julián · 8:35 – 8:55

**Pantalla:** monitor en tiempo real; presionen Reproducir.

Este panel reproduce un día de ventas transacción por transacción. En producción leería el flujo en vivo con Kafka y Spark Streaming, como vimos en la Unidad 3.

## 11. Recomendaciones · Gloria · 8:55 – 9:30

**Pantalla:** tabla de recomendaciones.

Proponemos cuatro acciones para 2025: reabastecer Bogotá Sur y Barranquilla con una alerta automática a los tres días de quiebre; un tope de 8 % al descuento online, donde cada punto equivale a unos 130 millones; renegociar los costos de Tecnología; y revisar la logística del e-commerce. Cada acción tiene su indicador en el tablero para medir si funcionó.

Los datos de MercaHogar son simulados, así que las cifras sirven para mostrar el método. El código y los datos están en el repositorio.
