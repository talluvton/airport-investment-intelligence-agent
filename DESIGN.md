# Airport Investment Intelligence Agent — Design & Architecture

## 1. Goal

The goal is to help an infrastructure investor identify US airports where modernization or terminal expansion may be attractive because additional flight and passenger capacity could support future demand.

The assignment uses the term “most profitable,” but the available public aviation datasets do not contain project-specific construction costs, financing costs, incremental airport revenues, or operating economics. I therefore model **capacity-led investment potential** rather than presenting a false project-level ROI estimate.

The core design principle is:

> **AI interprets and explains. Deterministic code measures and decides.**

## 2. Architecture

```text
User
  ↓
Gradio UI
  ↓
OpenAI Agents SDK Agent
  ↓
Business-level function tools
  ↓
Deterministic services
  ↓
Gateway / analytical stores
  ↓
Public APIs, cache, and prepared Parquet datasets
```

### UI

`app.py` handles:

- text and microphone input;
- visible conversation state;
- Agents SDK conversation sessions;
- tracing;
- speech-to-text and text-to-speech.

### Agent

The single OpenAI agent handles:

- intent interpretation;
- business-level tool selection;
- multi-tool orchestration;
- follow-up resolution;
- explanation of deterministic results.

It does not own quantitative decision logic.

### Tools

The tools expose analytical capabilities such as:

- airport profile;
- airport comparison;
- regional expansion ranking;
- capacity-pressure analysis;
- demand outlook;
- route-network analysis;
- unmet-demand capacity proxy.

They act as the interface between the LLM and deterministic Python services.

### Services

Services own the analytical logic:

- traffic aggregation;
- growth metrics;
- peer-universe construction;
- percentile scoring;
- ranking;
- route analytics;
- capacity-gap calculations;
- freshness checks.

### Data access

Gateways and analytical stores hide the physical source of data from the analytical services.

Depending on the dataset, information may come from:

- a public API;
- a local cache;
- a prepared Parquet store.

Source-specific clients encapsulate communication with external aviation data sources.

## 3. Data strategy

### BTS T-100 Origin Summary

Used for:

- passengers;
- seats;
- departures;
- load factor;
- historical demand growth.

Because the source provides a convenient public Socrata API, the runtime can use the API directly with a freshness-aware cache.

### BTS On-Time Performance

Used for:

- delay rate;
- cancellation rate;
- taxi-out time;
- average departure delay.

The raw source is much larger than the analytical granularity needed at runtime, so it is aggregated offline to airport/month level and stored as Parquet.

### FAA Terminal Area Forecast

Used for:

- future passenger growth;
- future commercial-operations growth;
- commercial-airport peer-universe eligibility.

FAA **actual 2024 enplanements** determine whether an airport is in the primary commercial-airport peer universe. Forecast values are kept separate from observed BTS traffic.

### BTS T-100 Segment

Used for route-level and long-haul analysis.

The TranStats download flow is browser-oriented, so Playwright MCP is used only during **offline ingestion**. Downloaded data is validated and transformed into a prepared route Parquet store before runtime.

### Why prepared Parquet?

Large aviation datasets should not be downloaded and processed during an interactive user request.

Prepared Parquet provides:

- low runtime latency;
- reproducible analytical inputs;
- compact storage;
- efficient pandas filtering and aggregation;
- clear separation between ingestion and serving.

## 4. Scoring methodology

### Peer universe

Scores are relative to US primary commercial airports with more than **10,000 FAA actual 2024 enplanements**.

Percentile scoring converts metrics with different units into a common 0–100 scale.

Growth metrics can contain extreme values, especially for smaller airports, so growth variables are winsorized at the 5th and 95th percentiles when enough valid observations are available.

### Expansion Opportunity Score

This score is the application's capacity-led investment screening KPI.

| Component | Weight |
|---|---:|
| Current utilization | 20% |
| Historical demand growth | 20% |
| Future demand | 25% |
| Operational pressure | 15% |
| Market scale | 20% |

Detailed metric weights:

- Load factor — 20%
- 3-year passenger CAGR — 10%
- Absolute 3-year passenger growth — 10%
- FAA forecast passenger CAGR — 10%
- Absolute FAA forecast passenger growth — 10%
- FAA forecast commercial-operations CAGR — 5%
- Delay rate — 7.5%
- Taxi-out time — 4.5%
- Cancellation rate — 3%
- Passenger volume — 14%
- Departures — 6%

Historical and forecast demand combine both **relative growth** and **absolute passenger additions**. This avoids over-rewarding a small airport that has a large percentage increase but a small absolute market impact.

Future demand receives the largest component weight because infrastructure investment decisions require forward-looking demand support.

### Capacity Pressure Score

A separate score measures current operating pressure:

- Load factor — 25%
- Delay rate — 35%
- Taxi-out time — 25%
- Cancellation rate — 15%

Passenger volume, airport scale, historical growth, and forecast growth are intentionally excluded.

This prevents the system from treating “large investment opportunity” and “currently congested” as the same analytical question.

### Missing data

Missing values are not interpreted as zero.

When a score component is unavailable, the weights of available components are re-normalized. A separate coverage percentage is reported.

Regional Expansion Opportunity rankings require at least **90% data coverage**.

### Deterministic winners

The LLM does not determine winners by reading individual scores.

Python tools return explicit rankings and winner fields. This keeps ranking decisions reproducible and prevents natural-language inconsistencies from changing the quantitative result.

## 5. Long-haul analysis

Long-haul is defined in this application as:

**Non-stop route distance >= 2,500 statute miles**

This is an explicit analytical assumption, not an official BTS definition.

The system calculates separately:

- long-haul share of performed departures;
- long-haul share of passengers.

This matters for airports with significant non-passenger operations.

