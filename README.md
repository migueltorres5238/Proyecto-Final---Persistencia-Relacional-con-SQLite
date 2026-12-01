# Proyecto Final - Persistencia Relacional con SQLite

**Alumno:** Miguel Angel Torres Monroy
**Materia:** Programación III

## ¿Qué es el programa?

Es una página web hecha con Streamlit donde se registran las conexiones
de una red de transporte (por ejemplo, de la estación A a la B se hacen
4 minutos). Con esas conexiones el programa arma un grafo y usa el
algoritmo de Dijkstra para decir cuál es el camino más corto entre dos
estaciones y cuánto cuesta en total.

## ¿Cómo funciona?

La página tiene tres pestañas:

1. **Agregar:** escribes el origen, el destino y el peso, y se guarda en
   la base de datos. Si dejas algo vacío, pones el mismo nodo dos veces
   o la conexión ya existe, te sale un aviso y no se guarda nada.
2. **Dijkstra:** eliges el origen y el destino de una lista (así no hay
   errores por escribir mal) y te muestra el camino y el costo total.
3. **Datos:** muestra la tabla con todas las conexiones y deja borrar
   una si te equivocaste.

En la barra lateral se ve cuántas estaciones y conexiones hay.

El grafo se guarda en `st.session_state`, así que la base de datos solo
se vuelve a leer cuando se agrega o se borra algo, no en cada clic.

## Archivos

| Archivo | Para qué sirve |
|---|---|
| `app.py` | La página web con streamlit |
| `db_handler.py` | Todo lo de la base de datos: crear tablas, guardar, consultar con JOIN y armar el grafo |
| `grafos.py` | Clases `Nodo`, `Grafo` y Dijkstra |
| `nodos.db` | La base de datos con datos de prueba |
| `requirements.txt` | Librerías que se usan y su versión |

## La base de datos

Antes todo estaba en un solo CSV con los nombres repetidos. Ahora hay
dos tablas:

- **nodos:** cada estación una sola vez (`id_nodo`, `nombre`).
- **conexiones:** cada tramo usa los `id` de la tabla `nodos`
  (`id_origen`, `id_destino`, `peso`).

Reglas que pone la base de datos para que no entren datos malos:

- `PRIMARY KEY` en los dos `id`.
- `FOREIGN KEY` para que una conexión no apunte a un nodo que no existe.
- `NOT NULL` y `UNIQUE` en el nombre del nodo.
- `CHECK (peso > 0)` para que no haya pesos negativos o en cero.

Para mostrar las conexiones con nombres en vez de números se usa un
`JOIN` entre las dos tablas, y todas las consultas usan `?` para pasar
los datos.

La primera vez que se corre, si la base está vacía y existe el
`nodos.csv` del proyecto 2, se pasan esas conexiones a la base de datos.

## Herramientas

- Python 3.13
- Streamlit
- pandas
- SQLite (`sqlite3`)
- DBeaver para revisar las tablas, las llaves foráneas y los registros
- flake8 para revisar el estilo del código

## Cómo ejecutarlo

```
pip install -r requirements.txt
streamlit run app.py
```

Para revisar el estilo:

```
flake8 .
```

## Conclusión de la materia

En conclusión Programación III se aprendio mucho, ya que en semestres anteriores
por falta de maestros o interes de los mismos, no lograba entender los conceptos.
Con el maestro Diego Ayala, pude comprender mejor los conceptos. Me gusto que cada 
unidad se construyera sobre la anterior, porque así se entiende para qué sirve cada 
tema y no se queda como ejercicio suelto.

De los temas que mas me sirvieron fue aprender las buenas prácticas usando falke8, asi
mas o menos me doy una idea de como se maneja en la industria. Desde separar el código
en modulos, poner type hints y docstrings, manejar errores con excepciones específicas.
Si bien es trabajo extra, hace que el codigo se entienda mejor y que no truene con 
cualqueir dato mal escrito.

Lo que se me hizo más pesado fue corregir los errores de estilo y entender cómo Streamlit 
vuelve a correr todo el script en cada clic. Algo que puedo mejorar es planear mejor 
la estructura desde el inicio y practicar más SQL, porque ahí todavía me cuesta pensar 
en las consultas con JOIN.