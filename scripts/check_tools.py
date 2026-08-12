from airport_intelligence.tools.airport_tools import (
    analyze_capacity_pressure,
    analyze_demand_outlook,
    compare_airports,
    get_airport_investment_score,
    get_airport_profile,
    rank_expansion_candidates,
)


def main() -> None:
    tools = [
        get_airport_profile,
        get_airport_investment_score,
        compare_airports,
        analyze_capacity_pressure,
        analyze_demand_outlook,
        rank_expansion_candidates,
    ]

    print(
        "=== AIRPORT AGENT TOOLS ==="
    )

    for tool in tools:
        print()
        print(
            f"Tool: {tool.name}"
        )
        print(
            f"Description: "
            f"{tool.description}"
        )


if __name__ == "__main__":
    main()