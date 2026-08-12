from __future__ import annotations

import json

from agents import function_tool

from airport_intelligence.data.route_store import (
    RouteAnalyticalStore,
)

from airport_intelligence.services.route_analytics import (
    RouteAnalyticsService,
)
from airport_intelligence.services.freshness import (
    freshness_service,
)


_route_store = (
    RouteAnalyticalStore()
)

_route_analytics = (
    RouteAnalyticsService(
        store=_route_store
    )
)


@function_tool
def analyze_route_network(
    airport_code: str,
) -> str:
    """
    Analyze the route network of a US airport using
    BTS T-100 Segment data.

    Use this tool for questions about:
    - long-haul flight share
    - route mix
    - destinations
    - long-haul routes
    - long-haul passenger share

    Args:
        airport_code:
            Three-letter US airport code,
            for example ANC, SFO, LAX or BOS.
    """

    result = (
        _route_analytics
        .analyze_airport_routes(
            airport_code
        )
    )
    result[
        "data_freshness"
    ] = (
        freshness_service
        .check_sources(
            [
                "BTS_T100_SEGMENT",
            ]
        )
    )
    result[
        "route_geography"
    ] = {
        "international_classification_available": False,
        "note": (
            "The prepared route dataset does not include "
            "a validated country or domestic/international "
            "classification. Do not infer international "
            "route status from airport codes."
        ),
    }

    return json.dumps(
        result,
        ensure_ascii=False,
        indent=2,
    )