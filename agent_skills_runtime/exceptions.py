"""Custom exceptions for the agent-skills-runtime package.

Sprint: 25
"""


class SkillError(Exception):
    """Base exception for skill-related errors."""

    pass


class SkillNotFoundError(SkillError):
    """Raised when a requested skill is not found."""

    def __init__(self, skill_name: str) -> None:
        self.skill_name = skill_name
        super().__init__(f"Skill not found: {skill_name}")


class SkillLoadError(SkillError):
    """Raised when a skill fails to load."""

    def __init__(self, path: str, reason: str) -> None:
        self.path = path
        self.reason = reason
        super().__init__(f"Failed to load skill from {path}: {reason}")


class SkillExecutionError(SkillError):
    """Raised when skill execution fails."""

    def __init__(self, skill_name: str, reason: str) -> None:
        self.skill_name = skill_name
        self.reason = reason
        super().__init__(f"Failed to execute skill '{skill_name}': {reason}")


class SkillValidationFailedError(SkillError):
    """Raised when skill validation fails."""

    def __init__(self, skill_name: str, errors: list[str]) -> None:
        self.skill_name = skill_name
        self.errors = errors
        super().__init__(
            f"Skill '{skill_name}' validation failed: {'; '.join(errors)}"
        )


class SkillDependencyError(SkillError):
    """Raised when skill dependencies are not satisfied."""

    def __init__(self, skill_name: str, missing_deps: list[str]) -> None:
        self.skill_name = skill_name
        self.missing_deps = missing_deps
        super().__init__(
            f"Skill '{skill_name}' has missing dependencies: {', '.join(missing_deps)}"
        )


class SkillTimeoutError(SkillError):
    """Raised when skill execution times out."""

    def __init__(self, skill_name: str, timeout: float) -> None:
        self.skill_name = skill_name
        self.timeout = timeout
        super().__init__(f"Skill '{skill_name}' execution timed out after {timeout}s")
