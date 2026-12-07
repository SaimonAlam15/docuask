import asyncio

from openai import AsyncOpenAI

from app.config.settings import Settings
from tests.evals.answer_quality.judge import AnswerJudge


async def main():
    settings = Settings()
    client = AsyncOpenAI(api_key=settings.openai.api_key.get_secret_value())
    judge = AnswerJudge(client)

    result = await judge.evaluate_correctness(
        question="What institution awarded Saimon's bachelor's degree?",
        expected_answer="ULAB",
        actual_answer="Saimon obtained his bachelor's degree from "
        "the University of Liberal Arts Bangladesh.",
    )

    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    asyncio.run(main())
