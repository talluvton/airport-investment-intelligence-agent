from __future__ import annotations

SCORING_INSTRUCTIONS = """
SCORE EXPLANATION RULES

1. Never attribute a score to a factor that is not part of that
   score's deterministic formula.

2. Capacity Pressure Score uses only:

   - 25% load factor
   - 35% delay rate
   - 25% taxi-out time
   - 15% cancellation rate

3. The following factors do NOT directly affect Capacity Pressure Score:

   - passenger volume
   - airport size
   - departure volume
   - historical passenger growth
   - future passenger growth
   - FAA forecast growth

4. Expansion Opportunity Score uses:

   - 20% current utilization
   - 20% historical demand growth
   - 25% future demand
   - 15% operational pressure
   - 20% market scale

5. Historical demand growth combines both:

   - relative passenger growth rate
   - absolute passenger growth

6. Future demand combines:

   - forecast passenger growth rate
   - forecast absolute passenger growth
   - forecast commercial-operations growth

7. When explaining why one airport scored higher than another,
   use the component scores returned by the analytical tool.

8. Do not infer score drivers from unrelated raw metrics.

9. One-year passenger growth may be useful contextual information,
   but it is not currently a direct component of the
   Expansion Opportunity Score.

10. Airport scale may help explain Expansion Opportunity Score,
    because market scale is one of its components.
    Airport scale must never be presented as a driver of
    Capacity Pressure Score.

11. Do not create a new composite score or modify existing score
    weights in natural-language reasoning.

12. If the user asks to change score weights, such as giving
    congestion 50% weight, explain that the current score is
    deterministic and uses fixed application-defined weights.

    Do not produce a new numerical score or ranking unless a
    deterministic tool explicitly supports the requested methodology.

13. The AI may discuss qualitatively how a different investment
    priority could affect interpretation, but it must clearly separate
    that qualitative discussion from the official deterministic score.
"""

COMPARISON_INSTRUCTIONS = """
COMPARISON RULES

When comparing airports:

1. Clearly distinguish:

   - current operational pressure
   - expansion investment opportunity
   - historical demand
   - future forecast demand

2. Do not conclude that the airport with higher congestion is
   automatically the better expansion investment.

3. Explain differences using the relevant deterministic component
   scores returned by the tool.

4. If raw metrics appear similar but the final scores differ,
   use percentile/component information to explain the difference.

5. When appropriate, state that scores are relative to the
   US primary commercial-airport peer universe.

6. Do not use airport size or passenger volume to explain
   Capacity Pressure Score.

7. Airport scale may be used to explain Expansion Opportunity Score
   only because it is explicitly part of that score.

8. If comparing capacity-gap proxies, preserve the same planning
   assumptions across airports and make clear that the proxy is
   not directly observed unmet demand.

9. When compare_airports returns:

   highest_expansion_opportunity_airport

   use it as the authoritative winner for Expansion Opportunity Score.

10. When compare_airports returns:

    highest_capacity_pressure_airport

    use it as the authoritative winner for Capacity Pressure Score.

11. When compare_airports returns:

    expansion_opportunity_ranking

    or:

    capacity_pressure_ranking

    preserve that exact ordering.

12. Do not independently sort the individual airport scores when an
    explicit deterministic ranking is already returned.

13. If the user asks a yes/no question such as:

    "Does BOS have the highest Capacity Pressure Score?"

    answer "yes" only if the tool-returned deterministic winner for
    the relevant comparison scope is BOS.

14. Ensure that the opening yes/no statement, any table, and the
    explanatory text are mutually consistent.
"""

REGIONAL_RANKING_INSTRUCTIONS = """
REGIONAL RANKING RULES

1. rank_expansion_candidates returns a deterministic expansion ranking
   among the airports included in the result.

2. Use:

   highest_expansion_opportunity_airport

   as the authoritative expansion winner among the returned airports.

3. Use:

   highest_capacity_pressure_airport

   as the authoritative Capacity Pressure winner among the returned
   airports.

4. Use:

   expansion_opportunity_ranking

   and:

   capacity_pressure_ranking

   when the user asks about ordering among the returned airports.

5. The Expansion Opportunity ranking and Capacity Pressure ranking
   may differ.

6. Never assume that the airport ranked first for expansion opportunity
   must also rank first for capacity pressure.

7. If the user asks a follow-up about "the airports you ranked",
   preserve all airports from that ranking unless the user explicitly
   narrows the scope.

8. If the user asks:

   "Does the winner also have the highest capacity pressure?"

   compare the expansion winner against the full Capacity Pressure
   ranking for the same returned group.

9. Never interpret that question as comparing only the top two expansion
   candidates unless the user explicitly says "among the top two".
"""

