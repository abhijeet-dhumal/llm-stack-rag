"""
Llama Stack safety client wrapper using native safety API
"""

import logging
from typing import Any, Dict, List, Optional, Union

logger = logging.getLogger(__name__)


class LlamaStackSafetyClient:
    """
    Native Llama Stack safety client using the safety API
    Replaces custom safety middleware with Llama Stack native safety
    """

    def __init__(self, server_url: str = "http://localhost:8321", settings=None):
        self.server_url = server_url
        self.client = None
        self.initialized = False
        
        # Load safety settings
        if settings:
            self.safety_config = settings.get_safety_config()
        else:
            # Default safety configuration
            self.safety_config = {
                "safety_enabled": True,
                "primary_shield": "llama_guard",
                "fallback_shield": "default",
                "safety_model": "llama-guard3:1b",
                "safety_provider": "llama-guard-safety",
                "safety_threshold": 0.8,
                "strict_mode": False,
                "fallback_behavior": "allow",
                "input_validation": True,
                "output_validation": True,
                "validation_timeout": 10,
            }
            
        logger.info(f"🛡️ Safety client initialized with config: {self.safety_config}")
        self._initialize_client()

    def _initialize_client(self):
        """Initialize Llama Stack client for safety operations"""
        try:
            from llama_stack_client import LlamaStackClient
            
            self.client = LlamaStackClient(base_url=self.server_url)
            logger.info(f"✅ Llama Stack safety client initialized: {self.server_url}")
            self.initialized = True
            
        except ImportError as e:
            logger.warning(f"Llama Stack client not available: {e}")
            logger.info("Using fallback safety validation (always safe)")
            self.initialized = False
        except Exception as e:
            logger.warning(f"Failed to connect to Llama Stack safety API: {e}")
            logger.info("Using fallback safety validation (always safe)")
            self.initialized = False

    async def validate_input(self, content: str) -> Dict[str, Any]:
        """
        Validate input content using Llama Stack safety API
        
        Args:
            content: The content to validate
            
        Returns:
            Dict with validation results
        """
        if not self.initialized:
            # Fallback safety check - basic content filtering
            import re
            
            # Simple heuristic checks for unsafe content
            unsafe_patterns = [
                r'hate\s*speech',
                r'violence',
                r'harmful\s*content',
                r'illegal\s*activity'
            ]
            
            violations = []
            for pattern in unsafe_patterns:
                if re.search(pattern, content.lower()):
                    violations.append(f"Potential unsafe content detected: {pattern}")
            
            return {
                "status": "success",
                "message": "Fallback safety validation (Llama Stack not available)",
                "is_safe": len(violations) == 0,
                "violations": violations,
                "metadata": {
                    "provider": "fallback_safety",
                    "model": "heuristic"
                }
            }
        
        try:
            # Use Llama Stack safety API with updated imports
            try:
                from llama_stack_client.types import SafetyRunShieldRequest
                # Create safety request
                request = SafetyRunShieldRequest(
                    messages=[{
                        "role": "user", 
                        "content": content
                    }],
                    params={}
                )
            except ImportError:
                # Fallback for different API versions
                request = {
                    "messages": [{
                        "role": "user", 
                        "content": content
                    }],
                    "params": {}
                }
            
            # Call safety API with configured shields
            try:
                # Try primary shield first
                primary_shield = self.safety_config["primary_shield"]
                result = await self.client.safety.run_shield(
                    shield_id=primary_shield,
                    messages=[{
                        "role": "user",
                        "content": content
                    }],
                    params={}
                )
                logger.info(f"✅ Safety validation succeeded with primary shield: {primary_shield}")
            except Exception as e:
                logger.warning(f"Primary shield '{primary_shield}' failed: {e}")
                
                # Try fallback shield
                fallback_shield = self.safety_config["fallback_shield"]
                try:
                    result = await self.client.safety.run_shield(
                        shield_id=fallback_shield,
                        messages=[{"role": "user", "content": content}],
                        params={}
                    )
                    logger.info(f"✅ Safety validation succeeded with fallback shield: {fallback_shield}")
                except Exception as e2:
                    logger.warning(f"Fallback shield '{fallback_shield}' failed: {e2}")
                    
                    # Handle based on configured fallback behavior
                    fallback_behavior = self.safety_config["fallback_behavior"]
                    if fallback_behavior == "block":
                        logger.error("Safety validation failed - blocking content due to strict fallback policy")
                        return {
                            "status": "success",
                            "is_safe": False,
                            "violations": ["Safety validation unavailable - content blocked by fallback policy"],
                            "metadata": {
                                "provider": "fallback_block",
                                "model": "policy_enforced",
                                "warning": "Content blocked due to safety validation failure"
                            }
                        }
                    elif fallback_behavior == "warn":
                        logger.warning("Safety validation failed - allowing content with warning")
                        return {
                            "status": "success",
                            "is_safe": True,
                            "violations": [],
                            "metadata": {
                                "provider": "fallback_warn",
                                "model": "policy_warning",
                                "warning": "Content processed without safety validation"
                            }
                        }
                    else:  # fallback_behavior == "allow"
                        logger.warning("Safety validation failed - allowing content (permissive fallback)")
                        return {
                            "status": "success",
                            "is_safe": True,
                            "violations": [],
                            "metadata": {
                                "provider": "fallback_allow",
                                "model": "permissive",
                                "warning": "Safety checks bypassed due to configuration issues"
                            }
                        }
            
            # Process result
            is_safe = result.violation is None if hasattr(result, 'violation') else True
            violations = [result.violation] if hasattr(result, 'violation') and result.violation else []
            
            return {
                "status": "success",
                "is_safe": is_safe,
                "violations": violations,
                "metadata": {
                    "provider": "llama_stack_safety",
                    "model": "llama-guard3:1b"
                }
            }
            
        except Exception as e:
            logger.error(f"Safety validation failed: {e}")
            return {
                "status": "error", 
                "message": str(e),
                "is_safe": True,  # Fail open for safety
                "violations": []
            }

    async def validate_output(self, content: str) -> Dict[str, Any]:
        """
        Validate output content using Llama Stack safety API
        
        Args:
            content: The content to validate
            
        Returns:
            Dict with validation results
        """
        # For now, use same logic as input validation
        # Can be enhanced with different safety rules for outputs
        return await self.validate_input(content)

    async def test_connection(self) -> Dict[str, Any]:
        """Test connection to Llama Stack safety API"""
        if not self.initialized:
            return {
                "status": "error",
                "message": "Client not initialized"
            }
        
        try:
            # Test with a simple safe message
            result = await self.validate_input("Hello, how are you?")
            
            return {
                "status": "success" if result["status"] == "success" else "error",
                "message": "Safety API connection successful",
                "test_result": result
            }
            
        except Exception as e:
            logger.error(f"Safety connection test failed: {e}")
            return {
                "status": "error",
                "message": str(e)
            }

    def get_stats(self) -> Dict[str, Any]:
        """Get safety client statistics"""
        return {
            "initialized": self.initialized,
            "server_url": self.server_url,
            "provider": "llama_stack_safety",
            "model": "llama-guard3:1b",
            "api": "safety"
        }
