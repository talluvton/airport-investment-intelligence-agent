# Airport Investment Intelligence Agent

An AI-powered decision-support agent for screening US airport modernization and terminal-expansion opportunities.

The system combines public BTS and FAA aviation data with deterministic Python analytics. An OpenAI Agents SDK agent interprets natural-language questions, selects the appropriate analytical tools, and explains the results to an investment analyst.

> **Core principle:** AI interprets and explains. Deterministic code measures and decides.

## Capabilities

The agent can answer questions such as:

- Which airports in New England are strong candidates for terminal expansion?
- Compare LAX and SNA congestion levels.
- What percentage of flights out of Anchorage are long-haul?
- What is the implied unmet-demand capacity gap at SFO and why?
- Which airports appear to offer the strongest capacity-led profitability potential?
- Follow-up questions such as “Why?”, “What about future demand?”, or “Does the winner also have the highest capacity pressure?”

The UI supports both text and voice interaction.

## High-level architecture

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
Public APIs, cache, and prepared Parquet data
```

The LLM does **not** calculate rankings, KPI values, long-haul percentages, capacity-gap values, or deterministic winners. Those are calculated in Python and returned to the agent as structured tool outputs.

## Public data sources

| Source | Runtime strategy | Main use |
|---|---|---|
| BTS T-100 Origin Summary | Public Socrata API + freshness-aware cache | Passengers, seats, departures, load factor, historical demand |
| BTS On-Time Performance | Prepared local Parquet | Delay rate, cancellations, taxi-out, departure delays |
| FAA Terminal Area Forecast (TAF) | Prepared local Parquet | Forecast passenger and commercial-operations growth |
| BTS T-100 Segment (All Carriers) | Offline ingestion via Playwright MCP, then prepared Parquet | Route network and long-haul analysis |

Prepared analytical stores are included under `data/prepared/` so runtime questions do not trigger large downloads or browser automation.

## Deterministic scoring

### Expansion Opportunity Score

A peer-relative 0–100 score used as a **capacity-led investment / profitability screening proxy**.

| Component | Weight |
|---|---:|
| Current utilization | 20% |
| Historical demand growth | 20% |
| Future demand | 25% |
| Operational pressure | 15% |
| Market scale | 20% |

The underlying metrics include load factor, historical passenger growth, FAA forecast growth, delays, taxi-out time, cancellations, passenger volume, and departures.

Metrics are converted to percentile scores across the US primary commercial-airport peer universe. Growth metrics are winsorized when sufficient observations exist to reduce the influence of extreme outliers.

The peer universe is based on FAA **actual 2024 enplanements** and requires more than 10,000 annual enplanements.

Missing components are not treated as zero. Available weights are re-normalized, data coverage is reported, and regional rankings require at least 90% coverage.

### Capacity Pressure Score

A separate peer-relative score focused on current operating pressure:

- Load factor — 25%
- Delay rate — 35%
- Taxi-out time — 25%
- Cancellation rate — 15%

It intentionally excludes passenger scale, historical growth, and forecast growth.

## Long-haul methodology

For this application, a route is classified as long-haul when:

**Non-stop route distance >= 2,500 statute miles**

This is an application-specific analytical assumption, not an official BTS definition.

The system reports both:

- long-haul share of performed departures; and
- long-haul share of passengers.

T-100 performed departures can include passenger and cargo activity, so zero-passenger route records are not treated as an exact cargo-only flight count.

## Unmet-demand capacity proxy

The available public data does not directly observe passengers who could not book a flight or flights airlines wanted to operate but could not.

The application therefore uses a deterministic planning proxy with an **80% target load factor**:

```text
required seats = observed passengers / 0.80

implied additional seats =
    max(required seats - currently available seats, 0)

average seats per departure =
    currently available seats / current departures

equivalent additional departures =
    implied additional seats / average seats per departure
