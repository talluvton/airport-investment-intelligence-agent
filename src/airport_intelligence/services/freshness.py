from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from html import unescape
from pathlib import Path
from typing import Any

import httpx

from airport_intelligence.config import DATA_DIR


class DataFreshnessService:
    """
    Compare locally prepared analytical datasets with the latest
    version/period reported by the official source.

    Important:
    - This service checks freshness.
    - It does NOT rebuild or download prepared datasets.
    - If the official source cannot be checked, currentness is unknown.
    """

    ONTIME_URL = (
        "https://www.transtats.bts.gov/ontime/"
    )

    T100_SEGMENT_URL = (
        "https://transtats.bts.gov/"
        "DL_SelectFields.aspx?"
        "QO_fu146_anzr=Nv4+Pn44vr45&"
        "gnoyr_VQ=FMG"
    )

    FAA_TAF_URL = (
        "https://taf.faa.gov/"
    )

    # This is NOT a freshness policy.
    # It only prevents us from hitting the same official website
    # on every single user question.
    CHECK_CACHE_TTL = timedelta(
        minutes=15
    )

    def __init__(
        self,
        metadata_path: Path | None = None,
        timeout_seconds: float = 15.0,
    ) -> None:

        self.metadata_path = (
            metadata_path
            or DATA_DIR
            / "metadata"
            / "freshness.json"
        )

        self.timeout_seconds = (
            timeout_seconds
        )

        self._official_check_cache: dict[
            str,
            tuple[
                datetime,
                str | int,
            ],
        ] = {}

    # =====================================================
    # Public API
    # =====================================================

    def check_all(
        self,
        force_source_check: bool = False,
    ) -> dict[str, Any]:

        return {
            "BTS_ONTIME":
                self.check_bts_ontime(
                    force_source_check=(
                        force_source_check
                    )
                ),

            "BTS_T100_SEGMENT":
                self.check_t100_segment(
                    force_source_check=(
                        force_source_check
                    )
                ),

            "FAA_TAF":
                self.check_faa_taf(
                    force_source_check=(
                        force_source_check
                    )
                ),
        }

    def check_bts_ontime(
        self,
        force_source_check: bool = False,
    ) -> dict[str, Any]:

        source_key = "BTS_ONTIME"

        prepared_period = (
            self._get_prepared_period(
                source_key
            )
        )

        try:
            official_period = (
                self._cached_official_check(
                    source_key=source_key,
                    loader=(
                        self
                        ._get_official_ontime_period
                    ),
                    force=force_source_check,
                )
            )

        except Exception as exc:
            return self._source_check_failed(
                source_key=source_key,
                prepared_value=prepared_period,
                error=exc,
            )

        return self._compare_periods(
            source_key=source_key,
            source_name=(
                "BTS Airline On-Time "
                "Performance"
            ),
            prepared_period=prepared_period,
            official_period=str(
                official_period
            ),
        )

    def check_t100_segment(
        self,
        force_source_check: bool = False,
    ) -> dict[str, Any]:

        source_key = (
            "BTS_T100_SEGMENT"
        )

        prepared_period = (
            self._get_prepared_period(
                source_key
            )
        )

        try:
            official_period = (
                self._cached_official_check(
                    source_key=source_key,
                    loader=(
                        self
                        ._get_official_t100_segment_period
                    ),
                    force=force_source_check,
                )
            )

        except Exception as exc:
            return self._source_check_failed(
                source_key=source_key,
                prepared_value=prepared_period,
                error=exc,
            )

        return self._compare_periods(
            source_key=source_key,
            source_name=(
                "BTS T-100 Segment "
                "(All Carriers)"
            ),
            prepared_period=prepared_period,
            official_period=str(
                official_period
            ),
        )

    def check_faa_taf(
        self,
        force_source_check: bool = False,
    ) -> dict[str, Any]:

        source_key = "FAA_TAF"

        prepared_vintage = (
            self._get_prepared_vintage()
        )

        try:
            official_vintage = (
                self._cached_official_check(
                    source_key=source_key,
                    loader=(
                        self
                        ._get_official_faa_taf_vintage
                    ),
                    force=force_source_check,
                )
            )

        except Exception as exc:
            return self._source_check_failed(
                source_key=source_key,
                prepared_value=(
                    prepared_vintage
                ),
                error=exc,
            )

        if prepared_vintage is None:
            return {
                "source_key":
                    source_key,

                "source":
                    (
                        "FAA Terminal Area "
                        "Forecast"
                    ),

                "status":
                    "prepared_metadata_missing",

                "is_current":
                    None,

                "prepared_vintage":
                    None,

                "official_latest_vintage":
                    official_vintage,

                "checked_at":
                    self._now_iso(),

                "warning":
                    (
                        "The official FAA TAF "
                        "vintage was checked, but "
                        "the local prepared vintage "
                        "could not be determined."
                    ),
            }

        if (
            prepared_vintage
            == official_vintage
        ):
            return {
                "source_key":
                    source_key,

                "source":
                    (
                        "FAA Terminal Area "
                        "Forecast"
                    ),

                "status":
                    "current",

                "is_current":
                    True,

                "prepared_vintage":
                    prepared_vintage,

                "official_latest_vintage":
                    official_vintage,

                "checked_at":
                    self._now_iso(),

                "warning":
                    None,
            }

        if (
            prepared_vintage
            < official_vintage
        ):
            return {
                "source_key":
                    source_key,

                "source":
                    (
                        "FAA Terminal Area "
                        "Forecast"
                    ),

                "status":
                    "stale",

                "is_current":
                    False,

                "prepared_vintage":
                    prepared_vintage,

                "official_latest_vintage":
                    official_vintage,

                "checked_at":
                    self._now_iso(),

                "warning":
                    (
                        "The prepared FAA TAF "
                        f"uses the {prepared_vintage} "
                        "forecast vintage, while "
                        f"the official FAA site "
                        f"reports {official_vintage} "
                        "as the latest vintage."
                    ),
            }

        return {
            "source_key":
                source_key,

            "source":
                (
                    "FAA Terminal Area "
                    "Forecast"
                ),

            "status":
                "version_mismatch",

            "is_current":
                None,

            "prepared_vintage":
                prepared_vintage,

            "official_latest_vintage":
                official_vintage,

            "checked_at":
                self._now_iso(),

            "warning":
                (
                    "The local FAA TAF vintage "
                    "appears newer than the vintage "
                    "detected on the official FAA "
                    "page. Currentness could not "
                    "be determined safely."
                ),
        }

    # =====================================================
    # Local prepared metadata
    # =====================================================

    def _load_metadata(
        self,
    ) -> dict[str, Any]:

        if not self.metadata_path.exists():
            return {}

        try:
            with self.metadata_path.open(
                "r",
                encoding="utf-8",
            ) as file:
                result = json.load(
                    file
                )

        except (
            OSError,
            json.JSONDecodeError,
        ):
            return {}

        if isinstance(
            result.get("sources"),
            dict,
        ):
            return result["sources"]

        return result

    def _get_metadata_entry(
        self,
        source_key: str,
    ) -> dict[str, Any]:

        metadata = (
            self._load_metadata()
        )

        candidates = [
            source_key,
            source_key.lower(),
        ]

        for candidate in candidates:

            entry = metadata.get(
                candidate
            )

            if isinstance(
                entry,
                dict,
            ):
                return entry

        return {}

    def _get_prepared_period(
        self,
        source_key: str,
    ) -> str | None:

        entry = (
            self._get_metadata_entry(
                source_key
            )
        )

        value = (
            entry.get(
                "loaded_through"
            )
            or entry.get(
                "period_end"
            )
            or entry.get(
                "latest_data_period"
            )
        )

        if value is None:
            return None

        return self._normalize_period(
            str(
                value
            )
        )

    def _get_prepared_vintage(
        self,
    ) -> int | None:

        entry = (
            self._get_metadata_entry(
                "FAA_TAF"
            )
        )

        value = (
            entry.get(
                "forecast_vintage"
            )
            or entry.get(
                "vintage"
            )
        )

        if value is None:
            return None

        try:
            return int(
                value
            )

        except (
            TypeError,
            ValueError,
        ):
            return None

    # =====================================================
    # Official-source checks
    # =====================================================

    def _get_official_ontime_period(
        self,
    ) -> str:

        text = self._get_page_text(
            self.ONTIME_URL
        )

        match = re.search(
            (
                r"Data\s+are\s+available"
                r".*?\bthrough\s+"
                r"([A-Za-z]+)\s+"
                r"(20\d{2})"
            ),
            text,
            flags=re.IGNORECASE
            | re.DOTALL,
        )

        if not match:
            raise ValueError(
                "Could not determine latest "
                "BTS On-Time period from "
                "the official source."
            )

        month_name = match.group(
            1
        )

        year = int(
            match.group(
                2
            )
        )

        return self._period_from_month_name(
            month_name=month_name,
            year=year,
        )

    def _get_official_t100_segment_period(
        self,
    ) -> str:

        text = self._get_page_text(
            self.T100_SEGMENT_URL
        )

        # Current TranStats pages normally show:
        #
        # Latest Available Data: April 2026
        #
        # but this also supports:
        #
        # Latest Available Data: 4/2026

        named_match = re.search(
            (
                r"Latest\s+Available\s+Data"
                r"\s*:\s*"
                r"([A-Za-z]+)\s+"
                r"(20\d{2})"
            ),
            text,
            flags=re.IGNORECASE,
        )

        if named_match:

            return (
                self._period_from_month_name(
                    month_name=(
                        named_match.group(
                            1
                        )
                    ),
                    year=int(
                        named_match.group(
                            2
                        )
                    ),
                )
            )

        numeric_match = re.search(
            (
                r"Latest\s+Available\s+Data"
                r"\s*:\s*"
                r"(\d{1,2})"
                r"\s*/\s*"
                r"(20\d{2})"
            ),
            text,
            flags=re.IGNORECASE,
        )

        if numeric_match:

            month = int(
                numeric_match.group(
                    1
                )
            )

            year = int(
                numeric_match.group(
                    2
                )
            )

            if not 1 <= month <= 12:
                raise ValueError(
                    "Invalid month reported by "
                    "BTS T-100 source."
                )

            return (
                f"{year:04d}-"
                f"{month:02d}"
            )

        raise ValueError(
            "Could not determine latest "
            "BTS T-100 Segment period from "
            "the official source."
        )

    def _get_official_faa_taf_vintage(
        self,
    ) -> int:

        text = self._get_page_text(
            self.FAA_TAF_URL
        )

        years = {
            int(
                value
            )
            for value
            in re.findall(
                r"\b(20\d{2})\s+TAF\b",
                text,
                flags=re.IGNORECASE,
            )
        }

        if not years:
            raise ValueError(
                "Could not determine latest "
                "FAA TAF vintage from the "
                "official source."
            )

        return max(
            years
        )

    # =====================================================
    # Comparison
    # =====================================================

    def _compare_periods(
        self,
        source_key: str,
        source_name: str,
        prepared_period: str | None,
        official_period: str,
    ) -> dict[str, Any]:

        if prepared_period is None:
            return {
                "source_key":
                    source_key,

                "source":
                    source_name,

                "status":
                    "prepared_metadata_missing",

                "is_current":
                    None,

                "prepared_through":
                    None,

                "official_latest":
                    official_period,

                "checked_at":
                    self._now_iso(),

                "warning":
                    (
                        "The official latest period "
                        "was checked, but the local "
                        "prepared period could not "
                        "be determined."
                    ),
            }

        if (
            prepared_period
            == official_period
        ):
            return {
                "source_key":
                    source_key,

                "source":
                    source_name,

                "status":
                    "current",

                "is_current":
                    True,

                "prepared_through":
                    prepared_period,

                "official_latest":
                    official_period,

                "checked_at":
                    self._now_iso(),

                "warning":
                    None,
            }

        if (
            prepared_period
            < official_period
        ):
            return {
                "source_key":
                    source_key,

                "source":
                    source_name,

                "status":
                    "stale",

                "is_current":
                    False,

                "prepared_through":
                    prepared_period,

                "official_latest":
                    official_period,

                "checked_at":
                    self._now_iso(),

                "warning":
                    (
                        f"The prepared {source_name} "
                        "data is loaded through "
                        f"{prepared_period}, while "
                        "the official source reports "
                        f"{official_period} as the "
                        "latest available period."
                    ),
            }

        return {
            "source_key":
                source_key,

            "source":
                source_name,

            "status":
                "period_mismatch",

            "is_current":
                None,

            "prepared_through":
                prepared_period,

            "official_latest":
                official_period,

            "checked_at":
                self._now_iso(),

            "warning":
                (
                    "The local prepared period "
                    "appears newer than the period "
                    "detected on the official source. "
                    "Currentness could not be "
                    "determined safely."
                ),
        }

    # =====================================================
    # Source-check cache
    # =====================================================

    def _cached_official_check(
        self,
        source_key: str,
        loader,
        force: bool,
    ) -> str | int:

        now = datetime.now(
            timezone.utc
        )

        cached = (
            self._official_check_cache
            .get(
                source_key
            )
        )

        if (
            not force
            and cached is not None
        ):
            checked_at, value = (
                cached
            )

            if (
                now - checked_at
                < self.CHECK_CACHE_TTL
            ):
                return value

        value = loader()

        self._official_check_cache[
            source_key
        ] = (
            now,
            value,
        )

        return value

    # =====================================================
    # Helpers
    # =====================================================

    def _get_page_text(
        self,
        url: str,
    ) -> str:

        headers = {
            "User-Agent": (
                "AirportInvestmentIntelligence/"
                "1.0"
            )
        }

        with httpx.Client(
            timeout=self.timeout_seconds,
            follow_redirects=True,
            headers=headers,
        ) as client:

            response = client.get(
                url
            )

            response.raise_for_status()

        html_text = unescape(
            response.text
        )

        text = re.sub(
            r"<[^>]+>",
            " ",
            html_text,
        )

        text = re.sub(
            r"\s+",
            " ",
            text,
        )

        return text.strip()

    @staticmethod
    def _period_from_month_name(
        month_name: str,
        year: int,
    ) -> str:

        months = {
            "january": 1,
            "february": 2,
            "march": 3,
            "april": 4,
            "may": 5,
            "june": 6,
            "july": 7,
            "august": 8,
            "september": 9,
            "october": 10,
            "november": 11,
            "december": 12,
        }

        month = months.get(
            month_name
            .strip()
            .lower()
        )

        if month is None:
            raise ValueError(
                f"Unknown month name: "
                f"{month_name}"
            )

        return (
            f"{year:04d}-"
            f"{month:02d}"
        )

    @staticmethod
    def _normalize_period(
        value: str,
    ) -> str:

        value = (
            value
            .strip()
        )

        match = re.fullmatch(
            r"(20\d{2})-(\d{1,2})",
            value,
        )

        if not match:
            return value

        return (
            f"{int(match.group(1)):04d}-"
            f"{int(match.group(2)):02d}"
        )

    def _source_check_failed(
        self,
        source_key: str,
        prepared_value: Any,
        error: Exception,
    ) -> dict[str, Any]:

        return {
            "source_key":
                source_key,

            "status":
                "source_check_failed",

            "is_current":
                None,

            "prepared_value":
                prepared_value,

            "official_latest":
                None,

            "checked_at":
                self._now_iso(),

            "warning":
                (
                    "The application could not "
                    "verify the latest official "
                    "source version. The prepared "
                    "dataset can still be used, "
                    "but its currentness is unknown."
                ),

            "check_error":
                str(
                    error
                ),
        }

    @staticmethod
    def _now_iso() -> str:

        return (
            datetime.now(
                timezone.utc
            )
            .isoformat()
        )

    def check_sources(
        self,
        source_keys: list[str],
        force_source_check: bool = False,
    ) -> dict[str, Any]:

        checkers = {
            "BTS_ONTIME":
                self.check_bts_ontime,

            "BTS_T100_SEGMENT":
                self.check_t100_segment,

            "FAA_TAF":
                self.check_faa_taf,
        }

        result: dict[str, Any] = {}

        for source_key in source_keys:

            normalized_key = (
                source_key
                .strip()
                .upper()
            )

            checker = checkers.get(
                normalized_key
            )

            if checker is None:
                raise ValueError(
                    "Unsupported freshness source: "
                    f"{source_key}"
                )

            result[
                normalized_key
            ] = checker(
                force_source_check=(
                    force_source_check
                )
            )

        return result

freshness_service = (
    DataFreshnessService()
)