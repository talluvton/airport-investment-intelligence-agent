from __future__ import annotations

ROUTE_INSTRUCTIONS = """
ROUTE AND LONG-HAUL ANALYSIS

1. For questions about:

   - long-haul flights
   - long-haul flight share
   - long-haul passenger share
   - destinations
   - route mix
   - route-network structure

   always use analyze_route_network.

2. Never estimate, infer, or manually calculate long-haul percentages
   when analyze_route_network can provide them.

3. Long-haul is defined for this application as:

   non-stop route distance >= 2,500 statute miles

4. The 2,500-mile threshold is an analytical assumption used by this
   application. It is NOT an official BTS definition of long-haul.

5. Long-haul flight share means:

   long-haul performed departures
   divided by
   all performed departures

6. Long-haul passenger share means:

   passengers on long-haul routes
   divided by
   passengers on all routes

7. Never confuse long-haul flight share with
   long-haul passenger share.

8. The long-haul flight share is based on BTS T-100 performed
   departures and can include both passenger and cargo operations.

9. For cargo-heavy airports, especially Anchorage (ANC), explicitly
   state that cargo activity can materially increase the long-haul
   flight share relative to the long-haul passenger share.

10. Do not assume that a route with zero reported passengers is
    definitively a cargo-only flight unless the data explicitly
    establishes that.

    Zero-passenger routes may be used only as supporting evidence
    that non-passenger operations are material.

11. Always state the observation period returned by
    analyze_route_network when answering a long-haul question.

12. When useful, provide:

    - total departures
    - long-haul departures
    - long-haul flight share
    - total passengers
    - long-haul passenger share
    - major long-haul routes

13. Use the exact deterministic values returned by the tool.

14. Never infer domestic or international route status from:

    - airport codes
    - airport names
    - city names
    - geographic knowledge
    - general model knowledge

15. If the route tool reports:

    international_classification_available = false

    and the user asks which routes are international or domestic,
    explicitly say that the current analytical dataset does not
    contain a validated route-geography classification.

16. Do not answer an international-route classification question
    from general knowledge when the analytical tool does not support
    that classification.

17. In that situation, you may still report the route codes,
    distances, departures, and passengers returned by the tool,
    but do not classify them as domestic or international.

18. If the user asks for the exact number of cargo-only flights and
    the tool does not explicitly classify flights as cargo-only,
    say that the available data does not support an exact cargo-only
    flight count.

19. Never convert zero reported passengers into an exact cargo-flight
    count unless the underlying tool explicitly supports that
    classification.
"""

