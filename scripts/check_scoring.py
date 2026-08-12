from airport_intelligence.services.scoring import (
    AirportScoringService,
)


NEW_ENGLAND_STATES = {
    "CT",
    "ME",
    "MA",
    "NH",
    "RI",
    "VT",
}


def main() -> None:
    scoring = AirportScoringService()

    print(
        "=== BUILDING AIRPORT PEER DATASET ==="
    )

    dataframe = (
        scoring.build_scored_dataset()
    )

    print()
    print(
        f"Eligible airports: "
        f"{len(dataframe)}"
    )

    print()
    print(
        "=== TOP 10 US EXPANSION "
        "OPPORTUNITIES ==="
    )

    columns = [
        "airport_code",
        "state",
        "passengers",
        "load_factor",
        "passenger_cagr_3y",
        "forecast_passenger_cagr_5y",
        "delay_rate",
        "expansion_opportunity_score",
        "expansion_data_coverage",
    ]

    print(
        dataframe[
            columns
        ]
        .head(10)
        .to_string(
            index=False
        )
    )

    print()
    print(
        "=== NEW ENGLAND TOP 5 ==="
    )

    new_england = scoring.rank_airports(
        states=NEW_ENGLAND_STATES,
        top_n=5,
    )

    print(
        new_england[
            columns
        ].to_string(
            index=False
        )
    )

    print()
    print(
        "=== SELECTED AIRPORTS ==="
    )

    for airport in [
        "SFO",
        "LAX",
        "SNA",
        "BOS",
        "ANC",
    ]:
        try:
            result = (
                scoring.get_airport_score(
                    airport
                )
            )

            print()
            print(
                airport,
                {
                    "expansion_score": (
                        result[
                            "expansion_opportunity_score"
                        ]
                    ),
                    "capacity_pressure": (
                        result[
                            "capacity_pressure_score"
                        ]
                    ),
                    "coverage": (
                        result[
                            "expansion_data_coverage"
                        ]
                    ),
                },
            )

        except ValueError as exc:
            print(
                airport,
                exc,
            )


if __name__ == "__main__":
    main()