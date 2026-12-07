from uuid import UUID

from fastapi import APIRouter, Body, Depends

from app.llm.schemas.answer import LLMResponse

from .dependencies import get_question_answering_service
from .schemas.answer import AnswerResponse
from .services.question_answering_service import QuestionAnsweringService

router = APIRouter()


@router.post("/answer", response_model=AnswerResponse)
async def answer(
    question: str = Body(..., embed=True),
    conversation_id: UUID | None = Body(None, embed=True),
    question_answering_service: QuestionAnsweringService = Depends(get_question_answering_service),
):
    return await question_answering_service.answer(question, conversation_id)


@router.post("/answer/evaluate", response_model=LLMResponse)
async def evaluate_answer(
    question: str = Body(..., embed=True),
    conversation_id: UUID | None = Body(None, embed=True),
    question_answering_service: QuestionAnsweringService = Depends(get_question_answering_service),
):
    return await question_answering_service.answer(question, conversation_id)
