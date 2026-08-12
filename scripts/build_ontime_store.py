from __future__ import annotations

import json
from datetime import datetime, timezone

import pandas as pd

from airport_intelligence.config import PROJECT_ROOT
from airport_intelligence.data.gateway import (
    AirportDataGateway,
)
from airport_intelligence.services.freshness import (
    freshness_service,
)


CACHE_DIR = (
    PROJECT_ROOT
    / "data"
    / "cache"
)

PREPARED_DIR = (
    PROJECT_ROOT
    / "data"
    / "prepared"
)

METADATA_DIR = (
    PROJECT_ROOT
    / "data"
    / "metadata"
)

ONTIME_PARQUET_PATH = (
    PREPARED_DIR
    / "bts_ontime_airport_monthly.parquet"
)

FRESHNESS_PATH = (
    METADATA_DIR
    / "freshness.json"
)


def _parse_period(
    period: str,
) -> tuple[int, int]:
    """
    Convert YYYY-MM into (year, month).
    """

    year_text, month_text = (
        period.split(
            "-",
            1,
        )
    )

    return (
        int(year_text),
        int(month_text),
    )


def _format_period(
    year: int,
    month: int,
) -> str:
    """
    Convert year/month into YYYY-MM.
    """

    return (
        f"{year:04d}-"
        f"{month:02d}"
    )


def _next_month(
    year: int,
    month: int,
) -> tuple[int, int]:

    if month == 12:
        return (
            year + 1,
            1,
        )

    return (
        year,
        month + 1,
    )


def _previous_month(
    year: int,
    month: int,
) -> tuple[int, int]:

    if month == 1:
        return (
            year - 1,
            12,
        )

    return (
        year,
        month - 1,
    )


def _month_range(
    start_year: int,
    start_month: int,
    end_year: int,
    end_month: int,
) -> list[tuple[int, int]]:
    """
    Return an inclusive list of months.
    """

    periods: list[
        tuple[int, int]
    ] = []

    current_year = (
        start_year
    )

    current_month = (
        start_month
    )

    while (
        current_year,
        current_month,
    ) <= (
        end_year,
        end_month,
    ):

        periods.append(
            (
                current_year,
                current_month,
            )
        )

        (
            current_year,
            current_month,
        ) = _next_month(
            current_year,
            current_month,
        )

    return periods


def _trailing_months(
    end_year: int,
    end_month: int,
    count: int,
) -> list[tuple[int, int]]:
    """
    Return the trailing N months ending at the
    supplied year/month.
    """

    periods: list[
        tuple[int, int]
    ] = [
        (
            end_year,
            end_month,
        )
    ]

    current_year = (
        end_year
    )

    current_month = (
        end_month
    )

    for _ in range(
        count - 1
    ):

        (
            current_year,
            current_month,
        ) = _previous_month(
            current_year,
            current_month,
        )

        periods.append(
            (
                current_year,
                current_month,
            )
        )

    periods.reverse()

    return periods


def _get_cached_periods(
) -> list[tuple[int, int]]:
    """
    Determine which BTS On-Time months already
    exist in the local JSON cache.
    """

    periods: list[
        tuple[int, int]
    ] = []

    for path in CACHE_DIR.glob(
        "bts_ontime_*.json"
    ):

        name = path.stem

        # Expected:
        # bts_ontime_2026_06

        parts = (
            name.split(
                "_"
            )
        )

        if len(parts) < 4:
            continue

        try:
            year = int(
                parts[-2]
            )

            month = int(
                parts[-1]
            )

        except ValueError:
            continue

        if not 1 <= month <= 12:
            continue

        periods.append(
            (
                year,
                month,
            )
        )

    return sorted(
        set(
            periods
        )
    )


def _refresh_missing_months(
) -> str:
    """
    Check the official BTS source for the latest
    available On-Time month and download any months
    missing from the local cache.

    Returns the latest official period.
    """

    freshness = (
        freshness_service
        .check_bts_ontime(
            force_source_check=True
        )
    )

    official_latest = (
        freshness.get(
            "official_latest"
        )
    )

    if not official_latest:
        raise RuntimeError(
            "Could not determine the latest "
            "official BTS On-Time period. "
            f"Freshness result: {freshness}"
        )

    (
        official_year,
        official_month,
    ) = _parse_period(
        official_latest
    )

    cached_periods = (
        _get_cached_periods()
    )

    if cached_periods:

        latest_cached = max(
            cached_periods
        )

        if (
            latest_cached
            >= (
                official_year,
                official_month,
            )
        ):
            print(
                "BTS On-Time cache is already "
                f"current through {official_latest}."
            )

            return official_latest

        (
            start_year,
            start_month,
        ) = _next_month(
            latest_cached[0],
            latest_cached[1],
        )

        periods_to_fetch = (
            _month_range(
                start_year=start_year,
                start_month=start_month,
                end_year=official_year,
                end_month=official_month,
            )
        )

    else:
        # If this project is being built from scratch,
        # download a trailing 12-month window.
        periods_to_fetch = (
            _trailing_months(
                end_year=official_year,
                end_month=official_month,
                count=12,
            )
        )

    gateway = (
        AirportDataGateway()
    )

    print()
    print(
        "=== REFRESHING BTS ON-TIME CACHE ==="
    )

    for (
        year,
        month,
    ) in periods_to_fetch:

        period = _format_period(
            year,
            month,
        )

        print(
            f"Downloading {period}..."
        )

        metrics = (
            gateway.get_ontime_month(
                year=year,
                month=month,
                force_refresh=False,
            )
        )

        print(
            f"  {len(metrics):,} "
            "airport records cached"
        )

    return official_latest


