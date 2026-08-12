from airport_intelligence.data.gateway import (
    AirportDataGateway,
)
from airport_intelligence.services.analytics import (
    AirportAnalyticsService,
)


def main() -> None:
    gateway = AirportDataGateway()

    analytics = AirportAnalyticsService(
        data_gateway=gateway,
    )

    print(
        "=== SFO FAA FORECAST METRICS ==="
    )

    metrics = analytics.get_forecast_metrics(
        airport_code="SFO",
    )

    print(metrics.model_dump())

    print()

    print(
        "=== LAX FAA FORECAST METRICS ==="
    )

    metrics = analytics.get_forecast_metrics(
        airport_code="LAX",
    )

    print(metrics.model_dump())


if __name__ == "__main__":
    main()