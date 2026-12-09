import requests
import streamlit as st

from api_client import solicitar_api


DISTRITOS_MADRID = (
    "Arganzuela",
    "Barajas",
    "Carabanchel",
    "Centro",
    "Chamartín",
    "Chamberí",
    "Ciudad Lineal",
    "Fuencarral-El Pardo",
    "Hortaleza",
    "Latina",
    "Moncloa-Aravaca",
    "Moratalaz",
    "Puente de Vallecas",
    "Retiro",
    "Salamanca",
    "San Blas - Canillejas",
    "Tetuán",
    "Usera",
    "Vicálvaro",
    "Villa de Vallecas",
    "Villaverde",
)


st.set_page_config(
    page_title="Tasación inmobiliaria de Madrid",
    page_icon="🏙️",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp {
        --primary-color: #17646a;
        --background-color: #f4f7fb;
        --secondary-background-color: #ffffff;
        --text-color: #1d3145;
        --secondary-text-color: #62758a;
        color-scheme: light;
    }

    [data-testid="stAppViewContainer"] {
        background: #f4f7fb;
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    .block-container {
        max-width: 1160px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    .hero {
        background: linear-gradient(120deg, #102b46 0%, #17646a 100%);
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 20px;
        box-shadow: 0 16px 40px rgba(16, 43, 70, 0.14);
        margin-bottom: 1.5rem;
        padding: 1.8rem 2rem;
    }

    .hero-kicker {
        color: #b7e5df;
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.12em;
        margin: 0 0 0.5rem;
        text-transform: uppercase;
    }

    .hero-title {
        color: #ffffff !important;
        font-size: clamp(2rem, 4vw, 2.8rem) !important;
        font-weight: 750 !important;
        letter-spacing: -0.04em !important;
        line-height: 1.1 !important;
        margin: 0 0 0.55rem !important;
    }

    .hero-copy {
        color: #e0edf3;
        font-size: 1rem;
        margin: 0;
        max-width: 720px;
    }

    [data-testid="stTabs"] [role="tab"] {
        font-size: 1rem;
        font-weight: 650;
    }

    [data-testid="stForm"] {
        background: #ffffff;
        border: 1px solid #e1e8f0;
        border-radius: 16px;
        padding: 1.35rem 1.5rem;
    }

    [data-testid="stMarkdownContainer"] p:not(.hero-kicker):not(.hero-copy),
    [data-testid="stWidgetLabel"] p,
    [data-testid="stRadio"] label p,
    [data-testid="stCheckbox"] label p,
    [data-testid="stMetricLabel"] p,
    [data-testid="stMetricValue"] {
        color: #33475b !important;
        font-weight: 600;
    }

    [data-testid="stMarkdownContainer"] h3,
    [data-testid="stMarkdownContainer"] h4 {
        color: #1d3145 !important;
    }

    .hero .hero-kicker {
        color: #b7e5df !important;
    }

    .hero .hero-copy {
        color: #e0edf3 !important;
    }

    [data-testid="stCaptionContainer"] p {
        color: #62758a !important;
    }

    [data-testid="stSelectbox"] [role="combobox"],
    [data-testid="stNumberInputContainer"],
    [data-testid="stNumberInputField"] {
        background: #ffffff;
        border-color: #cbd6e2 !important;
        border-radius: 10px;
        color: #1d3145 !important;
    }

    [data-testid="stSelectbox"] [role="group"] {
        background: #ffffff !important;
        border: 1px solid #cbd6e2 !important;
        border-radius: 10px !important;
        box-shadow: none !important;
        color-scheme: light;
    }

    [data-testid="stSelectbox"] [role="group"]:hover {
        border-color: #8ba3b5 !important;
    }

    [data-testid="stSelectbox"] [role="group"]:focus-within {
        border-color: #17646a !important;
        box-shadow: 0 0 0 1px #17646a !important;
    }

    [data-testid="stSelectbox"] button[aria-haspopup="listbox"],
    [data-testid="stNumberInputStepDown"],
    [data-testid="stNumberInputStepUp"] {
        background: #ffffff;
        color: #33475b !important;
    }

    [data-testid="stTooltipContent"] {
        background: #102b46 !important;
        border: 1px solid #31516b !important;
        border-radius: 8px !important;
    }

    [data-testid="stTooltipContent"] [data-testid="stMarkdownContainer"] p:not(.hero-kicker):not(.hero-copy) {
        color: #f4f7fb !important;
    }

    [role="listbox"] {
        background: #ffffff !important;
    }

    [role="option"] {
        color: #1d3145 !important;
    }

    [data-testid="stTabs"] [role="tab"] p {
        color: #62758a !important;
    }

    [data-testid="stTabs"] [role="tab"][aria-selected="true"] p {
        color: #17646a !important;
    }

    input[type="radio"],
    input[type="checkbox"] {
        accent-color: #17646a;
    }

    [data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #e1e8f0;
        border-radius: 14px;
        padding: 1rem 1.1rem;
    }

    [data-testid="stFormSubmitButton"] button,
    div.stButton > button[kind="primary"] {
        background: #17646a;
        border: 1px solid #17646a;
        border-radius: 10px;
        color: #ffffff;
        font-weight: 650;
        min-height: 2.8rem;
    }

    [data-testid="stFormSubmitButton"] button:hover,
    div.stButton > button[kind="primary"]:hover {
        background: #124f55;
        border-color: #124f55;
        color: #ffffff;
    }

    [data-testid="stFormSubmitButton"] button [data-testid="stMarkdownContainer"] p:not(.hero-kicker):not(.hero-copy),
    div.stButton > button[kind="primary"] [data-testid="stMarkdownContainer"] p:not(.hero-kicker):not(.hero-copy) {
        color: #ffffff !important;
    }

    @media (max-width: 700px) {
        .block-container {
            padding-left: 1rem;
            padding-right: 1rem;
            padding-top: 1rem;
        }

        .hero {
            border-radius: 14px;
            padding: 1.35rem;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <section class="hero">
        <p class="hero-kicker">Valoración inmobiliaria · Madrid</p>
        <h1 class="hero-title">Tasador de viviendas</h1>
        <p class="hero-copy">Una estimación orientativa a partir de las características y la ubicación del inmueble</p>
    </section>
    """,
    unsafe_allow_html=True,
)

tab_tasacion, tab_operacion = st.tabs(["Tasación", "Operación"])

with tab_tasacion:
    st.subheader("Nueva tasación")
    st.caption(
        "Los datos históricos utilizados para entrenar el modelo son de 2018 "
        "y pueden no reflejar los precios actuales."
    )

    tipo_ubicacion = st.radio(
        "Método para indicar la ubicación",
        ["Distrito", "Coordenadas"],
        horizontal=True,
    )

    with st.form("formulario_tasacion"):
        st.markdown("#### Características de la vivienda")
        columna_izquierda, columna_derecha = st.columns(2)
        with columna_izquierda:
            area = st.number_input(
                "Superficie construida (m²)",
                min_value=15.0,
                max_value=800.0,
                value=85.0,
                step=1.0,
            )
            habitaciones = st.number_input(
                "Habitaciones",
                min_value=0,
                max_value=20,
                value=2,
                step=1,
            )
        with columna_derecha:
            banos = st.number_input(
                "Baños",
                min_value=1,
                max_value=20,
                value=1,
                step=1,
            )
            ascensor = st.checkbox("La vivienda tiene ascensor", value=True)

        distrito = None
        latitud = None
        longitud = None
        if tipo_ubicacion == "Distrito":
            distrito = st.selectbox(
                "Distrito de Madrid",
                DISTRITOS_MADRID,
                index=DISTRITOS_MADRID.index("Centro"),
                help="Selecciona uno de los 21 distritos incluidos en el modelo",
            )
        else:
            st.markdown("#### Ubicación del inmueble")
            columna_latitud, columna_longitud = st.columns(2)
            with columna_latitud:
                latitud = st.number_input(
                    "Latitud",
                    min_value=-90.0,
                    max_value=90.0,
                    value=40.4168,
                    format="%.6f",
                )
            with columna_longitud:
                longitud = st.number_input(
                    "Longitud",
                    min_value=-180.0,
                    max_value=180.0,
                    value=-3.7038,
                    format="%.6f",
                )
            st.caption(
                "La API obtendrá el distrito y el barrio a partir de las coordenadas."
            )

        enviar = st.form_submit_button(
            "Calcular tasación",
            type="primary",
            use_container_width=True,
        )

    if enviar:
        datos = {
            "area": area,
            "rooms": habitaciones,
            "baths": banos,
            "has_lift": ascensor,
        }
        if tipo_ubicacion == "Distrito":
            datos["district"] = distrito
        else:
            datos["latitude"] = latitud
            datos["longitude"] = longitud

        try:
            with st.spinner("Calculando la tasación y generando el informe..."):
                respuesta = solicitar_api(
                    "POST",
                    "/evaluate",
                    timeout=90,
                    payload=datos,
                )
            if not respuesta.ok:
                try:
                    detalle = respuesta.json().get("detail", respuesta.text)
                except ValueError:
                    detalle = respuesta.text
                st.error(f"La API respondió {respuesta.status_code}: {detalle}")
            else:
                resultado = respuesta.json()
                st.success("Tasación calculada")
                columna_precio, columna_ubicacion = st.columns([1, 2])
                with columna_precio:
                    st.metric(
                        "Precio estimado",
                        f"{resultado['predicted_price']:,.2f} {resultado['currency']}",
                    )
                with columna_ubicacion:
                    ubicacion = resultado["location"]
                    texto_ubicacion = ubicacion.get("district", "Desconocido")
                    barrio = ubicacion.get("neighborhood")
                    if barrio and barrio.strip().lower() != "desconocido":
                        texto_ubicacion += f" · {barrio}"
                    st.markdown("**Ubicación**")
                    st.write(texto_ubicacion)
                    proveedor = resultado["ai_provider"]
                    if proveedor == "remote":
                        proveedor = "NVIDIA"
                    modelo_ia = resultado.get("ai_model")
                    if modelo_ia:
                        proveedor = f"{proveedor} · {modelo_ia}"
                    st.caption(f"Informe generado con: {proveedor}")
                st.markdown("#### Informe de tasación")
                with st.container(border=True):
                    st.markdown(resultado["valuation_report"])
        except requests.RequestException as error:
            st.error(f"No se pudo conectar con la API: {error}")
        except (KeyError, TypeError, ValueError) as error:
            st.error(f"La API devolvió una respuesta con formato inesperado: {error}")

with tab_operacion:
    st.subheader("Monitorización del sistema")
    st.write("Estado de la API, disponibilidad del modelo y métricas de evaluación")

    if st.button("Actualizar estado", type="primary"):
        try:
            respuesta_health = solicitar_api("GET", "/health", timeout=5)
            tiempo_health = respuesta_health.elapsed.total_seconds() * 1000
            if respuesta_health.status_code in (200, 503):
                salud = respuesta_health.json()
                estado = "Operativo" if salud["status"] == "ok" else "Degradado"
                if salud["model_loaded"]:
                    st.success(f"Estado: {estado}")
                else:
                    st.error(f"Estado: {estado}")
                metrica_latencia, metrica_modelo = st.columns(2)
                metrica_latencia.metric(
                    "Latencia informada por la API",
                    f"{salud['latency_ms']:.3f} ms",
                )
                metrica_modelo.metric(
                    "Modelo cargado",
                    "Sí" if salud["model_loaded"] else "No",
                )
                st.caption(f"Tiempo de respuesta HTTP: {tiempo_health:.1f} ms")
                if salud.get("model_error"):
                    st.error(f"Error del modelo: {salud['model_error']}")
            else:
                st.error(f"Error consultando /health: HTTP {respuesta_health.status_code}")
        except (requests.RequestException, ValueError, KeyError) as error:
            st.error(f"No se pudo consultar /health: {error}")

        try:
            respuesta_metrics = solicitar_api("GET", "/metrics", timeout=5)
            if respuesta_metrics.ok:
                metricas = respuesta_metrics.json()
                st.subheader("Métricas del modelo")
                columna_mae, columna_rmse, columna_r2 = st.columns(3)
                columna_mae.metric("MAE", f"{metricas['mae']:,.2f} €")
                columna_rmse.metric("RMSE", f"{metricas['rmse']:,.2f} €")
                columna_r2.metric("R²", f"{metricas['r2_score']:.4f}")
            else:
                try:
                    detalle = respuesta_metrics.json().get("detail", respuesta_metrics.text)
                except ValueError:
                    detalle = respuesta_metrics.text
                st.error(f"Error consultando /metrics: {detalle}")
        except (requests.RequestException, ValueError, KeyError) as error:
            st.error(f"No se pudieron consultar las métricas: {error}")
