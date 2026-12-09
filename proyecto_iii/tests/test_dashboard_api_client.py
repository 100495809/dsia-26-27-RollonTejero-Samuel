from pathlib import Path

from dashboard.api_client import solicitar_api
from streamlit.testing.v1 import AppTest


def test_solicitar_api_construye_url_y_envia_json(mocker):
    respuesta = mocker.Mock()
    peticion = mocker.patch(
        "dashboard.api_client.requests.request",
        return_value=respuesta,
    )
    payload = {"area": 85, "district": "Centro"}

    resultado = solicitar_api(
        "POST",
        "/evaluate",
        api_url="http://api:8000/",
        timeout=90,
        payload=payload,
    )

    assert resultado is respuesta
    peticion.assert_called_once_with(
        "POST",
        "http://api:8000/evaluate",
        json=payload,
        timeout=90,
    )


def test_dashboard_se_carga_sin_errores():
    ruta_dashboard = Path(__file__).parent.parent / "dashboard" / "app.py"
    resultado = AppTest.from_file(ruta_dashboard).run()

    assert not resultado.exception


def test_selector_coordenadas_muestra_campos_de_latitud_y_longitud():
    ruta_dashboard = Path(__file__).parent.parent / "dashboard" / "app.py"
    resultado = AppTest.from_file(ruta_dashboard).run()

    resultado.radio[0].set_value("Coordenadas").run()

    etiquetas_campos = [campo.label for campo in resultado.number_input]
    etiquetas_texto = [campo.label for campo in resultado.text_input]
    assert "Latitud" in etiquetas_campos
    assert "Longitud" in etiquetas_campos
    assert "Distrito de Madrid" not in etiquetas_texto


def test_selector_distrito_envia_el_distrito_seleccionado(mocker):
    respuesta = mocker.Mock()
    respuesta.ok = True
    respuesta.status_code = 200
    respuesta.json.return_value = {
        "predicted_price": 420000,
        "currency": "EUR",
        "location": {"district": "Salamanca", "neighborhood": "Recoletos"},
        "ai_provider": "mock",
        "valuation_report": "Informe de prueba",
    }
    peticion = mocker.patch("requests.request", return_value=respuesta)
    ruta_dashboard = Path(__file__).parent.parent / "dashboard" / "app.py"

    resultado = AppTest.from_file(ruta_dashboard).run()
    assert resultado.selectbox[0].label == "Distrito de Madrid"

    resultado.selectbox[0].set_value("Salamanca")
    resultado.button[0].click()
    resultado.run()

    assert peticion.call_args.kwargs["json"]["district"] == "Salamanca"


def test_dashboard_muestra_el_modelo_usado_para_generar_el_informe(mocker):
    respuesta = mocker.Mock()
    respuesta.ok = True
    respuesta.status_code = 200
    respuesta.json.return_value = {
        "predicted_price": 420000,
        "currency": "EUR",
        "location": {"district": "Centro", "neighborhood": "Sol"},
        "ai_provider": "remote",
        "ai_model": "nvidia/modelo-prueba",
        "valuation_report": "Informe de prueba",
    }
    mocker.patch("requests.request", return_value=respuesta)
    ruta_dashboard = Path(__file__).parent.parent / "dashboard" / "app.py"

    resultado = AppTest.from_file(ruta_dashboard).run()
    resultado.button[0].click().run()

    assert any(
        "Informe generado con: NVIDIA · nvidia/modelo-prueba" in elemento.value
        for elemento in resultado.caption
    )


def test_dashboard_oculta_barrio_desconocido_en_resultado(mocker):
    respuesta = mocker.Mock()
    respuesta.ok = True
    respuesta.status_code = 200
    respuesta.json.return_value = {
        "predicted_price": 420000,
        "currency": "EUR",
        "location": {"district": "Centro", "neighborhood": "Desconocido"},
        "ai_provider": "mock",
        "valuation_report": "Informe de prueba",
    }
    mocker.patch("requests.request", return_value=respuesta)
    ruta_dashboard = Path(__file__).parent.parent / "dashboard" / "app.py"

    resultado = AppTest.from_file(ruta_dashboard).run()
    resultado.button[0].click().run()

    textos = [elemento.value for elemento in resultado.markdown]
    assert "**Ubicación**" in textos
    assert "Centro" in textos
    assert "Centro · Desconocido" not in textos
