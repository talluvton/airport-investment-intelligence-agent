from __future__ import annotations

from agents import Agent

from airport_intelligence.config import (
    AGENT_MODEL,
)
from airport_intelligence.prompts import build_agent_instructions
from airport_intelligence.tools.airport_tools import (
    analyze_capacity_pressure,
    analyze_demand_outlook,
    compare_airports,
    get_airport_investment_score,
    get_airport_profile,
    rank_expansion_candidates,
)
from airport_intelligence.tools.route_tools import analyze_route_network
from airport_intelligence.tools.unmet_demand_tools import (
    analyze_unmet_demand_proxy,
)


airport_investment_agent = Agent(
    name="Airport Investment Intelligence Agent",
    model=AGENT_MODEL,
    instructions=build_agent_instructions(),
    tools=[
        get_airport_profile,
        get_airport_investment_score,
        compare_airports,
        analyze_capacity_pressure,
        analyze_demand_outlook,
        rank_expansion_candidates,
        analyze_route_network,
        analyze_unmet_demand_proxy,
    ],
)