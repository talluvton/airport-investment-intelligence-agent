from __future__ import annotations

from typing import Any

import pandas as pd

from airport_intelligence.data.route_store import (
    RouteAnalyticalStore,
)


class RouteAnalyticsService:
    """
    Deterministic route-network analytics.

    The LLM does not calculate route KPIs.
    """

    def __init__(
        self,
        store: RouteAnalyticalStore,
    ) -> None:
        self.store = store

    def analyze_airport_routes(
        self,
        airport_code: str,
    ) -> dict[str, Any]:

        airport_code = (
            airport_code
            .strip()
            .upper()
        )

        routes = (
            self.store
            .get_airport_routes(
                airport_code
            )
        )

        total_departures = int(
            routes[
                "departures"
            ].sum()
        )

        long_haul_routes = routes[
            routes[
                "is_long_haul"
            ]
        ].copy()

        long_haul_departures = int(
            long_haul_routes[
                "departures"
            ].sum()
        )

        long_haul_flight_share = (
            long_haul_departures
            / total_departures
            * 100
            if total_departures > 0
            else None
        )

        total_passengers = int(
            routes[
                "passengers"
            ].sum()
        )

        long_haul_passengers = int(
            long_haul_routes[
                "passengers"
            ].sum()
        )

        long_haul_passenger_share = (
            long_haul_passengers
            / total_passengers
            * 100
            if total_passengers > 0
            else None
        )

        # ---------------------------------------------
        # Cargo signal
        # ---------------------------------------------
        #
        # This is NOT a precise cargo-flight count.
        #
        # It identifies route-level departures on routes
        # reporting zero passengers and helps the Agent
        # explain why Anchorage can have a very high
        # long-haul flight share relative to passenger share.
        # ---------------------------------------------

        zero_passenger_routes = routes[
            routes[
                "passengers"
            ] == 0
        ]

        zero_passenger_route_departures = int(
            zero_passenger_routes[
                "departures"
            ].sum()
        )

        # ---------------------------------------------
        # Top long-haul routes
        # ---------------------------------------------

        top_long_haul_routes = (
            long_haul_routes
            .sort_values(
                "departures",
                ascending=False,
            )
            .head(10)
        )

        top_routes: list[
            dict[str, Any]
        ] = []

        for _, row in (
            top_long_haul_routes
            .iterrows()
        ):

            top_routes.append(
                {
                    "destination":
                        str(
                            row[
                                "dest"
                            ]
                        ),

                    "distance_miles":
                        round(
                            float(
                                row[
                                    "distance_miles"
                                ]
                            ),
                            1,
                        ),

                    "departures":
                        int(
                            row[
                                "departures"
                            ]
                        ),

                    "passengers":
                        int(
                            row[
                                "passengers"
                            ]
                        ),
                }
            )

        period_start = str(
            routes.iloc[0][
                "period_start"
            ]
        )

        period_end = str(
            routes.iloc[0][
                "period_end"
            ]
        )

        threshold = int(
            routes.iloc[0][
                "long_haul_threshold_miles"
            ]
        )

        return {
            "airport_code":
                airport_code,

            "period_start":
                period_start,

            "period_end":
                period_end,

            "total_routes":
                int(
                    len(routes)
                ),

            "long_haul_routes":
                int(
                    len(
                        long_haul_routes
                    )
                ),

            "total_departures":
                total_departures,

            "long_haul_departures":
                long_haul_departures,

            "long_haul_flight_share_pct":
                (
                    round(
                        long_haul_flight_share,
                        2,
                    )
                    if long_haul_flight_share
                    is not None
                    else None
                ),

            "total_passengers":
                total_passengers,

            "long_haul_passengers":
                long_haul_passengers,

            "long_haul_passenger_share_pct":
                (
                    round(
                        long_haul_passenger_share,
                        2,
                    )
                    if long_haul_passenger_share
                    is not None
                    else None
                ),

            "zero_passenger_route_departures":
                zero_passenger_route_departures,

            "long_haul_threshold_miles":
                threshold,

            "long_haul_definition":
                (
                    f"Non-stop route distance "
                    f">= {threshold:,} statute miles"
                ),

            "flight_scope":
                (
                    "All BTS T-100 departures performed. "
                    "Passenger and cargo operations are included."
                ),

            "important_caveat":
                (
                    "Long-haul flight share is based on all "
                    "performed departures, including cargo. "
                    "This distinction is especially important "
                    "for cargo-heavy airports such as Anchorage."
                ),

            "top_long_haul_routes":
                top_routes,

            "source":
                (
                    "BTS T-100 Segment "
                    "(All Carriers)"
                ),
        }