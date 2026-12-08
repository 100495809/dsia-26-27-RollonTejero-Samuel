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