def _load_existing_metadata(
) -> dict:
    """
    Load freshness metadata without destroying
    metadata belonging to other sources.
    """

    if not FRESHNESS_PATH.exists():
        return {}

    try:
        with FRESHNESS_PATH.open(
            "r",
            encoding="utf-8",
        ) as file:

            metadata = (
                json.load(
                    file
                )
            )

    except (
        OSError,
        json.JSONDecodeError,
    ):
        return {}

    if not isinstance(
        metadata,
        dict,
    ):
        return {}

    return metadata


def _update_freshness_metadata(
    ontime_metadata: dict,
) -> None:
    """
    Update only BTS_ONTIME while preserving
    FAA_TAF and BTS_T100_SEGMENT metadata.
    """

    metadata = (
        _load_existing_metadata()
    )

    # Support either:
    #
    # {
    #   "BTS_ONTIME": ...
    # }
    #
    # or:
    #
    # {
    #   "sources": {
    #       "BTS_ONTIME": ...
    #   }
    # }

    if isinstance(
        metadata.get(
            "sources"
        ),
        dict,
    ):
        metadata[
            "sources"
        ][
            "BTS_ONTIME"
        ] = ontime_metadata

    else:
        metadata[
            "BTS_ONTIME"
        ] = ontime_metadata

    with FRESHNESS_PATH.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            metadata,
            file,
            ensure_ascii=False,
            indent=2,
        )


def main() -> None:

    CACHE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    PREPARED_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    METADATA_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    # -----------------------------------------------------
    # Step 1:
    # Check the real official source and download
    # missing months into the JSON cache.
    # -----------------------------------------------------

    official_latest = (
        _refresh_missing_months()
    )

    # -----------------------------------------------------
    # Step 2:
    # Load all cached monthly airport aggregates.
    # -----------------------------------------------------

    cache_files = sorted(
        CACHE_DIR.glob(
            "bts_ontime_*.json"
        )
    )

    if not cache_files:
        raise RuntimeError(
            "No BTS On-Time cache files found."
        )

    rows: list[
        dict
    ] = []

    for path in cache_files:

        print(
            f"Reading {path.name}"
        )

        with path.open(
            "r",
            encoding="utf-8",
        ) as file:

            payload = (
                json.load(
                    file
                )
            )

        rows.extend(
            payload.get(
                "data",
                [],
            )
        )

    if not rows:
        raise RuntimeError(
            "BTS On-Time cache files "
            "contain no data."
        )

    # -----------------------------------------------------
    # Step 3:
    # Build deterministic analytical store.
    # -----------------------------------------------------

    dataframe = (
        pd.DataFrame(
            rows
        )
    )

    dataframe = (
        dataframe
        .drop_duplicates(
            subset=[
                "airport_code",
                "year",
                "month",
            ],
            keep="last",
        )
        .sort_values(
            [
                "year",
                "month",
                "airport_code",
            ]
        )
        .reset_index(
            drop=True
        )
    )

    dataframe.to_parquet(
        ONTIME_PARQUET_PATH,
        index=False,
    )

    # -----------------------------------------------------
    # Step 4:
    # Determine actual prepared coverage.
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
        .reset_index(
            drop=True
        )
    )

    earliest_row = (
        periods.iloc[0]
    )

    latest_row = (
        periods.iloc[-1]
    )

    earliest_period = (
        _format_period(
            int(
                earliest_row[
                    "year"
                ]
            ),
            int(
                earliest_row[
                    "month"
                ]
            ),
        )
    )

    latest_period = (
        _format_period(
            int(
                latest_row[
                    "year"
                ]
            ),
            int(
                latest_row[
                    "month"
                ]
            ),
        )
    )

    # -----------------------------------------------------
    # Step 5:
    # Update ONLY BTS_ONTIME freshness metadata.
    # -----------------------------------------------------

    ontime_metadata = {
        "source":
            "BTS On-Time Performance",

        "prepared_from":
            (
                "Official BTS monthly "
                "source files"
            ),

        "period_start":
            earliest_period,

        "loaded_through":
            latest_period,

        "official_latest_at_build":
            official_latest,

        "months_included":
            len(
                periods
            ),

        "airport_month_records":
            len(
                dataframe
            ),

        "generated_at":
            datetime.now(
                timezone.utc
            ).isoformat(),
    }

    _update_freshness_metadata(
        ontime_metadata
    )

    # -----------------------------------------------------
    # Result
    # -----------------------------------------------------

    print()
    print(
        "=== ON-TIME STORE CREATED ==="
    )

    print(
        f"Parquet: "
        f"{ONTIME_PARQUET_PATH}"
    )

    print(
        f"Records: "
        f"{len(dataframe):,}"
    )

    print(
        f"Period: "
        f"{earliest_period} "
        f"through {latest_period}"
    )

    print(
        f"Official latest: "
        f"{official_latest}"
    )

    print(
        f"Months: "
        f"{len(periods)}"
    )

    print(
        f"Metadata: "
        f"{FRESHNESS_PATH}"
    )

    if (
        latest_period
        == official_latest
    ):
        print(
            "Freshness: CURRENT"
        )
    else:
        print(
            "Freshness: NOT CURRENT"
        )


if __name__ == "__main__":
    main()