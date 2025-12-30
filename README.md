# Agent Skills Runtime

Anthropic Agent Skills format runtime for discovering, routing, and executing modular skills.

## Overview

This package provides a framework-agnostic runtime for skills in the Anthropic Agent Skills format. Skills coexist with existing Python agents - they are an ADDITIONAL capability layer, not a replacement.

**Key Features:**

- **Skill Discovery**: Automatically discover skills from configured directories
- **Trigger-Based Routing**: Route queries to skills based on keyword triggers
- **LLM Execution**: Execute skills by injecting instructions into LLM context
- **Runtime Registration**: Register and unregister skills dynamically
- **Protocol-Based DI**: Framework-agnostic design with Protocol-based dependency injection

## Installation

```bash
pip install agent-skills-runtime
```

## Quick Start

```python
from agent_skills_runtime import SkillLoader, SkillRouter, SkillExecutor
from pathlib import Path

# 1. Discover skills from a directory
loader = SkillLoader([Path("skills/")])
loader.discover()

# 2. Route queries to matching skills
router = SkillRouter(loader)
matches = router.route("How do I create a Jira ticket?")
print(f"Best match: {matches[0].skill_name} (confidence: {matches[0].confidence:.2%})")

# 3. Execute the best matching skill
executor = SkillExecutor(loader, your_llm_provider)
result = await executor.execute(matches[0].skill_name, "Create a bug ticket for login issue")
print(result.output)
```

## Skill Format

Skills use the Anthropic Agent Skills format with YAML frontmatter:

```markdown
---
name: jira-integration
description: Create and manage Jira tickets
version: 1.0.0
triggers:
  - jira
  - ticket
  - issue
  - bug
tags:
  - productivity
  - project-management
dependencies: []
author: Your Team
---

# Jira Integration Skill

You are a Jira expert. Help users create and manage Jira tickets.

## Capabilities

- Create new tickets (bugs, stories, tasks)
- Update existing tickets
- Search for tickets
```

## Components

### SkillLoader

Discovers and loads skills from configured directories:

```python
loader = SkillLoader([Path("skills/"), Path("custom-skills/")])
skills = loader.discover()
print(f"Found {len(skills)} skills")
```

### SkillRouter

Routes queries to matching skills based on triggers:

```python
router = SkillRouter(loader, min_confidence=0.3)
matches = router.route("Create a new Jira bug")

# Get explanation for debugging
explanation = router.explain_match("query", "skill-name")
```

### SkillExecutor

Executes skills with LLM context injection:

```python
executor = SkillExecutor(loader, llm_provider, timeout=30.0)
result = await executor.execute(
    skill_name="jira-integration",
    query="Create a bug ticket",
    context={"project": "PROJ"}
)
```

### SkillRegistry

Manages skill registration at runtime:

```python
registry = SkillRegistry()
registry.register(skill_metadata)
registry.add_listener(lambda name, skill: print(f"Registered: {name}"))
```

## LLM Provider Protocol

Implement the `LLMProvider` protocol to integrate your LLM:

```python
from agent_skills_runtime import LLMProvider

class MyLLMProvider:
    async def generate(self, prompt: str, **kwargs) -> str:
        # Your LLM integration here
        return await your_llm.complete(prompt)
```

## License

MIT
