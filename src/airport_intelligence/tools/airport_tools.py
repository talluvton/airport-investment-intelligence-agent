from __future__ import annotations

import json
from typing import Any

import pandas as pd
from agents import function_tool

from airport_intelligence.data.gateway import (
    AirportDataGateway,
)
from airport_intelligence.services.analytics import (
    AirportAnalyticsService,
)
from airport_intelligence.services.peer_dataset import (
    AirportPeerDatasetService,
)
from airport_intelligence.services.scoring import (
    AirportScoringService,
)
from airport_intelligence.services.freshness import (
    freshness_service,
)


# ---------------------------------------------------------
# Shared application services
# ---------------------------------------------------------
#
# These objects are intentionally created once per process.
# AirportScoringService keeps the scored peer dataset in
# memory after the first build.
#
# freshness_service is also shared across tools so official
# source freshness checks can reuse their short-lived cache.
# ---------------------------------------------------------

_gateway = AirportDataGateway()

_analytics = AirportAnalyticsService(
    data_gateway=_gateway,
)

_peer_dataset = AirportPeerDatasetService(
    data_gateway=_gateway,
)

_scoring = AirportScoringService(
    peer_service=_peer_dataset,
)


# ---------------------------------------------------------
# JSON helpers
# ---------------------------------------------------------

def _json_default(
    value: Any,
) -> Any:
    """
    Convert pandas / NumPy scalar values into JSON-safe values.
    """

    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        return value.item()

    return str(value)


def _to_json(
    data: Any,
) -> str:
    """
    Serialize tool output as readable JSON.
    """

    return json.dumps(
        data,
        default=_json_default,
        ensure_ascii=False,
        indent=2,
    )


# ---------------------------------------------------------
# Freshness helper
# ---------------------------------------------------------

def _prepared_freshness(
    source_keys: list[str],
) -> dict[str, Any]:
    """
    Check prepared analytical datasets against their
    official sources.

    This performs a freshness check only.
    It does not download or rebuild any dataset.
    """

    return (
        freshness_service
        .check_sources(
            source_keys
        )
    )


# ---------------------------------------------------------
# Investment / profitability scope helper
# ---------------------------------------------------------

def _investment_scope() -> dict[str, Any]:
    """
    Describe what the investment score can and cannot
    claim about profitability.
    """

    return {
        "analysis_type":
            "capacity_led_profitability_screening",

        "financial_roi_measured":
            False,

        "interpretation": (
            "The Expansion Opportunity Score is a "
            "screening proxy for investment upside from "
            "additional passenger and flight capacity. "
            "It prioritizes airports using utilization, "
            "historical demand growth, forecast demand, "
            "operational pressure, and market scale."
        ),

        "financial_limitation": (
            "The score is not a project-level profitability, "
            "ROI, IRR, NPV, or payback calculation because "
            "public aviation datasets do not provide the "
            "project-specific capital costs and incremental "
            "revenues required for those calculations."
        ),
    }


# ---------------------------------------------------------
# Deterministic ranking helper
# ---------------------------------------------------------

def _build_deterministic_ranking(
    records: list[dict[str, Any]],
    score_key: str,
) -> list[dict[str, Any]]:
    """
    Build a deterministic descending ranking from
    an already-calculated score.

    The AI must not determine winners or reorder scores.
    Ties are resolved deterministically by airport code.
    """

    eligible_records = [
        record
        for record in records
        if record.get(
            score_key
        ) is not None
    ]

    sorted_records = sorted(
        eligible_records,
        key=lambda record: (
            -float(
                record[
                    score_key
                ]
            ),
            str(
                record[
                    "airport_code"
                ]
            ),
        ),
    )

    return [
        {
            "rank": rank,
            "airport_code": record[
                "airport_code"
            ],
            "score": record[
                score_key
            ],
        }
        for rank, record in enumerate(
            sorted_records,
            start=1,
        )
    ]


# ---------------------------------------------------------
# Airport profile
# ---------------------------------------------------------

