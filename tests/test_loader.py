"""Tests for the loader module."""

import tempfile
from pathlib import Path

import pytest

from agent_skills_runtime import SkillLoader, SkillMetadata


class TestSkillLoader:
    """Tests for SkillLoader class."""

    def test_init_with_paths(self, temp_skills_dir: Path):
        """Test initializing loader with skill paths."""
        loader = SkillLoader([temp_skills_dir])
        assert len(loader.skill_dirs) == 1
        assert temp_skills_dir in loader.skill_dirs
        assert len(loader.skills) == 0  # Not discovered yet

    def test_init_with_multiple_paths(self):
        """Test initializing loader with multiple paths."""
        with tempfile.TemporaryDirectory() as dir1, tempfile.TemporaryDirectory() as dir2:
            loader = SkillLoader([Path(dir1), Path(dir2)])
            assert len(loader.skill_dirs) == 2

    def test_discover_finds_all_skills(self, temp_skills_dir: Path):
        """Test that discover finds all valid skills."""
        loader = SkillLoader([temp_skills_dir])
        skills = loader.discover()

        assert len(skills) == 3
        assert "jira-integration" in skills
        assert "confluence-docs" in skills
        assert "code-review" in skills

    def test_discover_parses_metadata(self, loaded_loader: SkillLoader):
        """Test that metadata is correctly parsed."""
        jira = loaded_loader.skills["jira-integration"]

        assert jira.name == "jira-integration"
        assert jira.description == "Create and manage Jira tickets"
        assert jira.version == "1.0.0"
        assert "jira" in jira.triggers
        assert "ticket" in jira.triggers
        assert "productivity" in jira.tags
        assert jira.author == "Deep-Thought Team"

    def test_discover_parses_instructions(self, loaded_loader: SkillLoader):
        """Test that instructions are extracted from markdown content."""
        jira = loaded_loader.skills["jira-integration"]

        assert "# Jira Integration Skill" in jira.instructions
        assert "Create new tickets" in jira.instructions

    def test_discover_parses_dependencies(self, loaded_loader: SkillLoader):
        """Test that dependencies are correctly parsed."""
        confluence = loaded_loader.skills["confluence-docs"]
        assert "jira-integration" in confluence.dependencies

    def test_discover_sets_path(self, loaded_loader: SkillLoader, temp_skills_dir: Path):
        """Test that skill path is set correctly."""
        jira = loaded_loader.skills["jira-integration"]
        assert jira.path is not None
        assert jira.path.parent == temp_skills_dir

    def test_load_skill_returns_skill(self, temp_skills_dir: Path):
        """Test loading a single skill."""
        loader = SkillLoader([temp_skills_dir])
        skill_md = temp_skills_dir / "jira-integration" / "SKILL.md"

        skill = loader.load_skill(skill_md)

        assert skill is not None
        assert skill.name == "jira-integration"

    def test_load_skill_nonexistent_returns_none(self, temp_skills_dir: Path):
        """Test loading a nonexistent skill returns None."""
        loader = SkillLoader([temp_skills_dir])
        skill_md = temp_skills_dir / "nonexistent" / "SKILL.md"

        skill = loader.load_skill(skill_md)
        assert skill is None

    def test_reload_updates_skills(self, temp_skills_dir: Path):
        """Test that reload refreshes skill cache."""
        loader = SkillLoader([temp_skills_dir])
        loader.discover()

        # Modify a skill
        skill_file = temp_skills_dir / "jira-integration" / "SKILL.md"
        content = skill_file.read_text()
        new_content = content.replace("version: 1.0.0", "version: 2.0.0")
        skill_file.write_text(new_content)

        # Reload
        loader.reload()

        # Verify update
        jira = loader.skills["jira-integration"]
        assert jira.version == "2.0.0"

    def test_empty_directory(self):
        """Test loading from empty directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            loader = SkillLoader([Path(tmpdir)])
            skills = loader.discover()
            assert len(skills) == 0

    def test_nonexistent_directory(self):
        """Test loading from nonexistent directory."""
        loader = SkillLoader([Path("/nonexistent/path")])
        skills = loader.discover()
        assert len(skills) == 0

    def test_invalid_yaml_skipped(self, invalid_skills_dir: Path):
        """Test that skills with invalid YAML are skipped."""
        loader = SkillLoader([invalid_skills_dir], validate_on_load=False)
        skills = loader.discover()

        # Should skip invalid-yaml due to parse error
        assert "invalid-yaml" not in skills

    def test_missing_name_not_added(self, invalid_skills_dir: Path):
        """Test that skills with missing name are not added."""
        loader = SkillLoader([invalid_skills_dir], validate_on_load=False)
        skills = loader.discover()

        # missing-name should NOT be in skills (empty name is filtered out)
        # The loader only adds skills with non-empty names
        assert "missing-name" not in skills

    def test_empty_file_skipped(self, invalid_skills_dir: Path):
        """Test that empty skill files are skipped."""
        loader = SkillLoader([invalid_skills_dir], validate_on_load=False)
        skills = loader.discover()

        assert "empty-skill" not in skills

    def test_add_skill_dir(self):
        """Test adding a skill directory."""
        loader = SkillLoader([])
        with tempfile.TemporaryDirectory() as tmpdir:
            new_dir = Path(tmpdir)
            loader.add_skill_dir(new_dir)
            assert new_dir in loader.skill_dirs

    def test_remove_skill_dir(self):
        """Test removing a skill directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            skill_dir = Path(tmpdir)
            loader = SkillLoader([skill_dir])

            result = loader.remove_skill_dir(skill_dir)

            assert result is True
            assert skill_dir not in loader.skill_dirs

    def test_remove_nonexistent_skill_dir(self):
        """Test removing nonexistent skill directory."""
        loader = SkillLoader([])
        result = loader.remove_skill_dir(Path("/nonexistent"))
        assert result is False

    def test_skills_property_returns_same_dict(self, loaded_loader: SkillLoader):
        """Test that skills property returns the internal dict."""
        skills1 = loaded_loader.skills
        skills2 = loaded_loader.skills

        # Should be the same object (internal dict)
        assert skills1 is skills2


class TestSkillLoaderValidation:
    """Tests for SkillLoader validation."""

    def test_validate_enabled_by_default(self):
        """Test that validation is enabled by default."""
        loader = SkillLoader([])
        assert loader.validate_on_load is True

    def test_validate_can_be_disabled(self):
        """Test that validation can be disabled."""
        loader = SkillLoader([], validate_on_load=False)
        assert loader.validate_on_load is False

    def test_validation_errors_collected(self, invalid_skills_dir: Path):
        """Test that validation errors are collected."""
        loader = SkillLoader([invalid_skills_dir], validate_on_load=True)
        loader.discover()

        # Should have validation errors
        assert len(loader.validation_errors) > 0
