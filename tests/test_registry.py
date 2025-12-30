"""Tests for the registry module."""

import pytest

from agent_skills_runtime import SkillMetadata, SkillRegistry, SkillValidationError


class TestSkillRegistry:
    """Tests for SkillRegistry class."""

    def test_init_default(self):
        """Test default initialization."""
        registry = SkillRegistry()
        assert len(registry) == 0
        assert registry._validate_on_register is True

    def test_init_disable_validation(self):
        """Test initialization with validation disabled."""
        registry = SkillRegistry(validate_on_register=False)
        assert registry._validate_on_register is False

    def test_register_skill(self, sample_skill: SkillMetadata):
        """Test registering a skill."""
        registry = SkillRegistry()
        registry.register(sample_skill)

        assert len(registry) == 1
        assert "sample-skill" in registry
        assert registry.get("sample-skill") == sample_skill

    def test_register_invalid_skill_raises(self):
        """Test registering invalid skill raises ValueError."""
        registry = SkillRegistry()
        invalid_skill = SkillMetadata(name="")  # Empty name

        with pytest.raises(ValueError) as exc_info:
            registry.register(invalid_skill)

        assert "invalid skill" in str(exc_info.value).lower()

    def test_register_invalid_name_chars(self):
        """Test registering skill with invalid name characters."""
        registry = SkillRegistry()
        skill = SkillMetadata(name="invalid name!")  # Space and exclamation

        with pytest.raises(ValueError):
            registry.register(skill)

    def test_register_valid_name_with_hyphens(self):
        """Test registering skill with hyphens in name."""
        registry = SkillRegistry()
        skill = SkillMetadata(name="my-skill-name")
        registry.register(skill)

        assert "my-skill-name" in registry

    def test_register_valid_name_with_underscores(self):
        """Test registering skill with underscores in name."""
        registry = SkillRegistry()
        skill = SkillMetadata(name="my_skill_name")
        registry.register(skill)

        assert "my_skill_name" in registry

    def test_unregister_skill(self, sample_skill: SkillMetadata):
        """Test unregistering a skill."""
        registry = SkillRegistry()
        registry.register(sample_skill)

        result = registry.unregister("sample-skill")

        assert result is True
        assert "sample-skill" not in registry
        assert len(registry) == 0

    def test_unregister_nonexistent(self):
        """Test unregistering nonexistent skill."""
        registry = SkillRegistry()
        result = registry.unregister("nonexistent")
        assert result is False

    def test_get_skill(self, sample_skill: SkillMetadata):
        """Test getting a registered skill."""
        registry = SkillRegistry()
        registry.register(sample_skill)

        skill = registry.get("sample-skill")
        assert skill == sample_skill

    def test_get_nonexistent(self):
        """Test getting nonexistent skill returns None."""
        registry = SkillRegistry()
        skill = registry.get("nonexistent")
        assert skill is None

    def test_has_skill(self, sample_skill: SkillMetadata):
        """Test checking if skill exists."""
        registry = SkillRegistry()
        registry.register(sample_skill)

        assert registry.has("sample-skill") is True
        assert registry.has("nonexistent") is False

    def test_list_skills(self):
        """Test listing all skill names."""
        registry = SkillRegistry()
        registry.register(SkillMetadata(name="skill-a"))
        registry.register(SkillMetadata(name="skill-b"))
        registry.register(SkillMetadata(name="skill-c"))

        names = registry.list_skills()

        assert names == ["skill-a", "skill-b", "skill-c"]  # Sorted

    def test_find_by_tag(self):
        """Test finding skills by tag."""
        registry = SkillRegistry()
        registry.register(SkillMetadata(name="s1", tags=["web", "api"]))
        registry.register(SkillMetadata(name="s2", tags=["web", "ui"]))
        registry.register(SkillMetadata(name="s3", tags=["cli"]))

        web_skills = registry.find_by_tag("web")

        assert len(web_skills) == 2
        names = [s.name for s in web_skills]
        assert "s1" in names
        assert "s2" in names

    def test_find_by_tag_case_insensitive(self):
        """Test find_by_tag is case-insensitive."""
        registry = SkillRegistry()
        registry.register(SkillMetadata(name="s1", tags=["Web"]))

        skills = registry.find_by_tag("WEB")
        assert len(skills) == 1

    def test_find_by_trigger(self):
        """Test finding skills by trigger."""
        registry = SkillRegistry()
        registry.register(SkillMetadata(name="s1", triggers=["jira", "ticket"]))
        registry.register(SkillMetadata(name="s2", triggers=["jira", "sprint"]))
        registry.register(SkillMetadata(name="s3", triggers=["github"]))

        jira_skills = registry.find_by_trigger("jira")

        assert len(jira_skills) == 2
        names = [s.name for s in jira_skills]
        assert "s1" in names
        assert "s2" in names

    def test_clear(self):
        """Test clearing all skills."""
        registry = SkillRegistry()
        registry.register(SkillMetadata(name="s1"))
        registry.register(SkillMetadata(name="s2"))

        count = registry.clear()

        assert count == 2
        assert len(registry) == 0

    def test_bulk_register_success(self):
        """Test bulk registering multiple skills."""
        registry = SkillRegistry()
        skills = [
            SkillMetadata(name="s1"),
            SkillMetadata(name="s2"),
            SkillMetadata(name="s3"),
        ]

        success_count, failures = registry.bulk_register(skills)

        assert success_count == 3
        assert failures == []
        assert len(registry) == 3

    def test_bulk_register_skip_invalid(self):
        """Test bulk register skips invalid when skip_invalid=True."""
        registry = SkillRegistry()
        skills = [
            SkillMetadata(name="valid-skill"),
            SkillMetadata(name=""),  # Invalid
            SkillMetadata(name="another-valid"),
        ]

        success_count, failures = registry.bulk_register(skills, skip_invalid=True)

        assert success_count == 2
        assert len(failures) == 1
        assert failures[0][0] == ""  # Invalid skill name

    def test_bulk_register_raises_on_invalid(self):
        """Test bulk register raises on invalid when skip_invalid=False."""
        registry = SkillRegistry()
        skills = [
            SkillMetadata(name="valid-skill"),
            SkillMetadata(name=""),  # Invalid
        ]

        with pytest.raises(ValueError):
            registry.bulk_register(skills, skip_invalid=False)

    def test_skills_property_returns_copy(self):
        """Test skills property returns a copy."""
        registry = SkillRegistry()
        registry.register(SkillMetadata(name="s1"))

        skills = registry.skills
        skills["s2"] = SkillMetadata(name="s2")

        assert "s2" not in registry

    def test_len(self):
        """Test __len__ returns skill count."""
        registry = SkillRegistry()
        assert len(registry) == 0

        registry.register(SkillMetadata(name="s1"))
        assert len(registry) == 1

    def test_iter(self):
        """Test __iter__ iterates over skills."""
        registry = SkillRegistry()
        registry.register(SkillMetadata(name="s1"))
        registry.register(SkillMetadata(name="s2"))

        names = [s.name for s in registry]
        assert "s1" in names
        assert "s2" in names

    def test_contains(self):
        """Test __contains__ for 'in' operator."""
        registry = SkillRegistry()
        registry.register(SkillMetadata(name="s1"))

        assert "s1" in registry
        assert "s2" not in registry

    def test_get_stats(self):
        """Test get_stats returns registry statistics."""
        registry = SkillRegistry()
        registry.register(SkillMetadata(
            name="s1",
            tags=["web", "api"],
            triggers=["create", "new"],
            dependencies=["s2"],
        ))
        registry.register(SkillMetadata(
            name="s2",
            tags=["web"],
            triggers=["update"],
        ))

        stats = registry.get_stats()

        assert stats["total_skills"] == 2
        assert stats["unique_tags"] == 2  # web, api
        assert stats["unique_triggers"] == 3  # create, new, update
        assert stats["skills_with_dependencies"] == 1
        assert sorted(stats["skill_names"]) == ["s1", "s2"]


