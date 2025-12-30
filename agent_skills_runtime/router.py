"""Trigger-based skill routing module.

This module provides the SkillRouter class for routing queries
to appropriate skills based on trigger keyword matching.

Sprint: 25
"""

import logging
import re
from collections import defaultdict

from .loader import SkillLoader
from .models import SkillMatch, SkillMetadata

logger = logging.getLogger(__name__)


class SkillRouter:
    """Routes queries to appropriate skills based on triggers.

    The router builds an inverted index mapping trigger keywords to skills,
    then uses this index to quickly find matching skills for any query.
    Confidence is calculated based on the ratio of matched triggers.

    Example:
        >>> loader = SkillLoader([Path("skills/")])
        >>> loader.discover()
        >>> router = SkillRouter(loader)
        >>> matches = router.route("How do I create a Jira ticket?")
        >>> print(matches[0].skill_name)
        'jira-integration'
    """

    def __init__(
        self,
        loader: SkillLoader,
        min_confidence: float = 0.0,
    ) -> None:
        """Initialize the skill router.

        Args:
            loader: SkillLoader instance with discovered skills.
            min_confidence: Minimum confidence threshold for matches.
        """
        self.loader = loader
        self.min_confidence = min_confidence
        self._trigger_index: dict[str, list[str]] = defaultdict(list)
        self._word_boundary_pattern = re.compile(r"\b")
        self._build_trigger_index()

    def _build_trigger_index(self) -> None:
        """Build inverted index of triggers to skill names."""
        self._trigger_index.clear()

        for skill_name, skill in self.loader.skills.items():
            for trigger in skill.triggers:
                # Triggers are already lowercase from SkillMetadata
                if skill_name not in self._trigger_index[trigger]:
                    self._trigger_index[trigger].append(skill_name)

        logger.debug(f"Built trigger index with {len(self._trigger_index)} triggers")

    def rebuild_index(self) -> None:
        """Rebuild the trigger-to-skill inverted index.

        Call this after adding/removing skills from the loader.
        """
        self._build_trigger_index()

    def route(self, query: str) -> list[SkillMatch]:
        """Find all matching skills for a query.

        Scans the query for trigger keywords and returns all matching skills
        sorted by confidence score (descending).

        Args:
            query: The user query to route.

        Returns:
            List of SkillMatch objects sorted by confidence (descending).
        """
        if not query or not query.strip():
            return []

        query_lower = query.lower()
        matches: dict[str, SkillMatch] = {}

        # Check each trigger against the query
        for trigger, skill_names in self._trigger_index.items():
            if self._trigger_matches(trigger, query_lower):
                for skill_name in skill_names:
                    if skill_name not in matches:
                        matches[skill_name] = SkillMatch(
                            skill_name=skill_name,
                            confidence=0.0,
                            matched_triggers=[],
                        )
                    matches[skill_name].matched_triggers.append(trigger)

        # Calculate confidence scores
        for match in matches.values():
            skill = self.loader.skills.get(match.skill_name)
            if skill and skill.triggers:
                match.confidence = len(match.matched_triggers) / len(skill.triggers)
            else:
                match.confidence = 0.0

        # Filter by minimum confidence
        filtered = [m for m in matches.values() if m.confidence >= self.min_confidence]

        # Sort by confidence (descending), then by skill name for stability
        return sorted(filtered, key=lambda m: (-m.confidence, m.skill_name))

    def _trigger_matches(self, trigger: str, query_lower: str) -> bool:
        """Check if a trigger matches the query.

        Uses word boundary matching for single-word triggers and
        substring matching for multi-word triggers.

        Args:
            trigger: The trigger keyword (already lowercase).
            query_lower: The query (already lowercase).

        Returns:
            True if trigger matches query.
        """
        if " " in trigger:
            # Multi-word trigger: simple substring match
            return trigger in query_lower
        else:
            # Single-word trigger: word boundary match
            # This prevents "find" from matching "refind" or "finding"
            # But we want it to match "find" as a standalone word
            pattern = rf"\b{re.escape(trigger)}\b"
            return bool(re.search(pattern, query_lower))

    def get_best_match(self, query: str) -> SkillMatch | None:
        """Get the best matching skill for a query.

        Args:
            query: The user query to route.

        Returns:
            The highest confidence SkillMatch, or None if no match.
        """
        matches = self.route(query)
        return matches[0] if matches else None

    def get_skills_by_trigger(self, trigger: str) -> list[SkillMetadata]:
        """Get all skills that respond to a specific trigger.

        Args:
            trigger: The trigger keyword to search for.

        Returns:
            List of skills with the given trigger.
        """
        trigger_lower = trigger.lower()
        skill_names = self._trigger_index.get(trigger_lower, [])
        return [
            self.loader.skills[name]
            for name in skill_names
            if name in self.loader.skills
        ]

    def explain_match(self, query: str, skill_name: str) -> dict:
        """Explain why a skill matched (or didn't match) a query.

        Useful for debugging and transparency.

        Args:
            query: The query that was routed.
            skill_name: The skill to explain.

        Returns:
            Dictionary with explanation details.
        """
        skill = self.loader.skills.get(skill_name)
        if not skill:
            return {
                "skill_name": skill_name,
                "found": False,
                "reason": "Skill not found",
            }

        query_lower = query.lower()
        matched = []
        unmatched = []

        for trigger in skill.triggers:
            if self._trigger_matches(trigger, query_lower):
                matched.append(trigger)
            else:
                unmatched.append(trigger)

        confidence = len(matched) / len(skill.triggers) if skill.triggers else 0.0

        return {
            "skill_name": skill_name,
            "found": True,
            "triggers_total": len(skill.triggers),
            "triggers_matched": matched,
            "triggers_unmatched": unmatched,
            "confidence": confidence,
            "would_match": confidence >= self.min_confidence,
        }