@function_tool
def get_airport_profile(
    airport_code: str,
) -> str:
    """
    Get a quantitative intelligence profile for one US airport.

    Use this tool when the user asks for an overview of an airport,
    its passenger traffic, utilization, historical growth,
    operational performance, or FAA demand forecast.

    The result combines BTS T-100 traffic data, BTS On-Time
    operational data, and FAA TAF forecast data.

    Prepared BTS On-Time and FAA TAF datasets are also checked
    against their official sources for freshness.

    Args:
        airport_code: Three-letter US airport code, such as
            SFO, LAX, BOS, ANC, or SNA.
    """

    profile = (
        _analytics.get_airport_profile(
            airport_code=airport_code,
        )
    )

    result = (
        profile.model_dump()
    )

    result[
        "data_freshness"
    ] = _prepared_freshness(
        [
            "BTS_ONTIME",
            "FAA_TAF",
        ]
    )

    return _to_json(
        result
    )


# ---------------------------------------------------------
# Airport investment score
# ---------------------------------------------------------

@function_tool
def get_airport_investment_score(
    airport_code: str,
) -> str:
    """
    Get the deterministic investment and capacity scores for one airport.

    Use this tool when the user asks whether an airport is a strong
    expansion or modernization investment candidate, asks about its
    capacity-led profitability potential, or asks for its
    Expansion Opportunity Score or Capacity Pressure Score.

    Scores are deterministic percentile-based scores relative to the
    US primary commercial-airport peer universe. The AI does not
    calculate or modify these scores.

    Expansion Opportunity Score is a capacity-led investment-screening
    proxy, not a project-level financial ROI calculation.

    Prepared operational and forecast sources are checked against
    their official sources for freshness.

    Args:
        airport_code: Three-letter US airport code, such as
            SFO, LAX, BOS, ANC, or SNA.
    """

    result = (
        _scoring.get_airport_score(
            airport_code=airport_code,
        )
    )

    selected = {
        "airport_code": result[
            "airport_code"
        ],
        "airport_name": result[
            "airport_name"
        ],
        "city": result[
            "city"
        ],
        "state": result[
            "state"
        ],
        "hub_size": result[
            "hub_size"
        ],

        "expansion_opportunity_score": result[
            "expansion_opportunity_score"
        ],
        "capacity_pressure_score": result[
            "capacity_pressure_score"
        ],

        "expansion_data_coverage": result[
            "expansion_data_coverage"
        ],
        "capacity_data_coverage": result[
            "capacity_data_coverage"
        ],

        "expansion_score_components": {
            "current_utilization_score": result[
                "current_utilization_score"
            ],
            "historical_growth_score": result[
                "historical_growth_score"
            ],
            "future_demand_score": result[
                "future_demand_score"
            ],
            "operational_pressure_score": result[
                "operational_pressure_score"
            ],
            "market_scale_score": result[
                "market_scale_score"
            ],
        },

        "capacity_score_components": {
            "load_factor_score": result[
                "load_factor_score"
            ],
            "delay_rate_score": result[
                "delay_rate_score"
            ],
            "taxi_out_score": result[
                "taxi_out_score"
            ],
            "cancellation_rate_score": result[
                "cancellation_rate_score"
            ],
        },

        "investment_scope":
            _investment_scope(),

        "data_freshness":
            _prepared_freshness(
                [
                    "BTS_ONTIME",
                    "FAA_TAF",
                ]
            ),
    }

    return _to_json(
        selected
    )


# ---------------------------------------------------------
# Compare airports
# ---------------------------------------------------------

