"""
Titulo: db_handler.py
Alumno: Miguel Angel Torres Monroy
Fecha de creación: 1 de diciembre del 2026
Descripción: Crea las tablas normalizadas (nodos y conexiones), guarda y consulta
las conexiones usando JOIN y arma el grafo en memoria.
"""

import os
import sqlite3
from contextlib import closing
from typing import List, Tuple

import pandas as pd

from grafos import Grafo

RUTA_BD = "nodos.db"
RUTA_CSV_VIEJO = "nodos.csv"

# Tipo para una conexion: (origen, destino, peso)
Conexion = Tuple[str, str, float]
# Tipo para una fila de la tabla: (id, origen, destino, peso)
FilaConexion = Tuple[int, str, str, float]

SQL_CREAR_NODOS = """
CREATE TABLE IF NOT EXISTS nodos (
    id_nodo INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre  TEXT NOT NULL UNIQUE
)
"""

SQL_CREAR_CONEXIONES = """
CREATE TABLE IF NOT EXISTS conexiones (
    id_conexion INTEGER PRIMARY KEY AUTOINCREMENT,
    id_origen   INTEGER NOT NULL,
    id_destino  INTEGER NOT NULL,
    peso        REAL NOT NULL CHECK (peso > 0),
    FOREIGN KEY (id_origen) REFERENCES nodos (id_nodo),
    FOREIGN KEY (id_destino) REFERENCES nodos (id_nodo),
    UNIQUE (id_origen, id_destino),
    CHECK (id_origen <> id_destino)
)
"""

# Consulta con JOIN para cambiar los id por los nombres
SQL_CONSULTAR_CONEXIONES = """
SELECT c.id_conexion AS ID,
       o.nombre      AS Origen,
       d.nombre      AS Destino,
       c.peso        AS Peso
FROM conexiones c
JOIN nodos o ON c.id_origen = o.id_nodo
JOIN nodos d ON c.id_destino = d.id_nodo
ORDER BY c.id_conexion
"""


class ErrorBaseDatos(Exception):
    """Error general al trabajar con la base de datos."""


class ConexionDuplicada(ErrorBaseDatos):
    """La conexion entre esos dos nodos ya existe."""


def conectar() -> sqlite3.Connection:
    """Abre la base de datos con las llaves foraneas activadas."""
    conexion = sqlite3.connect(RUTA_BD)
    # En SQLite las llaves foraneas vienen apagadas por defecto
    conexion.execute("PRAGMA foreign_keys = ON")
    return conexion


def limpiar_datos(origen: str, destino: str, peso: float) -> Conexion:
    """Quita espacios, pasa a mayusculas y valida. Lanza ValueError."""
    origen = origen.strip().upper()
    destino = destino.strip().upper()

    if origen == "" or destino == "":
        raise ValueError("El origen y el destino no pueden ir vacios.")
    if origen == destino:
        raise ValueError("El origen y el destino no pueden ser iguales.")
    if peso <= 0:
        raise ValueError("El peso debe ser mayor a 0.")

    return origen, destino, float(peso)


def obtener_id_nodo(cursor: sqlite3.Cursor, nombre: str) -> int:
    """Regresa el id del nodo. Si no existe lo crea primero."""
    cursor.execute("SELECT id_nodo FROM nodos WHERE nombre = ?", (nombre,))
    fila = cursor.fetchone()
    if fila is not None:
        return fila[0]

    cursor.execute("INSERT INTO nodos (nombre) VALUES (?)", (nombre,))
    return int(cursor.lastrowid)


def existe_conexion(cursor: sqlite3.Cursor, id_a: int, id_b: int) -> bool:
    """Revisa si ya hay conexion entre dos nodos (en cualquier sentido)."""
    cursor.execute(
        """
        SELECT COUNT(*) FROM conexiones
        WHERE (id_origen = ? AND id_destino = ?)
           OR (id_origen = ? AND id_destino = ?)
        """,
        (id_a, id_b, id_b, id_a),
    )
    return cursor.fetchone()[0] > 0


def insertar_conexion(origen: str, destino: str, peso: float) -> None:
    """
    Guarda una conexion nueva en la base de datos.

    Lanza ValueError si los datos no son validos, ConexionDuplicada si
    ya existe y ErrorBaseDatos si falla SQLite.
    """
    origen, destino, peso = limpiar_datos(origen, destino, peso)

    try:
        with closing(conectar()) as conexion:
            with conexion:  # hace commit solo si todo sale bien
                cursor = conexion.cursor()
                id_origen = obtener_id_nodo(cursor, origen)
                id_destino = obtener_id_nodo(cursor, destino)

                if existe_conexion(cursor, id_origen, id_destino):
                    raise ConexionDuplicada(
                        f"La conexion {origen} - {destino} ya existe."
                    )

                cursor.execute(
                    """
                    INSERT INTO conexiones (id_origen, id_destino, peso)
                    VALUES (?, ?, ?)
                    """,
                    (id_origen, id_destino, peso),
                )
    except sqlite3.IntegrityError as error:
        mensaje = f"Dato rechazado por la BD: {error}"
        raise ConexionDuplicada(mensaje) from error
    except sqlite3.OperationalError as error:
        mensaje = f"No se pudo escribir en la BD: {error}"
        raise ErrorBaseDatos(mensaje) from error


