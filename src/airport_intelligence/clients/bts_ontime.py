from __future__ import annotations

import re
from io import BytesIO
from zipfile import ZipFile

import httpx
import pandas as pd

from airport_intelligence.models import AirportOnTimeMetrics


class BtsOnTimeError(RuntimeError):
    pass


class BtsOnTimeClient:
    PREZIP_URL = "https://transtats.bts.gov/PREZIP/"

    FILE_URL = (
        PREZIP_URL
        + "On_Time_Reporting_Carrier_On_Time_Performance_"
        "1987_present_{year}_{month}.zip"
    )

    REQUIRED_COLUMNS = [
        "Origin",
        "DepDelayMinutes",
        "DepDel15",
        "TaxiOut",
        "Cancelled",
    ]

    def get_latest_available_period(
        self,
    ) -> tuple[int, int]:
        """
        Reads the BTS PREZIP index and detects the latest
        published On-Time monthly file.
        """

        try:
            response = httpx.get(
                self.PREZIP_URL,
                timeout=30.0,
                follow_redirects=True,
            )
            response.raise_for_status()

        except httpx.HTTPError as exc:
            raise BtsOnTimeError(
                "Failed to determine latest BTS On-Time period"
            ) from exc

        pattern = (
            r"On_Time_Reporting_Carrier_On_Time_Performance_"
            r"1987_present_(\d{4})_(\d{1,2})\.zip"
        )

        matches = re.findall(
            pattern,
            response.text,
            flags=re.IGNORECASE,
        )

        periods = [
            (int(year), int(month))
            for year, month in matches
            if 1 <= int(month) <= 12
        ]

        if not periods:
            raise BtsOnTimeError(
                "Could not detect latest BTS On-Time period"
            )

        return max(periods)

    def get_month_metrics(
        self,
        year: int,
        month: int,
    ) -> list[AirportOnTimeMetrics]:
        """
        Downloads one BTS monthly flight file and aggregates
        metrics for ALL origin airports.

        This is intentionally done once per month so the same
        source file can serve SFO, LAX, BOS, etc.
        """

        dataframe = self._download_month(
            year=year,
            month=month,
        )

        dataframe["Origin"] = (
            dataframe["Origin"]
            .astype(str)
            .str.strip()
            .str.upper()
        )

        results: list[AirportOnTimeMetrics] = []

        for airport_code, airport_df in dataframe.groupby(
            "Origin"
        ):
            if not airport_code:
                continue

            scheduled_flights = len(airport_df)

            delayed_flights = int(
                pd.to_numeric(
                    airport_df["DepDel15"],
                    errors="coerce",
                )
                .fillna(0)
                .sum()
            )

            cancelled_flights = int(
                pd.to_numeric(
                    airport_df["Cancelled"],
                    errors="coerce",
                )
                .fillna(0)
                .sum()
            )

            departure_delays = pd.to_numeric(
                airport_df["DepDelayMinutes"],
                errors="coerce",
            ).dropna()

            taxi_out_values = pd.to_numeric(
                airport_df["TaxiOut"],
                errors="coerce",
            ).dropna()

            departure_delay_observations = len(
                departure_delays
            )

            departure_delay_minutes_total = float(
                departure_delays.sum()
            )

            taxi_out_observations = len(
                taxi_out_values
            )

            taxi_out_minutes_total = float(
                taxi_out_values.sum()
            )

            delay_rate = (
                delayed_flights
                / scheduled_flights
                * 100
                if scheduled_flights > 0
                else None
            )

            cancellation_rate = (
                cancelled_flights
                / scheduled_flights
                * 100
                if scheduled_flights > 0
                else None
            )

            avg_departure_delay = (
                departure_delay_minutes_total
                / departure_delay_observations
                if departure_delay_observations > 0
                else None
            )

            avg_taxi_out = (
                taxi_out_minutes_total
                / taxi_out_observations
                if taxi_out_observations > 0
                else None
            )

            results.append(
                AirportOnTimeMetrics(
                    airport_code=airport_code,
                    year=year,
                    month=month,
                    scheduled_flights=scheduled_flights,
                    delayed_flights=delayed_flights,
                    cancelled_flights=cancelled_flights,
                    departure_delay_observations=(
                        departure_delay_observations
                    ),
                    departure_delay_minutes_total=(
                        departure_delay_minutes_total
                    ),
                    taxi_out_observations=(
                        taxi_out_observations
                    ),
                    taxi_out_minutes_total=(
                        taxi_out_minutes_total
                    ),
                    delay_rate=delay_rate,
                    cancellation_rate=cancellation_rate,
                    avg_departure_delay_minutes=(
                        avg_departure_delay
                    ),
                    avg_taxi_out_minutes=avg_taxi_out,
                )
            )

        return results

    def get_airport_month_metrics(
        self,
        airport_code: str,
        year: int,
        month: int,
    ) -> AirportOnTimeMetrics:
        airport_code = airport_code.strip().upper()

        all_airports = self.get_month_metrics(
            year=year,
            month=month,
        )

        for metrics in all_airports:
            if metrics.airport_code == airport_code:
                return metrics

        raise BtsOnTimeError(
            f"No BTS On-Time data found for "
            f"{airport_code} in {year}-{month:02d}"
        )

    def _download_month(
        self,
        year: int,
        month: int,
    ) -> pd.DataFrame:
        url = self.FILE_URL.format(
            year=year,
            month=month,
        )

        try:
            response = httpx.get(
                url,
                timeout=120.0,
                follow_redirects=True,
            )

            response.raise_for_status()

        except httpx.HTTPError as exc:
            raise BtsOnTimeError(
                f"Failed to download BTS On-Time "
                f"data for {year}-{month:02d}"
            ) from exc

        try:
            with ZipFile(
                BytesIO(response.content)
            ) as archive:

                csv_files = [
                    name
                    for name in archive.namelist()
                    if name.lower().endswith(".csv")
                ]

                if not csv_files:
                    raise BtsOnTimeError(
                        "BTS ZIP file does not contain a CSV"
                    )

                with archive.open(
                    csv_files[0]
                ) as csv_file:
                    dataframe = pd.read_csv(
                        csv_file,
                        usecols=self.REQUIRED_COLUMNS,
                        low_memory=False,
                    )

        except BtsOnTimeError:
            raise

        except Exception as exc:
            raise BtsOnTimeError(
                f"Failed to parse BTS On-Time "
                f"data for {year}-{month:02d}"
            ) from exc

        return dataframe