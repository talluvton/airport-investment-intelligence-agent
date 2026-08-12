from pydantic import BaseModel, Field


class AirportTrafficMonth(BaseModel):
    airport_code: str
    year: int
    month: int

    departures: int
    passengers: int
    seats: int

    load_factor: float | None = None


class AirportTrafficMetrics(BaseModel):
    airport_code: str

    period_start: str
    period_end: str

    passengers: int
    seats: int
    departures: int

    load_factor: float | None = None

    passenger_growth_1y: float | None = None
    passenger_cagr_3y: float | None = None

    source: str = "BTS T-100"

    data_coverage: float = Field(
        default=1.0,
        ge=0,
        le=1,
    )


class AirportOnTimeMetrics(BaseModel):
    airport_code: str

    year: int
    month: int

    scheduled_flights: int
    delayed_flights: int
    cancelled_flights: int

    departure_delay_observations: int
    departure_delay_minutes_total: float

    taxi_out_observations: int
    taxi_out_minutes_total: float

    delay_rate: float | None = None
    cancellation_rate: float | None = None

    avg_departure_delay_minutes: float | None = None
    avg_taxi_out_minutes: float | None = None

    source: str = "BTS On-Time"


class AirportOperationalMetrics(BaseModel):
    airport_code: str

    period_start: str
    period_end: str

    scheduled_flights: int
    delayed_flights: int
    cancelled_flights: int

    delay_rate: float | None = None
    cancellation_rate: float | None = None

    avg_departure_delay_minutes: float | None = None
    avg_taxi_out_minutes: float | None = None

    source: str = "BTS On-Time"
    data_coverage: float = Field(
        default=1.0,
        ge=0,
        le=1,
    )

class AirportForecastYear(BaseModel):
    airport_code: str
    airport_name: str | None = None
    city: str | None = None
    state: str | None = None
    hub_size: str | None = None

    year: int
    scenario: int

    is_forecast: bool

    total_enplanements: int
    commercial_operations: int


class AirportForecastMetrics(BaseModel):
    airport_code: str

    base_year: int
    forecast_year: int

    base_enplanements: int
    forecast_enplanements: int

    base_commercial_operations: int
    forecast_commercial_operations: int

    passenger_cagr_5y: float | None = None
    commercial_operations_cagr_5y: float | None = None

    source: str = "FAA TAF"
    forecast_vintage: int = 2025


class AirportProfile(BaseModel):
    airport_code: str

    traffic: AirportTrafficMetrics | None = None
    operations: AirportOperationalMetrics | None = None
    forecast: AirportForecastMetrics | None = None

    warnings: list[str] = Field(
        default_factory=list
    )


class AirportPeerMetrics(BaseModel):
    airport_code: str

    airport_name: str | None = None
    city: str | None = None
    state: str | None = None
    hub_size: str | None = None

    passengers: int
    departures: int
    load_factor: float | None = None

    passenger_growth_1y: float | None = None
    passenger_cagr_3y: float | None = None
    passenger_growth_absolute_3y: int | None = None

    delay_rate: float | None = None
    cancellation_rate: float | None = None
    avg_taxi_out_minutes: float | None = None

    forecast_passenger_cagr_5y: float | None = None
    forecast_operations_cagr_5y: float | None = None
    forecast_enplanement_growth_absolute_5y: int | None = None