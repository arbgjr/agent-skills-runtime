"""Skill execution module.

This module provides the SkillExecutor class for executing skills
by injecting instructions into the LLM context.

Sprint: 25
"""

import asyncio
import logging
import time
from typing import Any

from .models import SkillExecutionResult, SkillMetadata
from .protocols import LLMProvider, SkillLoaderProtocol

logger = logging.getLogger(__name__)


class SkillExecutor:
    """Executes skills by injecting instructions into LLM context.

    The executor takes a skill's instructions and combines them with
    the user's query to create a prompt for the LLM. It handles
    timeouts, retries, and error conditions gracefully.

    Example:
        >>> executor = SkillExecutor(loader, llm_provider, timeout=30.0)
        >>> result = await executor.execute("jira-integration", "Create a bug ticket")
        >>> print(result.output)
        'I'll help you create a bug ticket...'
    """

    def __init__(
        self,
        loader: SkillLoaderProtocol,
        llm_provider: LLMProvider,
        timeout: float = 30.0,
        max_retries: int = 2,
    ) -> None:
        """Initialize the skill executor.

        Args:
            loader: SkillLoader instance with discovered skills.
            llm_provider: LLM provider for generating responses.
            timeout: Maximum execution time in seconds.
            max_retries: Number of retries on transient failures.
        """
        self.loader = loader
        self.llm_provider = llm_provider
        self.timeout = timeout
        self.max_retries = max_retries

    async def execute(
        self,
        skill_name: str,
        query: str,
        context: dict[str, Any] | None = None,
    ) -> SkillExecutionResult:
        """Execute a skill with the given query.

        Builds a prompt from the skill's instructions and the user's query,
        then calls the LLM to generate a response.

        Args:
            skill_name: Name of the skill to execute.
            query: The user's query or request.
            context: Optional additional context for the execution.

        Returns:
            SkillExecutionResult with output or error information.
        """
        start_time = time.perf_counter()

        # Find the skill
        skill = self.loader.skills.get(skill_name)
        if not skill:
            return SkillExecutionResult(
                skill_name=skill_name,
                success=False,
                error=f"Skill '{skill_name}' not found",
                execution_time=time.perf_counter() - start_time,
            )

        # Build the prompt
        prompt = self._build_prompt(skill, query, context)

        # Execute with timeout and retries
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                output = await asyncio.wait_for(
                    self.llm_provider.generate(prompt),
                    timeout=self.timeout,
                )
                return SkillExecutionResult(
                    skill_name=skill_name,
                    success=True,
                    output=output,
                    execution_time=time.perf_counter() - start_time,
                )

            except TimeoutError:
                last_error = TimeoutError(
                    f"Skill execution timed out after {self.timeout}s"
                )
                logger.warning(
                    f"Skill '{skill_name}' execution timeout (attempt {attempt + 1}/{self.max_retries + 1})"
                )

            except Exception as e:
                last_error = e
                logger.warning(
                    f"Skill '{skill_name}' execution error (attempt {attempt + 1}/{self.max_retries + 1}): {e}"
                )

            # Exponential backoff between retries
            if attempt < self.max_retries:
                await asyncio.sleep(2**attempt * 0.5)

        # All retries exhausted
        return SkillExecutionResult(
            skill_name=skill_name,
            success=False,
            error=str(last_error) if last_error else "Unknown error",
            execution_time=time.perf_counter() - start_time,
        )

    def _build_prompt(
        self,
        skill: SkillMetadata,
        query: str,
        context: dict[str, Any] | None = None,
    ) -> str:
        """Build the LLM prompt from skill instructions and query.

        The prompt structure follows Anthropic's recommended format:
        1. Skill instructions (system-level guidance)
        2. Context (if provided)
        3. User query

        Args:
            skill: The skill metadata with instructions.
            query: The user's query.
            context: Optional additional context.

        Returns:
            The formatted prompt string.
        """
        parts: list[str] = []

        # Add skill instructions
        if skill.instructions:
            parts.append(f"<skill_instructions>\n{skill.instructions}\n</skill_instructions>")

        # Add context if provided
        if context:
            context_str = "\n".join(f"- {k}: {v}" for k, v in context.items())
            parts.append(f"<context>\n{context_str}\n</context>")

        # Add the user query
        parts.append(f"<user_query>\n{query}\n</user_query>")

        return "\n\n".join(parts)

    async def execute_with_dependencies(
        self,
        skill_name: str,
        query: str,
        context: dict[str, Any] | None = None,
    ) -> SkillExecutionResult:
        """Execute a skill after ensuring dependencies are available.

        Checks that all skill dependencies exist before execution.
        Does not execute dependencies (they are informational).

        Args:
            skill_name: Name of the skill to execute.
            query: The user's query.
            context: Optional additional context.

        Returns:
            SkillExecutionResult with output or error information.
        """
        start_time = time.perf_counter()

        # Find the skill
        skill = self.loader.skills.get(skill_name)
        if not skill:
            return SkillExecutionResult(
                skill_name=skill_name,
                success=False,
                error=f"Skill '{skill_name}' not found",
                execution_time=time.perf_counter() - start_time,
            )

        # Check dependencies
        missing_deps = []
        for dep in skill.dependencies:
            if dep not in self.loader.skills:
                missing_deps.append(dep)

        if missing_deps:
            return SkillExecutionResult(
                skill_name=skill_name,
                success=False,
                error=f"Missing dependencies: {', '.join(missing_deps)}",
                execution_time=time.perf_counter() - start_time,
            )

        # Execute normally
        return await self.execute(skill_name, query, context)

    def get_skill_info(self, skill_name: str) -> dict[str, Any] | None:
        """Get information about a skill for execution planning.

        Args:
            skill_name: Name of the skill.

        Returns:
            Dictionary with skill information, or None if not found.
        """
        skill = self.loader.skills.get(skill_name)
        if not skill:
            return None

        return {
            "name": skill.name,
            "description": skill.description,
            "version": skill.version,
            "triggers": skill.triggers,
            "tags": skill.tags,
            "dependencies": skill.dependencies,
            "has_instructions": bool(skill.instructions),
            "path": str(skill.path) if skill.path else None,
        }
