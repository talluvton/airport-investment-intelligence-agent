from __future__ import annotations

import json

from airport_intelligence.services.freshness import (
    DataFreshnessService,
)


def main() -> None:

    service = (
        DataFreshnessService()
    )

    result = (
        service.check_all(
            force_source_check=True
        )
    )

    print(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()