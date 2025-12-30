"""Skill registry module.

This module provides the SkillRegistry class for managing skill
registration and discovery at runtime.

Sprint: 25
"""

import logging
from collections.abc import Iterator
from typing import Callable

from .models import SkillMetadata, SkillValidationError

logger = logging.getLogger(__name__)


class SkillRegistry:
    """Manages skill registration and provides access to skills.

    The registry acts as a central catalog of available skills,
    supporting runtime registration, unregistration, and querying.
    It can optionally validate skills on registration.

    Example:
        >>> registry = SkillRegistry()
        >>> skill = SkillMetadata(name="jira", description="Jira integration")
        >>> registry.register(skill)
        >>> found = registry.get("jira")
        >>> print(found.description)
        'Jira integration'
    """

    def __init__(
        self,
        validate_on_register: bool = True,
        validators: list[Callable[[SkillMetadata], list[SkillValidationError]]] | None = None,
    ) -> None:
        """Initialize the skill registry.

        Args:
            validate_on_register: Whether to validate skills on registration.
            validators: Optional list of custom validators.
        """
        self._skills: dict[str, SkillMetadata] = {}
        self._validate_on_register = validate_on_register
        self._validators = validators or []
        self._listeners: list[Callable[[str, SkillMetadata | None], None]] = []

    @property
    def skills(self) -> dict[str, SkillMetadata]:
        """Get all registered skills as a read-only view."""
        return dict(self._skills)

    def register(self, skill: SkillMetadata) -> None:
        """Register a skill in the registry.

        Args:
            skill: The skill metadata to register.

        Raises:
            ValueError: If skill is invalid and validation is enabled.
        """
        if self._validate_on_register:
            errors = self._validate_skill(skill)
            if errors:
                error_msgs = "; ".join(e.message for e in errors)
                raise ValueError(f"Invalid skill '{skill.name}': {error_msgs}")

        self._skills[skill.name] = skill
        logger.info(f"Registered skill: {skill.name} v{skill.version}")

        # Notify listeners
        for listener in self._listeners:
            try:
                listener(skill.name, skill)
            except Exception as e:
                logger.warning(f"Listener error during register: {e}")

    def unregister(self, skill_name: str) -> bool:
        """Unregister a skill from the registry.

        Args:
            skill_name: Name of the skill to unregister.

        Returns:
            True if skill was unregistered, False if not found.
        """
        if skill_name not in self._skills:
            return False

        del self._skills[skill_name]
        logger.info(f"Unregistered skill: {skill_name}")

        # Notify listeners
        for listener in self._listeners:
            try:
                listener(skill_name, None)
            except Exception as e:
                logger.warning(f"Listener error during unregister: {e}")

        return True

    def get(self, skill_name: str) -> SkillMetadata | None:
        """Get a skill by name.

        Args:
            skill_name: Name of the skill to retrieve.

        Returns:
            The skill metadata, or None if not found.
        """
        return self._skills.get(skill_name)

    def has(self, skill_name: str) -> bool:
        """Check if a skill is registered.

        Args:
            skill_name: Name of the skill to check.

        Returns:
            True if skill is registered.
        """
        return skill_name in self._skills

    def list_skills(self) -> list[str]:
        """Get a list of all registered skill names.

        Returns:
            List of skill names, sorted alphabetically.
        """
        return sorted(self._skills.keys())

    def find_by_tag(self, tag: str) -> list[SkillMetadata]:
        """Find all skills with a specific tag.

        Args:
            tag: The tag to search for (case-insensitive).

        Returns:
            List of skills with the given tag.
        """
        tag_lower = tag.lower()
        return [
            skill
            for skill in self._skills.values()
            if tag_lower in [t.lower() for t in skill.tags]
        ]

    def find_by_trigger(self, trigger: str) -> list[SkillMetadata]:
        """Find all skills with a specific trigger.

        Args:
            trigger: The trigger to search for (case-insensitive).

        Returns:
            List of skills with the given trigger.
        """
        trigger_lower = trigger.lower()
        return [
            skill
            for skill in self._skills.values()
            if trigger_lower in skill.triggers
        ]

    def clear(self) -> int:
        """Remove all skills from the registry.

        Returns:
            Number of skills that were removed.
        """
        count = len(self._skills)
        self._skills.clear()
        logger.info(f"Cleared {count} skills from registry")
        return count

    def bulk_register(
        self,
        skills: list[SkillMetadata],
        skip_invalid: bool = False,
    ) -> tuple[int, list[tuple[str, str]]]:
        """Register multiple skills at once.

        Args:
            skills: List of skills to register.
            skip_invalid: If True, skip invalid skills instead of raising.

        Returns:
            Tuple of (success_count, list of (skill_name, error) for failures).
        """
        success_count = 0
        failures: list[tuple[str, str]] = []

        for skill in skills:
            try:
                self.register(skill)
                success_count += 1
            except ValueError as e:
                if skip_invalid:
                    failures.append((skill.name, str(e)))
                    logger.warning(f"Skipped invalid skill: {skill.name}")
                else:
                    raise

        return success_count, failures

    def add_listener(
        self,
        listener: Callable[[str, SkillMetadata | None], None],
    ) -> None:
        """Add a listener for registration/unregistration events.

        The listener is called with (skill_name, skill_metadata) on register,
        or (skill_name, None) on unregister.

        Args:
            listener: Callback function to add.
        """
        self._listeners.append(listener)

    def remove_listener(
        self,
        listener: Callable[[str, SkillMetadata | None], None],
    ) -> bool:
        """Remove a previously added listener.

        Args:
            listener: The listener to remove.

        Returns:
            True if listener was removed, False if not found.
        """
        try:
            self._listeners.remove(listener)
            return True
        except ValueError:
            return False

    def add_validator(
        self,
        validator: Callable[[SkillMetadata], list[SkillValidationError]],
    ) -> None:
        """Add a custom validator for skill registration.

        Args:
            validator: Function that takes SkillMetadata and returns errors.
        """
        self._validators.append(validator)

    def _validate_skill(self, skill: SkillMetadata) -> list[SkillValidationError]:
        """Validate a skill using built-in and custom validators.

        Args:
            skill: The skill to validate.

        Returns:
            List of validation errors (empty if valid).
        """
        errors: list[SkillValidationError] = []

        # Use skill path if available, otherwise create placeholder
        from pathlib import Path
        skill_path = skill.path or Path(f"<runtime>/{skill.name or 'unknown'}")

        # Built-in validations
        if not skill.name:
            errors.append(SkillValidationError(
                skill_path=skill_path,
                field="name",
                message="Skill name is required",
            ))
        elif not skill.name.replace("-", "").replace("_", "").isalnum():
            errors.append(SkillValidationError(
                skill_path=skill_path,
                field="name",
                message="Skill name must be alphanumeric (hyphens and underscores allowed)",
            ))

        # Check for duplicate triggers across skills
        existing_triggers = set()
        for existing_skill in self._skills.values():
            existing_triggers.update(existing_skill.triggers)

        duplicate_triggers = set(skill.triggers) & existing_triggers
        if duplicate_triggers:
            # This is a warning, not an error - triggers can be shared
            logger.debug(
                f"Skill '{skill.name}' has triggers shared with other skills: "
                f"{duplicate_triggers}"
            )

        # Run custom validators
        for validator in self._validators:
            try:
                custom_errors = validator(skill)
                errors.extend(custom_errors)
            except Exception as e:
                logger.warning(f"Custom validator error: {e}")

        return errors

    def __len__(self) -> int:
        """Return the number of registered skills."""
        return len(self._skills)

    def __iter__(self) -> Iterator[SkillMetadata]:
        """Iterate over registered skills."""
        return iter(self._skills.values())

    def __contains__(self, skill_name: str) -> bool:
        """Check if a skill is registered using 'in' operator."""
        return skill_name in self._skills

    def get_stats(self) -> dict[str, int | list[str]]:
        """Get statistics about the registry.

        Returns:
            Dictionary with registry statistics.
        """
        all_tags: set[str] = set()
        all_triggers: set[str] = set()
        skills_with_deps = 0

        for skill in self._skills.values():
            all_tags.update(skill.tags)
            all_triggers.update(skill.triggers)
            if skill.dependencies:
                skills_with_deps += 1

        return {
            "total_skills": len(self._skills),
            "unique_tags": len(all_tags),
            "unique_triggers": len(all_triggers),
            "skills_with_dependencies": skills_with_deps,
            "skill_names": sorted(self._skills.keys()),
        }
