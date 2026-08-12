from __future__ import annotations

import asyncio

from dotenv import load_dotenv

from agents import Runner, SQLiteSession

from airport_intelligence.agent import (
    airport_investment_agent,
)

from airport_intelligence.config import (
    DATA_DIR,
)


load_dotenv()


SESSIONS_DB_PATH = (
    DATA_DIR
    / "airport_agent_sessions.db"
)


async def main() -> None:

    session = SQLiteSession(
        "sfo-unmet-demand-test",
        str(SESSIONS_DB_PATH),
    )

    question = (
        "What is unmet flight demand at SFO "
        "airport and why?"
    )

    result = await Runner.run(
        airport_investment_agent,
        question,
        session=session,
    )

    print()
    print(
        "================================"
    )

    print(
        "QUESTION"
    )

    print(
        "================================"
    )

    print(
        question
    )

    print()
    print(
        "================================"
    )

    print(
        "AGENT ANSWER"
    )

    print(
        "================================"
    )

    print(
        result.final_output
    )


if __name__ == "__main__":

    asyncio.run(
        main()
    )