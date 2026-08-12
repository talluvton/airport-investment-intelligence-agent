from __future__ import annotations

import pandas as pd

from airport_intelligence.services.peer_dataset import (
    AirportPeerDatasetService,
)


EXPANSION_WEIGHTS = {
    # Current utilization - 20%
    "load_factor_score": 0.20,

    # Historical demand growth - 20%
    "historical_growth_rate_score": 0.10,
    "historical_growth_absolute_score": 0.10,

    # Future demand - 25%
    "forecast_passenger_growth_rate_score": 0.10,
    "forecast_passenger_growth_absolute_score": 0.10,
    "forecast_operations_growth_score": 0.05,

    # Operational pressure - 15%
    "delay_rate_score": 0.075,
    "taxi_out_score": 0.045,
    "cancellation_rate_score": 0.030,

    # Market scale - 20%
    "passenger_volume_score": 0.14,
    "departure_volume_score": 0.06,
}


CAPACITY_PRESSURE_WEIGHTS = {
    "load_factor_score": 0.25,
    "delay_rate_score": 0.35,
    "taxi_out_score": 0.25,
    "cancellation_rate_score": 0.15,
}


class AirportScoringService:
    def __init__(
        self,
        peer_service: AirportPeerDatasetService | None = None,
    ) -> None:
        self.peer_service = (
            peer_service
            or AirportPeerDatasetService()
        )

        self._scored_dataframe: (
            pd.DataFrame | None
        ) = None

    def build_scored_dataset(
        self,
        force_rebuild: bool = False,
    ) -> pd.DataFrame:

        if (
            self._scored_dataframe is not None
            and not force_rebuild
        ):
            return self._scored_dataframe

        peers = (
            self.peer_service
            .build_peer_dataset()
        )

        dataframe = pd.DataFrame(
            [
                peer.model_dump()
                for peer in peers
            ]
        )

        if dataframe.empty:
            raise ValueError(
                "Peer dataset is empty"
            )

        # -------------------------------------------------
        # Individual percentile scores
        # -------------------------------------------------

        dataframe["load_factor_score"] = (
            self._percentile_score(
                dataframe["load_factor"]
            )
        )

        dataframe[
            "historical_growth_rate_score"
        ] = self._percentile_score(
            dataframe["passenger_cagr_3y"],
            winsorize=True,
        )

        dataframe[
            "historical_growth_absolute_score"
        ] = self._percentile_score(
            dataframe[
                "passenger_growth_absolute_3y"
            ],
            winsorize=True,
        )

        dataframe[
            "forecast_passenger_growth_rate_score"
        ] = self._percentile_score(
            dataframe[
                "forecast_passenger_cagr_5y"
            ],
            winsorize=True,
        )

        dataframe[
            "forecast_passenger_growth_absolute_score"
        ] = self._percentile_score(
            dataframe[
                "forecast_enplanement_growth_absolute_5y"
            ],
            winsorize=True,
        )

        dataframe[
            "forecast_operations_growth_score"
        ] = self._percentile_score(
            dataframe[
                "forecast_operations_cagr_5y"
            ],
            winsorize=True,
        )

        dataframe["delay_rate_score"] = (
            self._percentile_score(
                dataframe["delay_rate"]
            )
        )

        dataframe["taxi_out_score"] = (
            self._percentile_score(
                dataframe[
                    "avg_taxi_out_minutes"
                ]
            )
        )

        dataframe[
            "cancellation_rate_score"
        ] = self._percentile_score(
            dataframe[
                "cancellation_rate"
            ]
        )

        dataframe[
            "passenger_volume_score"
        ] = self._percentile_score(
            dataframe["passengers"]
        )

        dataframe[
            "departure_volume_score"
        ] = self._percentile_score(
            dataframe["departures"]
        )

        # -------------------------------------------------
        # Human-readable component scores
        # -------------------------------------------------

        dataframe[
            "current_utilization_score"
        ] = dataframe[
            "load_factor_score"
        ]

        dataframe[
            "historical_growth_score"
        ] = self._weighted_score(
            dataframe,
            {
                "historical_growth_rate_score": 0.50,
                "historical_growth_absolute_score": 0.50,
            },
        )[0]

        dataframe[
            "future_demand_score"
        ] = self._weighted_score(
            dataframe,
            {
                "forecast_passenger_growth_rate_score": 0.40,
                "forecast_passenger_growth_absolute_score": 0.40,
                "forecast_operations_growth_score": 0.20,
            },
        )[0]

        dataframe[
            "operational_pressure_score"
        ] = self._weighted_score(
            dataframe,
            {
                "delay_rate_score": 0.50,
                "taxi_out_score": 0.30,
                "cancellation_rate_score": 0.20,
            },
        )[0]

        dataframe[
            "market_scale_score"
        ] = self._weighted_score(
            dataframe,
            {
                "passenger_volume_score": 0.70,
                "departure_volume_score": 0.30,
            },
        )[0]

        # -------------------------------------------------
        # Final deterministic scores
        # -------------------------------------------------

        (
            dataframe[
                "expansion_opportunity_score"
            ],
            dataframe[
                "expansion_data_coverage"
            ],
        ) = self._weighted_score(
            dataframe,
            EXPANSION_WEIGHTS,
        )

        (
            dataframe[
                "capacity_pressure_score"
            ],
            dataframe[
                "capacity_data_coverage"
            ],
        ) = self._weighted_score(
            dataframe,
            CAPACITY_PRESSURE_WEIGHTS,
        )

        # Convert coverage to percentages.
        dataframe[
            "expansion_data_coverage"
        ] *= 100

        dataframe[
            "capacity_data_coverage"
        ] *= 100

        dataframe = dataframe.sort_values(
            "expansion_opportunity_score",
            ascending=False,
        ).reset_index(
            drop=True
        )

        self._scored_dataframe = (
            dataframe
        )

        return dataframe

    def rank_airports(
        self,
        states: set[str] | None = None,
        top_n: int = 10,
        min_coverage: float = 90.0,
    ) -> pd.DataFrame:

        dataframe = (
            self.build_scored_dataset()
            .copy()
        )

        dataframe = dataframe[
            dataframe[
                "expansion_data_coverage"
            ] >= min_coverage
        ]

        if states:
            normalized_states = {
                state.strip().upper()
                for state in states
            }

            dataframe = dataframe[
                dataframe["state"]
                .astype(str)
                .str.strip()
                .str.upper()
                .isin(
                    normalized_states
                )
            ]

        return (
            dataframe
            .sort_values(
                "expansion_opportunity_score",
                ascending=False,
            )
            .head(top_n)
            .reset_index(
                drop=True
            )
        )

    def get_airport_score(
        self,
        airport_code: str,
    ) -> dict:

        airport_code = (
            airport_code
            .strip()
            .upper()
        )

        dataframe = (
            self.build_scored_dataset()
        )

        result = dataframe[
            dataframe[
                "airport_code"
            ]
            == airport_code
        ]

        if result.empty:
            raise ValueError(
                f"No score available for "
                f"{airport_code}"
            )

        return (
            result
            .iloc[0]
            .to_dict()
        )

    @staticmethod
    def _percentile_score(
        series: pd.Series,
        winsorize: bool = False,
    ) -> pd.Series:

        numeric = pd.to_numeric(
            series,
            errors="coerce",
        )

        if winsorize:
            valid = numeric.dropna()

            if len(valid) >= 20:
                lower = valid.quantile(
                    0.05
                )

                upper = valid.quantile(
                    0.95
                )

                numeric = numeric.clip(
                    lower=lower,
                    upper=upper,
                )

        return (
            numeric.rank(
                method="average",
                pct=True,
            )
            * 100
        )

    @staticmethod
    def _weighted_score(
        dataframe: pd.DataFrame,
        weights: dict[str, float],
    ) -> tuple[
        pd.Series,
        pd.Series,
    ]:

        weighted_sum = pd.Series(
            0.0,
            index=dataframe.index,
        )

        available_weight = pd.Series(
            0.0,
            index=dataframe.index,
        )

        for column, weight in (
            weights.items()
        ):
            available = (
                dataframe[column]
                .notna()
            )

            weighted_sum = (
                weighted_sum
                + dataframe[column]
                .fillna(0)
                * weight
            )

            available_weight = (
                available_weight
                + available.astype(float)
                * weight
            )

        score = weighted_sum.div(
            available_weight.replace(
                0,
                pd.NA,
            )
        )

        return (
            score,
            available_weight,
        )