class TestRegistryListeners:
    """Tests for registry listener functionality."""

    def test_add_listener(self, sample_skill: SkillMetadata):
        """Test listener is called on register."""
        registry = SkillRegistry()
        events = []

        def listener(name, skill):
            events.append((name, skill))

        registry.add_listener(listener)
        registry.register(sample_skill)

        assert len(events) == 1
        assert events[0][0] == "sample-skill"
        assert events[0][1] == sample_skill

    def test_listener_on_unregister(self, sample_skill: SkillMetadata):
        """Test listener is called on unregister with None."""
        registry = SkillRegistry()
        events = []

        def listener(name, skill):
            events.append((name, skill))

        registry.add_listener(listener)
        registry.register(sample_skill)
        registry.unregister("sample-skill")

        assert len(events) == 2
        assert events[1][0] == "sample-skill"
        assert events[1][1] is None

    def test_remove_listener(self, sample_skill: SkillMetadata):
        """Test removing a listener."""
        registry = SkillRegistry()
        events = []

        def listener(name, skill):
            events.append(name)

        registry.add_listener(listener)
        registry.remove_listener(listener)
        registry.register(sample_skill)

        assert len(events) == 0

    def test_remove_nonexistent_listener(self):
        """Test removing nonexistent listener returns False."""
        registry = SkillRegistry()

        def listener(name, skill):
            pass

        result = registry.remove_listener(listener)
        assert result is False


class TestCustomValidators:
    """Tests for custom validator functionality."""

    def test_add_custom_validator(self):
        """Test adding a custom validator."""
        from pathlib import Path

        registry = SkillRegistry()

        def require_description(skill: SkillMetadata) -> list[SkillValidationError]:
            if not skill.description:
                return [SkillValidationError(
                    skill_path=skill.path or Path(f"<runtime>/{skill.name}"),
                    field="description",
                    message="Description is required",
                )]
            return []

        registry.add_validator(require_description)

        # Should fail with our custom validator
        with pytest.raises(ValueError) as exc_info:
            registry.register(SkillMetadata(name="no-desc"))

        assert "description is required" in str(exc_info.value).lower()

    def test_custom_validator_passes(self):
        """Test custom validator allows valid skill."""
        from pathlib import Path

        registry = SkillRegistry()

        def require_description(skill: SkillMetadata) -> list[SkillValidationError]:
            if not skill.description:
                return [SkillValidationError(
                    skill_path=skill.path or Path(f"<runtime>/{skill.name}"),
                    field="description",
                    message="Description is required",
                )]
            return []

        registry.add_validator(require_description)

        # Should pass with description
        registry.register(SkillMetadata(name="has-desc", description="A description"))
        assert "has-desc" in registry