@function_tool
def compare_airports(
    airport_codes: list[str],
) -> str:
    """
    Compare two or more US airports using the same deterministic
    investment and capacity metrics.

    Use this tool when the user explicitly asks to compare airports,
    including congestion, expansion opportunity, passenger demand,
    growth, operational pressure, investment attractiveness, or
    capacity-led profitability potential.

    The tool also returns deterministic rankings and winners for
    Expansion Opportunity Score and Capacity Pressure Score.

    Expansion Opportunity Score is used as a capacity-led
    profitability-screening proxy, not a project-level financial
    ROI calculation.

    Prepared operational and forecast datasets are checked against
    their official sources for freshness.

    Args:
        airport_codes: List of three-letter airport codes.
            Example: ["LAX", "SNA"].
    """

    normalized_codes = [
        code.strip().upper()
        for code in airport_codes
    ]

    if len(normalized_codes) < 2:
        raise ValueError(
            "At least two airports are required "
            "for comparison."
        )

    results: list[
        dict[str, Any]
    ] = []

    for airport_code in normalized_codes:

        profile = (
            _analytics.get_airport_profile(
                airport_code
            )
        )

        score = (
            _scoring.get_airport_score(
                airport_code
            )
        )

        results.append(
            {
                "airport_code":
                    airport_code,

                "traffic": (
                    profile.traffic.model_dump()
                    if profile.traffic
                    else None
                ),

                "operations": (
                    profile.operations.model_dump()
                    if profile.operations
                    else None
                ),

                "forecast": (
                    profile.forecast.model_dump()
                    if profile.forecast
                    else None
                ),

                "expansion_opportunity_score": (
                    score[
                        "expansion_opportunity_score"
                    ]
                ),

                "capacity_pressure_score": (
                    score[
                        "capacity_pressure_score"
                    ]
                ),

                "expansion_data_coverage": (
                    score[
                        "expansion_data_coverage"
                    ]
                ),

                "capacity_data_coverage": (
                    score[
                        "capacity_data_coverage"
                    ]
                ),

                "capacity_score_components": {
                    "load_factor_score": (
                        score[
                            "load_factor_score"
                        ]
                    ),
                    "delay_rate_score": (
                        score[
                            "delay_rate_score"
                        ]
                    ),
                    "taxi_out_score": (
                        score[
                            "taxi_out_score"
                        ]
                    ),
                    "cancellation_rate_score": (
                        score[
                            "cancellation_rate_score"
                        ]
                    ),
                },

                "expansion_score_components": {
                    "current_utilization_score": (
                        score[
                            "current_utilization_score"
                        ]
                    ),
                    "historical_growth_score": (
                        score[
                            "historical_growth_score"
                        ]
                    ),
                    "future_demand_score": (
                        score[
                            "future_demand_score"
                        ]
                    ),
                    "operational_pressure_score": (
                        score[
                            "operational_pressure_score"
                        ]
                    ),
                    "market_scale_score": (
                        score[
                            "market_scale_score"
                        ]
                    ),
                },

                "warnings":
                    profile.warnings,
            }
        )

    # -----------------------------------------------------
    # Deterministic winner selection
    # -----------------------------------------------------

    expansion_ranking = (
        _build_deterministic_ranking(
            records=results,
            score_key=(
                "expansion_opportunity_score"
            ),
        )
    )

    capacity_ranking = (
        _build_deterministic_ranking(
            records=results,
            score_key=(
                "capacity_pressure_score"
            ),
        )
    )

    return _to_json(
        {
            "airports":
                results,

            "comparison_rule": (
                "All scores are deterministic and "
                "peer-relative. Higher scores indicate "
                "higher relative pressure or opportunity."
            ),

            "capacity_pressure_method": {
                "load_factor": 0.25,
                "delay_rate": 0.35,
                "taxi_out": 0.25,
                "cancellation_rate": 0.15,
            },

            "expansion_opportunity_method": {
                "current_utilization": 0.20,
                "historical_demand_growth": 0.20,
                "future_demand": 0.25,
                "operational_pressure": 0.15,
                "market_scale": 0.20,
            },

            "expansion_opportunity_ranking":
                expansion_ranking,

            "highest_expansion_opportunity_airport": (
                expansion_ranking[
                    0
                ][
                    "airport_code"
                ]
                if expansion_ranking
                else None
            ),

            "capacity_pressure_ranking":
                capacity_ranking,

            "highest_capacity_pressure_airport": (
                capacity_ranking[
                    0
                ][
                    "airport_code"
                ]
                if capacity_ranking
                else None
            ),

            "investment_scope":
                _investment_scope(),

            "data_freshness":
                _prepared_freshness(
                    [
                        "BTS_ONTIME",
                        "FAA_TAF",
                    ]
                ),
        }
    )


# ---------------------------------------------------------
# Capacity pressure
# ---------------------------------------------------------

