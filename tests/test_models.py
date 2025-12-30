"""Tests for the models module."""

from pathlib import Path

import pytest

from agent_skills_runtime import (
    SkillExecutionResult,
    SkillMatch,
    SkillMetadata,
    SkillValidationError,
)


class TestSkillMetadata:
    """Tests for SkillMetadata dataclass."""

    def test_basic_creation(self):
        """Test creating a basic skill metadata."""
        skill = SkillMetadata(
            name="test-skill",
            description="A test skill",
            version="1.0.0",
        )
        assert skill.name == "test-skill"
        assert skill.description == "A test skill"
        assert skill.version == "1.0.0"
        assert skill.triggers == []
        assert skill.tags == []
        assert skill.dependencies == []

    def test_triggers_normalized_to_lowercase(self):
        """Test that triggers are converted to lowercase."""
        skill = SkillMetadata(
            name="test",
            triggers=["JIRA", "Ticket", "BUG"],
        )
        assert skill.triggers == ["jira", "ticket", "bug"]

    def test_tags_normalized_to_lowercase(self):
        """Test that tags are converted to lowercase."""
        skill = SkillMetadata(
            name="test",
            tags=["Productivity", "AUTOMATION"],
        )
        assert skill.tags == ["productivity", "automation"]

    def test_has_resources_without_path(self):
        """Test has_resources returns False when path is None."""
        skill = SkillMetadata(name="test")
        assert skill.has_resources is False

    def test_has_scripts_without_path(self):
        """Test has_scripts returns False when path is None."""
        skill = SkillMetadata(name="test")
        assert skill.has_scripts is False

    def test_has_tools_without_path(self):
        """Test has_tools returns False when path is None."""
        skill = SkillMetadata(name="test")
        assert skill.has_tools is False


class TestSkillMatch:
    """Tests for SkillMatch dataclass."""

    def test_basic_creation(self):
        """Test creating a basic skill match."""
        match = SkillMatch(
            skill_name="jira-integration",
            confidence=0.75,
            matched_triggers=["jira", "ticket"],
        )
        assert match.skill_name == "jira-integration"
        assert match.confidence == 0.75
        assert match.matched_triggers == ["jira", "ticket"]

    def test_confidence_clamped_to_max(self):
        """Test that confidence is clamped to 1.0 maximum."""
        match = SkillMatch(skill_name="test", confidence=1.5)
        assert match.confidence == 1.0

    def test_confidence_clamped_to_min(self):
        """Test that confidence is clamped to 0.0 minimum."""
        match = SkillMatch(skill_name="test", confidence=-0.5)
        assert match.confidence == 0.0

    def test_default_values(self):
        """Test default values for optional fields."""
        match = SkillMatch(skill_name="test")
        assert match.confidence == 0.0
        assert match.matched_triggers == []


class TestSkillExecutionResult:
    """Tests for SkillExecutionResult dataclass."""

    def test_successful_result(self):
        """Test creating a successful execution result."""
        result = SkillExecutionResult(
            skill_name="jira",
            success=True,
            output="Ticket created: PROJ-123",
            execution_time=0.5,
        )
        assert result.skill_name == "jira"
        assert result.success is True
        assert result.output == "Ticket created: PROJ-123"
        assert result.error == ""
        assert result.execution_time == 0.5

    def test_failed_result(self):
        """Test creating a failed execution result."""
        result = SkillExecutionResult(
            skill_name="jira",
            success=False,
            error="Connection timeout",
            execution_time=30.0,
        )
        assert result.success is False
        assert result.error == "Connection timeout"
        assert result.output == ""

    def test_default_values(self):
        """Test default values."""
        result = SkillExecutionResult(skill_name="test")
        assert result.success is True
        assert result.output == ""
        assert result.error == ""
        assert result.execution_time == 0.0


class TestSkillValidationError:
    """Tests for SkillValidationError dataclass."""

    def test_creation(self):
        """Test creating a validation error."""
        from pathlib import Path

        error = SkillValidationError(
            skill_path=Path("/skills/broken-skill/SKILL.md"),
            field="name",
            message="Name is required",
        )
        assert error.skill_path == Path("/skills/broken-skill/SKILL.md")
        assert error.field == "name"
        assert error.message == "Name is required"
