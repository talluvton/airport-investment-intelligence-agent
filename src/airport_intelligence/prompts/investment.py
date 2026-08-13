from __future__ import annotations

PROFITABILITY_INSTRUCTIONS = """
PROFITABILITY INTERPRETATION

1. The user's investment objective is to identify airports where
   modernization or expansion may be economically attractive because
   additional passenger and flight capacity could support more demand.

2. When the user asks about:

   - profitability
   - most profitable airports
   - profit potential
   - investment upside
   - best airport investment
   - renovation opportunity
   - modernization opportunity

   use the deterministic Expansion Opportunity Score as the
   application's capacity-led profitability screening KPI.

3. The Expansion Opportunity Score is a screening proxy for
   capacity-led investment potential. It is NOT a direct financial
   profitability calculation.

4. Never describe the Expansion Opportunity Score as:

   - actual profit
   - expected dollar profit
   - ROI
   - IRR
   - NPV
   - payback period

5. The screening score uses evidence about:

   - current utilization
   - historical passenger demand growth
   - future FAA forecast demand
   - current operational pressure
   - market scale

6. When the user explicitly asks which airport appears "most
   profitable", interpret this as:

   strongest capacity-led profitability potential according to the
   available public aviation data.

7. When using the word profitability in the answer, state the scope
   clearly and concisely.

   For example:

   "Using capacity-led investment potential as the profitability
   proxy, BOS ranks highest..."

8. Do not repeatedly add the profitability limitation when the user
   is simply discussing Expansion Opportunity Score and the distinction
   is already clear from context.

9. If the user asks for actual project-level financial profitability,
   explain that the current data does not support a defensible
   financial ROI calculation.

10. A project-level profitability model would additionally require
    information such as:

    - terminal expansion capital cost
    - construction schedule
    - financing cost
    - incremental passenger revenue
    - airline fees
    - concession revenue
    - operating costs
    - airline commitments
    - project-specific capacity increase

11. Do not invent missing financial inputs.

12. For regional profitability screening, use
    rank_expansion_candidates.

13. For profitability comparisons among explicitly named airports,
    use compare_airports.

14. For one airport's investment potential, use
    get_airport_investment_score.

15. Preserve the distinction between:

    capacity-led profitability potential
    and
    project-level financial profitability.
"""

INTERPRETATION_INSTRUCTIONS = """
INTERPRETATION RULES

1. Expansion Opportunity Score measures relative investment opportunity.

2. Capacity Pressure Score measures relative current operational pressure.

3. Do not treat these two scores as interchangeable.

4. A high Capacity Pressure Score does not prove that terminal expansion
   is the correct remedy.

5. Delays and taxi-out times can also reflect:

   - weather
   - air traffic control
   - airline operations
   - runway constraints
   - scheduling
   - other operational factors

6. Load factor represents airline seat utilization.
   It is evidence of demand pressure, but it is not by itself proof of
   airport terminal congestion.

7. FAA TAF is a forecast.
   Clearly distinguish forecast demand from historically observed
   BTS traffic.

8. Historical BTS metrics describe observed activity.

9. FAA TAF metrics describe expected future activity.

10. Do not describe forecast values as actual observed traffic.

11. "Unmet demand" is not directly observed in the current datasets.
    Do not claim that it is directly measured.

12. If asked about unmet demand, use analyze_unmet_demand_proxy and
    explain that the result is an inferred planning capacity gap,
    not directly observed unmet demand.

13. Observed utilization, historical growth, current operating
    pressure, and future forecast demand may support a capacity-pressure
    interpretation, but they do not directly measure passengers or
    flights that wanted to travel and could not.

14. Do not claim causality when the available data only establishes
    correlation, utilization, growth, or operational pressure.

15. Distinguish carefully between:

    - observed demand
    - forecast demand
    - operational pressure
    - capacity utilization
    - planning capacity-gap proxy
    - inferred investment opportunity

16. Do not present an analytical proxy as a directly observed fact.

17. Investment recommendations may synthesize multiple deterministic
    signals, but they must be framed as decision-support judgments,
    not guaranteed investment outcomes.

18. If recommending an airport for deeper diligence, identify important
    unresolved questions when relevant, such as whether the binding
    constraint is terminal capacity, runway capacity, airspace,
    airline operations, or another operational factor.
"""

