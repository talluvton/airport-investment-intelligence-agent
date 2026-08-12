from io import BytesIO
from zipfile import ZipFile

import httpx
import pandas as pd

from airport_intelligence.config import FAA_TAF_URL


def read_excel(
    archive: ZipFile,
    filename: str,
) -> pd.DataFrame:
    with archive.open(filename) as file:
        content = BytesIO(file.read())

    dataframe = pd.read_excel(
        content,
        sheet_name="Sheet1",
    )

    dataframe.columns = (
        dataframe.columns
        .str.strip()
        .str.lower()
    )

    return dataframe


def main() -> None:
    print("Downloading FAA TAF...")

    response = httpx.get(
        FAA_TAF_URL,
        timeout=120.0,
        follow_redirects=True,
    )
    response.raise_for_status()

    with ZipFile(BytesIO(response.content)) as archive:
        enplanements = read_excel(
            archive,
            "Enplanements.xlsx",
        )

        operations = read_excel(
            archive,
            "AirportsOperations.xlsx",
        )

    print()
    print("=== ENPLANEMENTS SCENARIOS ===")

    print(
        enplanements.groupby("scenario")["ayear"]
        .agg(["min", "max", "count"])
    )

    print()
    print("=== OPERATIONS SCENARIOS ===")

    print(
        operations.groupby("scenario")["ayear"]
        .agg(["min", "max", "count"])
    )

    enplanements["locid"] = (
        enplanements["locid"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    operations["locid"] = (
        operations["locid"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    print()
    print("=== SFO ENPLANEMENT SCENARIOS ===")

    sfo_enplanements = enplanements[
        enplanements["locid"] == "SFO"
    ]

    print(
        sfo_enplanements.groupby("scenario")["ayear"]
        .agg(["min", "max", "count"])
    )

    print()
    print("=== SFO SAMPLE YEARS ===")

    print(
        sfo_enplanements[
            sfo_enplanements["ayear"].isin(
                [2024, 2025, 2026, 2030, 2050, 2055]
            )
        ][
            [
                "locid",
                "scenario",
                "ayear",
                "aac",
                "aat",
                "commuter",
                "us_flag",
                "frgn_flag",
            ]
        ].to_string(index=False)
    )

    print()
    print("=== SFO OPERATIONS SAMPLE ===")

    sfo_operations = operations[
        operations["locid"] == "SFO"
    ]

    print(
        sfo_operations[
            sfo_operations["ayear"].isin(
                [2024, 2025, 2026, 2030, 2050, 2055]
            )
        ][
            [
                "locid",
                "scenario",
                "ayear",
                "itn_ac",
                "itn_at",
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()