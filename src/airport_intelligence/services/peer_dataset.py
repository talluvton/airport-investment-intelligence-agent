from __future__ import annotations

from collections import defaultdict

from airport_intelligence.data.gateway import (
    AirportDataGateway,
)
from airport_intelligence.models import (
    AirportPeerMetrics,
    AirportTrafficMonth,
)
from airport_intelligence.services.analytics import (
    AirportAnalyticsService,
)


PRIMARY_AIRPORT_MIN_ENPLANEMENTS = 10_000


class AirportPeerDatasetService:
    def __init__(
        self,
        data_gateway: AirportDataGateway | None = None,
    ) -> None:
        self.data_gateway = (
            data_gateway
            or AirportDataGateway()
        )

        self.analytics = AirportAnalyticsService(
            data_gateway=self.data_gateway,
        )

    def build_peer_dataset(
        self,
    ) -> list[AirportPeerMetrics]:

        history = (
            self.data_gateway
            .get_t100_peer_history(
                start_year=2022,
            )
        )

        by_airport: dict[
            str,
            list[AirportTrafficMonth],
        ] = defaultdict(list)

        for row in history:
            by_airport[
                row.airport_code
            ].append(row)

        latest_period_index = max(
            self._period_index(
                row.year,
                row.month,
            )
            for row in history
        )

        peers: list[
            AirportPeerMetrics
        ] = []

        for airport_code, airport_history in (
            by_airport.items()
        ):
            traffic = self._calculate_traffic(
                airport_code=airport_code,
                history=airport_history,
                latest_period_index=(
                    latest_period_index
                ),
            )

            if traffic is None:
                continue

            # FAA actual enplanements are used only to
            # determine the commercial-airport peer universe.
            try:
                faa_actual = (
                    self.data_gateway
                    .get_taf_airport_year(
                        airport_code=airport_code,
                        year=2024,
                    )
                )
            except Exception:
                continue

            if (
                faa_actual.is_forecast
                or faa_actual.total_enplanements
                <= PRIMARY_AIRPORT_MIN_ENPLANEMENTS
            ):
                continue

            try:
                operational = (
                    self.analytics
                    .get_operational_metrics(
                        airport_code
                    )
                )
            except Exception:
                operational = None

            try:
                forecast = (
                    self.analytics
                    .get_forecast_metrics(
                        airport_code
                    )
                )
            except Exception:
                forecast = None

            peers.append(
                AirportPeerMetrics(
                    airport_code=airport_code,

                    airport_name=(
                        faa_actual.airport_name
                    ),
                    city=faa_actual.city,
                    state=faa_actual.state,
                    hub_size=faa_actual.hub_size,

                    passengers=traffic[
                        "passengers"
                    ],
                    departures=traffic[
                        "departures"
                    ],
                    load_factor=traffic[
                        "load_factor"
                    ],

                    passenger_growth_1y=traffic[
                        "passenger_growth_1y"
                    ],
                    passenger_cagr_3y=traffic[
                        "passenger_cagr_3y"
                    ],
                    passenger_growth_absolute_3y=(
                        traffic[
                            "passenger_growth_absolute_3y"
                        ]
                    ),

                    delay_rate=(
                        operational.delay_rate
                        if operational
                        else None
                    ),
                    cancellation_rate=(
                        operational.cancellation_rate
                        if operational
                        else None
                    ),
                    avg_taxi_out_minutes=(
                        operational.avg_taxi_out_minutes
                        if operational
                        else None
                    ),

                    forecast_passenger_cagr_5y=(
                        forecast.passenger_cagr_5y
                        if forecast
                        else None
                    ),
                    forecast_operations_cagr_5y=(
                        forecast
                        .commercial_operations_cagr_5y
                        if forecast
                        else None
                    ),
                    forecast_enplanement_growth_absolute_5y=(
                        (
                            forecast.forecast_enplanements
                            - forecast.base_enplanements
                        )
                        if forecast
                        else None
                    ),
                )
            )

        return peers

    def _calculate_traffic(
        self,
        airport_code: str,
        history: list[AirportTrafficMonth],
        latest_period_index: int,
    ) -> dict | None:

        history = sorted(
            history,
            key=lambda item: (
                item.year,
                item.month,
            ),
        )

        # Latest trailing 12 months.
        current_start = (
            latest_period_index - 11
        )

        current = [
            item
            for item in history
            if current_start
            <= self._period_index(
                item.year,
                item.month,
            )
            <= latest_period_index
        ]

        # Require a complete trailing 12-month period
        # so all airports are compared consistently.
        if len(current) != 12:
            return None

        passengers = sum(
            item.passengers
            for item in current
        )

        seats = sum(
            item.seats
            for item in current
        )

        departures = sum(
            item.departures
            for item in current
        )

        load_factor = (
            passengers / seats * 100
            if seats > 0
            else None
        )

        # Previous trailing 12 months for YoY growth.
        previous_start = (
            latest_period_index - 23
        )

        previous_end = (
            latest_period_index - 12
        )

        previous = [
            item
            for item in history
            if previous_start
            <= self._period_index(
                item.year,
                item.month,
            )
            <= previous_end
        ]

        passenger_growth_1y = None

        if len(previous) == 12:
            previous_passengers = sum(
                item.passengers
                for item in previous
            )

            if previous_passengers > 0:
                passenger_growth_1y = (
                    (
                        passengers
                        / previous_passengers
                    )
                    - 1
                ) * 100

        # Equivalent trailing-12-month period
        # exactly three years earlier.
        baseline_end = (
            latest_period_index
            - (3 * 12)
        )

        baseline_start = (
            baseline_end - 11
        )

        baseline = [
            item
            for item in history
            if baseline_start
            <= self._period_index(
                item.year,
                item.month,
            )
            <= baseline_end
        ]

        passenger_growth_absolute_3y = None
        passenger_cagr_3y = None

        if len(baseline) == 12:
            baseline_passengers = sum(
                item.passengers
                for item in baseline
            )

            passenger_growth_absolute_3y = (
                passengers
                - baseline_passengers
            )

            if baseline_passengers > 0:
                passenger_cagr_3y = (
                    (
                        passengers
                        / baseline_passengers
                    )
                    ** (1 / 3)
                    - 1
                ) * 100

        return {
            "airport_code": airport_code,
            "passengers": passengers,
            "departures": departures,
            "load_factor": load_factor,
            "passenger_growth_1y": (
                passenger_growth_1y
            ),
            "passenger_cagr_3y": (
                passenger_cagr_3y
            ),
            "passenger_growth_absolute_3y": (
                passenger_growth_absolute_3y
            ),
        }

    @staticmethod
    def _period_index(
        year: int,
        month: int,
    ) -> int:
        return year * 12 + month