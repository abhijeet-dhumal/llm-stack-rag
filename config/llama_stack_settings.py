"""
Llama Stack configuration settings
"""

from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class LlamaStackSettings(BaseSettings):
    """Llama Stack specific configuration settings"""

    # Master toggle for Llama Stack features
    enable_llama_stack: bool = Field(
        default=True,
        description="Enable Llama Stack features (disabled by default to use Ollama as primary)",
    )

    # Server configuration
    llama_stack_host: str = Field(
        default="localhost", description="Llama Stack server host"
    )
    llama_stack_port: int = Field(default=8321, description="Llama Stack server port")

    # Provider configurations
    inference_provider: str = Field(
        default="ollama",
        description="Inference provider (ollama, openai, anthropic, etc.)",
    )
    vector_provider: str = Field(
        default="faiss",
        description="Vector database provider (faiss, milvus, qdrant, chromadb, etc.)",
    )

    # Feature toggles (disabled by default to use Ollama as primary)
    enable_agents: bool = Field(
        default=True, description="Enable Llama Stack agent framework"
    )
    enable_safety: bool = Field(
        default=True, description="Enable Llama Stack safety features"
    )
    enable_evaluation: bool = Field(
        default=True, description="Enable Llama Stack evaluation framework"
    )
    enable_memory: bool = Field(
        default=True, description="Enable Llama Stack memory management"
    )
    enable_batch_processing: bool = Field(
        default=True, description="Enable Llama Stack batch processing"
    )

    # Safety-specific settings
    safety_shield_primary: str = Field(
        default="llama_guard", description="Primary safety shield ID"
    )
    safety_shield_fallback: str = Field(
        default="default", description="Fallback safety shield ID"
    )
    safety_model: str = Field(
        default="llama-guard3:1b", description="Safety validation model"
    )
    safety_provider: str = Field(
        default="llama-guard-safety", description="Safety provider ID"
    )
    safety_threshold: float = Field(
        default=0.8, description="Safety confidence threshold (0.0-1.0)"
    )
    safety_strict_mode: bool = Field(
        default=False, description="Enable strict safety validation (blocks more content)"
    )
    safety_fallback_behavior: str = Field(
        default="allow", description="Behavior when safety validation fails: 'allow', 'block', 'warn'"
    )
    safety_input_validation: bool = Field(
        default=True, description="Enable input content safety validation"
    )
    safety_output_validation: bool = Field(
        default=True, description="Enable output content safety validation"
    )
    safety_validation_timeout: int = Field(
        default=10, description="Safety validation timeout in seconds"
    )

    # Advanced settings
    enable_telemetry: bool = Field(
        default=True, description="Enable Llama Stack telemetry"
    )
    enable_synthetic_data: bool = Field(
        default=False, description="Enable Llama Stack synthetic data generation"
    )

    # Connection settings
    connection_timeout: int = Field(
        default=30, description="Connection timeout in seconds"
    )
    retry_attempts: int = Field(
        default=3, description="Number of retry attempts for failed requests"
    )

    # Model configuration
    default_model: str = Field(
        default="llama3.2:3b", description="Default model for Llama Stack operations"
    )

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "env_prefix": "LLAMA_",  # Environment variables will be prefixed with LLAMA_
        "case_sensitive": False,
    }

    @property
    def llama_stack_url(self) -> str:
        """Get complete Llama Stack server URL"""
        return f"http://{self.llama_stack_host}:{self.llama_stack_port}"

    @property
    def is_fully_enabled(self) -> bool:
        """Check if all Llama Stack features are enabled"""
        return (
            self.enable_llama_stack
            and self.enable_agents
            and self.enable_safety
            and self.enable_evaluation
            and self.enable_memory
        )

    def get_feature_status(self) -> dict:
        """Get status of all Llama Stack features"""
        return {
            "llama_stack_enabled": self.enable_llama_stack,
            "agents_enabled": self.enable_agents,
            "safety_enabled": self.enable_safety,
            "evaluation_enabled": self.enable_evaluation,
            "memory_enabled": self.enable_memory,
            "batch_processing_enabled": self.enable_batch_processing,
            "telemetry_enabled": self.enable_telemetry,
            "synthetic_data_enabled": self.enable_synthetic_data,
            "server_url": self.llama_stack_url,
            "inference_provider": self.inference_provider,
            "vector_provider": self.vector_provider,
        }
    
    def get_safety_config(self) -> dict:
        """Get complete safety configuration"""
        return {
            "safety_enabled": self.enable_safety,
            "primary_shield": self.safety_shield_primary,
            "fallback_shield": self.safety_shield_fallback,
            "safety_model": self.safety_model,
            "safety_provider": self.safety_provider,
            "safety_threshold": self.safety_threshold,
            "strict_mode": self.safety_strict_mode,
            "fallback_behavior": self.safety_fallback_behavior,
            "input_validation": self.safety_input_validation,
            "output_validation": self.safety_output_validation,
            "validation_timeout": self.safety_validation_timeout,
        }
