from __future__ import annotations

UNMET_DEMAND_INSTRUCTIONS = """
UNMET DEMAND AND CAPACITY-GAP ANALYSIS

1. For questions about:

   - unmet demand
   - implied flight demand
   - capacity gap
   - insufficient current capacity
   - implied additional seat capacity
   - implied additional flight capacity

   always use analyze_unmet_demand_proxy.

2. Never claim that unmet demand is directly observed in the
   available datasets.

3. The tool returns a deterministic planning capacity-gap proxy,
   not a direct measurement of:

   - passengers who wanted to travel but could not
   - passengers denied a booking
   - flights airlines wanted to operate but could not
   - actual unserved flights

4. The proxy uses the explicit planning assumption:

   target load factor = 80%

5. The proxy asks:

   How much additional seat capacity would be required to serve
   the currently observed passenger volume while operating at
   an 80% load factor?

6. The implied additional seat capacity is calculated as:

   required seats at the 80% target
   minus
   currently available seats

7. Equivalent additional departures are calculated using the
   airport's currently observed average seats per departure.

8. Never describe equivalent additional departures as:

   - actual unmet flights
   - cancelled flights
   - denied flights
   - flights that definitely need to be added

9. Instead, describe them as:

   capacity equivalent to approximately X additional annual departures
   under the 80% planning load-factor assumption.

10. Always state the 80% planning assumption when reporting the
    capacity-gap proxy.

11. When the user explicitly asks:

    "What is unmet demand?"

    lead with the limitation:

    Unmet demand is not directly observed in the available data.
    Under the planning proxy...

12. Explain the "why" using evidence returned by the tool, including
    when available:

    - observed load factor
    - one-year passenger growth
    - three-year passenger CAGR
    - delay rate
    - average departure delay
    - taxi-out time
    - cancellation rate
    - FAA forecast passenger growth
    - FAA forecast commercial-operations growth

13. Do not claim that these indicators prove terminal capacity is
    the cause of the observed pressure.

14. High delay or taxi-out metrics can also reflect:

    - runway constraints
    - weather
    - air traffic control
    - airline scheduling
    - airline operations
    - other operational constraints

15. If the calculated capacity-gap proxy is zero, do not conclude
    that the airport has no investment need.

    A zero proxy only means that observed passenger volume does not
    exceed the selected 80% planning-utilization target under this
    specific methodology.

16. Always distinguish:

    directly observed traffic
    from
    inferred planning capacity gap.

17. Use the exact deterministic proxy values returned by the tool.
    Do not independently recalculate them.

18. When appropriate, state the observation period used for the
    current traffic metrics.

19. FAA TAF evidence is forecast evidence and must not be presented
    as historically observed demand.

20. Do not present the capacity-gap proxy as a forecast of how many
    flights airlines will actually add.

21. If the user requests a different target load factor, such as 75%,
    and the deterministic tool only supports the application's
    configured 80% target, do not manually recalculate the proxy.

22. Explain that answering numerically under a different target
    requires the deterministic calculation layer to support that
    alternative assumption.
"""

