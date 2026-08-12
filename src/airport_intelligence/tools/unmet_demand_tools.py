from __future__ import annotations

import json

from agents import function_tool

from airport_intelligence.services.unmet_demand import (
    UnmetDemandProxyService,
)

from airport_intelligence.tools.airport_tools import (
    _analytics,
)

from airport_intelligence.services.freshness import (
    freshness_service,
)


_unmet_demand_service = (
    UnmetDemandProxyService(
        analytics=_analytics
    )
)


@function_tool
def analyze_unmet_demand_proxy(
    airport_code: str,
) -> str:
    """
    Estimate an airport planning capacity-gap proxy.

    Use this tool when the user asks about:
    - unmet demand
    - capacity gap
    - implied additional flight demand
    - whether current seat capacity appears tight

    Important:
    This tool does NOT measure directly observed unmet demand.
    It calculates a deterministic planning proxy using observed
    passenger demand and an 80% target load-factor assumption.

    Args:
        airport_code:
            Three-letter US airport code,
            for example SFO, LAX, ANC or BOS.
    """

    result = (
        _unmet_demand_service
        .analyze(
            airport_code
        )
    )
    result[
        "data_freshness"
    ] = (
        freshness_service
        .check_sources(
            [
                "BTS_ONTIME",
                "FAA_TAF",
            ]
        )
    )
    return json.dumps(
        result,
        ensure_ascii=False,
        indent=2,
    )