"""Pruebas unitarias para el cliente de Inteligencia Artificial"""
import pytest

from src.clients.ai_client import AIClient, AIClientError, AIResponse


def test_ai_client_mock_mode():
    """Comprueba que el modo mock devuelve un AIResponse simulado sin tocar la red"""
    client = AIClient(mock_mode=True)
    response = client.complete("Prompt de prueba para tasacion")

    assert isinstance(response, AIResponse)
    assert response.provider == "mock"
    assert "[mock]" in response.text
    assert len(response.text) > 20


def test_ai_client_remote_sends_openai_compatible_request(mocker):
    """Comprueba que la petición remota usa el formato compatible con NVIDIA NIM"""
    peticion = mocker.patch("src.clients.ai_client.requests.post")
    respuesta = mocker.Mock()
    respuesta.json.return_value = {
        "choices": [{"message": {"content": "  Informe de tasacion  "}}]
    }
    peticion.return_value = respuesta

    client = AIClient(
        provider="remote",
        model_id="nvidia/modelo-prueba",
        base_url="https://integrate.api.nvidia.com/v1",
        api_key="clave-de-prueba",
        mock_mode=False,
    )
    resultado = client.complete("Valora este inmueble")

    peticion.assert_called_once_with(
        "https://integrate.api.nvidia.com/v1/chat/completions",
        json={
            "model": "nvidia/modelo-prueba",
            "messages": [{"role": "user", "content": "Valora este inmueble"}],
            "max_tokens": 1024,
            "chat_template_kwargs": {"enable_thinking": False},
        },
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer clave-de-prueba",
        },
        timeout=60.0,
    )
    assert resultado == AIResponse(provider="remote", text="Informe de tasacion")


def test_ai_client_remote_empty_content_raises_clear_error(mocker):
    """Comprueba que una respuesta vacia del modelo produce un error claro"""
    peticion = mocker.patch("src.clients.ai_client.requests.post")
    respuesta = mocker.Mock()
    respuesta.json.return_value = {"choices": [{"message": {"content": None}}]}
    peticion.return_value = respuesta
    client = AIClient(
        provider="remote",
        model_id="nvidia/modelo-prueba",
        base_url="https://integrate.api.nvidia.com/v1",
        api_key="clave-de-prueba",
        mock_mode=False,
    )

    with pytest.raises(AIClientError, match="no devolvio contenido de texto"):
        client.complete("Valora este inmueble")


# def test_ai_client_hf_missing_token_raises_error():
#     """Verifica que se lanza AIClientError si se pide Hugging Face sin token configurado"""
#     client = AIClient(provider="hf", api_key="", mock_mode=False)

#     with pytest.raises(AIClientError, match="Falta HF_TOKEN"):
#         client.complete("Generar tasacion")


def test_ai_client_unsupported_provider():
    """Verifica que un proveedor desconocido lanza AIClientError"""
    client = AIClient(provider="proveedor_inventado", mock_mode=False)

    with pytest.raises(AIClientError, match="Proveedor no soportado"):
        client.complete("Prueba")
