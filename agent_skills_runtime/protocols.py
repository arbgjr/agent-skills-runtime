"""Protocol definitions for Agent Skills Runtime.

This module defines the protocols (interfaces) for dependency injection,
allowing consumers to provide their own implementations of LLM providers
and other services.

Sprint: 25
"""

from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol, runtime_checkable

if TYPE_CHECKING:
    from .models import SkillMatch, SkillMetadata


@runtime_checkable
class LLMProvider(Protocol):
    """Protocol for LLM integration - injected by consumer.

    This protocol defines the interface that LLM providers must implement
    to be used with the SkillExecutor. The consumer (e.g., Deep-Thought)
    provides the concrete implementation.
    """

    async def generate(self, prompt: str, **kwargs: Any) -> str:
        """Generate a response from the LLM.

        Args:
            prompt: The prompt to send to the LLM.
            **kwargs: Additional arguments (temperature, max_tokens, etc.)

        Returns:
            The generated response string.
        """
        ...


@runtime_checkable
class SkillLoaderProtocol(Protocol):
    """Protocol for skill discovery and loading."""

    @property
    def skills(self) -> dict[str, "SkillMetadata"]:
        """Get all loaded skills."""
        ...

    def discover(self) -> dict[str, "SkillMetadata"]:
        """Discover all skills in configured directories.

        Returns:
            Dictionary mapping skill names to their metadata.
        """
        ...

    def load_skill(self, skill_path: Path) -> "SkillMetadata | None":
        """Load a single skill from a SKILL.md file.

        Args:
            skill_path: Path to the SKILL.md file.

        Returns:
            SkillMetadata if successfully loaded, None otherwise.
        """
        ...

    def reload(self) -> dict[str, "SkillMetadata"]:
        """Reload all skills (clear cache and rediscover).

        Returns:
            Dictionary mapping skill names to their metadata.
        """
        ...


@runtime_checkable
class SkillRouterProtocol(Protocol):
    """Protocol for skill routing based on query triggers."""

    def route(self, query: str) -> list["SkillMatch"]:
        """Find all matching skills for a query.

        Args:
            query: The user query to route.

        Returns:
            List of SkillMatch objects sorted by confidence (descending).
        """
        ...

    def get_best_match(self, query: str) -> "SkillMatch | None":
        """Get the best matching skill for a query.

        Args:
            query: The user query to route.

        Returns:
            The highest confidence SkillMatch, or None if no match.
        """
        ...

    def rebuild_index(self) -> None:
        """Rebuild the trigger-to-skill inverted index."""
        ...


@runtime_checkable
class SkillExecutorProtocol(Protocol):
    """Protocol for skill execution with LLM context."""

    async def execute(
        self,
        skill_name: str,
        query: str,
        context: dict[str, Any] | None = None,
    ) -> str:
        """Execute a skill with the given query.

        Args:
            skill_name: Name of the skill to execute.
            query: The user query.
            context: Optional additional context.

        Returns:
            The skill execution response.

        Raises:
            ValueError: If skill not found.
            TimeoutError: If execution times out.
        """
        ...


@runtime_checkable
class SkillRegistryProtocol(Protocol):
    """Protocol for skill registration management."""

    def register(self, skill: "SkillMetadata") -> None:
        """Register a skill.

        Args:
            skill: The skill metadata to register.
        """
        ...

    def unregister(self, skill_name: str) -> bool:
        """Unregister a skill by name.

        Args:
            skill_name: Name of the skill to unregister.

        Returns:
            True if skill was unregistered, False if not found.
        """
        ...

    def get(self, skill_name: str) -> "SkillMetadata | None":
        """Get a skill by name.

        Args:
            skill_name: Name of the skill to retrieve.

        Returns:
            SkillMetadata if found, None otherwise.
        """
        ...

    def list_all(self) -> list["SkillMetadata"]:
        """List all registered skills.

        Returns:
            List of all registered SkillMetadata objects.
        """
        ...

    def find_by_tag(self, tag: str) -> list["SkillMetadata"]:
        """Find skills by tag.

        Args:
            tag: Tag to search for.

        Returns:
            List of skills with the given tag.
        """
        ...