def eliminar_conexion(id_conexion: int) -> None:
    """Borra una conexion por su id. Lanza ErrorBaseDatos si falla."""
    try:
        with closing(conectar()) as conexion:
            with conexion:
                conexion.execute(
                    "DELETE FROM conexiones WHERE id_conexion = ?",
                    (id_conexion,),
                )
                # Borrar los nodos que se quedaron sin conexiones
                conexion.execute(
                    """
                    DELETE FROM nodos
                    WHERE id_nodo NOT IN (SELECT id_origen FROM conexiones)
                      AND id_nodo NOT IN (SELECT id_destino FROM conexiones)
                    """
                )
    except sqlite3.IntegrityError as error:
        mensaje = f"No se pudo borrar: {error}"
        raise ErrorBaseDatos(mensaje) from error
    except sqlite3.OperationalError as error:
        mensaje = f"No se pudo leer la BD: {error}"
        raise ErrorBaseDatos(mensaje) from error


def consultar_conexiones() -> pd.DataFrame:
    """Regresa todas las conexiones con nombres (usa JOIN)."""
    try:
        with closing(conectar()) as conexion:
            return pd.read_sql_query(SQL_CONSULTAR_CONEXIONES, conexion)
    except sqlite3.OperationalError as error:
        mensaje = f"No se pudo leer la BD: {error}"
        raise ErrorBaseDatos(mensaje) from error
    except pd.errors.DatabaseError as error:
        mensaje = f"Error en la consulta: {error}"
        raise ErrorBaseDatos(mensaje) from error


def construir_grafo(tabla: pd.DataFrame) -> Grafo:
    """Arma el grafo en memoria con las filas de la consulta."""
    grafo = Grafo()
    for fila in tabla.itertuples(index=False):
        grafo.agregar_arista(fila.Origen, fila.Destino, float(fila.Peso))
    return grafo


def tabla_a_lista(tabla: pd.DataFrame) -> List[FilaConexion]:
    """Convierte el DataFrame en una lista normal para la interfaz."""
    lista: List[FilaConexion] = []
    for fila in tabla.itertuples(index=False):
        lista.append(
            (int(fila.ID), fila.Origen, fila.Destino, float(fila.Peso))
        )
    return lista


def cargar_datos() -> Tuple[Grafo, pd.DataFrame, List[FilaConexion]]:
    """
    Hace una sola consulta y regresa todo lo que ocupa la interfaz:
    el grafo, la tabla para mostrar y la lista de conexiones.
    """
    tabla = consultar_conexiones()
    return construir_grafo(tabla), tabla, tabla_a_lista(tabla)


def migrar_desde_csv(ruta_csv: str) -> int:
    """
    Pasa las conexiones del CSV viejo (Proyecto 2) a la base de datos.

    Regresa cuantas conexiones se migraron. Las filas malas se saltan.
    """
    try:
        datos = pd.read_csv(ruta_csv)
    except FileNotFoundError:
        return 0
    except pd.errors.EmptyDataError:
        return 0

    migradas = 0
    for fila in datos.itertuples(index=False):
        try:
            insertar_conexion(str(fila.Origen), str(fila.Destino),
                              float(fila.Peso))
            migradas += 1
        except ValueError:
            continue  # peso con texto, vacio o negativo
        except ErrorBaseDatos:
            continue  # repetida o rechazada por la BD
    return migradas


def inicializar_bd() -> None:
    """Crea las tablas y, si la BD esta vacia, migra el CSV viejo."""
    try:
        with closing(conectar()) as conexion:
            with conexion:
                conexion.execute(SQL_CREAR_NODOS)
                conexion.execute(SQL_CREAR_CONEXIONES)
                total = conexion.execute(
                    "SELECT COUNT(*) FROM conexiones"
                ).fetchone()[0]
    except sqlite3.OperationalError as error:
        mensaje = f"No se pudieron crear las tablas: {error}"
        raise ErrorBaseDatos(mensaje) from error
    except sqlite3.DatabaseError as error:
        mensaje = f"El archivo {RUTA_BD} esta corrupto: {error}"
        raise ErrorBaseDatos(mensaje) from error

    if total == 0 and os.path.exists(RUTA_CSV_VIEJO):
        migrar_desde_csv(RUTA_CSV_VIEJO)
