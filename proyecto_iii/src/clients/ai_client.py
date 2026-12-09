"""Cliente unificado para servicios de Inteligencia Artificial y LLMs"""
from __future__ import annotations

from dataclasses import dataclass
import logging
import time
from openai import APIConnectionError, APIError, APITimeoutError, OpenAI

from config.settings import settings

logger = logging.getLogger("ai_client")
MAX_INTENTOS = 3
RETRASO_REINTENTO = 1.0


@dataclass
class AIResponse:
    """Estructura tipada para la respuesta devuelta por el servicio de IA"""
    provider: str
    text: str
    model: str | None = None


class AIClientError(RuntimeError):
    """Excepcion para errores en llamadas a servicios de IA"""
    pass


class AIClient:
    """Cliente para interactuar con modelos de lenguaje en modo mock o real"""

    def __init__(self, provider=None, model_id=None, base_url=None, api_key=None, mock_mode=None,):

        # Determinar si se activa el modo mock
        if mock_mode is not None:
            self.mock_mode = mock_mode
        else:
            self.mock_mode = settings.LLM_MOCK

        # Determinar el proveedor
        if provider is not None:
            self.provider = provider.lower().strip()
        else:
            self.provider = "mock" if self.mock_mode else "remote"

        # Identificador del modelo
        if model_id is not None:
            self.model_id = model_id
        else:
            self.model_id = settings.LLM_MODEL_ID

        # URL del servidor remoto
        if base_url is not None:
            self.base_url = base_url
        else:
            self.base_url = settings.LLM_BASE_URL

        # Clave o token de autorizacion
        if api_key is not None:
            self.api_key = api_key
        else:
            self.api_key = settings.LLM_API_KEY

    def complete(self, prompt: str) -> AIResponse:
        """Envia un prompt al proveedor seleccionado y devuelve un objeto AIResponse"""

        if self.mock_mode or self.provider == "mock":
            logger.info("Generando respuesta simulada en modo mock")
            texto_mock = (
                "[mock] Informe de Valoracion Oficial: "
                "El inmueble analizado presenta caracteristicas acordes al mercado residencial de Madrid. "
                "La tasacion estimada por el modelo refleja adecuadamente el valor de la zona "
                "y el estado general de las comodidades declaradas."
            )
            return AIResponse(provider="mock", text=texto_mock)

        if self.provider == "remote":
            return self._complete_remote(prompt)

        raise AIClientError(f"Proveedor no soportado: {self.provider}")

    def _complete_remote(self, prompt: str) -> AIResponse:
        """Realiza la llamada a un servicio remoto compatible con OpenAI"""
        logger.info("Realizando llamada a servidor remoto en %s...", self.base_url)
        if not self.api_key:
            raise AIClientError("Falta NVIDIA_API_KEY o LLM_API_KEY para llamar al servicio remoto")

        cliente = OpenAI(
            base_url=self.base_url,
            api_key=self.api_key,
            max_retries=0,
            timeout=60.0,
        )

        if self.model_id is not None and self.model_id != "":
            modelo_remoto = self.model_id
        else:
            modelo_remoto = "nvidia/nemotron-3.5-super-vl-120b-a12b"

        response = None
        for intento in range(MAX_INTENTOS):
            try:
                response = cliente.chat.completions.create(
                    model=modelo_remoto,
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=1024,
                    extra_body={"chat_template_kwargs": {"enable_thinking": False}},
                )
                break
            except (APIConnectionError, APITimeoutError) as err:
                if intento == MAX_INTENTOS - 1:
                    logger.error("Se agotaron los reintentos de conexion: %s", err)
                    raise AIClientError(
                        f"No se pudo conectar con {self.base_url} tras {MAX_INTENTOS} intentos: {err}"
                    ) from err
                time.sleep(RETRASO_REINTENTO)
            except APIError as err:
                logger.error("Error en la llamada al servicio remoto: %s", err)
                raise AIClientError(f"No se pudo conectar con {self.base_url}: {err}") from err

        if response is None:
            raise AIClientError("No se recibio respuesta del servidor remoto")

        try:
            texto = response.choices[0].message.content
        except (AttributeError, IndexError, TypeError) as err:
            raise AIClientError("El servidor remoto devolvio una respuesta con formato inesperado") from err

        if not isinstance(texto, str) or not texto.strip():
            raise AIClientError("El modelo remoto no devolvio contenido de texto")

        return AIResponse(provider="remote", text=texto.strip(), model=modelo_remoto)
