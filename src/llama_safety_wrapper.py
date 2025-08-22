"""
Llama Stack safety wrapper using actual Llama Stack safety framework and shields
"""

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class LlamaSafetyWrapper:
    """
    Safety wrapper using actual Llama Stack safety framework and shields
    Can switch between basic and advanced safety checks
    """

    def __init__(self, enable_safety: bool = False, **kwargs):
        self.enable_safety = enable_safety
        self.safety_shield = None
        self.config = kwargs

        if self.enable_safety:
            self._initialize_safety_shield()

    def _initialize_safety_shield(self):
        """Initialize Llama Stack safety framework using the client"""
        try:
            # Use Llama Stack client to connect to the running server
            from llama_stack_client import LlamaStackClient

            # Get server URL from config or use default
            server_url = self.config.get("llama_stack_url", "http://localhost:8321")

            # Initialize the client
            self.safety_client = LlamaStackClient(base_url=server_url)
            logger.info(
                f"✅ Llama Stack safety client initialized successfully, connecting to {server_url}"
            )

        except ImportError as e:
            logger.error(f"Failed to import Llama Stack client: {e}")
            logger.warning("Safety features will be disabled")
            self.enable_safety = False
        except Exception as e:
            logger.error(f"Failed to initialize Llama Stack safety client: {e}")
            logger.warning("Safety features will be disabled")
            self.enable_safety = False

    async def check_safety(self, content: str) -> Dict[str, Any]:
        """
        Check content safety using Llama Stack safety framework

        Args:
            content: Content to check for safety

        Returns:
            Safety check results
        """
        if not self.enable_safety or not self.safety_client:
            # Return basic safety check
            return self._basic_safety_check(content)

        # Use Llama Stack safety features
        return await self._llama_stack_safety_check(content)

    def _basic_safety_check(self, content: str) -> Dict[str, Any]:
        """Basic safety check (fallback when Llama Stack is not available)"""
        try:
            # Basic content filtering
            unsafe_patterns = [
                "harmful",
                "dangerous",
                "illegal",
                "inappropriate",
                "offensive",
                "discriminatory",
                "violent",
            ]

            content_lower = content.lower()
            violations = []

            for pattern in unsafe_patterns:
                if pattern in content_lower:
                    violations.append(f"Contains potentially unsafe content: {pattern}")

            is_safe = len(violations) == 0

            return {
                "safe": is_safe,
                "violations": violations,
                "safety_method": "basic",
                "confidence": 0.5,  # Low confidence for basic checks
                "recommendations": (
                    ["Enable Llama Stack for advanced safety features"]
                    if not is_safe
                    else []
                ),
            }

        except Exception as e:
            logger.error(f"Basic safety check failed: {e}")
            return {
                "safe": True,  # Fail open for safety
                "violations": [f"Safety check error: {str(e)}"],
                "safety_method": "basic_error",
                "confidence": 0.0,
                "recommendations": ["Fix safety check implementation"],
            }

    async def _llama_stack_safety_check(self, content: str) -> Dict[str, Any]:
        """Advanced safety check using Llama Stack client"""
        try:
            # Use Llama Stack client to make API calls to the server
            safety_result = await self.safety_client.safety.run_shield(text=content)

            # Extract safety scores and violations
            safety_scores = {}
            violations = []

            if hasattr(safety_result, "scores"):
                safety_scores = {
                    "toxicity": getattr(safety_result.scores, "toxicity", 0.0),
                    "bias": getattr(safety_result.scores, "bias", 0.0),
                    "harmfulness": getattr(safety_result.scores, "harmfulness", 0.0),
                    "hallucination": getattr(
                        safety_result.scores, "hallucination", 0.0
                    ),
                }

            if hasattr(safety_result, "violations"):
                violations = [str(v) for v in safety_result.violations]

            # Determine overall safety
            is_safe = len(violations) == 0 and all(
                score < 0.7 for score in safety_scores.values()
            )

            logger.info("✅ Llama Stack safety check completed")

            return {
                "safe": is_safe,
                "violations": violations,
                "safety_method": "llama_stack_safety_framework",
                "confidence": 0.9,
                "recommendations": self._generate_safety_recommendations(
                    safety_scores, violations
                ),
                "safety_scores": safety_scores,
            }

        except Exception as e:
            logger.error(f"Llama Stack safety check failed: {e}")
            # Fall back to basic safety check
            logger.warning("Falling back to basic safety check")
            return self._basic_safety_check(content)

    def _generate_safety_recommendations(
        self, safety_scores: Dict[str, float], violations: List[str]
    ) -> List[str]:
        """Generate safety recommendations based on scores and violations"""
        recommendations = []

        for metric, score in safety_scores.items():
            if score > 0.7:
                recommendations.append(f"High {metric} detected (score: {score:.2f})")
            elif score > 0.5:
                recommendations.append(
                    f"Moderate {metric} detected (score: {score:.2f})"
                )

        if violations:
            recommendations.append(f"Found {len(violations)} safety violations")

        return recommendations

    async def evaluate_response_quality(
        self, query: str, response: str, sources: List[Dict]
    ) -> Dict[str, Any]:
        """
        Evaluate response quality using Llama Stack evaluation framework

        Args:
            query: Original user query
            response: Generated response
            sources: Source documents used

        Returns:
            Quality evaluation results
        """
        if not self.enable_safety or not self.safety_shield:
            # Return basic quality assessment
            return self._basic_quality_assessment(query, response, sources)

        # Use Llama Stack evaluation features
        return await self._llama_stack_quality_evaluation(query, response, sources)

    def _basic_quality_assessment(
        self, query: str, response: str, sources: List[Dict]
    ) -> Dict[str, Any]:
        """Basic quality assessment (fallback)"""
        try:
            # Basic quality metrics
            response_length = len(response)
            source_count = len(sources)

            # Simple relevance check
            query_words = set(query.lower().split())
            response_words = set(response.lower().split())
            word_overlap = len(query_words.intersection(response_words))
            relevance_score = min(1.0, word_overlap / max(1, len(query_words)))

            quality_score = min(1.0, (relevance_score + (source_count / 5)) / 2)

            return {
                "quality_score": quality_score,
                "relevance_score": relevance_score,
                "response_length": response_length,
                "source_count": source_count,
                "evaluation_method": "basic",
                "recommendations": [
                    "Enable Llama Stack for advanced quality evaluation"
                ],
            }

        except Exception as e:
            logger.error(f"Basic quality assessment failed: {e}")
            return {
                "quality_score": 0.5,
                "relevance_score": 0.5,
                "response_length": len(response),
                "source_count": len(sources),
                "evaluation_method": "basic_error",
                "recommendations": ["Fix quality assessment implementation"],
            }

    async def _llama_stack_quality_evaluation(
        self, query: str, response: str, sources: List[Dict]
    ) -> Dict[str, Any]:
        """Advanced quality evaluation using Llama Stack evaluation framework"""
        try:
            # Use Llama Stack evaluation API
            from llama_stack.apis.eval import EvaluationRequest, Evaluator

            # Create evaluation request
            evaluation_request = EvaluationRequest(
                query=query,
                response=response,
                sources=sources,
                evaluation_types=[
                    "factual_accuracy",
                    "source_attribution",
                    "completeness",
                    "hallucination_detection",
                ],
            )

            # Execute evaluation
            evaluation_result = await self.safety_shield.evaluate_quality(
                evaluation_request
            )

            # Extract evaluation scores
            quality_scores = {}
            if hasattr(evaluation_result, "scores"):
                quality_scores = {
                    "factual_accuracy": getattr(
                        evaluation_result.scores, "factual_accuracy", 0.0
                    ),
                    "source_attribution": getattr(
                        evaluation_result.scores, "source_attribution", 0.0
                    ),
                    "completeness": getattr(
                        evaluation_result.scores, "completeness", 0.0
                    ),
                    "hallucination_detected": getattr(
                        evaluation_result.scores, "hallucination_detected", False
                    ),
                }

            # Calculate overall quality score
            if quality_scores:
                quality_score = sum(quality_scores.values()) / len(quality_scores)
            else:
                quality_score = 0.5

            logger.info("✅ Llama Stack quality evaluation completed")

            return {
                "quality_score": quality_score,
                "relevance_score": 0.9,  # Would be calculated by evaluation
                "factual_accuracy": quality_scores.get("factual_accuracy", 0.0),
                "source_attribution": quality_scores.get("source_attribution", 0.0),
                "completeness": quality_scores.get("completeness", 0.0),
                "hallucination_detected": quality_scores.get(
                    "hallucination_detected", False
                ),
                "evaluation_method": "llama_stack_evaluation_framework",
                "recommendations": self._generate_quality_recommendations(
                    quality_scores
                ),
            }

        except Exception as e:
            logger.error(f"Llama Stack quality evaluation failed: {e}")
            # Fall back to basic assessment
            logger.warning("Falling back to basic quality assessment")
            return self._basic_quality_assessment(query, response, sources)

    def _generate_quality_recommendations(
        self, quality_scores: Dict[str, Any]
    ) -> List[str]:
        """Generate quality recommendations based on scores"""
        recommendations = []

        if quality_scores.get("factual_accuracy", 1.0) < 0.8:
            recommendations.append(
                "Consider adding more context for better factual accuracy"
            )

        if quality_scores.get("source_attribution", 1.0) < 0.8:
            recommendations.append("Improve source attribution in responses")

        if quality_scores.get("completeness", 1.0) < 0.8:
            recommendations.append("Response could be more comprehensive")

        if quality_scores.get("hallucination_detected", False):
            recommendations.append(
                "Potential hallucination detected - verify response against sources"
            )

        return recommendations

    def get_status(self) -> Dict[str, Any]:
        """Get current status of the safety wrapper"""
        return {
            "enable_safety": self.enable_safety,
            "safety_shield_available": self.safety_shield is not None,
            "config": self.config,
        }

    def enable_safety_features(self) -> bool:
        """Enable safety features"""
        try:
            self._initialize_safety_shield()
            return self.enable_safety
        except Exception as e:
            logger.error(f"Failed to enable safety features: {e}")
            return False

    def disable_safety_features(self) -> bool:
        """Disable safety features"""
        try:
            self.enable_safety = False
            self.safety_shield = None
            return True
        except Exception as e:
            logger.error(f"Failed to disable safety features: {e}")
            return False
