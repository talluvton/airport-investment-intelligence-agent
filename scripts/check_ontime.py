from airport_intelligence.data.gateway import (
    AirportDataGateway,
)
from airport_intelligence.data.store import (
    OnTimeAnalyticalStore,
)
from airport_intelligence.services.analytics import (
    AirportAnalyticsService,
)


def main() -> None:
    store = OnTimeAnalyticalStore()

    period_start, period_end = (
        store.get_period_range()
    )

    print(
        "=== LOCAL BTS ON-TIME STORE ==="
    )

    print(
        f"Available period: "
        f"{period_start} through {period_end}"
    )

    print()

    gateway = AirportDataGateway(
        ontime_store=store,
    )

    analytics = AirportAnalyticsService(
        data_gateway=gateway,
    )

    print(
        "=== LAX TRAILING 12 MONTH "
        "OPERATIONAL METRICS ==="
    )

    metrics = analytics.get_operational_metrics(
        "LAX"
    )

    print(metrics.model_dump())


if __name__ == "__main__":
    main()