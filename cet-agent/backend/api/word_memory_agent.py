"""HTTP adapter for the vocabulary memory Agent."""

from fastapi import APIRouter

from backend.vocab.memory_agent import (
    MemoryAgentCard,
    MemoryAgentInput,
    generate_memory_card,
)

router = APIRouter(prefix="/vocab/memory-agent", tags=["vocab-memory-agent"])


@router.post("", response_model=MemoryAgentCard)
async def reinforce_word(request: MemoryAgentInput) -> MemoryAgentCard:
    return await generate_memory_card(request)