@function_tool
def analyze_capacity_pressure(
    airport_code: str,
) -> str:
    """
    Analyze current capacity and congestion pressure at one airport.

    Use this tool for questions about congestion, operational pressure,
    delays, taxi-out times, cancellations, or whether an airport appears
    capacity constrained.

    Capacity Pressure Score emphasizes observed operating conditions.
    It should not be interpreted as proof that terminal expansion alone
    would solve the underlying constraint.

    BTS On-Time prepared data is checked against the official source
    for freshness.

    Args:
        airport_code: Three-letter US airport code.
    """

    profile = (
        _analytics.get_airport_profile(
            airport_code
        )
    )

    score = (
        _scoring.get_airport_score(
            airport_code
        )
    )

    result = {
        "airport_code": (
            airport_code
            .strip()
            .upper()
        ),

        "capacity_pressure_score": score[
            "capacity_pressure_score"
        ],

        "capacity_data_coverage": score[
            "capacity_data_coverage"
        ],

        "load_factor": (
            profile.traffic.load_factor
            if profile.traffic
            else None
        ),

        "delay_rate": (
            profile.operations.delay_rate
            if profile.operations
            else None
        ),

        "cancellation_rate": (
            profile.operations.cancellation_rate
            if profile.operations
            else None
        ),

        "avg_departure_delay_minutes": (
            profile.operations
            .avg_departure_delay_minutes
            if profile.operations
            else None
        ),

        "avg_taxi_out_minutes": (
            profile.operations
            .avg_taxi_out_minutes
            if profile.operations
            else None
        ),

        "score_components": {
            "load_factor_percentile": (
                score[
                    "load_factor_score"
                ]
            ),
            "delay_rate_percentile": (
                score[
                    "delay_rate_score"
                ]
            ),
            "taxi_out_percentile": (
                score[
                    "taxi_out_score"
                ]
            ),
            "cancellation_rate_percentile": (
                score[
                    "cancellation_rate_score"
                ]
            ),
        },

        "score_weights": {
            "load_factor": 0.25,
            "delay_rate": 0.35,
            "taxi_out": 0.25,
            "cancellation_rate": 0.15,
        },

        "operational_period": (
            {
                "start": (
                    profile.operations
                    .period_start
                ),
                "end": (
                    profile.operations
                    .period_end
                ),
            }
            if profile.operations
            else None
        ),

        "warning": (
            "Operational pressure may reflect weather, "
            "air traffic control, airline operations, "
            "runway constraints, or terminal constraints. "
            "The score does not attribute causality."
        ),

        "data_freshness":
            _prepared_freshness(
                [
                    "BTS_ONTIME",
                ]
            ),
    }

    return _to_json(
        result
    )


# ---------------------------------------------------------
# Demand outlook
# ---------------------------------------------------------

@function_tool
def analyze_demand_outlook(
    airport_code: str,
) -> str:
    """
    Analyze historical and future passenger demand for one airport.

    Use this tool when the user asks about demand growth, future
    passenger capacity needs, FAA forecasts, or whether airport traffic
    is expected to increase.

    The tool separates observed historical BTS growth from the FAA TAF
    forecast so that actual momentum and expected future demand are not
    conflated.

    FAA TAF prepared data is checked against the official source
    for freshness.

    Args:
        airport_code: Three-letter US airport code.
    """

    profile = (
        _analytics.get_airport_profile(
            airport_code
        )
    )

    score = (
        _scoring.get_airport_score(
            airport_code
        )
    )

    result = {
        "airport_code": (
            airport_code
            .strip()
            .upper()
        ),

        "historical": (
            {
                "period_start": (
                    profile.traffic
                    .period_start
                ),
                "period_end": (
                    profile.traffic
                    .period_end
                ),
                "passengers": (
                    profile.traffic
                    .passengers
                ),
                "passenger_growth_1y": (
                    profile.traffic
                    .passenger_growth_1y
                ),
                "passenger_cagr_3y": (
                    profile.traffic
                    .passenger_cagr_3y
                ),
            }
            if profile.traffic
            else None
        ),

        "forecast": (
            {
                "base_year": (
                    profile.forecast
                    .base_year
                ),
                "forecast_year": (
                    profile.forecast
                    .forecast_year
                ),
                "base_enplanements": (
                    profile.forecast
                    .base_enplanements
                ),
                "forecast_enplanements": (
                    profile.forecast
                    .forecast_enplanements
                ),
                "passenger_cagr_5y": (
                    profile.forecast
                    .passenger_cagr_5y
                ),
                "commercial_operations_cagr_5y": (
                    profile.forecast
                    .commercial_operations_cagr_5y
                ),
            }
            if profile.forecast
            else None
        ),

        "historical_growth_score": score[
            "historical_growth_score"
        ],

        "future_demand_score": score[
            "future_demand_score"
        ],

        "data_coverage": score[
            "expansion_data_coverage"
        ],

        "data_freshness":
            _prepared_freshness(
                [
                    "FAA_TAF",
                ]
            ),
    }

    return _to_json(
        result
    )


