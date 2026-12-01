"""
Titulo: app.py
Alumno: Miguel Angel Torres Monroy
Fecha de creación: 1 de diciembre del 2026
Descripción: Programa final. Es la pagina web creada con streamlit. 
"""

from typing import List

import streamlit as st

from db_handler import (
    ConexionDuplicada,
    ErrorBaseDatos,
    FilaConexion,
    cargar_datos,
    eliminar_conexion,
    inicializar_bd,
    insertar_conexion,
)

st.set_page_config(
    page_title="Proyecto Final",
    layout="wide",
)


def sincronizar() -> None:
    """Lee la BD una vez y guarda grafo, tabla y lista en session_state."""
    try:
        grafo, tabla, lista = cargar_datos()
        st.session_state.grafo = grafo
        st.session_state.tabla = tabla
        st.session_state.lista = lista
    except ErrorBaseDatos as error:
        st.error(f"Error con la base de datos: {error}")
        st.stop()
    except (KeyError, ValueError) as error:
        st.error(f"La base de datos tiene datos inesperados: {error}")
        st.stop()


def iniciar() -> None:
    """Solo la primera vez: crea las tablas y carga los datos."""
    if "grafo" in st.session_state:
        return

    try:
        inicializar_bd()
    except ErrorBaseDatos as error:
        st.error(f"No se pudo preparar la base de datos: {error}")
        st.stop()
    except PermissionError:
        st.error("No hay permiso para crear el archivo nodos.db")
        st.stop()

    sincronizar()
    st.session_state.mensaje = ""


def guardar_mensaje(texto: str) -> None:
    """Guarda un mensaje para mostrarlo despues del st.rerun()."""
    st.session_state.mensaje = texto


def mostrar_sidebar() -> None:
    """Barra lateral con el resumen de la red."""
    grafo = st.session_state.grafo

    st.sidebar.title("Red de transporte")
    st.sidebar.caption("Proyecto Final - Miguel Angel Torres Monroy")
    st.sidebar.divider()

    st.sidebar.metric("Estaciones", len(grafo.nodos))
    st.sidebar.metric("Conexiones", len(st.session_state.lista))

    with st.sidebar.expander("Estaciones registradas"):
        st.write(", ".join(sorted(grafo.nodos)) or "Ninguna")

    st.sidebar.caption("Datos guardados en SQLite (nodos.db)")


def seccion_agregar() -> None:
    """Formulario para registrar una conexion nueva."""
    st.subheader("Agregar conexión")

    with st.form("form_agregar", clear_on_submit=True):
        col1, col2, col3 = st.columns(3)
        with col1:
            origen = st.text_input("Origen")
        with col2:
            destino = st.text_input("Destino")
        with col3:
            peso = st.number_input(
                "Peso / Distancia", min_value=0.1, value=1.0, step=1.0
            )
        enviar = st.form_submit_button("Registrar conexión", type="primary")

    if not enviar:
        return

    if origen.strip() == "" or destino.strip() == "":
        st.warning("Escribe el origen y el destino.")
        return

    try:
        insertar_conexion(origen, destino, peso)
        guardar_mensaje(
            f"Conexión registrada: {origen.strip().upper()} - "
            f"{destino.strip().upper()} = {peso}"
        )
        sincronizar()
        st.rerun()
    except ValueError as error:
        st.warning(str(error))
    except ConexionDuplicada as error:
        st.warning(str(error))
    except ErrorBaseDatos as error:
        st.error(str(error))


def seccion_dijkstra() -> None:
    """Selectores alimentados desde session_state y calculo de la ruta."""
    st.subheader("Ejecución Dijkstra")
    grafo = st.session_state.grafo
    nodos: List[str] = sorted(grafo.nodos)

    if len(nodos) < 2:
        st.info("Se necesitan al menos 2 estaciones para buscar una ruta.")
        return

    col1, col2 = st.columns(2)
    with col1:
        select_origen = st.selectbox("Seleccione el origen", nodos)
    with col2:
        select_destino = st.selectbox(
            "Seleccione el destino", nodos, index=len(nodos) - 1
        )

    costo, camino = grafo.dijkstra(select_origen, select_destino)

    if not camino:
        st.error(f"No existe ruta entre {select_origen} y {select_destino}")
        return

    st.success(f"Camino recorrido: {' → '.join(camino)}")
    col_a, col_b = st.columns(2)
    col_a.metric("Costo total", costo)
    col_b.metric("Estaciones recorridas", len(camino))

    with st.expander("Ver recorrido paso a paso"):
        suma = 0.0
        for i in range(len(camino) - 1):
            a = camino[i]
            b = camino[i + 1]
            peso = grafo.nodos[a].vecinos[b]
            suma += peso
            st.write(f"{a} → {b} | Peso: {peso} | Acumulado: {suma}")


def texto_conexion(fila: FilaConexion) -> str:
    """Texto que se ve en el selector para borrar."""
    id_conexion, origen, destino, peso = fila
    return f"#{id_conexion}: {origen} - {destino} ({peso})"


def seccion_datos() -> None:
    """Tabla con los registros (JOIN) y opcion para borrar."""
    st.subheader("Visualización de datos")

    if len(st.session_state.lista) == 0:
        st.info("No hay conexiones registradas.")
        return

    st.dataframe(
        st.session_state.tabla, use_container_width=True, hide_index=True
    )

    with st.expander("Eliminar una conexión"):
        fila = st.selectbox(
            "Conexión",
            st.session_state.lista,
            format_func=texto_conexion,
        )
        if st.button("Eliminar"):
            try:
                eliminar_conexion(fila[0])
                guardar_mensaje(f"Conexión {texto_conexion(fila)} eliminada")
                sincronizar()
                st.rerun()
            except ErrorBaseDatos as error:
                st.error(str(error))
            except (TypeError, IndexError):
                st.warning("Selecciona una conexión válida.")


# ---------------- Pagina ----------------
iniciar()

st.title("Proyecto Final")
st.caption("Persistencia Relacional con SQLite")

# Mensaje que quedo guardado antes del st.rerun()
if st.session_state.mensaje:
    st.success(st.session_state.mensaje)
    st.session_state.mensaje = ""

mostrar_sidebar()

tab1, tab2, tab3 = st.tabs(["Agregar", "Dijkstra", "Datos"])

with tab1:
    seccion_agregar()

with tab2:
    seccion_dijkstra()

with tab3:
    seccion_datos()
