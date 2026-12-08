import requests
import streamlit as st

from api_client import API_URL, solicitar_api


st.set_page_config(
    page_title="Tasación inmobiliaria de Madrid",
    page_icon="🏠",
    layout="wide",
)

st.title("Tasación inmobiliaria de Madrid")
st.caption(f"Dashboard conectado a la API: {API_URL}")

tab_tasacion, tab_operacion = st.tabs(["Tasación", "Operación"])

with tab_tasacion:
    st.subheader("Solicitar una tasación")
    st.write("Introduce las características de la vivienda y elige cómo indicar su ubicación")

    tipo_ubicacion = st.radio(
        "Indica la ubicación mediante",
        ["Distrito", "Coordenadas"],
        horizontal=True,
    )

    with st.form("formulario_tasacion"):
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
            distrito = st.text_input("Distrito de Madrid", value="Centro")
        else:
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

        enviar = st.form_submit_button("Valorar vivienda", type="primary")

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
                st.success("Tasación completada")
                st.metric(
                    "Precio estimado",
                    f"{resultado['predicted_price']:,.2f} {resultado['currency']}",
                )
                ubicacion = resultado["location"]
                texto_ubicacion = f"**Ubicación:** {ubicacion.get('district', 'Desconocido')}"
                barrio = ubicacion.get("neighborhood")
                if barrio and barrio.strip().lower() != "desconocido":
                    texto_ubicacion += f" — {barrio}"
                st.write(texto_ubicacion)
                st.write(f"**Proveedor del informe:** {resultado['ai_provider']}")
                st.subheader("Informe de tasación")
                st.markdown(resultado["valuation_report"])
        except requests.RequestException as error:
            st.error(f"No se pudo conectar con la API: {error}")
        except (KeyError, TypeError, ValueError) as error:
            st.error(f"La API devolvió una respuesta con formato inesperado: {error}")

with tab_operacion:
    st.subheader("Estado del servicio")
    st.write("Consulta el estado de la API y las métricas del modelo")

    if st.button("Actualizar monitorización"):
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