# ---------------------------------------------------------
# Regional expansion ranking
# ---------------------------------------------------------

@function_tool
def rank_expansion_candidates(
    states: list[str],
    top_n: int = 5,
) -> str:
    """
    Rank airport terminal-expansion candidates within one or more
    US states using the deterministic Expansion Opportunity Score.

    Use this tool when the user asks which airports in a state or
    multi-state region are the strongest investment, profitability-
    screening, or terminal-expansion candidates.

    The tool also returns deterministic Expansion Opportunity
    and Capacity Pressure rankings among the returned airports.

    Expansion Opportunity Score is used as a capacity-led
    profitability-screening proxy, not a project-level financial
    ROI calculation.

    For New England use:
    CT, ME, MA, NH, RI, VT.

    Prepared operational and forecast datasets are checked against
    their official sources for freshness.

    Args:
        states: Two-letter US state abbreviations to include.
            Example for New England:
            ["CT", "ME", "MA", "NH", "RI", "VT"].
        top_n: Maximum number of airports to return.
    """

    if not states:
        raise ValueError(
            "At least one state is required."
        )

    top_n = max(
        1,
        min(
            top_n,
            20,
        ),
    )

    normalized_states = [
        state.strip().upper()
        for state in states
    ]

    dataframe = (
        _scoring.rank_airports(
            states=set(
                normalized_states
            ),
            top_n=top_n,
            min_coverage=90.0,
        )
    )

    columns = [
        "airport_code",
        "airport_name",
        "city",
        "state",
        "hub_size",
        "passengers",
        "load_factor",
        "passenger_cagr_3y",
        "forecast_passenger_cagr_5y",
        "delay_rate",
        "expansion_opportunity_score",
        "capacity_pressure_score",
        "expansion_data_coverage",
    ]

    records = (
        dataframe[
            columns
        ]
        .to_dict(
            orient="records"
        )
    )

    # -----------------------------------------------------
    # Deterministic rankings among returned airports
    # -----------------------------------------------------

    expansion_ranking = (
        _build_deterministic_ranking(
            records=records,
            score_key=(
                "expansion_opportunity_score"
            ),
        )
    )

    capacity_ranking = (
        _build_deterministic_ranking(
            records=records,
            score_key=(
                "capacity_pressure_score"
            ),
        )
    )

    return _to_json(
        {
            "states":
                normalized_states,

            "ranking_method": (
                "Deterministic Expansion Opportunity "
                "Score relative to the US primary "
                "commercial-airport peer universe."
            ),

            "score_components": {
                "current_utilization": 0.20,
                "historical_demand_growth": 0.20,
                "future_demand": 0.25,
                "operational_pressure": 0.15,
                "market_scale": 0.20,
            },

            "minimum_data_coverage_percent":
                90.0,

            "airports":
                records,

            "expansion_opportunity_ranking":
                expansion_ranking,

            "highest_expansion_opportunity_airport": (
                expansion_ranking[
                    0
                ][
                    "airport_code"
                ]
                if expansion_ranking
                else None
            ),

            "capacity_pressure_ranking":
                capacity_ranking,

            "highest_capacity_pressure_airport": (
                capacity_ranking[
                    0
                ][
                    "airport_code"
                ]
                if capacity_ranking
                else None
            ),

            "investment_scope":
                _investment_scope(),

            "data_freshness":
                _prepared_freshness(
                    [
                        "BTS_ONTIME",
                        "FAA_TAF",
                    ]
                ),
        }
    )