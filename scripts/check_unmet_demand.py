from __future__ import annotations

import json

from airport_intelligence.services.unmet_demand import (
    UnmetDemandProxyService,
)

from airport_intelligence.tools.airport_tools import (
    _analytics,
)


def main() -> None:

    service = (
        UnmetDemandProxyService(
            analytics=_analytics
        )
    )

    result = service.analyze(
        "SFO"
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