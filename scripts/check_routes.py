from __future__ import annotations

import json

from airport_intelligence.data.route_store import (
    RouteAnalyticalStore,
)

from airport_intelligence.services.route_analytics import (
    RouteAnalyticsService,
)


def main() -> None:

    store = (
        RouteAnalyticalStore()
    )

    service = (
        RouteAnalyticsService(
            store=store
        )
    )

    result = (
        service
        .analyze_airport_routes(
            "ANC"
        )
    )

    print(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()