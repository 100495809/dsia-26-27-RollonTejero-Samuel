"""Pruebas unitarias para el cliente de Inteligencia Artificial"""
import pytest
from openai import APIConnectionError, APITimeoutError

from src.clients.ai_client import AIClient, AIClientError, AIResponse


def test_ai_client_mock_mode():
    """Comprueba que el modo mock devuelve un AIResponse simulado sin tocar la red"""
    client = AIClient(mock_mode=True)
    response = client.complete("Prompt de prueba para tasacion")

    assert isinstance(response, AIResponse)
    assert response.provider == "mock"
    assert "[mock]" in response.text
    assert len(response.text) > 20


def test_ai_client_uses_remote_provider_when_mock_is_disabled(mocker):
    """Comprueba que NVIDIA remoto es el proveedor real por defecto"""
    mocker.patch("src.clients.ai_client.settings.LLM_MOCK", False)

    client = AIClient()

    assert client.provider == "remote"


def test_ai_client_remote_sends_openai_compatible_request(mocker):
    """Comprueba que el cliente usa el SDK OpenAI con la configuración de NVIDIA NIM"""
    sdk = mocker.Mock()
    sdk.chat.completions.create.return_value = mocker.Mock(
        choices=[mocker.Mock(message=mocker.Mock(content="  Informe de tasacion  "))]
    )
    constructor = mocker.patch("src.clients.ai_client.OpenAI", return_value=sdk)

    client = AIClient(
        provider="remote",
        model_id="nvidia/modelo-prueba",
        base_url="https://integrate.api.nvidia.com/v1",
        api_key="clave-de-prueba",
        mock_mode=False,
    )
    resultado = client.complete("Valora este inmueble")

    constructor.assert_called_once_with(
        base_url="https://integrate.api.nvidia.com/v1",
        api_key="clave-de-prueba",
        max_retries=0,
        timeout=60.0,
    )
    sdk.chat.completions.create.assert_called_once_with(
        model="nvidia/modelo-prueba",
        messages=[{"role": "user", "content": "Valora este inmueble"}],
        max_tokens=1024,
        extra_body={"chat_template_kwargs": {"enable_thinking": False}},
    )
    assert resultado == AIResponse(
        provider="remote",
        text="Informe de tasacion",
        model="nvidia/modelo-prueba",
    )


def test_ai_client_empty_model_uses_nvidia_default(mocker):
    """Comprueba que el cliente usa Nemotron cuando no se especifica un modelo"""
    sdk = mocker.Mock()
    sdk.chat.completions.create.return_value = mocker.Mock(
        choices=[mocker.Mock(message=mocker.Mock(content="Informe"))]
    )
    mocker.patch("src.clients.ai_client.OpenAI", return_value=sdk)
    client = AIClient(
        provider="remote",
        model_id="",
        base_url="https://integrate.api.nvidia.com/v1",
        api_key="clave-de-prueba",
        mock_mode=False,
    )

    resultado = client.complete("Valora este inmueble")

    assert sdk.chat.completions.create.call_args.kwargs["model"] == (
        "nvidia/nemotron-3.5-super-vl-120b-a12b"
    )
    assert resultado.model == "nvidia/nemotron-3.5-super-vl-120b-a12b"


def test_ai_client_retries_after_connection_error(mocker):
    """Comprueba que se reintenta una peticion fallida y se devuelve la respuesta siguiente"""
    sdk = mocker.Mock()
    sdk.chat.completions.create.side_effect = [
        APIConnectionError(request=mocker.Mock()),
        mocker.Mock(choices=[mocker.Mock(message=mocker.Mock(content="Informe"))]),
    ]
    mocker.patch(
        "src.clients.ai_client.OpenAI",
        return_value=sdk,
    )
    mocker.patch("src.clients.ai_client.time.sleep")
    client = AIClient(
        provider="remote",
        model_id="nvidia/modelo-prueba",
        base_url="https://integrate.api.nvidia.com/v1",
        api_key="clave-de-prueba",
        mock_mode=False,
    )

    resultado = client.complete("Valora este inmueble")

    assert sdk.chat.completions.create.call_count == 2
    assert resultado == AIResponse(
        provider="remote",
        text="Informe",
        model="nvidia/modelo-prueba",
    )


def test_ai_client_raises_error_when_retries_are_exhausted(mocker):
    """Comprueba que se informa cuando fallan todos los intentos de conexion"""
    sdk = mocker.Mock()
    sdk.chat.completions.create.side_effect = APITimeoutError(request=mocker.Mock())
    mocker.patch("src.clients.ai_client.OpenAI", return_value=sdk)
    espera = mocker.patch("src.clients.ai_client.time.sleep")
    client = AIClient(
        provider="remote",
        model_id="nvidia/modelo-prueba",
        base_url="https://integrate.api.nvidia.com/v1",
        api_key="clave-de-prueba",
        mock_mode=False,
    )

    with pytest.raises(AIClientError, match="tras 3 intentos"):
        client.complete("Valora este inmueble")

    assert sdk.chat.completions.create.call_count == 3
    assert espera.call_count == 2


def test_ai_client_remote_empty_content_raises_clear_error(mocker):
    """Comprueba que una respuesta vacia del modelo produce un error claro"""
    sdk = mocker.Mock()
    sdk.chat.completions.create.return_value = mocker.Mock(
        choices=[mocker.Mock(message=mocker.Mock(content=None))]
    )
    mocker.patch("src.clients.ai_client.OpenAI", return_value=sdk)
    client = AIClient(
        provider="remote",
        model_id="nvidia/modelo-prueba",
        base_url="https://integrate.api.nvidia.com/v1",
        api_key="clave-de-prueba",
        mock_mode=False,
    )

    with pytest.raises(AIClientError, match="no devolvio contenido de texto"):
        client.complete("Valora este inmueble")


def test_ai_client_remote_without_api_key_raises_clear_error():
    """Comprueba que falta de clave produce un error claro antes de usar el SDK"""
    client = AIClient(provider="remote", api_key="", mock_mode=False)

    with pytest.raises(AIClientError, match="Falta NVIDIA_API_KEY o LLM_API_KEY"):
        client.complete("Valora este inmueble")


def test_ai_client_unsupported_provider():
    """Verifica que un proveedor desconocido lanza AIClientError"""
    client = AIClient(provider="proveedor_inventado", mock_mode=False)

    with pytest.raises(AIClientError, match="Proveedor no soportado"):
        client.complete("Prueba")
