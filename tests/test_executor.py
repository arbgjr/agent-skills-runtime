"""Tests for the executor module."""

import asyncio
from typing import Any

import pytest

from agent_skills_runtime import SkillExecutor, SkillLoader


class SlowMockLLM:
    """Mock LLM that simulates slow responses."""

    def __init__(self, delay: float = 0.1) -> None:
        self.delay = delay
        self.calls: list[str] = []

    async def generate(self, prompt: str, **kwargs: Any) -> str:
        self.calls.append(prompt)
        await asyncio.sleep(self.delay)
        return f"Response for: {prompt[:50]}..."


class FailingMockLLM:
    """Mock LLM that fails on first N calls."""

    def __init__(self, fail_count: int = 1) -> None:
        self.fail_count = fail_count
        self.call_count = 0

    async def generate(self, prompt: str, **kwargs: Any) -> str:
        self.call_count += 1
        if self.call_count <= self.fail_count:
            raise ConnectionError("LLM service unavailable")
        return "Success after retries"


@pytest.mark.asyncio
class TestSkillExecutor:
    """Tests for SkillExecutor class."""

    async def test_init(self, loaded_loader: SkillLoader, mock_llm):
        """Test initializing executor."""
        executor = SkillExecutor(loaded_loader, mock_llm)
        assert executor.loader == loaded_loader
        assert executor.llm_provider == mock_llm
        assert executor.timeout == 30.0
        assert executor.max_retries == 2

    async def test_execute_success(self, loaded_loader: SkillLoader, mock_llm):
        """Test successful skill execution."""
        executor = SkillExecutor(loaded_loader, mock_llm)
        result = await executor.execute(
            "jira-integration",
            "Create a bug ticket for login issue",
        )

        assert result.success is True
        assert result.skill_name == "jira-integration"
        assert result.output == "Mock response"
        assert result.error == ""
        assert result.execution_time > 0

    async def test_execute_skill_not_found(self, loaded_loader: SkillLoader, mock_llm):
        """Test execution with nonexistent skill."""
        executor = SkillExecutor(loaded_loader, mock_llm)
        result = await executor.execute(
            "nonexistent-skill",
            "Some query",
        )

        assert result.success is False
        assert "not found" in result.error.lower()

    async def test_execute_with_context(self, loaded_loader: SkillLoader, mock_llm):
        """Test execution with additional context."""
        executor = SkillExecutor(loaded_loader, mock_llm)
        result = await executor.execute(
            "jira-integration",
            "Create a ticket",
            context={"project": "PROJ", "user": "developer"},
        )

        assert result.success is True
        # Context should be in the prompt
        assert len(mock_llm.calls) == 1
        prompt = mock_llm.calls[0]
        assert "project: PROJ" in prompt
        assert "user: developer" in prompt

    async def test_execute_builds_prompt_with_instructions(
        self, loaded_loader: SkillLoader, mock_llm
    ):
        """Test that prompt includes skill instructions."""
        executor = SkillExecutor(loaded_loader, mock_llm)
        await executor.execute("jira-integration", "Create a ticket")

        prompt = mock_llm.calls[0]
        assert "<skill_instructions>" in prompt
        assert "Jira Integration Skill" in prompt
        assert "<user_query>" in prompt
        assert "Create a ticket" in prompt

    async def test_execute_timeout(self, loaded_loader: SkillLoader):
        """Test execution timeout handling."""
        slow_llm = SlowMockLLM(delay=2.0)
        executor = SkillExecutor(loaded_loader, slow_llm, timeout=0.1, max_retries=0)

        result = await executor.execute("jira-integration", "Query")

        assert result.success is False
        assert "timed out" in result.error.lower()

    async def test_execute_retries_on_failure(self, loaded_loader: SkillLoader):
        """Test that executor retries on transient failures."""
        failing_llm = FailingMockLLM(fail_count=1)
        executor = SkillExecutor(loaded_loader, failing_llm, max_retries=2)

        result = await executor.execute("jira-integration", "Query")

        assert result.success is True
        assert failing_llm.call_count == 2  # Failed once, succeeded on retry

    async def test_execute_exhausts_retries(self, loaded_loader: SkillLoader):
        """Test that executor fails after exhausting retries."""
        failing_llm = FailingMockLLM(fail_count=5)
        executor = SkillExecutor(loaded_loader, failing_llm, max_retries=2)

        result = await executor.execute("jira-integration", "Query")

        assert result.success is False
        assert failing_llm.call_count == 3  # Initial + 2 retries
        assert "unavailable" in result.error.lower()

    async def test_execute_with_dependencies_success(
        self, loaded_loader: SkillLoader, mock_llm
    ):
        """Test execution with satisfied dependencies."""
        executor = SkillExecutor(loaded_loader, mock_llm)
        # confluence-docs depends on jira-integration (which exists)
        result = await executor.execute_with_dependencies(
            "confluence-docs",
            "Search for documentation",
        )

        assert result.success is True

    async def test_execute_with_dependencies_missing(self, loaded_loader: SkillLoader, mock_llm):
        """Test execution with missing dependencies."""
        # Manually remove jira-integration to create missing dependency
        del loaded_loader._skills["jira-integration"]

        executor = SkillExecutor(loaded_loader, mock_llm)
        result = await executor.execute_with_dependencies(
            "confluence-docs",
            "Query",
        )

        assert result.success is False
        assert "missing dependencies" in result.error.lower()
        assert "jira-integration" in result.error

    async def test_get_skill_info(self, loaded_loader: SkillLoader, mock_llm):
        """Test getting skill information."""
        executor = SkillExecutor(loaded_loader, mock_llm)
        info = executor.get_skill_info("jira-integration")

        assert info is not None
        assert info["name"] == "jira-integration"
        assert info["description"] == "Create and manage Jira tickets"
        assert "jira" in info["triggers"]
        assert info["has_instructions"] is True

    async def test_get_skill_info_not_found(self, loaded_loader: SkillLoader, mock_llm):
        """Test getting info for nonexistent skill."""
        executor = SkillExecutor(loaded_loader, mock_llm)
        info = executor.get_skill_info("nonexistent")
        assert info is None


@pytest.mark.asyncio
class TestPromptBuilding:
    """Tests for prompt building logic."""

    async def test_prompt_structure(self, loaded_loader: SkillLoader, mock_llm):
        """Test the structure of built prompts."""
        executor = SkillExecutor(loaded_loader, mock_llm)
        await executor.execute("jira-integration", "Test query")

        prompt = mock_llm.calls[0]

        # Should have proper XML-like structure
        assert prompt.count("<skill_instructions>") == 1
        assert prompt.count("</skill_instructions>") == 1
        assert prompt.count("<user_query>") == 1
        assert prompt.count("</user_query>") == 1

    async def test_prompt_with_all_components(self, loaded_loader: SkillLoader, mock_llm):
        """Test prompt includes all components when context provided."""
        executor = SkillExecutor(loaded_loader, mock_llm)
        await executor.execute(
            "jira-integration",
            "Create ticket",
            context={"key": "value"},
        )

        prompt = mock_llm.calls[0]

        assert "<skill_instructions>" in prompt
        assert "<context>" in prompt
        assert "</context>" in prompt
        assert "<user_query>" in prompt
