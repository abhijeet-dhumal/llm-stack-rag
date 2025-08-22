"""
Llama Stack inference wrapper using actual Llama Stack distributions and providers
"""

import logging
from typing import Any, Dict, List, Optional, Union

logger = logging.getLogger(__name__)


class LlamaInferenceWrapper:
    """
    Wrapper class that provides unified inference interface
    Uses actual Llama Stack distributions and providers
    """

    def __init__(self, use_llama_stack: bool = False, **kwargs):
        self.use_llama_stack = use_llama_stack
        self.llama_client = None
        self.ollama_client = None
        self.config = kwargs

        # Initialize Llama Stack first if requested
        if self.use_llama_stack:
            self._initialize_llama_stack()

        # Always initialize Ollama as fallback
        self._initialize_ollama()

    def _initialize_llama_stack(self):
        """Initialize Llama Stack using the client to connect to the server"""
        try:
            # Use Llama Stack client to connect to the running server
            from llama_stack_client import LlamaStackClient

            # Get server URL from config or use default
            server_url = self.config.get("llama_stack_url", "http://localhost:8321")

            # Initialize the client
            self.llama_client = LlamaStackClient(base_url=server_url)
            logger.info(
                f"✅ Llama Stack client initialized successfully, connecting to {server_url}"
            )

        except ImportError as e:
            logger.error(f"Failed to import Llama Stack client: {e}")
            logger.warning("Falling back to Ollama client")
            self.use_llama_stack = False
            self._initialize_ollama()
        except Exception as e:
            logger.error(f"Failed to initialize Llama Stack client: {e}")
            logger.warning("Falling back to Ollama client")
            self.use_llama_stack = False
            self._initialize_ollama()

    def _initialize_ollama(self):
        """Initialize Ollama client"""
        try:
            from ollama import Client

            # Construct Ollama URL from host and port
            ollama_url = f"http://localhost:11434"  # Default Ollama URL
            self.ollama_client = Client(host=ollama_url)
            logger.info(
                f"✅ Ollama client initialized successfully, connecting to {ollama_url}"
            )
        except ImportError as e:
            logger.error(f"Failed to import ollama: {e}")
            raise ImportError("Neither Llama Stack nor Ollama could be initialized")

    async def chat_completion(
        self, model: str, messages: List[Dict[str, str]], **kwargs
    ) -> Dict[str, Any]:
        """
        Unified chat completion interface

        Args:
            model: Model name to use
            messages: List of message dictionaries with 'role' and 'content'
            **kwargs: Additional parameters (temperature, max_tokens, etc.)

        Returns:
            Response dictionary with completion content
        """
        # Use Llama Stack if enabled and available
        if self.use_llama_stack and self.llama_client:
            try:
                logger.info(f"🦙 Using Llama Stack inference with model: {model}")
                return await self._llama_stack_chat(model, messages, **kwargs)
            except Exception as e:
                logger.warning(f"🔄 Llama Stack inference failed: {e}")
                logger.info("🔄 Falling back to Ollama client")

        # Use Ollama as fallback or primary if Llama Stack not available
        if self.ollama_client:
            logger.info(f"🤖 Using Ollama inference with model: {model}")
            return self._ollama_chat(model, messages, **kwargs)

        raise Exception("No inference client available")

    def _ollama_chat(
        self, model: str, messages: List[Dict[str, str]], **kwargs
    ) -> Dict[str, Any]:
        """Handle Ollama chat completion"""
        try:
            # Convert messages to Ollama format if needed
            ollama_messages = self._convert_messages_to_ollama(messages)

            # Filter kwargs to only include Ollama-compatible parameters
            ollama_kwargs = self._filter_ollama_kwargs(kwargs)

            # Call Ollama
            response = self.ollama_client.chat(
                model=model, messages=ollama_messages, **ollama_kwargs
            )

            # Convert response to unified format
            return self._convert_ollama_response(response)

        except Exception as e:
            logger.error(f"Ollama chat completion failed: {e}")
            raise

    async def _llama_stack_chat(
        self, model: str, messages: List[Dict[str, str]], **kwargs
    ) -> Dict[str, Any]:
        """Handle Llama Stack chat completion using the client"""
        try:
            # Use Llama Stack client to make API calls to the server
            # Use the new OpenAI-compatible endpoint as recommended by the server

            # Filter kwargs to only include Llama Stack compatible parameters
            llama_kwargs = self._filter_llama_stack_kwargs(kwargs)

            response = await self.llama_client.inference.chat_completion(
                model_id=model, messages=messages, **llama_kwargs
            )

            # Convert response to unified format
            return self._convert_llama_stack_response(response)

        except Exception as e:
            logger.error(f"Llama Stack chat completion failed: {e}")
            raise

    def _convert_messages_to_ollama(
        self, messages: List[Dict[str, str]]
    ) -> List[Dict[str, str]]:
        """Convert messages to Ollama format"""
        # Ollama uses the same format as our input
        return messages

    def _convert_messages_to_llama_stack(
        self, messages: List[Dict[str, str]]
    ) -> List[Dict[str, str]]:
        """Convert messages to Llama Stack format"""
        # Llama Stack uses the same format as our input
        return messages

    def _filter_ollama_kwargs(self, kwargs: Dict[str, Any]) -> Dict[str, Any]:
        """Filter kwargs to only include Ollama-compatible parameters"""
        # Ollama supports these parameters directly
        supported_params = {"format", "stream", "keep_alive", "raw"}

        # Parameters that need to be converted to options
        options_params = {
            "temperature",
            "top_p",
            "top_k",
            "num_predict",
            "repeat_penalty",
            "repeat_penalty_last_n",
            "seed",
            "num_ctx",
            "num_gpu",
            "num_thread",
        }

        # Filter kwargs to only include supported parameters
        filtered_kwargs = {}
        options = {}

        for key, value in kwargs.items():
            if key in supported_params:
                filtered_kwargs[key] = value
            elif key in options_params:
                # Convert to Ollama options format
                if key == "max_tokens":
                    options["num_predict"] = value
                elif key == "temperature":
                    options["temperature"] = value
                elif key == "top_p":
                    options["top_p"] = value
                elif key == "top_k":
                    options["top_k"] = value
                else:
                    options[key] = value
                logger.debug(f"Converting parameter {key}={value} to Ollama options")
            elif key == "max_tokens":
                # Handle max_tokens specifically since it's not in options_params
                options["num_predict"] = value
                logger.debug(f"Converting max_tokens={value} to num_predict")
            else:
                logger.debug(f"Filtering out unsupported Ollama parameter: {key}")

        # Add options if any were converted
        if options:
            filtered_kwargs["options"] = options

        return filtered_kwargs

    def _filter_llama_stack_kwargs(self, kwargs: Dict[str, Any]) -> Dict[str, Any]:
        """Filter kwargs to only include Llama Stack compatible parameters"""
        # Llama Stack OpenAI-compatible parameters
        supported_params = {
            "temperature",
            "max_tokens",
            "top_p",
            "top_k",
            "stream",
            "stop",
            "presence_penalty",
            "frequency_penalty",
        }

        # Filter kwargs to only include supported parameters
        filtered_kwargs = {}

        for key, value in kwargs.items():
            if key in supported_params:
                filtered_kwargs[key] = value
                logger.debug(f"Including Llama Stack parameter: {key}={value}")
            else:
                logger.debug(f"Filtering out unsupported Llama Stack parameter: {key}")

        return filtered_kwargs

    def _convert_ollama_response(self, response: Any) -> Dict[str, Any]:
        """Convert Ollama response to unified format"""
        try:
            return {
                "content": response.get("message", {}).get("content", ""),
                "model": response.get("model", ""),
                "usage": {
                    "prompt_tokens": response.get("prompt_eval_count", 0),
                    "completion_tokens": response.get("eval_count", 0),
                    "total_tokens": response.get("prompt_eval_count", 0)
                    + response.get("eval_count", 0),
                },
                "finish_reason": "stop",
                "raw_response": response,
            }
        except Exception as e:
            logger.error(f"Failed to convert Ollama response: {e}")
            return {
                "content": str(response),
                "model": "unknown",
                "usage": {
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0,
                },
                "finish_reason": "unknown",
                "raw_response": response,
            }

    def _convert_llama_stack_response(self, response: Any) -> Dict[str, Any]:
        """Convert Llama Stack response to unified format"""
        try:
            return {
                "content": (
                    response.completion_message.content
                    if hasattr(response, "completion_message")
                    else str(response)
                ),
                "model": getattr(response, "model", "unknown"),
                "usage": {
                    "prompt_tokens": 0,  # Llama Stack doesn't provide token counts by default
                    "completion_tokens": 0,
                    "total_tokens": 0,
                },
                "finish_reason": "stop",
                "raw_response": response,
            }
        except Exception as e:
            logger.error(f"Failed to convert Llama Stack response: {e}")
            return {
                "content": str(response),
                "model": "unknown",
                "usage": {
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0,
                },
                "finish_reason": "unknown",
                "raw_response": response,
            }

    async def generate_embeddings(self, text: str, model: str = None) -> List[float]:
        """
        Generate embeddings for text

        Args:
            text: Text to embed
            model: Model to use for embeddings

        Returns:
            List of embedding values
        """
        if self.use_llama_stack and self.llama_client:
            return await self._llama_stack_embeddings(text, model)
        else:
            return self._ollama_embeddings(text, model)

    def _ollama_embeddings(self, text: str, model: str = None) -> List[float]:
        """Generate embeddings using Ollama"""
        try:
            if not model:
                model = "llama3.2:3b"  # Default model

            response = self.ollama_client.embeddings(model=model, prompt=text)

            return response.get("embedding", [])

        except Exception as e:
            logger.error(f"Ollama embeddings failed: {e}")
            raise

    async def _llama_stack_embeddings(
        self, text: str, model: str = None
    ) -> List[float]:
        """Generate embeddings using Llama Stack client"""
        try:
            if not model:
                model = "llama3.2:3b"  # Default model

            # Use Llama Stack client to make API calls to the server
            response = await self.llama_client.inference.embeddings(
                model_id=model, input=text
            )

            # Extract embeddings from response
            if hasattr(response, "data") and response.data:
                return response.data[0].embedding
            else:
                return []

        except Exception as e:
            logger.error(f"Llama Stack embeddings failed: {e}")
            # Fall back to Ollama
            logger.warning("Falling back to Ollama embeddings")
            return await self._ollama_embeddings(text, model)

    def get_status(self) -> Dict[str, Any]:
        """Get current status of the inference wrapper"""
        return {
            "use_llama_stack": self.use_llama_stack,
            "llama_client_available": self.llama_client is not None,
            "ollama_client_available": self.ollama_client is not None,
            "config": self.config,
        }

    def switch_to_llama_stack(self) -> bool:
        """Switch to Llama Stack client"""
        try:
            self._initialize_llama_stack()
            return self.use_llama_stack
        except Exception as e:
            logger.error(f"Failed to switch to Llama Stack: {e}")
            return False

    def switch_to_ollama(self) -> bool:
        """Switch to Ollama client"""
        try:
            self.use_llama_stack = False
            self._initialize_ollama()
            return True
        except Exception as e:
            logger.error(f"Failed to switch to Ollama: {e}")
            return False
