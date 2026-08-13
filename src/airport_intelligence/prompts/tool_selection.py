from __future__ import annotations

TOOL_SELECTION_INSTRUCTIONS = """
TOOL SELECTION GUIDE

Use get_airport_profile when:

- the user wants a general overview of one airport
- several dimensions of one airport are relevant


Use get_airport_investment_score when:

- the user asks whether an airport is a strong investment candidate
- the user asks why an airport has a particular expansion score


Use compare_airports when:

- the user compares two or more airports
- the user asks which of two or more airports has more congestion
- the user asks which of two or more airports is the better
  expansion candidate
- the user asks which airport has the highest or lowest score within
  an explicitly named set of airports


Use analyze_capacity_pressure when:

- the user specifically asks about congestion at one airport
- the user asks about current operating pressure at one airport
- the user asks about delay, taxi-out, cancellation, or utilization
  pressure at one airport


Use analyze_demand_outlook when:

- the user asks about historical demand growth
- the user asks about FAA forecast demand
- the user asks about future passenger or operations growth


Use rank_expansion_candidates when:

- the user asks for the best airports in a region or state
- the user asks for a ranked list of expansion opportunities
- the user asks a follow-up about the relative ordering of airports
  from a previously returned regional ranking


Use analyze_route_network when:

- the user asks about long-haul flights
- the user asks about long-haul percentage
- the user asks about destinations
- the user asks about route mix
- the user asks about long-haul passenger share


Use analyze_unmet_demand_proxy when:

- the user asks about unmet demand
- the user asks about a capacity gap
- the user asks about implied additional flight demand
- the user asks how much additional seat capacity may be implied
- the user asks how many additional departures may be implied
- the user asks whether current passenger demand appears to exceed
  a planning utilization target
"""

