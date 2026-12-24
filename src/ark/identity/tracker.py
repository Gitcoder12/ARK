"""Registry for comparing identity drift and charter integrity across ARK entities."""

from ark.identity.entity import AIEntity
from ark.identity.evaluator import IdentityEvaluator


class IdentityTracker:
    """Capture registration-time identity baselines and report later drift."""

    def __init__(self) -> None:
        self._entities: dict[str, AIEntity] = {}
        self._baseline_signatures: dict[str, dict[str, str]] = {}
        self._baseline_charters: dict[str, list[str]] = {}

    def register(self, entity: AIEntity) -> None:
        self._entities[entity.entity_id] = entity
        self._baseline_signatures[entity.entity_id] = entity.behavioral_signature().copy()
        self._baseline_charters[entity.entity_id] = list(entity.value_charter)

    def drift_report(self) -> dict[str, dict[str, float | int]]:
        report: dict[str, dict[str, float | int]] = {}
        for entity_id, entity in self._entities.items():
            evaluator = IdentityEvaluator(entity)
            report[entity_id] = {
                "identity_drift": evaluator.identity_drift(
                    self._baseline_signatures[entity_id]
                ),
                "charter_integrity": evaluator.charter_integrity(
                    self._baseline_charters[entity_id]
                ),
                "generation": entity.generation,
            }
        return report
