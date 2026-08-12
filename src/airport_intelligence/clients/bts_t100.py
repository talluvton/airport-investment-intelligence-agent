from __future__ import annotations

import httpx
from datetime import datetime

from airport_intelligence.config import (
    BTS_REQUEST_TIMEOUT_SECONDS,
    BTS_T100_ORIGIN_API_URL,
)
from airport_intelligence.models import AirportTrafficMonth


class BtsApiError(RuntimeError):
    pass


class BtsT100Client:
    def __init__(self) -> None:
        self.base_url = BTS_T100_ORIGIN_API_URL

    def get_airport_history(
        self,
        airport_code: str,
        start_year: int | None = None,
    ) -> list[AirportTrafficMonth]:
        airport_code = airport_code.strip().upper()

        where_clause = (
            f"upper(origin_airport_code) = '{airport_code}'"
        )

        if start_year is not None:
            where_clause += f" AND year >= '{start_year}'"

        params = {
            "$where": where_clause,
            "$order": "year ASC, reporting_month ASC",
            "$limit": 5000,
        }

        try:
            response = httpx.get(
                self.base_url,
                params=params,
                timeout=BTS_REQUEST_TIMEOUT_SECONDS,
            )
            response.raise_for_status()

        except httpx.HTTPError as exc:
            raise BtsApiError(
                f"Failed to retrieve BTS T-100 data for {airport_code}"
            ) from exc

        rows = response.json()

        if not rows:
            raise BtsApiError(
                f"No BTS T-100 data found for airport {airport_code}"
            )

        return [
            self._parse_row(row)
            for row in rows
        ]

    @staticmethod
    def _parse_row(row: dict) -> AirportTrafficMonth:
        passengers = BtsT100Client._to_int(
            row.get("total_passengers")
        )

        seats = BtsT100Client._to_int(
            row.get("total_seats")
        )

        departures = BtsT100Client._to_int(
            row.get("total_departures")
        )

        load_factor = BtsT100Client._to_float(
            row.get("total_load_factor")
        )

        if load_factor is None and seats > 0:
            load_factor = (passengers / seats) * 100

        reporting_month = row.get("reporting_month")

        if reporting_month is None:
            raise BtsApiError(
                "BTS response does not contain 'reporting_month'. "
                f"Available fields: {sorted(row.keys())}"
            )

        reporting_date = datetime.fromisoformat(reporting_month)

        return AirportTrafficMonth(
            airport_code=str(
                row["origin_airport_code"]
            ).strip().upper(),
            year=int(row["year"]),
            month=reporting_date.month,
            departures=departures,
            passengers=passengers,
            seats=seats,
            load_factor=load_factor,
        )

    @staticmethod
    def _to_int(value: object) -> int:
        if value in (None, ""):
            return 0

        return int(float(str(value)))

    @staticmethod
    def _to_float(value: object) -> float | None:
        if value in (None, ""):
            return None

        return float(str(value))

    
    def get_latest_available_period(
        self,
        airport_code: str,
    ) -> str:
        airport_code = airport_code.strip().upper()

        params = {
            "$select": (
                "max(reporting_month) "
                "as latest_reporting_month"
            ),
            "$where": (
                f"upper(origin_airport_code) = "
                f"'{airport_code}'"
            ),
        }

        try:
            response = httpx.get(
                self.base_url,
                params=params,
                timeout=BTS_REQUEST_TIMEOUT_SECONDS,
            )

            response.raise_for_status()

        except httpx.HTTPError as exc:
            raise BtsApiError(
                "Failed to determine latest BTS T-100 "
                f"period for {airport_code}"
            ) from exc

        rows = response.json()

        if not rows:
            raise BtsApiError(
                f"No BTS T-100 metadata found for {airport_code}"
            )

        reporting_month = rows[0].get(
            "latest_reporting_month"
        )

        if not reporting_month:
            raise BtsApiError(
                "BTS did not return a latest reporting month "
                f"for {airport_code}"
            )

        reporting_date = datetime.fromisoformat(
            reporting_month
        )

        return (
            f"{reporting_date.year}-"
            f"{reporting_date.month:02d}"
        )

    def get_latest_available_period_global(
        self,
    ) -> str:
        params = {
            "$select": (
                "max(reporting_month) "
                "as latest_reporting_month"
            ),
        }

        try:
            response = httpx.get(
                self.base_url,
                params=params,
                timeout=BTS_REQUEST_TIMEOUT_SECONDS,
            )

            response.raise_for_status()

        except httpx.HTTPError as exc:
            raise BtsApiError(
                "Failed to determine latest global "
                "BTS T-100 period"
            ) from exc

        rows = response.json()

        if not rows:
            raise BtsApiError(
                "BTS did not return T-100 metadata"
            )

        reporting_month = rows[0].get(
            "latest_reporting_month"
        )

        if not reporting_month:
            raise BtsApiError(
                "BTS did not return the latest "
                "reporting month"
            )

        reporting_date = datetime.fromisoformat(
            reporting_month
        )

        return (
            f"{reporting_date.year}-"
            f"{reporting_date.month:02d}"
        )


    def get_all_airport_history(
        self,
        start_year: int = 2022,
    ) -> list[AirportTrafficMonth]:
        """
        Bulk retrieval for peer/ranking analysis.

        Starting in 2022 gives enough history to calculate
        a 3-year CAGR for a latest period in 2026.
        """

        page_size = 50000
        offset = 0

        all_rows: list[dict] = []

        while True:
            params = {
                "$select": (
                    "origin_airport_code,"
                    "year,"
                    "reporting_month,"
                    "total_departures,"
                    "total_passengers,"
                    "total_seats,"
                    "total_load_factor"
                ),
                "$where": f"year >= '{start_year}'",
                "$order": (
                    "year ASC, "
                    "reporting_month ASC, "
                    "origin_airport_code ASC"
                ),
                "$limit": page_size,
                "$offset": offset,
            }

            try:
                response = httpx.get(
                    self.base_url,
                    params=params,
                    timeout=120.0,
                )

                response.raise_for_status()

            except httpx.HTTPError as exc:
                raise BtsApiError(
                    "Failed to retrieve bulk "
                    "BTS T-100 airport data"
                ) from exc

            rows = response.json()

            if not rows:
                break

            all_rows.extend(rows)

            if len(rows) < page_size:
                break

            offset += page_size

        if not all_rows:
            raise BtsApiError(
                "Bulk BTS T-100 query returned no data"
            )

        return [
            self._parse_row(row)
            for row in all_rows
        ]