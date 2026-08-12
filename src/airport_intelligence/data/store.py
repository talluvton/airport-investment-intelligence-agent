from __future__ import annotations

from pathlib import Path

import pandas as pd

from airport_intelligence.config import (
    BTS_ONTIME_PARQUET_PATH,
    FAA_TAF_PARQUET_PATH,
)
from airport_intelligence.models import (
    AirportForecastYear,
    AirportOnTimeMetrics,
)


class AnalyticalStoreError(RuntimeError):
    pass


class OnTimeAnalyticalStore:
    def __init__(
        self,
        path: Path = BTS_ONTIME_PARQUET_PATH,
    ) -> None:
        self.path = path
        self._dataframe: pd.DataFrame | None = None

    def get_airport_history(
        self,
        airport_code: str,
        months: int = 12,
    ) -> list[AirportOnTimeMetrics]:
        airport_code = airport_code.strip().upper()

        dataframe = self._load()

        # A monotonically increasing month identifier.
        dataframe = dataframe.copy()
        dataframe["_period_index"] = (
            dataframe["year"].astype(int) * 12
            + dataframe["month"].astype(int)
        )

        latest_period_index = int(
            dataframe["_period_index"].max()
        )

        earliest_period_index = (
            latest_period_index - months + 1
        )

        airport_df = dataframe[
            (dataframe["airport_code"].str.upper() == airport_code)
            & (
                dataframe["_period_index"]
                >= earliest_period_index
            )
            & (
                dataframe["_period_index"]
                <= latest_period_index
            )
        ].copy()

        airport_df = airport_df.sort_values(
            ["year", "month"]
        )

        if airport_df.empty:
            raise AnalyticalStoreError(
                f"No prepared BTS On-Time data "
                f"found for {airport_code}"
            )

        airport_df = airport_df.drop(
            columns=["_period_index"]
        )

        return [
            AirportOnTimeMetrics.model_validate(row)
            for row in airport_df.to_dict(
                orient="records"
            )
        ]

    def get_period_range(
        self,
    ) -> tuple[str, str]:
        dataframe = self._load()

        ordered = dataframe.sort_values(
            ["year", "month"]
        )

        first = ordered.iloc[0]
        last = ordered.iloc[-1]

        period_start = (
            f"{int(first['year'])}-"
            f"{int(first['month']):02d}"
        )

        period_end = (
            f"{int(last['year'])}-"
            f"{int(last['month']):02d}"
        )

        return period_start, period_end

    def _load(
        self,
    ) -> pd.DataFrame:
        if self._dataframe is not None:
            return self._dataframe

        if not self.path.exists():
            raise AnalyticalStoreError(
                "Prepared BTS On-Time store is missing: "
                f"{self.path}"
            )

        try:
            dataframe = pd.read_parquet(
                self.path
            )
        except Exception as exc:
            raise AnalyticalStoreError(
                "Failed to read prepared BTS On-Time store"
            ) from exc

        if dataframe.empty:
            raise AnalyticalStoreError(
                "Prepared BTS On-Time store is empty"
            )

        self._dataframe = dataframe

        return dataframe


class TafAnalyticalStore:
    def __init__(
        self,
        path: Path = FAA_TAF_PARQUET_PATH,
    ) -> None:
        self.path = path
        self._dataframe: pd.DataFrame | None = None

    def get_airport_year(
        self,
        airport_code: str,
        year: int,
    ) -> AirportForecastYear:
        airport_code = airport_code.strip().upper()

        dataframe = self._load()

        result = dataframe[
            (dataframe["airport_code"].str.upper() == airport_code)
            & (dataframe["year"] == year)
        ]

        if result.empty:
            raise AnalyticalStoreError(
                f"No FAA TAF data found for "
                f"{airport_code} in {year}"
            )

        row = result.iloc[0].to_dict()

        return AirportForecastYear.model_validate(
            row
        )

    def get_forecast_window(
        self,
        airport_code: str,
        base_year: int = 2025,
        forecast_year: int = 2030,
    ) -> tuple[
        AirportForecastYear,
        AirportForecastYear,
    ]:
        base = self.get_airport_year(
            airport_code=airport_code,
            year=base_year,
        )

        forecast = self.get_airport_year(
            airport_code=airport_code,
            year=forecast_year,
        )

        if not base.is_forecast:
            raise AnalyticalStoreError(
                f"{airport_code} {base_year} "
                "is not marked as FAA forecast data"
            )

        if not forecast.is_forecast:
            raise AnalyticalStoreError(
                f"{airport_code} {forecast_year} "
                "is not marked as FAA forecast data"
            )

        return base, forecast

    def _load(
        self,
    ) -> pd.DataFrame:
        if self._dataframe is not None:
            return self._dataframe

        if not self.path.exists():
            raise AnalyticalStoreError(
                "Prepared FAA TAF store is missing: "
                f"{self.path}"
            )

        try:
            dataframe = pd.read_parquet(
                self.path
            )

        except Exception as exc:
            raise AnalyticalStoreError(
                "Failed to read FAA TAF analytical store"
            ) from exc

        if dataframe.empty:
            raise AnalyticalStoreError(
                "FAA TAF analytical store is empty"
            )

        self._dataframe = dataframe

        return dataframe