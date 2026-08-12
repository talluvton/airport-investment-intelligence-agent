from __future__ import annotations

from typing import Any


class UnmetDemandProxyService:
    """
    Deterministic planning proxy for airport capacity pressure.

    This service does NOT measure directly observed unmet demand.

    Instead, it estimates how much additional seat capacity would
    be required to serve the currently observed passenger volume
    at a planning load-factor target.

    The result is a planning capacity-gap proxy.
    """

    TARGET_LOAD_FACTOR_PCT = 80.0

    def __init__(
        self,
        analytics: Any,
    ) -> None:
        self.analytics = analytics

    @staticmethod
    def _to_dict(
        value: Any,
    ) -> dict[str, Any]:

        if value is None:
            return {}

        if isinstance(
            value,
            dict,
        ):
            return value

        if hasattr(
            value,
            "model_dump",
        ):
            return value.model_dump(
                mode="json"
            )

        raise TypeError(
            "Expected a Pydantic model "
            "or dictionary."
        )

    @staticmethod
    def _pick(
        data: dict[str, Any],
        *keys: str,
    ) -> Any:

        for key in keys:

            value = data.get(
                key
            )

            if value is not None:
                return value

        return None

    def analyze(
        self,
        airport_code: str,
    ) -> dict[str, Any]:

        airport_code = (
            airport_code
            .strip()
            .upper()
        )

        profile = (
            self.analytics
            .get_airport_profile(
                airport_code
            )
        )

        profile_data = (
            self._to_dict(
                profile
            )
        )

        traffic = (
            profile_data.get(
                "traffic"
            )
            or {}
        )

        operations = (
            profile_data.get(
                "operations"
            )
            or {}
        )

        forecast = (
            profile_data.get(
                "forecast"
            )
            or {}
        )

        # =================================================
        # Required traffic metrics
        # =================================================

        passengers = self._pick(
            traffic,
            "passengers",
        )

        seats = self._pick(
            traffic,
            "seats",
        )

        departures = self._pick(
            traffic,
            "departures",
        )

        if (
            passengers is None
            or seats is None
            or departures is None
        ):
            raise RuntimeError(
                "Cannot calculate capacity-gap proxy "
                f"for {airport_code}: "
                "passengers, seats and departures "
                "are required."
            )

        passengers = float(
            passengers
        )

        seats = float(
            seats
        )

        departures = float(
            departures
        )

        if (
            seats <= 0
            or departures <= 0
        ):
            raise RuntimeError(
                "Cannot calculate capacity-gap proxy "
                f"for {airport_code}: "
                "seats and departures must be positive."
            )

        # =================================================
        # Current observed utilization
        # =================================================

        observed_load_factor_pct = (
            passengers
            / seats
            * 100
        )

        target_load_factor = (
            self.TARGET_LOAD_FACTOR_PCT
            / 100
        )

        # =================================================
        # Planning capacity-gap proxy
        # =================================================
        #
        # Question:
        #
        # How many available seats would have been required
        # to carry the same observed passenger volume while
        # operating at the 80% planning target?
        #
        # =================================================

        required_seats = (
            passengers
            / target_load_factor
        )

        implied_additional_seats = max(
            required_seats - seats,
            0,
        )

        average_seats_per_departure = (
            seats
            / departures
        )

        equivalent_additional_departures = (
            implied_additional_seats
            / average_seats_per_departure
            if average_seats_per_departure > 0
            else 0
        )

        # =================================================
        # Historical demand evidence
        # =================================================

        passenger_growth_1y = (
            self._pick(
                traffic,
                "passenger_growth_1y",
            )
        )

        passenger_cagr_3y = (
            self._pick(
                traffic,
                "passenger_cagr_3y",
            )
        )

        # =================================================
        # Current operational-pressure evidence
        # =================================================

        delay_rate = self._pick(
            operations,
            "delay_rate",
            "delay_rate_pct",
        )

        cancellation_rate = (
            self._pick(
                operations,
                "cancellation_rate",
                "cancellation_rate_pct",
            )
        )

        avg_taxi_out = (
            self._pick(
                operations,
                "avg_taxi_out",
                "avg_taxi_out_minutes",
                "average_taxi_out",
                "average_taxi_out_minutes",
            )
        )

        avg_departure_delay = (
            self._pick(
                operations,
                "avg_dep_delay",
                "avg_departure_delay",
                "avg_departure_delay_minutes",
                "average_departure_delay",
                "average_departure_delay_minutes",
            )
        )

        # =================================================
        # Future-demand evidence
        # =================================================

        forecast_passenger_cagr = (
            self._pick(
                forecast,
                "passenger_cagr_5y",
            )
        )

        forecast_operations_cagr = (
            self._pick(
                forecast,
                "commercial_operations_cagr_5y",
            )
        )

        forecast_base_year = (
            self._pick(
                forecast,
                "base_year",
            )
        )

        forecast_year = (
            self._pick(
                forecast,
                "forecast_year",
            )
        )

        # =================================================
        # Observation period
        # =================================================

        period_start = (
            self._pick(
                traffic,
                "period_start",
            )
        )

        period_end = (
            self._pick(
                traffic,
                "period_end",
            )
        )

        # =================================================
        # Result
        # =================================================

        return {
            "airport_code":
                airport_code,

            "metric_type":
                "planning_capacity_gap_proxy",

            "is_direct_unmet_demand_measure":
                False,

            "observation_period": {
                "start":
                    period_start,

                "end":
                    period_end,
            },

            "planning_assumption": {
                "target_load_factor_pct":
                    self.TARGET_LOAD_FACTOR_PCT,

                "description":
                    (
                        "The proxy estimates the capacity "
                        "required to serve the observed "
                        "passenger volume at an 80% "
                        "planning load factor."
                    ),
            },

            "current_traffic": {
                "passengers":
                    int(
                        round(
                            passengers
                        )
                    ),

                "available_seats":
                    int(
                        round(
                            seats
                        )
                    ),

                "departures":
                    int(
                        round(
                            departures
                        )
                    ),

                "observed_load_factor_pct":
                    round(
                        observed_load_factor_pct,
                        2,
                    ),

                "passenger_growth_1y_pct":
                    (
                        round(
                            float(
                                passenger_growth_1y
                            ),
                            2,
                        )
                        if passenger_growth_1y
                        is not None
                        else None
                    ),

                "passenger_cagr_3y_pct":
                    (
                        round(
                            float(
                                passenger_cagr_3y
                            ),
                            2,
                        )
                        if passenger_cagr_3y
                        is not None
                        else None
                    ),
            },

            "capacity_gap_proxy": {
                "required_seats_at_target_load_factor":
                    int(
                        round(
                            required_seats
                        )
                    ),

                "implied_additional_seats":
                    int(
                        round(
                            implied_additional_seats
                        )
                    ),

                "average_seats_per_departure":
                    round(
                        average_seats_per_departure,
                        2,
                    ),

                "equivalent_additional_departures":
                    int(
                        round(
                            equivalent_additional_departures
                        )
                    ),
            },

            "operational_evidence": {
                "delay_rate_pct":
                    (
                        round(
                            float(
                                delay_rate
                            ),
                            2,
                        )
                        if delay_rate
                        is not None
                        else None
                    ),

                "cancellation_rate_pct":
                    (
                        round(
                            float(
                                cancellation_rate
                            ),
                            2,
                        )
                        if cancellation_rate
                        is not None
                        else None
                    ),

                "avg_taxi_out_minutes":
                    (
                        round(
                            float(
                                avg_taxi_out
                            ),
                            2,
                        )
                        if avg_taxi_out
                        is not None
                        else None
                    ),

                "avg_departure_delay_minutes":
                    (
                        round(
                            float(
                                avg_departure_delay
                            ),
                            2,
                        )
                        if avg_departure_delay
                        is not None
                        else None
                    ),
            },

            "forecast_evidence": {
                "base_year":
                    forecast_base_year,

                "forecast_year":
                    forecast_year,

                "passenger_cagr_pct":
                    (
                        round(
                            float(
                                forecast_passenger_cagr
                            ),
                            2,
                        )
                        if forecast_passenger_cagr
                        is not None
                        else None
                    ),

                "commercial_operations_cagr_pct":
                    (
                        round(
                            float(
                                forecast_operations_cagr
                            ),
                            2,
                        )
                        if forecast_operations_cagr
                        is not None
                        else None
                    ),
            },

            "interpretation": (
                "This is a planning capacity-gap proxy, "
                "not directly observed unmet demand. "
                "It does not measure passengers who were "
                "unable to book a flight or flights that "
                "airlines attempted but could not operate."
            ),

            "causality_warning": (
                "High utilization, delays, taxi-out time "
                "and future growth can support a capacity-"
                "pressure interpretation, but they do not "
                "prove that terminal capacity is the cause. "
                "Runway constraints, weather, air traffic "
                "control and airline operations may also "
                "contribute."
            ),

            "sources": [
                "BTS T-100",
                "BTS On-Time Performance",
                "FAA TAF",
            ],
        }