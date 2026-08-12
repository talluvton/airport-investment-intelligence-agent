from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from airport_intelligence.config import (
    BTS_T100_ROUTE_STORE_PATH,
    FRESHNESS_METADATA_PATH,
    ROUTE_DOWNLOAD_DIR,
)


# =========================================================
# Configuration
# =========================================================

LONG_HAUL_THRESHOLD_MILES = 2500

YEARS_TO_LOAD = [
    2025,
    2026,
]


# =========================================================
# Read downloaded ZIP files
# =========================================================

def _read_zip(
    path: Path,
) -> pd.DataFrame:
    """
    Read all CSV files contained inside a TranStats ZIP.
    """

    frames: list[pd.DataFrame] = []

    with ZipFile(path) as archive:

        csv_files = [
            name
            for name in archive.namelist()
            if name.lower().endswith(".csv")
        ]

        if not csv_files:
            raise RuntimeError(
                f"No CSV found inside {path.name}"
            )

        for csv_name in csv_files:

            print(
                f"Reading {csv_name} "
                f"from {path.name}..."
            )

            with archive.open(csv_name) as file:

                dataframe = pd.read_csv(
                    file,
                    low_memory=False,
                )

                frames.append(
                    dataframe
                )

    return pd.concat(
        frames,
        ignore_index=True,
    )


# =========================================================
# Validate and normalize TranStats schema
# =========================================================

def _normalize_dataframe(
    dataframe: pd.DataFrame,
) -> pd.DataFrame:
    """
    Validate the actual schema returned by BTS T-100 Segment.

    Required fields:

    YEAR
    MONTH
    ORIGIN
    DEST
    DISTANCE
    DEPARTURES_PERFORMED
    PASSENGERS

    Seats is intentionally NOT required because it is not
    needed for the long-haul flight-share calculation.
    """

    required_columns = [
        "YEAR",
        "MONTH",
        "ORIGIN",
        "DEST",
        "DISTANCE",
        "DEPARTURES_PERFORMED",
        "PASSENGERS",
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in dataframe.columns
    ]

    if missing_columns:

        print()
        print(
            "Available downloaded columns:"
        )

        print(
            dataframe.columns.tolist()
        )

        raise RuntimeError(
            "Missing required T-100 Segment columns: "
            + ", ".join(
                missing_columns
            )
        )

    dataframe = dataframe[
        required_columns
    ].copy()

    dataframe = dataframe.rename(
        columns={
            "YEAR":
                "year",

            "MONTH":
                "month",

            "ORIGIN":
                "origin",

            "DEST":
                "dest",

            "DISTANCE":
                "distance_miles",

            "DEPARTURES_PERFORMED":
                "departures",

            "PASSENGERS":
                "passengers",
        }
    )

    return dataframe


# =========================================================
# Prepare detailed T-100 data
# =========================================================

