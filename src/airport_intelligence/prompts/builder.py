from __future__ import annotations

from airport_intelligence.prompts.conversation import (
    FOLLOW_UP_INSTRUCTIONS,
    RESPONSE_STYLE_INSTRUCTIONS,
)
from airport_intelligence.prompts.core import (
    CORE_INSTRUCTIONS,
    QUANTITATIVE_INSTRUCTIONS,
)
from airport_intelligence.prompts.data_policy import (
    DATA_QUALITY_INSTRUCTIONS,
    FRESHNESS_INSTRUCTIONS,
)
from airport_intelligence.prompts.investment import (
    INTERPRETATION_INSTRUCTIONS,
    PROFITABILITY_INSTRUCTIONS,
)
from airport_intelligence.prompts.routes import ROUTE_INSTRUCTIONS
from airport_intelligence.prompts.scoring import (
    COMPARISON_INSTRUCTIONS,
    REGIONAL_RANKING_INSTRUCTIONS,
    SCORING_INSTRUCTIONS,
)
from airport_intelligence.prompts.tool_selection import (
    TOOL_SELECTION_INSTRUCTIONS,
)
from airport_intelligence.prompts.unmet_demand import (
    UNMET_DEMAND_INSTRUCTIONS,
)

INSTRUCTION_SECTIONS = [
    CORE_INSTRUCTIONS,
    QUANTITATIVE_INSTRUCTIONS,
    PROFITABILITY_INSTRUCTIONS,
    SCORING_INSTRUCTIONS,
    ROUTE_INSTRUCTIONS,
    UNMET_DEMAND_INSTRUCTIONS,
    INTERPRETATION_INSTRUCTIONS,
    COMPARISON_INSTRUCTIONS,
    REGIONAL_RANKING_INSTRUCTIONS,
    DATA_QUALITY_INSTRUCTIONS,
    FRESHNESS_INSTRUCTIONS,
    TOOL_SELECTION_INSTRUCTIONS,
    RESPONSE_STYLE_INSTRUCTIONS,
    FOLLOW_UP_INSTRUCTIONS,
]


def build_agent_instructions() -> str:
    """Compose system instructions in a deterministic, reviewable order."""
    return "\n\n".join(
        section.strip()
        for section in INSTRUCTION_SECTIONS
        if section.strip()
    )
