from __future__ import annotations

import json
from datetime import datetime, timezone

import pandas as pd

from airport_intelligence.clients.faa_taf import (
    FaaTafClient,
)
from airport_intelligence.config import (
    FAA_TAF_PARQUET_PATH,
    FAA_TAF_VINTAGE,
    FRESHNESS_METADATA_PATH,
)


def main() -> None:
    print(
        f"Downloading FAA {FAA_TAF_VINTAGE} TAF..."
    )

    client = FaaTafClient()

    rows = client.download_and_prepare()

    dataframe = pd.DataFrame(
        [
            row.model_dump()
            for row in rows
        ]
    )

    FAA_TAF_PARQUET_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    dataframe.to_parquet(
        FAA_TAF_PARQUET_PATH,
        index=False,
    )

    # Preserve metadata we already have
    # for BTS On-Time.
    metadata = {}

    if FRESHNESS_METADATA_PATH.exists():
        with FRESHNESS_METADATA_PATH.open(
            "r",
            encoding="utf-8",
        ) as file:
            metadata = json.load(file)

    metadata["FAA_TAF"] = {
        "source": "FAA Terminal Area Forecast",
        "forecast_vintage": FAA_TAF_VINTAGE,
        "year_start": int(
            dataframe["year"].min()
        ),
        "year_end": int(
            dataframe["year"].max()
        ),
        "records": len(dataframe),
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
    }

    with FRESHNESS_METADATA_PATH.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            metadata,
            file,
            ensure_ascii=False,
            indent=2,
        )

    print()
    print("=== FAA TAF STORE CREATED ===")

    print(
        f"Parquet: {FAA_TAF_PARQUET_PATH}"
    )

    print(
        f"Records: {len(dataframe):,}"
    )

    print(
        f"Years: "
        f"{dataframe['year'].min()} "
        f"through "
        f"{dataframe['year'].max()}"
    )

    print()
    print("=== SFO SAMPLE ===")

    sfo = dataframe[
        dataframe["airport_code"] == "SFO"
    ]

    print(
        sfo[
            sfo["year"].isin(
                [
                    2024,
                    2025,
                    2026,
                    2030,
                ]
            )
        ][
            [
                "airport_code",
                "year",
                "scenario",
                "is_forecast",
                "total_enplanements",
                "commercial_operations",
            ]
        ].to_string(
            index=False
        )
    )


if __name__ == "__main__":
    main()