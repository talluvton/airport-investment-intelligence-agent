from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from airport_intelligence.config import CACHE_DIR


class JsonCache:
    def __init__(
        self,
        cache_dir: Path = CACHE_DIR,
    ) -> None:
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

    def load(
        self,
        source: str,
        key: str,
    ) -> dict[str, Any] | None:
        path = self._get_path(
            source=source,
            key=key,
        )

        if not path.exists():
            return None

        try:
            with path.open(
                "r",
                encoding="utf-8",
            ) as file:
                return json.load(file)

        except (json.JSONDecodeError, OSError):
            return None

    def save(
        self,
        source: str,
        key: str,
        latest_data_period: str,
        data: list[dict[str, Any]],
    ) -> None:
        path = self._get_path(
            source=source,
            key=key,
        )

        payload = {
            "source": source,
            "key": key,
            "fetched_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "latest_data_period": latest_data_period,
            "data": data,
        }

        with path.open(
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                payload,
                file,
                ensure_ascii=False,
                indent=2,
            )

    def _get_path(
        self,
        source: str,
        key: str,
    ) -> Path:
        safe_source = source.lower().replace(
            " ",
            "_",
        )

        safe_key = key.lower().replace(
            " ",
            "_",
        )

        return (
            self.cache_dir
            / f"{safe_source}_{safe_key}.json"
        )