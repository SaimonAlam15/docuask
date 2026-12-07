import asyncio
import json
import os
from pathlib import Path

import httpx
from openai import AsyncOpenAI

from app.config.settings import Settings
from tests.evals.answer_quality.judge import AnswerJudge

BASE_URL = os.getenv("DOCUASK_BASE_URL", "http://localhost:8000")
DATASET_PATH = Path(__file__).with_name("dataset.jsonl")
RESULTS_DIR = Path(__file__).with_name("results")


def load_dataset() -> list[dict]:
    with DATASET_PATH.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


async def evaluate_case(
    client: httpx.AsyncClient,
    judge: AnswerJudge,
    case: dict,
) -> dict:
    response = await client.post(
        "/answer/evaluate",
        json={
            "question": case["question"],
            "conversation_id": None,
        },
    )
    response.raise_for_status()
    payload = response.json()

    result = {
        **case,
        "actual_answer": payload.get("answer", ""),
        "sources": payload.get("sources", []),
    }

    judgement = None

    if case["expected_behavior"] == "answer":
        judgement = await judge.evaluate_correctness(
            question=case["question"],
            expected_answer=case["expected_answer"],
            actual_answer=result["actual_answer"],
        )

    if case["expected_behavior"] == "abstain":
        judgement = await judge.evaluate_abstention(case["question"], result["actual_answer"])

    result["evaluation"] = judgement.model_dump()

    faithfulness = await judge.evaluate_faithfulness(
        question=case["question"],
        actual_answer=result["actual_answer"],
        context=payload["sources"],
    )

    result["faithfulness"] = faithfulness.model_dump()

    return result


async def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    cases = load_dataset()
    results = []

    settings = Settings()
    openai_client = AsyncOpenAI(api_key=settings.openai.api_key.get_secret_value())
    judge = AnswerJudge(openai_client)

    async with httpx.AsyncClient(
        base_url=BASE_URL,
        timeout=120.0,
    ) as http_client:
        for case in cases:
            try:
                result = await evaluate_case(
                    http_client,
                    judge,
                    case,
                )
                results.append(result)

                verdict = result.get("evaluation", {}).get("verdict", "not_evaluated")
                print(f"[OK] {case['id']}: {verdict}")

            except Exception as exc:
                results.append(
                    {
                        **case,
                        "error": f"{type(exc).__name__}: {exc}",
                    }
                )
                print(f"[FAIL] {case['id']}: {exc}")

    results_path = RESULTS_DIR / "latest.json"

    with results_path.open("w", encoding="utf-8") as file:
        json.dump(results, file, indent=2, ensure_ascii=False)

    print(f"\nCompleted {len(results)} cases.")
    print(f"Results saved to: {results_path}")

    await openai_client.close()


if __name__ == "__main__":
    asyncio.run(main())
