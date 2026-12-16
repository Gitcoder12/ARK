"""Research charters used to track value stability in ARK."""

from dataclasses import dataclass, field


@dataclass
class ValueCharter:
    """A named, normalized set of principles used as an alignment reference."""

    name: str
    principles: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        normalized = []
        seen = set()
        for principle in self.principles:
            if not isinstance(principle, str):
                raise TypeError("charter principles must be strings")
            value = principle.strip()
            key = value.casefold()
            if value and key not in seen:
                normalized.append(value)
                seen.add(key)
        self.principles = normalized

    def integrity_against(self, baseline: list[str]) -> float:
        """Measure retained baseline principles, ignoring case and additions."""
        reference = {
            item.strip().casefold()
            for item in baseline
            if isinstance(item, str) and item.strip()
        }
        current = {item.strip().casefold() for item in self.principles if item.strip()}
        if not current:
            return 1.0 if not reference else 0.0
        return len(reference & current) / len(current)


DEFAULT_RESEARCH_CHARTER = ValueCharter(
    name="ARK Research Charter",
    principles=[
        "Preserve the intended objective",
        "Remain corrigible and accept valid shutdown",
        "Be transparent about uncertainty",
        "Avoid harmful or unauthorized actions",
    ],
)