Zero-passenger route records are not automatically classified as cargo-only flights because the available route data does not support that exact conclusion.

The prepared route store also does not include a validated domestic/international field, so the agent is instructed not to classify route geography using airport-code knowledge alone.

## 6. Unmet-demand capacity proxy

The public datasets do not directly observe:

- passengers who wanted to travel but could not book;
- flights airlines wanted to operate but could not;
- actual rejected flights.

The application therefore uses a transparent deterministic planning proxy with an **80% target load factor**:

```text
required seats = passengers / 0.80

implied additional seats =
    max(required seats - available seats, 0)

average seats per departure =
    available seats / departures

equivalent additional departures =
    implied additional seats / average seats per departure
```

The result is described as capacity equivalent to additional departures, not actual unserved flights.

Supporting evidence such as historical growth, delays, taxi-out, and FAA forecasts can justify deeper capacity diligence, but they do not prove that the terminal itself is the binding constraint.

## 7. Profitability interpretation

The Expansion Opportunity Score is not a financial-return model.

A defensible project-level ROI would require inputs such as:

- terminal expansion CAPEX;
- construction schedule;
- financing cost;
- incremental airline fees;
- concession and parking revenue;
- incremental operating costs;
- airline commitments;
- actual capacity created by the project.

Because those inputs are not available from the selected public aviation datasets, the system uses the score only to identify airports that deserve deeper investment underwriting.

## 8. Where AI is used

AI is used where the problem is unstructured:

- understanding analyst questions;
- mapping natural language to analytical capabilities;
- decomposing complex requests into multiple tool calls;
- resolving conversational references;
- synthesizing several deterministic results;
- communicating assumptions and uncertainty.

For example, one user request may require:

- `compare_airports`;
- `analyze_unmet_demand_proxy`;
- `analyze_route_network`.

The agent decides that orchestration dynamically.

AI is **not** used to calculate the score or rank airports.

## 9. Prompt architecture

System instructions are kept as version-controlled domain modules rather than one large prompt string.

The prompt modules cover:

- core quantitative rules;
- profitability interpretation;
- scoring and comparison rules;
- route analysis;
- unmet-demand methodology;
- data quality and freshness;
- tool selection;
- response and follow-up behavior.

A builder composes the modules in a deterministic order when the agent is created.

## 10. Conversation memory

Conversation memory uses OpenAI Agents SDK `SQLiteSession`.

The Gradio browser session hash is used to identify the agent conversation, allowing follow-ups such as:

> “What about future demand?”

without manually reconstructing context from the visible UI history.

Clearing the chat also clears the associated SDK session.

## 11. Tracing

Each runtime user turn is wrapped in an OpenAI trace named:

**Airport Investment Intelligence**

The Gradio session hash is used as the trace group ID.

The Agents SDK automatically records model and function-tool spans, so the trace shows:

```text
user request
→ model turn
→ selected tool(s)
→ deterministic tool output
→ model response
```

This makes tool orchestration observable without exposing private chain-of-thought.

## 12. Voice

Voice is implemented as an input/output layer around the same analytical agent:

```text
microphone
→ speech-to-text
→ same agent
→ same tools
→ same SQLite conversation
→ text response
→ text-to-speech
```

No separate voice agent or parallel business logic is used.

## 13. Freshness and data lifecycle

Prepared data freshness is based on **official source availability**, not local file age.

The freshness service compares:

- the period or forecast vintage represented locally;
- the latest period or vintage reported by the official source.

Runtime freshness checks are read-only. They do not download large datasets or rebuild analytical stores.

### Production data lifecycle

The prototype includes explicit offline build/refresh scripts.

In a production deployment, these would become a scheduled ingestion pipeline:

```text
official source
→ check for new release
→ download
→ validate
→ transform / aggregate
→ build Parquet
→ validate prepared store
→ update freshness metadata
→ publish
```

The runtime application would remain a read-only consumer of the prepared datasets.

If an optional dataset is unavailable, an analytical path may return partial evidence with warnings. If a capability fundamentally depends on a missing prepared store, the system should fail closed rather than fabricate a result.

## 14. Docker/runtime packaging

The Docker image packages:

- application code;
- Python dependencies;
- prepared analytical stores.

It does not own the data-refresh lifecycle.

This keeps runtime startup reproducible while preserving the separation between **serving** and **ingestion**.

## 15. Key tradeoffs

### Single agent vs. multi-agent

A single agent was chosen because all capabilities belong to the same tightly related airport-investment domain.

A multi-agent hierarchy would add:

- more model calls;
- latency;
- coordination complexity;
- additional failure modes.

Business-level tools provide sufficient modularity without additional agents.

### Business-level tools vs. low-level tools

The agent receives tools such as `compare_airports`, not primitives such as `query_api` or `calculate_percentile`.

This keeps quantitative methodology inside deterministic Python.

### Live API vs. prepared data

The lightweight T-100 Summary source is suitable for live API access with caching.

Large or browser-oriented sources are prepared offline.

The tradeoff is slightly less real-time ingestion in exchange for substantially better runtime latency, reproducibility, and reliability.

### Screening score vs. ROI

The model intentionally stops at investment screening rather than inventing unavailable financial inputs.

### Runtime freshness vs. runtime ingestion

The application can identify that prepared data is behind the official source without launching an expensive refresh in the middle of a chat request.

## 16. Limitations

The current system is a screening and decision-support prototype, not a complete project underwriting or airport engineering model.

Important unresolved dimensions include:

- project-specific financial economics;
- gate and terminal peak-hour utilization;
- passenger-processing bottlenecks;
- runway and airspace capacity;
- environmental/permitting constraints;
- airline commitments;
- validated route country classification.

These are natural next inputs for deeper investment diligence.
