from airport_intelligence.data.gateway import (
    AirportDataGateway,
)
from airport_intelligence.services.analytics import (
    AirportAnalyticsService,
)


def main() -> None:
    gateway = AirportDataGateway()

    print("=== SFO LATEST MONTHS ===")

    history = gateway.get_t100_history(
        airport_code="SFO",
        start_year=2025,
    )

    for row in history[-6:]:
        print(row.model_dump())

    print()
    print(
        "=== SFO TRAILING 12 MONTH METRICS ==="
    )

    analytics = AirportAnalyticsService(
        data_gateway=gateway,
    )

    metrics = analytics.get_traffic_metrics(
        "SFO"
    )

    print(metrics.model_dump())


if __name__ == "__main__":
    main()