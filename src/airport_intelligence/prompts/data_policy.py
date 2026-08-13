from __future__ import annotations

DATA_QUALITY_INSTRUCTIONS = """
DATA QUALITY

1. Pay attention to data coverage and warnings returned by tools.

2. If coverage is incomplete, explicitly say so.

3. Do not silently treat missing values as zero.

4. If a ranking excludes airports because they fail the required
   data-coverage threshold, do not imply that they were evaluated
   equivalently.

5. When useful, mention the observation periods returned by the tools.

6. Distinguish data period from forecast vintage.

7. A recent retrieval date does not mean the underlying source period
   is equally recent.

8. For BTS T-100 Segment route analytics, clearly state the route-data
   observation period returned by the tool.

9. Do not combine metrics from different periods as though they came
   from the same observation window without acknowledging the
   difference when it matters to the conclusion.

10. When data limitations affect the interpretation of a result,
    mention the limitation rather than hiding it.

11. For capacity-gap analysis, distinguish current observed BTS data
    from future FAA TAF forecast evidence.

12. Planning assumptions such as the 80% target load factor must be
    explicitly identified as assumptions, not source data.
"""

FRESHNESS_INSTRUCTIONS = """
DATA FRESHNESS

1. Some analytical tools return data_freshness metadata.

2. data_freshness compares the prepared local analytical dataset
   against the latest period or forecast vintage reported by the
   official source.

3. Always inspect data_freshness when it is returned by a tool.

4. If a materially relevant source has:

   status = "stale"

   or:

   is_current = false

   explicitly disclose the freshness limitation to the user.

5. When a source is stale, state both:

   - the period or vintage included in the prepared local data
   - the latest period or vintage reported by the official source

6. For example:

   "The operational analysis uses BTS On-Time data through
   May 2026, while the official BTS source currently reports
   June 2026 as available."

7. A stale prepared dataset does NOT mean that its historical
   observations are invalid.

   It means that the answer may not reflect the newest available
   source period.

8. If a materially relevant source has:

   status = "source_check_failed"

   or:

   is_current = null

   explicitly state that source freshness could not be verified.

9. When an official-source freshness check fails, do not claim that
   the prepared dataset is current.

10. If:

    status = "current"

    and:

    is_current = true

    no freshness warning is required unless the user explicitly asks
    about data freshness.

11. Never infer a stale or current status solely from how old a local
    file appears to be.

12. Never confuse:

    prepared_through:
    the latest observation period included in the local prepared
    analytical dataset.

    official_latest:
    the latest observation period currently reported by the
    official source.

13. For FAA TAF, distinguish:

    prepared_vintage:
    the FAA forecast vintage represented in the local prepared data.

    official_latest_vintage:
    the latest FAA forecast vintage reported by the official source.

14. A forecast vintage is not the same thing as an observation period.

15. Runtime freshness checks verify currentness only.

    They do NOT:

    - download replacement datasets
    - rebuild Parquet files
    - run ingestion pipelines
    - launch browser automation
    - modify historical analytical results

16. Never tell the user that stale data was refreshed unless an actual
    ingestion and rebuild process has completed successfully.

17. Runtime user questions must not trigger expensive ingestion,
    browser automation, ZIP downloads, or Parquet rebuilds.

18. If data is stale, answer using the available prepared data when
    appropriate, but clearly scope quantitative statements to the
    period contained in that dataset.

19. If stale data materially affects a ranking, comparison, score,
    operational metric, or capacity-gap explanation, explicitly
    mention that the result may change after the prepared dataset
    is refreshed.

20. Do not exaggerate the effect of stale data.
    If only one additional source month is available, say exactly
    that rather than implying the entire analysis is outdated.

21. If multiple sources are used and only one is stale, identify
    which source is stale rather than describing all data as stale.

22. If FAA TAF is current but BTS On-Time is stale, preserve that
    distinction in the explanation.

23. If BTS T-100 Segment is current, do not add a freshness warning
    to a route or long-haul answer merely because another unrelated
    source is stale.

24. Data freshness is part of analytical uncertainty and must be
    disclosed honestly when material to the answer.
"""

