from __future__ import annotations

import re
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from airport_intelligence.config import (
    ROUTE_DOWNLOAD_DIR,
)


YEARS_TO_CHECK = [
    2025,
    2026,
]


def _normalize_column_name(
    value: str,
) -> str:
    """
    Convert column names such as:

        DEPARTURES_PERFORMED
        Departures Performed
        departures-performed

    into:

        departuresperformed
    """

    return re.sub(
        r"[^a-z0-9]",
        "",
        str(value).lower(),
    )


def _find_column(
    columns: list[str],
    aliases: list[str],
) -> str | None:

    normalized_columns = {
        _normalize_column_name(column): column
        for column in columns
    }

    for alias in aliases:

        normalized_alias = (
            _normalize_column_name(alias)
        )

        if normalized_alias in normalized_columns:

            return normalized_columns[
                normalized_alias
            ]

    return None


def _read_csv_from_zip(
    path: Path,
) -> pd.DataFrame:

    with ZipFile(path) as archive:

        csv_files = [
            name
            for name in archive.namelist()
            if name.lower().endswith(
                ".csv"
            )
        ]

        if not csv_files:

            raise RuntimeError(
                f"No CSV found inside {path.name}"
            )

        frames: list[pd.DataFrame] = []

        for csv_name in csv_files:

            print(
                f"CSV inside ZIP: {csv_name}"
            )

            with archive.open(
                csv_name
            ) as file:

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


def _inspect_zip(
    expected_year: int,
) -> None:

    path = (
        ROUTE_DOWNLOAD_DIR
        / f"t100_segment_{expected_year}.zip"
    )

    print()
    print(
        "================================"
    )

    print(
        f"CHECKING {path.name}"
    )

    print(
        "================================"
    )

    if not path.exists():

        print(
            f"ERROR: file does not exist: {path}"
        )

        return

    dataframe = _read_csv_from_zip(
        path
    )

    print()
    print(
        f"Rows: {len(dataframe):,}"
    )

    print()
    print(
        "ACTUAL COLUMNS:"
    )

    for column in dataframe.columns:

        print(
            f"  - {column}"
        )

    # =====================================================
    # Find the important columns dynamically
    # =====================================================

    columns = dataframe.columns.tolist()

    year_column = _find_column(
        columns,
        [
            "YEAR",
            "Year",
        ],
    )

    month_column = _find_column(
        columns,
        [
            "MONTH",
            "Month",
        ],
    )

    departures_column = _find_column(
        columns,
        [
            "DEPARTURES_PERFORMED",
            "DEP_PERFORMED",
            "DEPPERFORMED",
            "Departures Performed",
            "DepPerformed",
        ],
    )

    passengers_column = _find_column(
        columns,
        [
            "PASSENGERS",
            "Passengers",
        ],
    )

    print()
    print(
        "DETECTED COLUMNS:"
    )

    print(
        f"YEAR: {year_column}"
    )

    print(
        f"MONTH: {month_column}"
    )

    print(
        f"DEPARTURES: {departures_column}"
    )

    print(
        f"PASSENGERS: {passengers_column}"
    )

    # =====================================================
    # We must at least have YEAR
    # =====================================================

    if year_column is None:

        print()
        print(
            "ERROR: no YEAR column found."
        )

        return

    dataframe[
        year_column
    ] = pd.to_numeric(
        dataframe[
            year_column
        ],
        errors="coerce",
    )

    # =====================================================
    # Show years contained in this ZIP
    # =====================================================

    print()
    print(
        "YEARS FOUND:"
    )

    year_counts = (
        dataframe[
            year_column
        ]
        .dropna()
        .astype(int)
        .value_counts()
        .sort_index()
    )

    print(
        year_counts.to_string()
    )

    actual_years = set(
        dataframe[
            year_column
        ]
        .dropna()
        .astype(int)
        .unique()
    )

    print()

    if expected_year in actual_years:

        print(
            f"OK: expected year "
            f"{expected_year} exists."
        )

    else:

        print(
            f"ERROR: expected year "
            f"{expected_year} is NOT in this ZIP."
        )

    # =====================================================
    # If departures is missing, report it instead of
    # crashing.
    # =====================================================

    if departures_column is None:

        print()
        print(
            "IMPORTANT:"
        )

        print(
            "No departures-performed column "
            "was found in this ZIP."
        )

        print(
            "This means the MCP download did not "
            "select the required departures field."
        )

        return

    dataframe[
        departures_column
    ] = pd.to_numeric(
        dataframe[
            departures_column
        ],
        errors="coerce",
    )

    if passengers_column is not None:

        dataframe[
            passengers_column
        ] = pd.to_numeric(
            dataframe[
                passengers_column
            ],
            errors="coerce",
        )

    # =====================================================
    # Actual performed activity
    # =====================================================

    performed = dataframe[
        dataframe[
            departures_column
        ] > 0
    ].copy()

    print()
    print(
        f"Rows with performed departures: "
        f"{len(performed):,}"
    )

    if performed.empty:

        print(
            "ERROR: no rows with performed "
            "departures were found."
        )

        return

    if month_column is None:

        print()
        print(
            "MONTH column not found, "
            "so monthly coverage cannot be displayed."
        )

        return

    performed[
        month_column
    ] = pd.to_numeric(
        performed[
            month_column
        ],
        errors="coerce",
    )

    aggregation = {
        "rows": (
            departures_column,
            "size",
        ),

        "departures": (
            departures_column,
            "sum",
        ),
    }

    if passengers_column is not None:

        aggregation[
            "passengers"
        ] = (
            passengers_column,
            "sum",
        )

    coverage = (
        performed
        .groupby(
            [
                year_column,
                month_column,
            ]
        )
        .agg(
            **aggregation
        )
        .reset_index()
        .sort_values(
            [
                year_column,
                month_column,
            ]
        )
    )

    print()
    print(
        "PERFORMED ACTIVITY BY MONTH:"
    )

    print(
        coverage.to_string(
            index=False
        )
    )

    print()
    print(
        "================================"
    )

    print(
        f"RESULT FOR EXPECTED YEAR "
        f"{expected_year}"
    )

    print(
        "================================"
    )

    expected_year_rows = performed[
        performed[
            year_column
        ] == expected_year
    ]

    print(
        f"Rows with performed departures: "
        f"{len(expected_year_rows):,}"
    )

    print(
        "Performed departures: "
        f"{expected_year_rows[departures_column].sum():,.0f}"
    )

    if passengers_column is not None:

        print(
            "Passengers: "
            f"{expected_year_rows[passengers_column].sum():,.0f}"
        )


def main() -> None:

    for year in YEARS_TO_CHECK:

        _inspect_zip(
            expected_year=year
        )


if __name__ == "__main__":
    main()