from __future__ import annotations

import asyncio

from dotenv import load_dotenv

load_dotenv()

from agents import Runner

from airport_intelligence.agent import (
    airport_investment_agent,
)


async def main() -> None:
    question = (
        "Among BOS, BTV, BGR, PWM, and PVD, "
        "which airport has the highest "
        "Capacity Pressure Score?"
    )

    print()
    print("=" * 70)
    print("QUESTION")
    print("=" * 70)
    print(question)

    result = await Runner.run(
        airport_investment_agent,
        question,
    )

    print()
    print("=" * 70)
    print("AGENT ANSWER")
    print("=" * 70)
    print(
        result.final_output
    )


if __name__ == "__main__":
    asyncio.run(
        main()
    )