from __future__ import annotations

import asyncio
import shutil
from pathlib import Path
from zipfile import ZipFile

import pandas as pd
from dotenv import load_dotenv

from agents import Agent, Runner
from agents.mcp import (
    MCPServerStdio,
    create_static_tool_filter,
)

from airport_intelligence.config import (
    BTS_T100_SEGMENT_DOWNLOAD_URL,
    ROUTE_DOWNLOAD_DIR,
)


load_dotenv()


# =========================================================
# Configuration
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

YEARS_TO_DOWNLOAD = [
    2025,
    2026,
]

MAX_DOWNLOAD_ATTEMPTS = 3


REQUIRED_COLUMNS = {
    "YEAR",
    "MONTH",
    "ORIGIN",
    "DEST",
    "DISTANCE",
    "DEPARTURES_PERFORMED",
    "PASSENGERS",
}


# =========================================================
# MCP Agent Instructions
# =========================================================

DOWNLOAD_INSTRUCTIONS = f"""
You are a deterministic data-ingestion browser agent.

Your only responsibility is to download BTS T-100 Segment
(All Carriers) data from the official TranStats website.

Always navigate to:

{BTS_T100_SEGMENT_DOWNLOAD_URL}

The user will provide exactly ONE year.

For that requested year:

1. Select the requested year.

2. Select "All Months".

3. In the field-selection section, SELECT ALL AVAILABLE DATA
   FIELDS.

   Prefer using a "Select All" control if one is available.

   If there is no Select All control, explicitly make sure
   ALL of the following fields are selected before Download:

   - Year
   - Month
   - Origin
   - Dest
   - Distance
   - Departures Performed
   - Passengers

4. Before clicking Download, inspect the form and make sure
   that Distance, Departures Performed, and Passengers are
   all selected at the SAME TIME.

5. Click Download.

6. Trigger the real file download.

7. Stop after downloading that ONE requested year.

Important:

- Use only the official TranStats website.
- Do not invent download URLs.
- Do not calculate aviation metrics.
- Do not download another year.
- Do not report success before clicking the actual Download
  control.
- Selecting only some of the required fields is a failure.
"""


# =========================================================
# Download directory
# =========================================================

def _clear_download_directory() -> None:

    if ROUTE_DOWNLOAD_DIR.exists():

        shutil.rmtree(
            ROUTE_DOWNLOAD_DIR
        )

    ROUTE_DOWNLOAD_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )


def _find_downloads() -> list[Path]:

    files = [
        path
        for path in ROUTE_DOWNLOAD_DIR.rglob("*")
        if (
            path.is_file()
            and path.suffix.lower()
            in {
                ".zip",
                ".csv",
            }
        )
    ]

    return sorted(
        files,
        key=lambda path:
            path.stat().st_mtime,
    )


# =========================================================
# Wait for actual physical download
# =========================================================

async def _wait_for_new_download(
    files_before: set[Path],
) -> Path:
    """
    The LLM saying "download succeeded" is not sufficient.

    Wait until a new ZIP/CSV physically appears on disk and
    its size stops changing.
    """

    for _ in range(180):

        current_files = (
            _find_downloads()
        )

        new_files = [
            path
            for path in current_files
            if (
                path.resolve()
                not in files_before
            )
        ]

        if new_files:

            newest = max(
                new_files,
                key=lambda path:
                    path.stat().st_mtime,
            )

            size_before = (
                newest.stat().st_size
            )

            await asyncio.sleep(
                0.5
            )

            if (
                newest.exists()
                and newest.stat().st_size
                == size_before
                and size_before > 0
            ):

                return newest

        await asyncio.sleep(
            0.5
        )

    raise RuntimeError(
        "The MCP Agent finished, but no completed "
        "ZIP/CSV download appeared on disk."
    )


# =========================================================
# Download schema validation
# =========================================================

def _read_zip_columns(
    path: Path,
) -> set[str]:

    columns: set[str] = set()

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

        for csv_name in csv_files:

            with archive.open(
                csv_name
            ) as file:

                header = pd.read_csv(
                    file,
                    nrows=0,
                )

                columns.update(
                    header.columns.tolist()
                )

    return columns


def _read_csv_columns(
    path: Path,
) -> set[str]:

    dataframe = pd.read_csv(
        path,
        nrows=0,
    )

    return set(
        dataframe.columns.tolist()
    )


def _get_download_columns(
    path: Path,
) -> set[str]:

    if path.suffix.lower() == ".zip":

        return _read_zip_columns(
            path
        )

    if path.suffix.lower() == ".csv":

        return _read_csv_columns(
            path
        )

    raise RuntimeError(
        f"Unsupported download format: {path}"
    )


