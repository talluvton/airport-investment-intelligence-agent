from __future__ import annotations

from io import BytesIO
from zipfile import ZipFile

import httpx
import pandas as pd


TAF_URL = (
    "https://taf.faa.gov/Downloads/"
    "APO100_TAF_Final_2025.zip"
)


def main() -> None:
    print("Downloading FAA 2025 TAF...")

    response = httpx.get(
        TAF_URL,
        timeout=120.0,
        follow_redirects=True,
    )

    response.raise_for_status()

    print(
        f"Downloaded: "
        f"{len(response.content) / 1024 / 1024:.1f} MB"
    )

    with ZipFile(BytesIO(response.content)) as archive:
        print()
        print("=== FILES IN ZIP ===")

        for name in archive.namelist():
            print(name)

        excel_files = [
            name
            for name in archive.namelist()
            if name.lower().endswith(
                (".xlsx", ".xls")
            )
        ]

        print()
        print("=== EXCEL FILES ===")

        for name in excel_files:
            print(name)

        for excel_name in excel_files:
            print()
            print(
                f"=== INSPECTING {excel_name} ==="
            )

            with archive.open(
                excel_name
            ) as file:
                excel_bytes = BytesIO(
                    file.read()
                )

            excel = pd.ExcelFile(
                excel_bytes
            )

            print("Sheets:")
            print(excel.sheet_names)

            for sheet_name in excel.sheet_names:
                print()
                print(
                    f"--- {sheet_name} ---"
                )

                # Reset because the same BytesIO object
                # is reused between sheet reads.
                excel_bytes.seek(0)

                preview = pd.read_excel(
                    excel_bytes,
                    sheet_name=sheet_name,
                    nrows=5,
                )

                print("Columns:")
                print(
                    preview.columns.tolist()
                )

                print("Preview:")
                print(
                    preview.head().to_string()
                )


if __name__ == "__main__":
    main()