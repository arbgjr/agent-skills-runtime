"""Skill discovery and loading module.

This module provides the SkillLoader class for discovering and loading
skills from SKILL.md files in configured directories.

Sprint: 25
"""

import logging
from pathlib import Path

import yaml

from .models import SkillMetadata, SkillValidationError

logger = logging.getLogger(__name__)


class SkillLoader:
    """Discovers and loads skills from skill directories.

    The loader scans configured directories for SKILL.md files,
    parses their YAML frontmatter, and creates SkillMetadata objects.

    Example:
        >>> loader = SkillLoader([Path("skills/")])
        >>> skills = loader.discover()
        >>> print(skills.keys())
        dict_keys(['knowledge-search', 'jira-integration'])
    """

    def __init__(
        self,
        skill_dirs: list[Path] | None = None,
        validate_on_load: bool = True,
    ) -> None:
        """Initialize the skill loader.

        Args:
            skill_dirs: List of directories to scan for skills.
            validate_on_load: Whether to validate skills when loading.
        """
        self.skill_dirs = skill_dirs or []
        self.validate_on_load = validate_on_load
        self._skills: dict[str, SkillMetadata] = {}
        self._validation_errors: list[SkillValidationError] = []

    @property
    def skills(self) -> dict[str, SkillMetadata]:
        """Get all loaded skills."""
        return self._skills

    @property
    def validation_errors(self) -> list[SkillValidationError]:
        """Get validation errors from last discovery."""
        return self._validation_errors

    def discover(self) -> dict[str, SkillMetadata]:
        """Discover all skills in configured directories.

        Scans each skill directory for subdirectories containing SKILL.md files.
        Each valid skill is loaded and added to the skills dictionary.

        Returns:
            Dictionary mapping skill names to their metadata.
        """
        self._skills.clear()
        self._validation_errors.clear()

        for skill_dir in self.skill_dirs:
            skill_dir = Path(skill_dir).expanduser()
            if not skill_dir.exists():
                logger.debug(f"Skill directory does not exist: {skill_dir}")
                continue

            if not skill_dir.is_dir():
                logger.warning(f"Skill path is not a directory: {skill_dir}")
                continue

            for skill_path in skill_dir.iterdir():
                if not skill_path.is_dir():
                    continue

                skill_md = skill_path / "SKILL.md"
                if skill_md.exists():
                    skill = self.load_skill(skill_md)
                    if skill and skill.name:
                        if skill.name in self._skills:
                            logger.warning(
                                f"Duplicate skill name '{skill.name}' found at {skill_path}, "
                                f"keeping first from {self._skills[skill.name].path}"
                            )
                        else:
                            self._skills[skill.name] = skill
                            logger.debug(f"Loaded skill: {skill.name} from {skill_path}")

        logger.info(f"Discovered {len(self._skills)} skills")
        return self._skills

    def load_skill(self, skill_md: Path) -> SkillMetadata | None:
        """Load a single skill from a SKILL.md file.

        Parses the YAML frontmatter and extracts skill metadata.
        The markdown content after the frontmatter becomes the instructions.

        Args:
            skill_md: Path to the SKILL.md file.

        Returns:
            SkillMetadata if successfully loaded, None otherwise.
        """
        try:
            content = skill_md.read_text(encoding="utf-8")
        except OSError as e:
            logger.error(f"Failed to read skill file {skill_md}: {e}")
            return None

        # Parse YAML frontmatter (content between --- delimiters)
        if not content.startswith("---"):
            logger.warning(f"Skill file missing frontmatter: {skill_md}")
            if self.validate_on_load:
                self._validation_errors.append(
                    SkillValidationError(
                        skill_path=skill_md,
                        field="frontmatter",
                        message="Missing YAML frontmatter (must start with ---)",
                    )
                )
            return None

        parts = content.split("---", 2)
        if len(parts) < 3:
            logger.warning(f"Invalid frontmatter format in {skill_md}")
            if self.validate_on_load:
                self._validation_errors.append(
                    SkillValidationError(
                        skill_path=skill_md,
                        field="frontmatter",
                        message="Invalid frontmatter format (need opening and closing ---)",
                    )
                )
            return None

        try:
            frontmatter = yaml.safe_load(parts[1])
        except yaml.YAMLError as e:
            logger.error(f"Failed to parse YAML in {skill_md}: {e}")
            if self.validate_on_load:
                self._validation_errors.append(
                    SkillValidationError(
                        skill_path=skill_md,
                        field="frontmatter",
                        message=f"Invalid YAML: {e}",
                    )
                )
            return None

        if not frontmatter:
            frontmatter = {}

        instructions = parts[2].strip()

        # Extract metadata
        skill = SkillMetadata(
            name=frontmatter.get("name", ""),
            description=frontmatter.get("description", ""),
            version=frontmatter.get("version", "1.0.0"),
            triggers=frontmatter.get("triggers", []),
            tags=frontmatter.get("tags", []),
            dependencies=frontmatter.get("dependencies", []),
            instructions=instructions,
            path=skill_md.parent,
            author=frontmatter.get("author", ""),
        )

        # Set resources path if exists
        resources = skill_md.parent / "resources"
        if resources.exists() and resources.is_dir():
            skill.resources_path = resources

        # Validate if enabled
        if self.validate_on_load:
            errors = self._validate_skill(skill, skill_md)
            self._validation_errors.extend(errors)
            if any(e.field == "name" for e in errors):
                return None

        return skill

    def _validate_skill(
        self, skill: SkillMetadata, skill_md: Path
    ) -> list[SkillValidationError]:
        """Validate a skill's metadata.

        Args:
            skill: The skill to validate.
            skill_md: Path to the skill file (for error reporting).

        Returns:
            List of validation errors.
        """
        errors: list[SkillValidationError] = []

        # Name is required
        if not skill.name:
            errors.append(
                SkillValidationError(
                    skill_path=skill_md,
                    field="name",
                    message="Skill name is required",
                )
            )

        # Name should be lowercase with hyphens
        if skill.name and not skill.name.replace("-", "").replace("_", "").isalnum():
            errors.append(
                SkillValidationError(
                    skill_path=skill_md,
                    field="name",
                    message="Skill name should only contain alphanumeric characters, hyphens, and underscores",
                )
            )

        # Triggers are recommended
        if not skill.triggers:
            logger.warning(f"Skill {skill.name} has no triggers defined")

        # Version format check (basic)
        if skill.version and not self._is_valid_version(skill.version):
            errors.append(
                SkillValidationError(
                    skill_path=skill_md,
                    field="version",
                    message=f"Invalid version format: {skill.version} (expected semver like 1.0.0)",
                )
            )

        return errors

    def _is_valid_version(self, version: str) -> bool:
        """Check if version string is valid semver format."""
        parts = version.split(".")
        if len(parts) < 2:
            return False
        return all(part.isdigit() for part in parts[:3] if part)

    def reload(self) -> dict[str, SkillMetadata]:
        """Reload all skills (clear cache and rediscover).

        Returns:
            Dictionary mapping skill names to their metadata.
        """
        return self.discover()

    def add_skill_dir(self, skill_dir: Path) -> None:
        """Add a skill directory to the search path.

        Args:
            skill_dir: Directory to add.
        """
        if skill_dir not in self.skill_dirs:
            self.skill_dirs.append(skill_dir)

    def remove_skill_dir(self, skill_dir: Path) -> bool:
        """Remove a skill directory from the search path.

        Args:
            skill_dir: Directory to remove.

        Returns:
            True if removed, False if not found.
        """
        try:
            self.skill_dirs.remove(skill_dir)
            return True
        except ValueError:
            return False
