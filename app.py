import streamlit as st
import app_estudio
import app_noticias


st.set_page_config(
    page_title="Temporizador de estudio",
    page_icon="⏱️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

if "usuario_seleccionado" not in st.session_state:
    st.session_state.usuario_seleccionado = None
if "current_page" not in st.session_state:
    st.session_state.current_page = "estudio"
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False


def seleccionar_usuario(usuario):
    st.session_state.usuario_seleccionado = usuario
    st.session_state.clear_cache_estudio = True
    st.session_state.pop("selector_materia_rapido", None)


if st.session_state.usuario_seleccionado is None:
    st.title("Temporizador de estudio")
    st.caption("Elegí quién va a usar el temporizador.")
    col_facundo, col_ivan = st.columns(2)
    with col_facundo:
        if st.button("Facundo", key="seleccionar_facundo", use_container_width=True):
            seleccionar_usuario("Facundo")
            st.rerun()
    with col_ivan:
        if st.button("Iván", key="seleccionar_ivan", use_container_width=True):
            seleccionar_usuario("Iván")
            st.rerun()
    st.stop()

usuario = st.session_state.usuario_seleccionado
otro_usuario = "Iván" if usuario == "Facundo" else "Facundo"

if st.sidebar.button(f"Cambiar usuario · {otro_usuario}", use_container_width=True):
    seleccionar_usuario(otro_usuario)
    st.rerun()

if st.session_state.current_page == "noticias":
    st.sidebar.button(
        "Volver al temporizador",
        use_container_width=True,
        on_click=lambda: st.session_state.update(current_page="estudio"),
    )
    if usuario != "Facundo":
        st.error("La sección de noticias está disponible para Facundo.")
        st.stop()
    if not st.session_state.authenticated:
        with st.sidebar.form("autenticar_noticias"):
            password = st.text_input("Contraseña", type="password")
            enviar = st.form_submit_button("Abrir noticias")
        if enviar:
            if password == st.secrets.get("password", ""):
                st.session_state.authenticated = True
                st.rerun()
            st.sidebar.error("Contraseña incorrecta.")
        st.stop()
    app_noticias.main()
else:
    if usuario == "Facundo" and st.sidebar.button("Noticias", use_container_width=True):
        st.session_state.current_page = "noticias"
        st.rerun()
    app_estudio.main()

