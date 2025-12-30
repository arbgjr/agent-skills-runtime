"""Shared test fixtures for agent-skills-runtime tests."""

import tempfile
from pathlib import Path
from typing import Any

import pytest

from agent_skills_runtime import SkillLoader, SkillMetadata


class MockLLMProvider:
    """Mock LLM provider for testing."""

    def __init__(self, response: str = "Mock response") -> None:
        self.response = response
        self.calls: list[str] = []

    async def generate(self, prompt: str, **kwargs: Any) -> str:
        """Record the call and return mock response."""
        self.calls.append(prompt)
        return self.response


@pytest.fixture
def mock_llm():
    """Create a mock LLM provider."""
    return MockLLMProvider()


@pytest.fixture
def temp_skills_dir():
    """Create a temporary directory with sample skills."""
    with tempfile.TemporaryDirectory() as tmpdir:
        skills_path = Path(tmpdir)

        # Create jira-integration skill
        jira_skill = skills_path / "jira-integration"
        jira_skill.mkdir()
        (jira_skill / "SKILL.md").write_text("""---
name: jira-integration
description: Create and manage Jira tickets
version: 1.0.0
triggers:
  - jira
  - ticket
  - issue
  - bug
  - story
tags:
  - productivity
  - project-management
dependencies: []
author: Deep-Thought Team
---

# Jira Integration Skill

You are a Jira expert. Help users create and manage Jira tickets.

## Capabilities

- Create new tickets (bugs, stories, tasks)
- Update existing tickets
- Search for tickets
- Manage sprints and boards

## Guidelines

1. Always confirm ticket details before creating
2. Use appropriate issue types
3. Include acceptance criteria for stories
""")

        # Create confluence-docs skill
        confluence_skill = skills_path / "confluence-docs"
        confluence_skill.mkdir()
        (confluence_skill / "SKILL.md").write_text("""---
name: confluence-docs
description: Search and create Confluence documentation
version: 1.2.0
triggers:
  - confluence
  - documentation
  - docs
  - wiki
tags:
  - documentation
  - knowledge-base
dependencies:
  - jira-integration
author: Deep-Thought Team
---

# Confluence Documentation Skill

You help users work with Confluence documentation.

## Capabilities

- Search existing documentation
- Create new pages
- Update content
- Manage spaces
""")

        # Create code-review skill
        code_review_skill = skills_path / "code-review"
        code_review_skill.mkdir()
        (code_review_skill / "SKILL.md").write_text("""---
name: code-review
description: Perform code reviews with best practices
version: 2.0.0
triggers:
  - review
  - code review
  - pr
  - pull request
tags:
  - development
  - quality
dependencies: []
---

# Code Review Skill

Provide thorough code reviews following best practices.
""")

        yield skills_path


@pytest.fixture
def loaded_loader(temp_skills_dir: Path) -> SkillLoader:
    """Create a SkillLoader with discovered skills."""
    loader = SkillLoader([temp_skills_dir])
    loader.discover()
    return loader


@pytest.fixture
def sample_skill() -> SkillMetadata:
    """Create a sample skill metadata."""
    return SkillMetadata(
        name="sample-skill",
        description="A sample skill for testing",
        version="1.0.0",
        triggers=["sample", "test", "example"],
        tags=["testing"],
        dependencies=[],
        instructions="You are a sample skill for testing purposes.",
    )


@pytest.fixture
def invalid_skills_dir():
    """Create a directory with invalid skill files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        skills_path = Path(tmpdir)

        # Create skill with invalid YAML
        invalid_yaml = skills_path / "invalid-yaml"
        invalid_yaml.mkdir()
        (invalid_yaml / "SKILL.md").write_text("""---
name: invalid
triggers: [unclosed
---

Invalid YAML content
""")

        # Create skill with missing name
        missing_name = skills_path / "missing-name"
        missing_name.mkdir()
        (missing_name / "SKILL.md").write_text("""---
description: Missing name field
triggers:
  - test
---

Content without name
""")

        # Create empty skill file
        empty_skill = skills_path / "empty-skill"
        empty_skill.mkdir()
        (empty_skill / "SKILL.md").write_text("")

        yield skills_path
