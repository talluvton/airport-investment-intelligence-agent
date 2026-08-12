from __future__ import annotations

from dotenv import load_dotenv

load_dotenv()

from agents import Runner, SQLiteSession

from airport_intelligence.agent import (
    airport_investment_agent,
)
from airport_intelligence.config import (
    SESSIONS_DB_PATH,
)


def run_turn(
    session: SQLiteSession,
    message: str,
) -> None:
    print()
    print("=" * 70)
    print("USER:")
    print(message)
    print("=" * 70)

    result = Runner.run_sync(
        airport_investment_agent,
        message,
        session=session,
    )

    print()
    print("AGENT:")
    print(result.final_output)


def main() -> None:
    session = SQLiteSession(
        session_id="airport-agent-smoke-test",
        db_path=SESSIONS_DB_PATH,
    )

    run_turn(
        session,
        (
            "Compare LAX and SNA congestion levels. "
            "Which airport is under more capacity pressure?"
        ),
    )

    run_turn(
        session,
        (
            "Which one looks like the better "
            "terminal expansion investment?"
        ),
    )


if __name__ == "__main__":
    main()