```

The result is described as a **capacity equivalent**, not actual rejected or unserved flights.

## Where AI is used

The OpenAI agent is responsible for:

- understanding natural-language intent;
- selecting one or more business-level analytical tools;
- resolving conversational follow-ups;
- combining tool outputs into a concise investment-oriented explanation;
- communicating assumptions, uncertainty, and data limitations.

The deterministic Python layer is responsible for:

- KPI calculations;
- scoring and ranking;
- deterministic winner selection;
- route percentages;
- capacity-gap calculations;
- data coverage;
- freshness checks.

System instructions are version-controlled as domain-focused prompt modules under `src/airport_intelligence/prompts/`.

## Conversation, tracing, and voice

- **Conversation memory:** OpenAI Agents SDK `SQLiteSession`, keyed to the Gradio browser session.
- **Tracing:** each user turn is wrapped in an OpenAI trace named `Airport Investment Intelligence`. Function-tool calls appear as spans in the OpenAI traces dashboard.
- **Voice:** microphone input is transcribed, sent to the same agent and same session as text input, and the response can be synthesized to speech.

## Quick start

### Prerequisites

- Python 3.12+
- `uv`
- An OpenAI API key

### Install

```bash
uv sync
```

Create a local `.env` file:

```env
OPENAI_API_KEY=your_key_here
```

`.env` should never be committed.

### Run locally

```bash
uv run python app.py
```

Open the local Gradio URL printed in the terminal.

## Docker

A simple Docker setup is included for running the application with the prepared analytical stores.

Build:

```bash
docker build -t airport-investment-agent .
```

Run:

```bash
docker run --rm -p 7860:7860 \
  -e OPENAI_API_KEY=your_key_here \
  airport-investment-agent
```

Then open:

```text
http://localhost:7860
```

The Docker image packages the **runtime application**. Data refresh and ingestion remain separate offline workflows.

## Project structure

```text
airport-investment-agent/
├── app.py
├── README.md
├── DESIGN.md
├── Dockerfile
├── .dockerignore
├── pyproject.toml
├── uv.lock
├── package.json
├── package-lock.json
│
├── data/
│   ├── metadata/
│   └── prepared/
│
├── scripts/
│   ├── build_ontime_store.py
│   ├── build_route_store.py
│   ├── build_taf_store.py
│   └── refresh_route_data_mcp.py
│
└── src/airport_intelligence/
    ├── agent.py
    ├── config.py
    ├── models.py
    ├── clients/
    ├── data/
    ├── prompts/
    ├── services/
    └── tools/
```

### Layer responsibilities

- `clients/` — adapters for external aviation data sources.
- `data/` — cache, gateway, and analytical-store access.
- `services/` — deterministic analytical and business logic.
- `tools/` — business-level functions exposed to the agent.
- `prompts/` — version-controlled system instruction modules.
- `agent.py` — model, prompts, and tool wiring.
- `app.py` — Gradio UI, conversation session, tracing, speech-to-text, and text-to-speech.

## Offline data refresh

Large or browser-oriented datasets are refreshed outside the runtime request path.

The included build/refresh scripts support:

- BTS On-Time prepared-store rebuilds;
- FAA TAF prepared-store rebuilds;
- T-100 Segment browser-assisted ingestion and route-store rebuilds.

In a production system, these scripts would typically run as a scheduled ingestion pipeline. The runtime agent remains read-only and never performs heavy data ingestion during a user request.

## Data freshness

Prepared data is not considered current merely because a file was generated recently.

The freshness service compares the period or forecast vintage in each prepared dataset with what the official source currently reports as latest.

Runtime freshness checks do not trigger downloads or rebuilds.

Current prepared-store scope used by the project:

- BTS On-Time: through June 2026
- BTS T-100 Segment: through April 2026
- FAA TAF: 2025 forecast vintage

## Important limitations

- The Expansion Opportunity Score is a screening KPI, **not project-level ROI, IRR, NPV, payback, or expected dollar profit**.
- A project-level financial model would require project-specific CAPEX, financing, incremental revenue, O&M costs, airline commitments, and capacity uplift.
- Capacity Pressure Score indicates operating pressure but does not prove that terminal capacity is the binding constraint.
- FAA TAF values are forecasts and are kept distinct from observed BTS traffic.
- The 80% load-factor proxy and 2,500-mile long-haul threshold are explicit analytical assumptions.

For the rationale behind these decisions, see [`DESIGN.md`](DESIGN.md).