def _prepare_dataframe(
    dataframe: pd.DataFrame,
) -> pd.DataFrame:

    numeric_columns = [
        "year",
        "month",
        "distance_miles",
        "departures",
        "passengers",
    ]

    for column in numeric_columns:

        dataframe[column] = pd.to_numeric(
            dataframe[column],
            errors="coerce",
        )

    dataframe = dataframe.dropna(
        subset=[
            "year",
            "month",
            "origin",
            "dest",
            "distance_miles",
            "departures",
        ]
    )

    dataframe["year"] = (
        dataframe["year"]
        .astype(int)
    )

    dataframe["month"] = (
        dataframe["month"]
        .astype(int)
    )

    dataframe["origin"] = (
        dataframe["origin"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    dataframe["dest"] = (
        dataframe["dest"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    # -----------------------------------------------------
    # Keep only valid calendar months
    # -----------------------------------------------------

    dataframe = dataframe[
        dataframe["month"].between(
            1,
            12,
        )
    ].copy()

    # -----------------------------------------------------
    # IMPORTANT:
    #
    # Remove rows with zero performed departures BEFORE
    # deciding what the latest available month is.
    #
    # TranStats can contain rows for future/not-yet-loaded
    # months with zero activity.
    #
    # If we calculate the latest month first, those rows can
    # incorrectly move the trailing-12-month window forward.
    # -----------------------------------------------------

    dataframe = dataframe[
        dataframe[
            "departures"
        ] > 0
    ].copy()

    if dataframe.empty:

        raise RuntimeError(
            "No performed T-100 Segment "
            "departures remained after filtering."
        )

    # -----------------------------------------------------
    # Create sortable month index
    # -----------------------------------------------------

    dataframe[
        "_period_index"
    ] = (
        dataframe["year"] * 12
        + dataframe["month"]
    )

    # -----------------------------------------------------
    # Determine latest month with ACTUAL activity
    # -----------------------------------------------------

    latest_period = int(
        dataframe[
            "_period_index"
        ].max()
    )

    latest_year = (
        (latest_period - 1) // 12
    )

    latest_month = (
        (latest_period - 1) % 12
        + 1
    )

    print()
    print(
        "Latest month with performed departures: "
        f"{latest_year}-{latest_month:02d}"
    )

    # -----------------------------------------------------
    # Latest trailing 12 months
    # -----------------------------------------------------

    start_period = (
        latest_period - 11
    )

    dataframe = dataframe[
        dataframe[
            "_period_index"
        ].between(
            start_period,
            latest_period,
        )
    ].copy()

    if dataframe.empty:

        raise RuntimeError(
            "No T-100 Segment rows remained "
            "inside the trailing 12-month window."
        )

    # -----------------------------------------------------
    # Long-haul analytical assumption
    #
    # This is our analytical definition,
    # not an official BTS definition.
    # -----------------------------------------------------

    dataframe[
        "is_long_haul"
    ] = (
        dataframe[
            "distance_miles"
        ]
        >= LONG_HAUL_THRESHOLD_MILES
    )

    return dataframe


# =========================================================
# Build route-level analytical store
# =========================================================

def _build_route_store(
    dataframe: pd.DataFrame,
) -> pd.DataFrame:
    """
    Aggregate detailed T-100 Segment rows into one row per:

        origin -> destination

    The raw dataset can contain multiple rows for the same
    route because of carrier / aircraft / service detail.
    """

    routes = (
        dataframe
        .groupby(
            [
                "origin",
                "dest",
            ],
            as_index=False,
        )
        .agg(
            departures=(
                "departures",
                "sum",
            ),

            passengers=(
                "passengers",
                "sum",
            ),

            distance_miles=(
                "distance_miles",
                "max",
            ),

            is_long_haul=(
                "is_long_haul",
                "max",
            ),
        )
    )

    # -----------------------------------------------------
    # Clean aggregate numeric fields
    # -----------------------------------------------------

    routes[
        "departures"
    ] = (
        routes[
            "departures"
        ]
        .fillna(0)
        .round()
        .astype(int)
    )

    routes[
        "passengers"
    ] = (
        routes[
            "passengers"
        ]
        .fillna(0)
        .round()
        .astype(int)
    )

    # -----------------------------------------------------
    # Determine actual data period
    # -----------------------------------------------------

    periods = (
        dataframe[
            [
                "year",
                "month",
            ]
        ]
        .drop_duplicates()
        .sort_values(
            [
                "year",
                "month",
            ]
        )
    )

    first_period = (
        periods.iloc[0]
    )

    last_period = (
        periods.iloc[-1]
    )

    period_start = (
        f"{int(first_period['year'])}-"
        f"{int(first_period['month']):02d}"
    )

    period_end = (
        f"{int(last_period['year'])}-"
        f"{int(last_period['month']):02d}"
    )

    routes[
        "period_start"
    ] = period_start

    routes[
        "period_end"
    ] = period_end

    routes[
        "long_haul_threshold_miles"
    ] = (
        LONG_HAUL_THRESHOLD_MILES
    )

    # -----------------------------------------------------
    # Save prepared Parquet
    # -----------------------------------------------------

    BTS_T100_ROUTE_STORE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    routes.to_parquet(
        BTS_T100_ROUTE_STORE_PATH,
        index=False,
    )

    _update_metadata(
        routes=routes,
        period_start=period_start,
        period_end=period_end,
    )

    return routes


# =========================================================
# Freshness metadata
# =========================================================

def _update_metadata(
    routes: pd.DataFrame,
    period_start: str,
    period_end: str,
) -> None:

    metadata = {}

    if FRESHNESS_METADATA_PATH.exists():

        with FRESHNESS_METADATA_PATH.open(
            "r",
            encoding="utf-8",
        ) as file:

            metadata = json.load(
                file
            )

    metadata[
        "BTS_T100_SEGMENT"
    ] = {
        "source":
            "BTS T-100 Segment "
            "(All Carriers)",

        "period_start":
            period_start,

        "loaded_through":
            period_end,

        "route_records":
            int(
                len(routes)
            ),

        "origin_airports":
            int(
                routes[
                    "origin"
                ].nunique()
            ),

        "long_haul_threshold_miles":
            LONG_HAUL_THRESHOLD_MILES,

        "long_haul_definition":
            (
                "Non-stop route distance "
                ">= 2,500 statute miles"
            ),

        "flight_scope":
            (
                "All BTS T-100 departures performed; "
                "passenger and cargo operations included"
            ),

        "generated_at":
            datetime.now(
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


# =========================================================
# Anchorage sanity check
# =========================================================

def _print_anc_check(
    routes: pd.DataFrame,
) -> None:

    anc = routes[
        routes[
            "origin"
        ] == "ANC"
    ].copy()

    print()
    print(
        "================================"
    )

    print(
        "ANC SANITY CHECK"
    )

    print(
        "================================"
    )

    if anc.empty:

        print(
            "No ANC routes found."
        )

        return

    total_departures = int(
        anc[
            "departures"
        ].sum()
    )

    long_haul_departures = int(
        anc.loc[
            anc[
                "is_long_haul"
            ],
            "departures",
        ].sum()
    )

    total_passengers = int(
        anc[
            "passengers"
        ].sum()
    )

    long_haul_passengers = int(
        anc.loc[
            anc[
                "is_long_haul"
            ],
            "passengers",
        ].sum()
    )

    long_haul_flight_share = (
        long_haul_departures
        / total_departures
        * 100
        if total_departures > 0
        else None
    )

    long_haul_passenger_share = (
        long_haul_passengers
        / total_passengers
        * 100
        if total_passengers > 0
        else None
    )

    print(
        f"Period: "
        f"{anc.iloc[0]['period_start']} "
        f"through "
        f"{anc.iloc[0]['period_end']}"
    )

    print(
        f"Routes: "
        f"{len(anc):,}"
    )

    print(
        "Long-haul routes: "
        f"{int(anc['is_long_haul'].sum()):,}"
    )

    print(
        f"Total departures: "
        f"{total_departures:,}"
    )

    print(
        "Long-haul departures: "
        f"{long_haul_departures:,}"
    )

    if long_haul_flight_share is not None:

        print(
            "Long-haul flight share: "
            f"{long_haul_flight_share:.2f}%"
        )

    print(
        f"Total passengers: "
        f"{total_passengers:,}"
    )

    print(
        "Long-haul passengers: "
        f"{long_haul_passengers:,}"
    )

    if long_haul_passenger_share is not None:

        print(
            "Long-haul passenger share: "
            f"{long_haul_passenger_share:.2f}%"
        )

    # -----------------------------------------------------
    # Top long-haul routes
    # -----------------------------------------------------

    print()
    print(
        "Top long-haul routes:"
    )

    top_long_haul_routes = (
        anc[
            anc[
                "is_long_haul"
            ]
        ]
        .sort_values(
            "departures",
            ascending=False,
        )
        .head(15)
    )

    if top_long_haul_routes.empty:

        print(
            "No long-haul routes found."
        )

        return

    print(
        top_long_haul_routes[
            [
                "dest",
                "distance_miles",
                "departures",
                "passengers",
            ]
        ]
        .to_string(
            index=False
        )
    )


# =========================================================
# Main
# =========================================================

def main() -> None:

    frames: list[
        pd.DataFrame
    ] = []

    # -----------------------------------------------------
    # Load ZIP files downloaded by refresh_route_data_mcp.py
    # -----------------------------------------------------

    for year in YEARS_TO_LOAD:

        path = (
            ROUTE_DOWNLOAD_DIR
            / f"t100_segment_{year}.zip"
        )

        if not path.exists():

            raise RuntimeError(
                f"Missing downloaded T-100 file: "
                f"{path}\n"
                "Run refresh_route_data_mcp.py first."
            )

        print()
        print(
            f"Loading {year}..."
        )

        dataframe = _read_zip(
            path
        )

        print(
            f"Raw rows: "
            f"{len(dataframe):,}"
        )

        frames.append(
            dataframe
        )

    # -----------------------------------------------------
    # Combine downloaded years
    # -----------------------------------------------------

    combined = pd.concat(
        frames,
        ignore_index=True,
    )

    print()
    print(
        f"Combined raw rows: "
        f"{len(combined):,}"
    )

    # -----------------------------------------------------
    # Validate + normalize schema
    # -----------------------------------------------------

    combined = (
        _normalize_dataframe(
            combined
        )
    )

    # -----------------------------------------------------
    # Prepare latest complete activity window
    # -----------------------------------------------------

    combined = (
        _prepare_dataframe(
            combined
        )
    )

    # -----------------------------------------------------
    # Build prepared Parquet
    # -----------------------------------------------------

    routes = (
        _build_route_store(
            combined
        )
    )

    print()
    print(
        "================================"
    )

    print(
        "T-100 ROUTE STORE CREATED"
    )

    print(
        "================================"
    )

    print(
        f"Routes: "
        f"{len(routes):,}"
    )

    print(
        "Origin airports: "
        f"{routes['origin'].nunique():,}"
    )

    print(
        f"Saved to: "
        f"{BTS_T100_ROUTE_STORE_PATH}"
    )

    _print_anc_check(
        routes
    )


if __name__ == "__main__":
    main()