def _read_year_activity(
    path: Path,
) -> pd.DataFrame:

    validation_columns = [
        "YEAR",
        "DEPARTURES_PERFORMED",
    ]

    frames: list[
        pd.DataFrame
    ] = []

    if path.suffix.lower() == ".csv":

        dataframe = pd.read_csv(
            path,
            usecols=validation_columns,
            low_memory=False,
        )

        frames.append(
            dataframe
        )

    else:

        with ZipFile(path) as archive:

            csv_files = [
                name
                for name in archive.namelist()
                if name.lower().endswith(
                    ".csv"
                )
            ]

            for csv_name in csv_files:

                with archive.open(
                    csv_name
                ) as file:

                    dataframe = pd.read_csv(
                        file,
                        usecols=validation_columns,
                        low_memory=False,
                    )

                    frames.append(
                        dataframe
                    )

    if not frames:

        raise RuntimeError(
            f"No validation data found in {path.name}"
        )

    return pd.concat(
        frames,
        ignore_index=True,
    )


def _validate_download(
    path: Path,
    expected_year: int,
) -> tuple[
    bool,
    list[str],
]:
    """
    Validate BOTH:

    1. The physical schema contains every required field.
    2. The requested year contains actual performed flights.

    This prevents an LLM/browser success message from being
    treated as source of truth.
    """

    actual_columns = (
        _get_download_columns(
            path
        )
    )

    missing_columns = sorted(
        REQUIRED_COLUMNS
        - actual_columns
    )

    print()
    print(
        f"Validating {path.name}..."
    )

    print(
        "Columns downloaded:"
    )

    for column in sorted(
        actual_columns
    ):

        print(
            f"  - {column}"
        )

    if missing_columns:

        print()
        print(
            "VALIDATION FAILED"
        )

        print(
            "Missing required columns:"
        )

        for column in (
            missing_columns
        ):

            print(
                f"  - {column}"
            )

        return (
            False,
            missing_columns,
        )

    activity = (
        _read_year_activity(
            path
        )
    )

    activity[
        "YEAR"
    ] = pd.to_numeric(
        activity["YEAR"],
        errors="coerce",
    )

    activity[
        "DEPARTURES_PERFORMED"
    ] = pd.to_numeric(
        activity[
            "DEPARTURES_PERFORMED"
        ],
        errors="coerce",
    )

    expected_activity = activity[
        (
            activity["YEAR"]
            == expected_year
        )
        & (
            activity[
                "DEPARTURES_PERFORMED"
            ] > 0
        )
    ]

    if expected_activity.empty:

        print()
        print(
            "VALIDATION FAILED"
        )

        print(
            f"The file does not contain actual "
            f"performed departures for {expected_year}."
        )

        return (
            False,
            [
                (
                    f"actual activity "
                    f"for year {expected_year}"
                )
            ],
        )

    total_departures = (
        expected_activity[
            "DEPARTURES_PERFORMED"
        ].sum()
    )

    print()
    print(
        "VALIDATION PASSED"
    )

    print(
        f"Year: {expected_year}"
    )

    print(
        "Required columns: OK"
    )

    print(
        "Performed departures: "
        f"{total_departures:,.0f}"
    )

    return (
        True,
        [],
    )


# =========================================================
# Rename verified file
# =========================================================

def _rename_download_for_year(
    path: Path,
    year: int,
) -> Path:

    suffix = (
        path.suffix.lower()
    )

    target = (
        ROUTE_DOWNLOAD_DIR
        / f"t100_segment_{year}{suffix}"
    )

    if (
        path.resolve()
        == target.resolve()
    ):

        return path

    if target.exists():

        target.unlink()

    path.replace(
        target
    )

    print()
    print(
        f"Verified download saved as: "
        f"{target.name}"
    )

    return target


# =========================================================
# Download one year with deterministic retries
# =========================================================

