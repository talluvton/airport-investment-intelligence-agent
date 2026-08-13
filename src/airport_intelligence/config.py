from pathlib import Path

AGENT_MODEL = "gpt-5.6-sol"

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data"
CACHE_DIR = DATA_DIR / "cache"

CACHE_DIR.mkdir(parents=True, exist_ok=True)
PREPARED_DIR = DATA_DIR / "prepared"
METADATA_DIR = DATA_DIR / "metadata"

BTS_ONTIME_PARQUET_PATH = (
    PREPARED_DIR
    / "bts_ontime_airport_monthly.parquet"
)

FRESHNESS_METADATA_PATH = (
    METADATA_DIR
    / "freshness.json"
)

PREPARED_DIR.mkdir(parents=True, exist_ok=True)
METADATA_DIR.mkdir(parents=True, exist_ok=True)


# BTS public Socrata dataset:
# AFF - T100 Segment Summary By Origin Airport
BTS_T100_ORIGIN_API_URL = (
    "https://data.bts.gov/resource/r495-tyji.json"
)

BTS_REQUEST_TIMEOUT_SECONDS = 30.0

FAA_TAF_VINTAGE = 2025

FAA_TAF_URL = (
    "https://taf.faa.gov/Downloads/"
    "APO100_TAF_Final_2025.zip"
)

FAA_TAF_PARQUET_PATH = (
    PREPARED_DIR
    / "faa_taf_airport_yearly.parquet"
)

SESSIONS_DB_PATH = (
    DATA_DIR
    / "airport_agent_sessions.db"
)

RAW_DATA_DIR = DATA_DIR / "raw"

ROUTE_DOWNLOAD_DIR = (
    RAW_DATA_DIR
    / "t100_segment"
)

BTS_T100_ROUTE_STORE_PATH = (
    PREPARED_DIR
    / "bts_t100_routes.parquet"
)

BTS_T100_SEGMENT_DOWNLOAD_URL = (
    "https://www.transtats.bts.gov/"
    "DL_SelectFields.aspx"
    "?QO_fu146_anzr=Nv4+Pn44vr45"
    "&gnoyr_VQ=FMG"
)