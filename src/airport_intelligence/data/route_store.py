from __future__ import annotations

from pathlib import Path

import pandas as pd

from airport_intelligence.config import (
    BTS_T100_ROUTE_STORE_PATH,
)


class RouteAnalyticalStore:
    """
    Lazy-loading analytical store for prepared
    BTS T-100 route-level data.
    """

    REQUIRED_COLUMNS = {
        "origin",
        "dest",
        "departures",
        "passengers",
        "distance_miles",
        "is_long_haul",
        "period_start",
        "period_end",
        "long_haul_threshold_miles",
    }

    def __init__(
        self,
        path: Path = BTS_T100_ROUTE_STORE_PATH,
    ) -> None:
        self.path = path
        self._dataframe: pd.DataFrame | None = None

    def _load(
        self,
    ) -> pd.DataFrame:

        if self._dataframe is not None:
            return self._dataframe

        if not self.path.exists():
            raise FileNotFoundError(
                f"Route analytical store not found: "
                f"{self.path}. "
                "Run scripts/build_route_store.py first."
            )

        dataframe = pd.read_parquet(
            self.path
        )

        missing_columns = (
            self.REQUIRED_COLUMNS
            - set(
                dataframe.columns
            )
        )

        if missing_columns:
            raise RuntimeError(
                "Route store is missing required columns: "
                + ", ".join(
                    sorted(
                        missing_columns
                    )
                )
            )

        dataframe[
            "origin"
        ] = (
            dataframe[
                "origin"
            ]
            .astype(str)
            .str.strip()
            .str.upper()
        )

        dataframe[
            "dest"
        ] = (
            dataframe[
                "dest"
            ]
            .astype(str)
            .str.strip()
            .str.upper()
        )

        self._dataframe = dataframe

        return self._dataframe

    def get_airport_routes(
        self,
        airport_code: str,
    ) -> pd.DataFrame:

        airport_code = (
            airport_code
            .strip()
            .upper()
        )

        dataframe = self._load()

        routes = dataframe[
            dataframe[
                "origin"
            ] == airport_code
        ].copy()

        if routes.empty:
            raise ValueError(
                f"No T-100 route data found "
                f"for airport {airport_code}."
            )

        return routes