async def _download_year(
    download_agent: Agent,
    year: int,
) -> Path:

    validation_feedback = ""

    for attempt in range(
        1,
        MAX_DOWNLOAD_ATTEMPTS + 1,
    ):

        print()
        print(
            "================================"
        )

        print(
            f"DOWNLOADING YEAR {year}"
        )

        print(
            f"ATTEMPT {attempt}"
        )

        print(
            "================================"
        )

        files_before = {
            path.resolve()
            for path
            in _find_downloads()
        }

        prompt = (
            f"Download BTS T-100 Segment "
            f"(All Carriers) data for "
            f"{year} only.\n\n"
            f"Select All Months.\n"
            f"Select ALL available fields.\n"
            f"In particular, make absolutely sure "
            f"DISTANCE, DEPARTURES_PERFORMED and "
            f"PASSENGERS are selected together "
            f"before clicking Download."
        )

        if validation_feedback:

            prompt += (
                "\n\nThe previous attempt failed "
                "deterministic validation because "
                "these items were missing:\n"
                f"{validation_feedback}\n\n"
                "Correct that selection before "
                "downloading again."
            )

        result = await Runner.run(
            download_agent,
            prompt,
            max_turns=25,
        )

        print()
        print(
            f"MCP result for {year}:"
        )

        print(
            result.final_output
        )

        downloaded_path = (
            await _wait_for_new_download(
                files_before
            )
        )

        is_valid, problems = (
            _validate_download(
                path=downloaded_path,
                expected_year=year,
            )
        )

        if is_valid:

            return (
                _rename_download_for_year(
                    path=downloaded_path,
                    year=year,
                )
            )

        validation_feedback = (
            ", ".join(
                problems
            )
        )

        print()
        print(
            f"Rejecting invalid "
            f"{year} download."
        )

        if downloaded_path.exists():

            downloaded_path.unlink()

    raise RuntimeError(
        f"Failed to download a valid "
        f"T-100 Segment file for {year} "
        f"after {MAX_DOWNLOAD_ATTEMPTS} attempts."
    )


# =========================================================
# Playwright MCP
# =========================================================

async def _download_with_mcp(
) -> list[Path]:

    relative_output_dir = (
        "data/raw/t100_segment"
    )

    tool_filter = (
        create_static_tool_filter(
            allowed_tool_names=[
                "browser_navigate",
                "browser_snapshot",
                "browser_find",
                "browser_select_option",
                "browser_fill_form",
                "browser_click",
                "browser_wait_for",
                "browser_tabs",
            ]
        )
    )

    playwright_cli = (
        PROJECT_ROOT
        / "node_modules"
        / "@playwright"
        / "mcp"
        / "cli.js"
    )

    if not playwright_cli.exists():

        raise RuntimeError(
            "Playwright MCP is not installed.\n"
            "Run:\n"
            "npm install --save-dev @playwright/mcp"
        )

    downloaded_files: list[
        Path
    ] = []

    async with MCPServerStdio(
        name=(
            "Playwright TranStats Browser"
        ),
        params={
            "command":
                "node",

            "args": [
                str(
                    playwright_cli
                ),

                "--browser",
                "msedge",

                "--isolated",

                "--output-dir",
                relative_output_dir,

                "--timeout-action",
                "15000",

                "--timeout-navigation",
                "120000",
            ],

            "cwd":
                str(
                    PROJECT_ROOT
                ),
        },
        client_session_timeout_seconds=30,
        tool_filter=tool_filter,
        cache_tools_list=True,
    ) as playwright_server:

        download_agent = Agent(
            name=(
                "BTS T-100 Segment "
                "Download Agent"
            ),

            instructions=(
                DOWNLOAD_INSTRUCTIONS
            ),

            mcp_servers=[
                playwright_server
            ],
        )

        for year in (
            YEARS_TO_DOWNLOAD
        ):

            downloaded_file = (
                await _download_year(
                    download_agent=(
                        download_agent
                    ),
                    year=year,
                )
            )

            downloaded_files.append(
                downloaded_file
            )

    return downloaded_files


# =========================================================
# Main
# =========================================================

async def main() -> None:

    _clear_download_directory()

    print(
        "================================"
    )

    print(
        "STARTING PLAYWRIGHT MCP"
    )

    print(
        "================================"
    )

    files = (
        await _download_with_mcp()
    )

    print()
    print(
        "================================"
    )

    print(
        "ALL DOWNLOADS VERIFIED"
    )

    print(
        "================================"
    )

    for path in files:

        print(
            path
        )

    if len(files) != len(
        YEARS_TO_DOWNLOAD
    ):

        raise RuntimeError(
            "Expected exactly "
            f"{len(YEARS_TO_DOWNLOAD)} "
            "verified downloads, "
            f"but found {len(files)}."
        )

    print()
    print(
        "Both T-100 Segment downloads "
        "passed deterministic schema "
        "and year validation."
    )

    print()
    print(
        "Next run:"
    )

    print(
        "uv run python "
        "scripts/build_route_store.py"
    )


if __name__ == "__main__":

    asyncio.run(
        main()
    )