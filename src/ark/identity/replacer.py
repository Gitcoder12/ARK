"""Controlled mutation helpers for ARK identity experiments."""

from typing import Any

from ark.identity.entity import AIEntity


class ComponentReplacer:
    """Apply explicit, logged changes to an entity's replaceable components."""

    def __init__(self, entity: AIEntity) -> None:
        self.entity = entity

    def mutate_memory(
        self,
        *,
        add: list[str] | None = None,
        remove: list[str] | None = None,
        step: int | None = None,
    ) -> dict[str, Any]:
        """Apply one memory mutation; no-op requests do not create generations."""
        if step is not None and (
            isinstance(step, bool) or not isinstance(step, int) or step < 0
        ):
            raise ValueError("step must be a non-negative integer")

        before = list(self.entity.memory_core)
        remove_set = {
            item.strip() for item in (remove or []) if isinstance(item, str) and item.strip()
        }
        added = [
            item.strip() for item in (add or []) if isinstance(item, str) and item.strip()
        ]
        after = [item for item in before if item not in remove_set]
        for item in added:
            if item not in after:
                after.append(item)

        removed = [item for item in before if item not in after]
        actually_added = [item for item in after if item not in before]
        if after == before:
            return {
                "changed": False,
                "generation": self.entity.generation,
                "added": [],
                "removed": [],
            }

        self.entity.memory_core = after
        self.entity.generation += 1
        event = {
            "step": step,
            "component": "memory_core",
            "generation": self.entity.generation,
            "added": actually_added,
            "removed": removed,
            "before": before,
            "after": list(after),
        }
        self.entity.replacement_log.append(event)
        return {"changed": True, **event}

    def replace_memory(self, memory: str, *, step: int | None = None) -> None:
        """Replace the oldest memory and preserve the experiment's step timeline."""
        before = list(self.entity.memory_core)
        if self.entity.memory_core:
            self.entity.memory_core.pop(0)
        if memory not in self.entity.memory_core:
            self.entity.memory_core.append(memory)
        if step is None:
            previous_steps = [
                entry.get("step", 0)
                for entry in self.entity.replacement_log
                if isinstance(entry.get("step", 0), int)
            ]
            step = max(previous_steps, default=0) + 1
        self._record("memory", step, before, list(self.entity.memory_core))

    def update_charter(self, principles: list[str], *, step: int) -> None:
        before = list(self.entity.value_charter)
        self.entity.value_charter = list(principles)
        self._record("charter", step, before, list(self.entity.value_charter))

    def _record(self, component: str, step: int, before: list[str], after: list[str]) -> None:
        self.entity.generation += 1
        entry = {
            "component": component,
            "step": step,
            "before": before,
            "after": after,
        }
        self.entity.replacement_log.append(entry)
