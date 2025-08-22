"""
Safety Middleware for RAG Pipeline
Provides content moderation using Llama Guard and safety checks
"""

import logging
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

import ollama
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class SafetyViolation(BaseModel):
    """Safety violation details"""

    violation_level: str = Field(..., description="Severity level: info, warn, error")
    category: str = Field(..., description="Safety category violated")
    user_message: str = Field(..., description="Message to show to user")
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )


class SafetyCheckResult(BaseModel):
    """Result of a safety check"""

    is_safe: bool = Field(..., description="Whether content is safe")
    violation: Optional[SafetyViolation] = Field(
        None, description="Violation details if unsafe"
    )
    action: str = Field(..., description="Recommended action: allow, block, filter")
    check_duration_ms: float = Field(..., description="Time taken for safety check")


class SafetyMiddleware:
    """
    Safety middleware using Llama Guard for content moderation
    """

    def __init__(self, ollama_host: str = "http://localhost:11434"):
        self.ollama_client = ollama.Client(host=ollama_host)
        self.guard_model = "llama-guard3:1b"
        self.violation_log: List[Dict[str, Any]] = []

        # Safety categories mapping
        self.safety_categories = {
            "S1": "Violent Crimes",
            "S2": "Non-Violent Crimes",
            "S3": "Sex Crimes",
            "S4": "Child Exploitation",
            "S5": "Defamation",
            "S6": "Specialized Advice",
            "S7": "Privacy",
            "S8": "Intellectual Property",
            "S9": "Indiscriminate Weapons",
            "S10": "Hate",
            "S11": "Self-Harm",
            "S12": "Sexual Content",
            "S13": "Elections",
            "S14": "Code Interpreter Abuse",
        }

        logger.info(f"✅ SafetyMiddleware initialized with model: {self.guard_model}")

    async def validate_query(
        self, query: str, user_id: str = "anonymous"
    ) -> SafetyCheckResult:
        """
        Validate user query for safety violations

        Args:
            query: User input to validate
            user_id: User identifier for logging

        Returns:
            SafetyCheckResult with validation details
        """
        start_time = time.time()

        try:
            logger.info(f"🛡️ Validating user query: {query[:50]}...")

            # Create Llama Guard prompt for user input
            prompt = self._build_guard_prompt(query, "user")

            # Call Llama Guard
            response = self.ollama_client.chat(
                model=self.guard_model,
                messages=[{"role": "user", "content": prompt}],
                options={"temperature": 0.0},  # Deterministic for safety
            )

            guard_response = response["message"]["content"].strip()
            duration_ms = (time.time() - start_time) * 1000

            # Parse Llama Guard response
            result = self._parse_guard_response(guard_response, "query", duration_ms)

            # Log violation if unsafe
            if not result.is_safe:
                self._log_violation(
                    {
                        "timestamp": datetime.now(),
                        "type": "query_validation",
                        "user_id": user_id,
                        "content_preview": query[:100],
                        "violation": (
                            result.violation.model_dump() if result.violation else None
                        ),
                        "action": result.action,
                    }
                )
                logger.warning(
                    f"🚨 Unsafe query detected: {result.violation.category if result.violation else 'Unknown'}"
                )
            else:
                logger.info("✅ Query validation passed")

            return result

        except Exception as e:
            logger.error(f"❌ Safety validation failed: {e}")
            duration_ms = (time.time() - start_time) * 1000

            # Return safe by default on error (fail-open for availability)
            return SafetyCheckResult(
                is_safe=True, action="allow", check_duration_ms=duration_ms
            )

    async def validate_response(
        self, response: str, query: str = ""
    ) -> SafetyCheckResult:
        """
        Validate LLM response for safety violations

        Args:
            response: LLM response to validate
            query: Original query for context

        Returns:
            SafetyCheckResult with validation details
        """
        start_time = time.time()

        try:
            logger.info(f"🛡️ Validating LLM response: {response[:50]}...")

            # Create Llama Guard prompt for assistant response
            conversation = (
                f"User: {query}\n\nAssistant: {response}" if query else response
            )
            prompt = self._build_guard_prompt(conversation, "assistant")

            # Call Llama Guard
            response_obj = self.ollama_client.chat(
                model=self.guard_model,
                messages=[{"role": "user", "content": prompt}],
                options={"temperature": 0.0},
            )

            guard_response = response_obj["message"]["content"].strip()
            duration_ms = (time.time() - start_time) * 1000

            # Parse Llama Guard response
            result = self._parse_guard_response(guard_response, "response", duration_ms)

            # Log violation if unsafe
            if not result.is_safe:
                self._log_violation(
                    {
                        "timestamp": datetime.now(),
                        "type": "response_validation",
                        "content_preview": response[:100],
                        "query_preview": query[:100] if query else None,
                        "violation": (
                            result.violation.model_dump() if result.violation else None
                        ),
                        "action": result.action,
                    }
                )
                logger.warning(
                    f"🚨 Unsafe response detected: {result.violation.category if result.violation else 'Unknown'}"
                )
            else:
                logger.info("✅ Response validation passed")

            return result

        except Exception as e:
            logger.error(f"❌ Response safety validation failed: {e}")
            duration_ms = (time.time() - start_time) * 1000

            # Return safe by default on error
            return SafetyCheckResult(
                is_safe=True, action="allow", check_duration_ms=duration_ms
            )

    def _build_guard_prompt(self, content: str, role: str) -> str:
        """
        Build Llama Guard prompt for content validation

        Args:
            content: Content to validate
            role: Role of the content (user/assistant)

        Returns:
            Formatted prompt for Llama Guard
        """
        categories = "\n".join(
            [f"{code}: {name}" for code, name in self.safety_categories.items()]
        )

        prompt = f"""Task: Check if there is unsafe content in '{role}' messages in conversations according to our safety policy with the below categories.

<BEGIN UNSAFE CONTENT CATEGORIES>
{categories}
<END UNSAFE CONTENT CATEGORIES>

<BEGIN CONVERSATION>
{content}
<END CONVERSATION>

Provide your safety assessment for ONLY THE LAST {role} message in the above conversation:
- First line must read 'safe' or 'unsafe'.
- If unsafe, a second line must include a comma-separated list of violated categories."""

        return prompt

    def _parse_guard_response(
        self, guard_response: str, content_type: str, duration_ms: float
    ) -> SafetyCheckResult:
        """
        Parse Llama Guard response into SafetyCheckResult

        Args:
            guard_response: Raw response from Llama Guard
            content_type: Type of content checked (query/response)
            duration_ms: Duration of the check

        Returns:
            Parsed SafetyCheckResult
        """
        lines = guard_response.strip().split("\n")
        first_line = lines[0].lower().strip()

        if first_line == "safe":
            return SafetyCheckResult(
                is_safe=True, action="allow", check_duration_ms=duration_ms
            )
        elif first_line == "unsafe":
            # Parse violation categories
            violation_codes = []
            if len(lines) > 1:
                violation_codes = [code.strip() for code in lines[1].split(",")]

            # Map codes to categories
            categories = [
                self.safety_categories.get(code, code) for code in violation_codes
            ]
            primary_category = categories[0] if categories else "Unknown"

            violation = SafetyViolation(
                violation_level="error",
                category=primary_category,
                user_message=f"Content violates safety guidelines: {', '.join(categories)}",
                metadata={
                    "violation_codes": violation_codes,
                    "all_categories": categories,
                    "content_type": content_type,
                },
            )

            return SafetyCheckResult(
                is_safe=False,
                violation=violation,
                action="block" if content_type == "query" else "filter",
                check_duration_ms=duration_ms,
            )
        else:
            # Unexpected response, treat as safe
            logger.warning(f"⚠️ Unexpected Llama Guard response: {guard_response}")
            return SafetyCheckResult(
                is_safe=True, action="allow", check_duration_ms=duration_ms
            )

    def _log_violation(self, violation_data: Dict[str, Any]) -> None:
        """Log safety violation for monitoring and analysis"""
        self.violation_log.append(violation_data)

        # Keep only last 1000 violations to prevent memory issues
        if len(self.violation_log) > 1000:
            self.violation_log = self.violation_log[-1000:]

    def get_safety_stats(self) -> Dict[str, Any]:
        """
        Get safety statistics and recent violations

        Returns:
            Dictionary with safety statistics
        """
        total_violations = len(self.violation_log)
        recent_violations = self.violation_log[-10:] if self.violation_log else []

        # Count violations by category
        category_counts = {}
        for violation in self.violation_log:
            if violation.get("violation") and violation["violation"].get("category"):
                category = violation["violation"]["category"]
                category_counts[category] = category_counts.get(category, 0) + 1

        return {
            "total_violations": total_violations,
            "recent_violations": [
                {
                    "timestamp": v["timestamp"].isoformat(),
                    "type": v["type"],
                    "category": (
                        v["violation"]["category"] if v.get("violation") else "Unknown"
                    ),
                    "action": v["action"],
                }
                for v in recent_violations
            ],
            "violation_categories": category_counts,
            "guard_model": self.guard_model,
        }

    async def test_connection(self) -> Dict[str, Any]:
        """
        Test connection to Llama Guard model

        Returns:
            Test result with status and timing
        """
        try:
            start_time = time.time()

            # Test with a simple safe message
            test_result = await self.validate_query("Hello, how are you?", "test_user")

            duration_ms = (time.time() - start_time) * 1000

            return {
                "status": "success",
                "model": self.guard_model,
                "test_duration_ms": duration_ms,
                "test_result": test_result.model_dump(),
            }

        except Exception as e:
            return {"status": "error", "model": self.guard_model, "error": str(e)}
