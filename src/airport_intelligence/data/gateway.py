from __future__ import annotations

from airport_intelligence.clients.bts_t100 import (
    BtsApiError,
    BtsT100Client,
)
from airport_intelligence.clients.bts_ontime import (
    BtsOnTimeClient,
    BtsOnTimeError,
)
from airport_intelligence.data.cache import JsonCache
from airport_intelligence.data.store import (
    OnTimeAnalyticalStore,
    TafAnalyticalStore,
)
from airport_intelligence.models import (
    AirportOnTimeMetrics,
    AirportTrafficMonth,
    AirportForecastYear,
)


class AirportDataGateway:
    def __init__(
        self,
        t100_client: BtsT100Client | None = None,
        ontime_client: BtsOnTimeClient | None = None,
        ontime_store: OnTimeAnalyticalStore | None = None,
        taf_store: TafAnalyticalStore | None = None,
        cache: JsonCache | None = None,
    ) -> None:
        self.t100_client = (
            t100_client
            or BtsT100Client()
        )

        self.ontime_client = (
            ontime_client
            or BtsOnTimeClient()
        )

        self.ontime_store = (
            ontime_store
            or OnTimeAnalyticalStore()
        )

        self.taf_store = (
            taf_store
            or TafAnalyticalStore()
        )

        self.cache = cache or JsonCache()

        self._t100_peer_history_cache: (
            list[AirportTrafficMonth] | None
        ) = None

        self._t100_peer_period: str | None = None

    def get_t100_history(
        self,
        airport_code: str,
        start_year: int | None = None,
        force_refresh: bool = False,
    ) -> list[AirportTrafficMonth]:

        airport_code = (
            airport_code
            .strip()
            .upper()
        )

        cached = self.cache.load(
            source="BTS_T100",
            key=airport_code,
        )

        if not force_refresh:
            history = self._try_get_current_cache(
                airport_code=airport_code,
                cached=cached,
            )

            if history is not None:
                return self._filter_history(
                    history=history,
                    start_year=start_year,
                )

        try:
            history = (
                self.t100_client
                .get_airport_history(
                    airport_code=airport_code,
                )
            )

            latest_period = (
                self.t100_client
                .get_latest_available_period(
                    airport_code=airport_code,
                )
            )

            self.cache.save(
                source="BTS_T100",
                key=airport_code,
                latest_data_period=latest_period,
                data=[
                    item.model_dump()
                    for item in history
                ],
            )

            return self._filter_history(
                history=history,
                start_year=start_year,
            )

        except BtsApiError:
            # The external API may be temporarily unavailable.
            # If we already have cached data, use it as a fallback.
            if cached is not None:
                history = self._deserialize_history(
                    cached
                )

                return self._filter_history(
                    history=history,
                    start_year=start_year,
                )

            raise

    def _try_get_current_cache(
        self,
        airport_code: str,
        cached: dict | None,
    ) -> list[AirportTrafficMonth] | None:

        if cached is None:
            return None

        try:
            latest_source_period = (
                self.t100_client
                .get_latest_available_period(
                    airport_code
                )
            )

        except BtsApiError:
            # Cannot check the source right now.
            # Use cached data as graceful fallback.
            return self._deserialize_history(
                cached
            )

        cached_period = cached.get(
            "latest_data_period"
        )

        if cached_period != latest_source_period:
            return None

        return self._deserialize_history(
            cached
        )

    @staticmethod
    def _deserialize_history(
        cached: dict,
    ) -> list[AirportTrafficMonth]:

        return [
            AirportTrafficMonth.model_validate(
                item
            )
            for item in cached.get(
                "data",
                []
            )
        ]

    @staticmethod
    def _filter_history(
        history: list[AirportTrafficMonth],
        start_year: int | None,
    ) -> list[AirportTrafficMonth]:

        if start_year is None:
            return history

        return [
            item
            for item in history
            if item.year >= start_year
        ]


    def get_ontime_month(
        self,
        year: int,
        month: int,
        force_refresh: bool = False,
    ) -> list[AirportOnTimeMetrics]:

        cache_key = f"{year}_{month:02d}"

        cached = self.cache.load(
            source="BTS_ONTIME",
            key=cache_key,
        )

        if cached is not None and not force_refresh:
            return self._deserialize_ontime(
                cached
            )

        try:
            metrics = self.ontime_client.get_month_metrics(
                year=year,
                month=month,
            )

            self.cache.save(
                source="BTS_ONTIME",
                key=cache_key,
                latest_data_period=cache_key.replace(
                    "_",
                    "-",
                ),
                data=[
                    item.model_dump()
                    for item in metrics
                ],
            )

            return metrics

        except BtsOnTimeError:
            if cached is not None:
                return self._deserialize_ontime(
                    cached
                )

            raise


    def get_ontime_trailing_months(
        self,
        airport_code: str,
        months: int = 12,
    ) -> list[AirportOnTimeMetrics]:

        return self.ontime_store.get_airport_history(
            airport_code=airport_code,
            months=months,
        )


    @staticmethod
    def _deserialize_ontime(
        cached: dict,
    ) -> list[AirportOnTimeMetrics]:

        return [
            AirportOnTimeMetrics.model_validate(
                item
            )
            for item in cached.get(
                "data",
                []
            )
        ]


    @staticmethod
    def _get_previous_months(
        year: int,
        month: int,
        count: int,
    ) -> list[tuple[int, int]]:

        periods: list[
            tuple[int, int]
        ] = []

        current_year = year
        current_month = month

        for _ in range(count):
            periods.append(
                (
                    current_year,
                    current_month,
                )
            )

            current_month -= 1

            if current_month == 0:
                current_month = 12
                current_year -= 1

        periods.reverse()

        return periods

    
    def get_taf_forecast_window(
        self,
        airport_code: str,
        base_year: int = 2025,
        forecast_year: int = 2030,
    ) -> tuple[
        AirportForecastYear,
        AirportForecastYear,
    ]:
        return self.taf_store.get_forecast_window(
            airport_code=airport_code,
            base_year=base_year,
            forecast_year=forecast_year,
        )

    def get_t100_peer_history(
        self,
        start_year: int = 2022,
        force_refresh: bool = False,
    ) -> list[AirportTrafficMonth]:

        cache_key = f"peer_history_{start_year}"

        cached = self.cache.load(
            source="BTS_T100",
            key=cache_key,
        )

        try:
            latest_source_period = (
                self.t100_client
                .get_latest_available_period_global()
            )

        except BtsApiError:
            # If BTS is temporarily unavailable,
            # prefer the in-memory copy.
            if self._t100_peer_history_cache is not None:
                return self._t100_peer_history_cache

            # Otherwise fall back to disk cache.
            if cached is not None:
                history = self._deserialize_t100(
                    cached
                )

                self._t100_peer_history_cache = history

                return history

            raise

        # Fastest path: already loaded in this process
        # and still matches the current BTS release.
        if (
            not force_refresh
            and self._t100_peer_history_cache is not None
            and self._t100_peer_period
            == latest_source_period
        ):
            return self._t100_peer_history_cache

        # Disk snapshot is still current.
        if (
            not force_refresh
            and cached is not None
            and cached.get("latest_data_period")
            == latest_source_period
        ):
            history = self._deserialize_t100(
                cached
            )

            self._t100_peer_history_cache = history
            self._t100_peer_period = (
                latest_source_period
            )

            return history

        # Source has newer data or no local snapshot exists.
        history = (
            self.t100_client
            .get_all_airport_history(
                start_year=start_year,
            )
        )

        self.cache.save(
            source="BTS_T100",
            key=cache_key,
            latest_data_period=latest_source_period,
            data=[
                item.model_dump()
                for item in history
            ],
        )

        self._t100_peer_history_cache = history
        self._t100_peer_period = latest_source_period

        return history


    @staticmethod
    def _deserialize_t100(
        cached: dict,
    ) -> list[AirportTrafficMonth]:

        return [
            AirportTrafficMonth.model_validate(
                item
            )
            for item in cached.get(
                "data",
                []
            )
        ]

    def get_taf_airport_year(
        self,
        airport_code: str,
        year: int,
    ) -> AirportForecastYear:

        return self.taf_store.get_airport_year(
            airport_code=airport_code,
            year=year,
        )