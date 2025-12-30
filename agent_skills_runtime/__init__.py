"""Agent Skills Runtime - Anthropic Agent Skills format implementation.

This package provides a framework-agnostic runtime for discovering,
routing, and executing skills in the Anthropic Agent Skills format.

Skills coexist with existing Python agents - they are an ADDITIONAL
capability layer, not a replacement.

Sprint: 25

Example:
    >>> from agent_skills_runtime import SkillLoader, SkillRouter, SkillExecutor
    >>> from pathlib import Path
    >>>
    >>> # Discover skills
    >>> loader = SkillLoader([Path("skills/")])
    >>> loader.discover()
    >>>
    >>> # Route queries
    >>> router = SkillRouter(loader)
    >>> matches = router.route("Create a Jira ticket for the bug")
    >>>
    >>> # Execute best match
    >>> executor = SkillExecutor(loader, llm_provider)
    >>> result = await executor.execute(matches[0].skill_name, query)
"""

from .exceptions import (
    SkillDependencyError,
    SkillError,
    SkillExecutionError,
    SkillLoadError,
    SkillNotFoundError,
    SkillTimeoutError,
    SkillValidationFailedError,
)
from .executor import SkillExecutor
from .loader import SkillLoader
from .models import (
    SkillExecutionResult,
    SkillMatch,
    SkillMetadata,
    SkillValidationError,
)
from .protocols import (
    LLMProvider,
    SkillExecutorProtocol,
    SkillLoaderProtocol,
    SkillRegistryProtocol,
    SkillRouterProtocol,
)
from .registry import SkillRegistry
from .router import SkillRouter

__version__ = "1.0.0"

__all__ = [
    # Version
    "__version__",
    # Core classes
    "SkillLoader",
    "SkillRouter",
    "SkillExecutor",
    "SkillRegistry",
    # Models
    "SkillMetadata",
    "SkillMatch",
    "SkillExecutionResult",
    "SkillValidationError",
    # Protocols
    "LLMProvider",
    "SkillLoaderProtocol",
    "SkillRouterProtocol",
    "SkillExecutorProtocol",
    "SkillRegistryProtocol",
    # Exceptions
    "SkillError",
    "SkillNotFoundError",
    "SkillLoadError",
    "SkillExecutionError",
    "SkillValidationFailedError",
    "SkillDependencyError",
    "SkillTimeoutError",
]
