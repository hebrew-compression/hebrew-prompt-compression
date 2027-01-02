"""Topic bank: per-domain scope descriptions, sub-areas, and deterministic slot assignment.

Loads batches/prompts/topics.json so all human-editable domain scopes, sub-areas, and goals
live in one JSON file instead of being hardcoded in the system prompt or Python code.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

DEFAULT_TOPICS_FILE = Path("batches/prompts/topics.json")


@dataclass(frozen=True)
class DomainTopics:
    """Scope description and sub-areas for one customer-service domain."""

    description: str
    sub_areas: tuple[str, ...]


@dataclass(frozen=True)
class TopicAssignment:
    """Concrete scenario assigned to a single case slot."""

    description: str
    sub_area: str
    goal: str


@dataclass(frozen=True)
class TopicBank:
    """All shared customer goals and per-domain topic pools loaded from topics.json."""

    goals: tuple[str, ...]
    domains: dict[str, DomainTopics]

    def assign(
        self,
        domain: str,
        *,
        run: int,
        index_in_domain: int,
        per_domain: int,
    ) -> TopicAssignment:
        """Deterministically pick (sub_area, goal) for a slot across runs without early repeats.

        Uses Latin-square stepping over (sub_areas x goals): for any n_sub and n_goal, stepping
        by 1 per lcm(n_sub, n_goal) cycle visits every unique pair once before wrapping
        (with 12 sub-areas x 12 goals = 144 unique pairs per domain = 1,152 across 8 domains).
        """
        if domain not in self.domains:
            raise KeyError(f"domain {domain!r} is missing from topics bank")
        info = self.domains[domain]
        n_sub, n_goal = len(info.sub_areas), len(self.goals)

        # Map (run, index_in_domain) to a global per-domain counter that wraps cleanly for pilot runs.
        global_idx = ((max(run, 1) - 1) * per_domain + index_in_domain) % (n_sub * n_goal)
        cycle_len = math.lcm(n_sub, n_goal)
        sub_idx = global_idx % n_sub
        goal_idx = (global_idx + global_idx // cycle_len) % n_goal

        return TopicAssignment(
            description=info.description,
            sub_area=info.sub_areas[sub_idx],
            goal=self.goals[goal_idx],
        )


def load_topics(path: Path) -> TopicBank:
    """Read and validate topics.json, raising TypeError/ValueError with a clear message on bad schema."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise TypeError(f"{path} must contain a JSON object")

    raw_goals = raw.get("goals")
    if not isinstance(raw_goals, list) or not raw_goals or not all(isinstance(g, str) and g.strip() for g in raw_goals):
        raise ValueError(f"{path}: 'goals' must be a non-empty list of strings")

    raw_domains = raw.get("domains")
    if not isinstance(raw_domains, dict) or not raw_domains:
        raise ValueError(f"{path}: 'domains' must be a non-empty object keyed by domain name")

    domains: dict[str, DomainTopics] = {}
    for name, entry in raw_domains.items():
        if not isinstance(entry, dict):
            raise TypeError(f"{path}: domain {name!r} must be an object")
        desc = entry.get("description", "")
        subs = entry.get("sub_areas")
        if not isinstance(desc, str) or not desc.strip():
            raise ValueError(f"{path}: domain {name!r} needs a non-empty 'description'")
        if not isinstance(subs, list) or not subs or not all(isinstance(s, str) and s.strip() for s in subs):
            raise ValueError(f"{path}: domain {name!r} needs a non-empty 'sub_areas' list")
        domains[name] = DomainTopics(description=desc.strip(), sub_areas=tuple(s.strip() for s in subs))

    return TopicBank(goals=tuple(g.strip() for g in raw_goals), domains=domains)
