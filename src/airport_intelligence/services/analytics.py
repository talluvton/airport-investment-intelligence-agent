from __future__ import annotations

from airport_intelligence.data.gateway import AirportDataGateway
from airport_intelligence.models import (
    AirportForecastMetrics,
    AirportOperationalMetrics,
    AirportProfile,
    AirportTrafficMetrics,
    AirportTrafficMonth,
)


class AirportAnalyticsService:
    def __init__(
        self,
        data_gateway: AirportDataGateway | None = None,
    ) -> None:
        self.data_gateway = (
            data_gateway
            or AirportDataGateway()
        )

    def get_traffic_metrics(
        self,
        airport_code: str,
    ) -> AirportTrafficMetrics:
        history = self.data_gateway.get_t100_history(
            airport_code=airport_code,
        )

        history = sorted(
            history,
            key=lambda item: (item.year, item.month),
        )

        if len(history) < 12:
            raise ValueError(
                f"Not enough T-100 data for {airport_code}. "
                "At least 12 months are required."
            )

        # Latest trailing 12 months
        latest_12_months = history[-12:]

        passengers = sum(
            item.passengers
            for item in latest_12_months
        )

        seats = sum(
            item.seats
            for item in latest_12_months
        )

        departures = sum(
            item.departures
            for item in latest_12_months
        )

        load_factor = (
            (passengers / seats) * 100
            if seats > 0
            else None
        )

        passenger_growth_1y = self._calculate_ttm_yoy_growth(
            history
        )

        passenger_cagr_3y = self._calculate_ttm_cagr(
            history=history,
            years=3,
        )

        first_month = latest_12_months[0]
        last_month = latest_12_months[-1]

        return AirportTrafficMetrics(
            airport_code=airport_code.upper(),
            period_start=self._format_period(first_month),
            period_end=self._format_period(last_month),
            passengers=passengers,
            seats=seats,
            departures=departures,
            load_factor=load_factor,
            passenger_growth_1y=passenger_growth_1y,
            passenger_cagr_3y=passenger_cagr_3y,
        )

    @staticmethod
    def _calculate_ttm_yoy_growth(
        history: list[AirportTrafficMonth],
    ) -> float | None:
        """
        Compares the latest trailing 12 months
        with the preceding 12 months.
        """

        if len(history) < 24:
            return None

        latest_12 = history[-12:]
        previous_12 = history[-24:-12]

        current_passengers = sum(
            item.passengers
            for item in latest_12
        )

        previous_passengers = sum(
            item.passengers
            for item in previous_12
        )

        if previous_passengers <= 0:
            return None

        return (
            (current_passengers / previous_passengers) - 1
        ) * 100

    @staticmethod
    def _calculate_ttm_cagr(
        history: list[AirportTrafficMonth],
        years: int,
    ) -> float | None:
        """
        Compares the latest trailing-12-month period
        with the equivalent trailing-12-month period
        N years earlier.
        """

        months_required = (years + 1) * 12

        if len(history) < months_required:
            return None

        latest_12 = history[-12:]

        baseline_end_index = -(years * 12)
        baseline_start_index = baseline_end_index - 12

        baseline_12 = history[
            baseline_start_index:baseline_end_index
        ]

        if len(baseline_12) != 12:
            return None

        latest_passengers = sum(
            item.passengers
            for item in latest_12
        )

        baseline_passengers = sum(
            item.passengers
            for item in baseline_12
        )

        if baseline_passengers <= 0:
            return None

        return (
            (
                latest_passengers
                / baseline_passengers
            )
            ** (1 / years)
            - 1
        ) * 100

    @staticmethod
    def _format_period(
        item: AirportTrafficMonth,
    ) -> str:
        return f"{item.year}-{item.month:02d}"


    def get_operational_metrics(
        self,
        airport_code: str,
    ) -> AirportOperationalMetrics:

        history = (
            self.data_gateway
            .get_ontime_trailing_months(
                airport_code=airport_code,
                months=12,
            )
        )

        if not history:
            raise ValueError(
                f"No BTS On-Time data available "
                f"for {airport_code}"
            )

        history = sorted(
            history,
            key=lambda item: (
                item.year,
                item.month,
            ),
        )

        scheduled_flights = sum(
            item.scheduled_flights
            for item in history
        )

        delayed_flights = sum(
            item.delayed_flights
            for item in history
        )

        cancelled_flights = sum(
            item.cancelled_flights
            for item in history
        )

        delay_observations = sum(
            item.departure_delay_observations
            for item in history
        )

        delay_minutes_total = sum(
            item.departure_delay_minutes_total
            for item in history
        )

        taxi_observations = sum(
            item.taxi_out_observations
            for item in history
        )

        taxi_minutes_total = sum(
            item.taxi_out_minutes_total
            for item in history
        )

        delay_rate = (
            delayed_flights
            / scheduled_flights
            * 100
            if scheduled_flights > 0
            else None
        )

        cancellation_rate = (
            cancelled_flights
            / scheduled_flights
            * 100
            if scheduled_flights > 0
            else None
        )

        avg_departure_delay = (
            delay_minutes_total
            / delay_observations
            if delay_observations > 0
            else None
        )

        avg_taxi_out = (
            taxi_minutes_total
            / taxi_observations
            if taxi_observations > 0
            else None
        )

        first = history[0]
        last = history[-1]

        return AirportOperationalMetrics(
            airport_code=airport_code.upper(),
            period_start=(
                f"{first.year}-"
                f"{first.month:02d}"
            ),
            period_end=(
                f"{last.year}-"
                f"{last.month:02d}"
            ),
            scheduled_flights=scheduled_flights,
            delayed_flights=delayed_flights,
            cancelled_flights=cancelled_flights,
            delay_rate=delay_rate,
            cancellation_rate=cancellation_rate,
            avg_departure_delay_minutes=(
                avg_departure_delay
            ),
            avg_taxi_out_minutes=avg_taxi_out,
            data_coverage=len(history) / 12,
        )

    def get_forecast_metrics(
        self,
        airport_code: str,
        base_year: int = 2025,
        forecast_year: int = 2030,
    ) -> AirportForecastMetrics:

        base, forecast = (
            self.data_gateway
            .get_taf_forecast_window(
                airport_code=airport_code,
                base_year=base_year,
                forecast_year=forecast_year,
            )
        )

        years = (
            forecast.year
            - base.year
        )

        passenger_cagr = self._calculate_value_cagr(
            start_value=base.total_enplanements,
            end_value=forecast.total_enplanements,
            years=years,
        )

        operations_cagr = self._calculate_value_cagr(
            start_value=base.commercial_operations,
            end_value=forecast.commercial_operations,
            years=years,
        )

        return AirportForecastMetrics(
            airport_code=airport_code.upper(),
            base_year=base.year,
            forecast_year=forecast.year,
            base_enplanements=base.total_enplanements,
            forecast_enplanements=(
                forecast.total_enplanements
            ),
            base_commercial_operations=(
                base.commercial_operations
            ),
            forecast_commercial_operations=(
                forecast.commercial_operations
            ),
            passenger_cagr_5y=passenger_cagr,
            commercial_operations_cagr_5y=(
                operations_cagr
            ),
        )

    @staticmethod
    def _calculate_value_cagr(
        start_value: int | float,
        end_value: int | float,
        years: int,
    ) -> float | None:

        if (
            start_value <= 0
            or end_value < 0
            or years <= 0
        ):
            return None

        return (
            (
                end_value
                / start_value
            )
            ** (1 / years)
            - 1
        ) * 100

    
    def get_airport_profile(
        self,
        airport_code: str,
    ) -> AirportProfile:
        airport_code = airport_code.strip().upper()

        warnings: list[str] = []

        traffic = None
        operations = None
        forecast = None

        try:
            traffic = self.get_traffic_metrics(
                airport_code
            )
        except Exception as exc:
            warnings.append(
                f"Traffic data unavailable: {exc}"
            )

        try:
            operations = self.get_operational_metrics(
                airport_code
            )
        except Exception as exc:
            warnings.append(
                f"Operational data unavailable: {exc}"
            )

        try:
            forecast = self.get_forecast_metrics(
                airport_code
            )
        except Exception as exc:
            warnings.append(
                f"FAA forecast unavailable: {exc}"
            )

        if (
            traffic is None
            and operations is None
            and forecast is None
        ):
            raise ValueError(
                f"No airport intelligence data available "
                f"for {airport_code}"
            )

        return AirportProfile(
            airport_code=airport_code,
            traffic=traffic,
            operations=operations,
            forecast=forecast,
            warnings=warnings,
        )