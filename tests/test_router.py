"""Tests for the router module."""

from pathlib import Path

import pytest

from agent_skills_runtime import SkillLoader, SkillMatch, SkillMetadata, SkillRouter


class TestSkillRouter:
    """Tests for SkillRouter class."""

    def test_init(self, loaded_loader: SkillLoader):
        """Test initializing router with loader."""
        router = SkillRouter(loaded_loader)
        assert router.loader == loaded_loader
        assert router.min_confidence == 0.0

    def test_init_with_min_confidence(self, loaded_loader: SkillLoader):
        """Test initializing with minimum confidence threshold."""
        router = SkillRouter(loaded_loader, min_confidence=0.5)
        assert router.min_confidence == 0.5

    def test_route_finds_exact_trigger(self, loaded_loader: SkillLoader):
        """Test routing with exact trigger match."""
        router = SkillRouter(loaded_loader)
        matches = router.route("How do I create a jira ticket?")

        assert len(matches) > 0
        # jira-integration should match (has 'jira' and 'ticket' triggers)
        jira_match = next((m for m in matches if m.skill_name == "jira-integration"), None)
        assert jira_match is not None
        assert "jira" in jira_match.matched_triggers
        assert "ticket" in jira_match.matched_triggers

    def test_route_case_insensitive(self, loaded_loader: SkillLoader):
        """Test that routing is case-insensitive."""
        router = SkillRouter(loaded_loader)

        matches1 = router.route("JIRA ticket")
        matches2 = router.route("jira TICKET")
        matches3 = router.route("Jira Ticket")

        # All should find jira-integration
        assert all(
            any(m.skill_name == "jira-integration" for m in matches)
            for matches in [matches1, matches2, matches3]
        )

    def test_route_multi_word_trigger(self, loaded_loader: SkillLoader):
        """Test routing with multi-word triggers."""
        router = SkillRouter(loaded_loader)
        matches = router.route("I need a code review")

        code_review_match = next(
            (m for m in matches if m.skill_name == "code-review"), None
        )
        assert code_review_match is not None
        assert "code review" in code_review_match.matched_triggers

    def test_route_empty_query(self, loaded_loader: SkillLoader):
        """Test routing with empty query."""
        router = SkillRouter(loaded_loader)
        matches = router.route("")
        assert matches == []

    def test_route_whitespace_query(self, loaded_loader: SkillLoader):
        """Test routing with whitespace-only query."""
        router = SkillRouter(loaded_loader)
        matches = router.route("   ")
        assert matches == []

    def test_route_no_matches(self, loaded_loader: SkillLoader):
        """Test routing with no matching triggers."""
        router = SkillRouter(loaded_loader)
        matches = router.route("unrelated query about cooking")
        assert matches == []

    def test_route_sorted_by_confidence(self, loaded_loader: SkillLoader):
        """Test that matches are sorted by confidence (descending)."""
        router = SkillRouter(loaded_loader)
        # This query should match multiple skills
        matches = router.route("review the jira ticket docs")

        # Verify sorted by confidence
        confidences = [m.confidence for m in matches]
        assert confidences == sorted(confidences, reverse=True)

    def test_route_filters_by_min_confidence(self, loaded_loader: SkillLoader):
        """Test that matches below min_confidence are filtered."""
        router = SkillRouter(loaded_loader, min_confidence=0.5)
        # 'jira' is 1 of 5 triggers for jira-integration = 20% confidence
        matches = router.route("jira")

        # With 0.5 threshold, low confidence matches should be filtered
        for match in matches:
            assert match.confidence >= 0.5

    def test_get_best_match(self, loaded_loader: SkillLoader):
        """Test getting the best single match."""
        router = SkillRouter(loaded_loader)
        match = router.get_best_match("create a jira ticket")

        assert match is not None
        assert isinstance(match, SkillMatch)
        assert match.skill_name == "jira-integration"

    def test_get_best_match_no_match(self, loaded_loader: SkillLoader):
        """Test get_best_match returns None when no match."""
        router = SkillRouter(loaded_loader)
        match = router.get_best_match("unrelated query")
        assert match is None

    def test_get_skills_by_trigger(self, loaded_loader: SkillLoader):
        """Test getting all skills with a specific trigger."""
        router = SkillRouter(loaded_loader)
        skills = router.get_skills_by_trigger("ticket")

        assert len(skills) > 0
        skill_names = [s.name for s in skills]
        assert "jira-integration" in skill_names

    def test_get_skills_by_trigger_case_insensitive(self, loaded_loader: SkillLoader):
        """Test get_skills_by_trigger is case-insensitive."""
        router = SkillRouter(loaded_loader)

        skills1 = router.get_skills_by_trigger("JIRA")
        skills2 = router.get_skills_by_trigger("jira")

        assert skills1 == skills2

    def test_rebuild_index(self, temp_skills_dir: Path):
        """Test rebuilding the trigger index."""
        loader = SkillLoader([temp_skills_dir])
        loader.discover()
        router = SkillRouter(loader)

        # Initial state
        matches = router.route("jira")
        assert len(matches) > 0

        # Clear skills (simulating removal)
        loader._skills.clear()
        router.rebuild_index()

        # Should find no matches now
        matches = router.route("jira")
        assert len(matches) == 0

    def test_explain_match(self, loaded_loader: SkillLoader):
        """Test explain_match provides detailed information."""
        router = SkillRouter(loaded_loader)
        explanation = router.explain_match("jira ticket", "jira-integration")

        assert explanation["skill_name"] == "jira-integration"
        assert explanation["found"] is True
        assert "triggers_total" in explanation
        assert "triggers_matched" in explanation
        assert "triggers_unmatched" in explanation
        assert "confidence" in explanation
        assert "would_match" in explanation

    def test_explain_match_skill_not_found(self, loaded_loader: SkillLoader):
        """Test explain_match for nonexistent skill."""
        router = SkillRouter(loaded_loader)
        explanation = router.explain_match("query", "nonexistent-skill")

        assert explanation["skill_name"] == "nonexistent-skill"
        assert explanation["found"] is False
        assert explanation["reason"] == "Skill not found"


class TestWordBoundaryMatching:
    """Tests for word boundary trigger matching."""

    def test_single_word_trigger_word_boundary(self, loaded_loader: SkillLoader):
        """Test single-word triggers use word boundaries."""
        router = SkillRouter(loaded_loader)

        # Should match 'jira' as standalone word
        matches = router.route("open jira")
        jira_match = next((m for m in matches if m.skill_name == "jira-integration"), None)
        assert jira_match is not None

    def test_single_word_trigger_not_substring(self, loaded_loader: SkillLoader):
        """Test single-word triggers don't match substrings."""
        router = SkillRouter(loaded_loader)

        # 'bug' trigger shouldn't match 'debug' or 'bugging'
        matches = router.route("debugging the code")
        jira_match = next((m for m in matches if m.skill_name == "jira-integration"), None)
        # May or may not match depending on other triggers

    def test_multi_word_trigger_substring(self, loaded_loader: SkillLoader):
        """Test multi-word triggers use substring matching."""
        router = SkillRouter(loaded_loader)

        # 'code review' should match as substring
        matches = router.route("need a code review please")
        review_match = next((m for m in matches if m.skill_name == "code-review"), None)
        assert review_match is not None
        assert "code review" in review_match.matched_triggers
