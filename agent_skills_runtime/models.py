"""Data models for Agent Skills Runtime.

This module defines the core data structures used throughout the package.

Sprint: 25
"""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class SkillMetadata:
    """Metadata for a loaded skill.

    Attributes:
        name: Unique skill identifier.
        description: Human-readable description of the skill.
        version: Semantic version string (e.g., "1.0.0").
        triggers: Keywords that activate this skill.
        tags: Categories for organization and filtering.
        dependencies: Names of other skills this skill depends on.
        instructions: The skill instructions (markdown content after frontmatter).
        path: Filesystem path to the skill directory.
        author: Optional author name.
        resources_path: Optional path to resources directory.
    """

    name: str
    description: str = ""
    version: str = "1.0.0"
    triggers: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    instructions: str = ""
    path: Path | None = None
    author: str = ""
    resources_path: Path | None = None

    def __post_init__(self) -> None:
        """Validate and normalize fields after initialization."""
        # Ensure triggers are lowercase for case-insensitive matching
        self.triggers = [t.lower() for t in self.triggers]
        # Ensure tags are lowercase for consistency
        self.tags = [t.lower() for t in self.tags]

    @property
    def has_resources(self) -> bool:
        """Check if skill has a resources directory."""
        if self.path is None:
            return False
        resources = self.path / "resources"
        return resources.exists() and resources.is_dir()

    @property
    def has_scripts(self) -> bool:
        """Check if skill has a scripts directory."""
        if self.path is None:
            return False
        scripts = self.path / "scripts"
        return scripts.exists() and scripts.is_dir()

    @property
    def has_tools(self) -> bool:
        """Check if skill has a tools directory."""
        if self.path is None:
            return False
        tools = self.path / "tools"
        return tools.exists() and tools.is_dir()


@dataclass
class SkillMatch:
    """Result of routing a query to a skill.

    Attributes:
        skill_name: Name of the matched skill.
        confidence: Confidence score (0.0 to 1.0) based on trigger matches.
        matched_triggers: List of triggers that matched the query.
    """

    skill_name: str
    confidence: float = 0.0
    matched_triggers: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Validate confidence is in valid range."""
        self.confidence = max(0.0, min(1.0, self.confidence))


@dataclass
class SkillExecutionResult:
    """Result of executing a skill.

    Attributes:
        skill_name: Name of the executed skill.
        success: Whether execution was successful.
        output: The generated output (response from LLM).
        error: Error message if execution failed.
        execution_time: Execution time in seconds.
    """

    skill_name: str
    success: bool = True
    output: str = ""
    error: str = ""
    execution_time: float = 0.0


@dataclass
class SkillValidationError:
    """Validation error for a skill.

    Attributes:
        skill_path: Path to the skill file that failed validation.
        field: The field that failed validation.
        message: Description of the validation error.
    """

    skill_path: Path
    field: str
    message: str
