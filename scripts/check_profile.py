from pprint import pprint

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

    for airport_code in [
        "SFO",
        "LAX",
        "SNA",
        "BOS",
        "ANC",
    ]:
        print()
        print("=" * 70)
        print(f"=== {airport_code} AIRPORT PROFILE ===")
        print("=" * 70)

        profile = analytics.get_airport_profile(
            airport_code
        )

        pprint(
            profile.model_dump(),
            sort_dicts=False,
        )


if __name__ == "__main__":
    main()