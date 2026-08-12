from __future__ import annotations

from io import BytesIO
from zipfile import ZipFile

import httpx
import pandas as pd

from airport_intelligence.config import (
    FAA_TAF_URL,
    FAA_TAF_VINTAGE,
)
from airport_intelligence.models import (
    AirportForecastYear,
)


class FaaTafError(RuntimeError):
    pass


class FaaTafClient:
    def download_and_prepare(
        self,
    ) -> list[AirportForecastYear]:
        content = self._download()

        with ZipFile(BytesIO(content)) as archive:
            airports = self._read_excel(
                archive,
                "Airports.xlsx",
            )

            enplanements = self._read_excel(
                archive,
                "Enplanements.xlsx",
            )

            operations = self._read_excel(
                archive,
                "AirportsOperations.xlsx",
            )

        return self._prepare(
            airports=airports,
            enplanements=enplanements,
            operations=operations,
        )

    def _download(self) -> bytes:
        try:
            response = httpx.get(
                FAA_TAF_URL,
                timeout=120.0,
                follow_redirects=True,
            )

            response.raise_for_status()

        except httpx.HTTPError as exc:
            raise FaaTafError(
                "Failed to download FAA TAF"
            ) from exc

        return response.content

    @staticmethod
    def _read_excel(
        archive: ZipFile,
        filename: str,
    ) -> pd.DataFrame:

        try:
            with archive.open(filename) as file:
                content = BytesIO(
                    file.read()
                )

            return pd.read_excel(
                content,
                sheet_name="Sheet1",
            )

        except Exception as exc:
            raise FaaTafError(
                f"Failed to read {filename}"
            ) from exc

    def _prepare(
        self,
        airports: pd.DataFrame,
        enplanements: pd.DataFrame,
        operations: pd.DataFrame,
    ) -> list[AirportForecastYear]:

        airports.columns = (
            airports.columns
            .str.strip()
            .str.lower()
        )

        enplanements.columns = (
            enplanements.columns
            .str.strip()
            .str.lower()
        )

        operations.columns = (
            operations.columns
            .str.strip()
            .str.lower()
        )

        enplanement_columns = [
            "aac",
            "aat",
            "commuter",
            "us_flag",
            "frgn_flag",
        ]

        for column in enplanement_columns:
            enplanements[column] = pd.to_numeric(
                enplanements[column],
                errors="coerce",
            ).fillna(0)

        enplanements[
            "total_enplanements"
        ] = enplanements[
            enplanement_columns
        ].sum(axis=1)

        for column in [
            "itn_ac",
            "itn_at",
        ]:
            operations[column] = pd.to_numeric(
                operations[column],
                errors="coerce",
            ).fillna(0)

        operations[
            "commercial_operations"
        ] = (
            operations["itn_ac"]
            + operations["itn_at"]
        )

        for dataframe in [
            airports,
            enplanements,
            operations,
        ]:
            dataframe["locid"] = (
                dataframe["locid"]
                .astype(str)
                .str.strip()
                .str.upper()
            )

        combined = enplanements[
            [
                "locid",
                "scenario",
                "ayear",
                "total_enplanements",
            ]
        ].merge(
            operations[
                [
                    "locid",
                    "scenario",
                    "ayear",
                    "commercial_operations",
                ]
            ],
            on=[
                "locid",
                "scenario",
                "ayear",
            ],
            how="outer",
        )

        combined = combined.merge(
            airports[
                [
                    "locid",
                    "aport_name",
                    "city",
                    "state",
                    "hub_size",
                ]
            ],
            on="locid",
            how="left",
        )

        combined[
            "total_enplanements"
        ] = (
            pd.to_numeric(
                combined["total_enplanements"],
                errors="coerce",
            )
            .fillna(0)
            .astype(int)
        )

        combined[
            "commercial_operations"
        ] = (
            pd.to_numeric(
                combined["commercial_operations"],
                errors="coerce",
            )
            .fillna(0)
            .astype(int)
        )

        combined["ayear"] = pd.to_numeric(
            combined["ayear"],
            errors="coerce",
        )

        combined["scenario"] = pd.to_numeric(
            combined["scenario"],
            errors="coerce",
        )

        combined = combined.dropna(
            subset=[
                "ayear",
                "scenario",
            ]
        )

        combined["ayear"] = (
            combined["ayear"].astype(int)
        )

        combined["scenario"] = (
            combined["scenario"].astype(int)
        )

        combined = combined.sort_values(
            [
                "locid",
                "ayear",
                "scenario",
            ]
        )

        return [
            AirportForecastYear(
                airport_code=row["locid"],
                airport_name=self._optional_string(
                    row.get("aport_name")
                ),
                city=self._optional_string(
                    row.get("city")
                ),
                state=self._optional_string(
                    row.get("state")
                ),
                hub_size=self._optional_string(
                    row.get("hub_size")
                ),
                year=int(row["ayear"]),
                scenario=int(row["scenario"]),
                is_forecast=(
                    int(row["scenario"]) == 1
                ),
                total_enplanements=int(
                    row["total_enplanements"]
                ),
                commercial_operations=int(
                    row["commercial_operations"]
                ),
            )
            for _, row in combined.iterrows()
        ]

    @staticmethod
    def _optional_string(
        value: object,
    ) -> str | None:

        if value is None or pd.isna(value):
            return None

        text = str(value).strip()

        return text or None