from __future__ import annotations

from datetime import datetime
from typing import List, Optional

import numpy as np
from fastapi import FastAPI, Depends, HTTPException, Query, WebSocket
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from .database import get_session
from .models import Call
from .schema import (
    CallOut,
    CallDetail,
    AgentAnalytics,
    RecommendationOut
)
from .ai import coaching_nudges
from .auth import require_jwt

app = FastAPI(
    title="Sales Call Analytics API",
    version="1.0.0"
)


# Health check endpoint
@app.get("/healthz")
async def health_check():
    return {"status": "ok"}


# -------------------------------
# Calls listing
# -------------------------------
@app.get("/api/v1/calls", response_model=List[CallOut])
async def list_calls(
    limit: int = Query(20, ge=1, le=200),
    offset: int = Query(0, ge=0),
    agent_id: Optional[str] = None,
    from_date: Optional[datetime] = None,
    to_date: Optional[datetime] = None,
    min_sentiment: Optional[float] = Query(None, ge=-1, le=1),
    max_sentiment: Optional[float] = Query(None, ge=-1, le=1),
    session: AsyncSession = Depends(get_session)
):
    filters = []
    if agent_id:
        filters.append(Call.agent_id == agent_id)
    if from_date:
        filters.append(Call.start_time >= from_date)
    if to_date:
        filters.append(Call.start_time <= to_date)
    if min_sentiment is not None:
        filters.append(Call.customer_sentiment >= min_sentiment)
    if max_sentiment is not None:
        filters.append(Call.customer_sentiment <= max_sentiment)

    stmt = (
        select(Call)
        .where(and_(*filters) if filters else True)
        .order_by(Call.start_time.desc())
        .limit(limit)
        .offset(offset)
    )

    result = await session.execute(stmt)
    calls = result.scalars().all()

    return [
        CallOut(
            id=c.id,
            call_id=c.call_id,
            agent_id=c.agent_id,
            customer_id=c.customer_id,
            language=c.language,
            start_time=c.start_time,
            duration_seconds=c.duration_seconds,
            transcript=c.transcript,
            agent_words=c.agent_words,
            total_words=c.total_words,
            agent_talk_ratio=c.agent_talk_ratio,
            customer_sentiment=c.customer_sentiment
        )
        for c in calls
    ]


# -------------------------------
# Call details
# -------------------------------
@app.get("/api/v1/calls/{call_id}", response_model=CallDetail)
async def get_call(call_id: str, session: AsyncSession = Depends(get_session)):
    stmt = select(Call).where(Call.call_id == call_id)
    result = await session.execute(stmt)
    call = result.scalar_one_or_none()

    if not call:
        raise HTTPException(status_code=404, detail={"error": "not_found"})

    return CallDetail(
        id=call.id,
        call_id=call.call_id,
        agent_id=call.agent_id,
        customer_id=call.customer_id,
        language=call.language,
        start_time=call.start_time,
        duration_seconds=call.duration_seconds,
        transcript=call.transcript,
        agent_words=call.agent_words,
        total_words=call.total_words,
        agent_talk_ratio=call.agent_talk_ratio,
        customer_sentiment=call.customer_sentiment,
        meta=call.meta
    )


# -------------------------------
# Call recommendations
# -------------------------------
@app.get("/api/v1/calls/{call_id}/recommendations", response_model=RecommendationOut)
async def get_recommendations(call_id: str, session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Call))
    all_calls = result.scalars().all()

    call_index_map = {c.call_id: i for i, c in enumerate(all_calls)}
    if call_id not in call_index_map:
        raise HTTPException(status_code=404, detail={"error": "not_found"})

    # Prepare embeddings (zero vector if missing)
    embeddings = []
    for c in all_calls:
        if c.embedding is None:
            embeddings.append(np.zeros(384, dtype=np.float32))
        else:
            embeddings.append(np.frombuffer(c.embedding, dtype=np.float32))

    M = np.vstack(embeddings)
    idx = call_index_map[call_id]
    vec = M[idx]

    # Cosine similarity (dot product works since normalized)
    sims = M @ vec
    similar_idxs = np.argsort(-sims)

    nearest_ids = [
        all_calls[i].call_id
        for i in similar_idxs
        if i != idx
    ][:5]

    # Coaching tips
    tips = coaching_nudges(
        all_calls[idx].agent_talk_ratio,
        all_calls[idx].customer_sentiment,
        has_openai=True
    )

    return RecommendationOut(nearest_call_ids=nearest_ids, coaching_nudges=tips)


# -------------------------------
# Agent analytics
# -------------------------------
@app.get("/api/v1/analytics/agents", response_model=List[AgentAnalytics])
async def agent_analytics(session: AsyncSession = Depends(get_session)):
    stmt = (
        select(
            Call.agent_id,
            func.avg(Call.customer_sentiment),
            func.avg(Call.agent_talk_ratio),
            func.count(Call.id)
        )
        .group_by(Call.agent_id)
        .order_by(func.count(Call.id).desc())
    )

    rows = await session.execute(stmt)

    return [
        AgentAnalytics(
            agent_id=agent_id,
            avg_sentiment=float(avg_sent),
            avg_talk_ratio=float(avg_ratio),
            total_calls=int(count)
        )
        for agent_id, avg_sent, avg_ratio, count in rows
    ]


# -------------------------------
# JWT-protected sample
# -------------------------------
@app.get("/api/v1/protected")
async def protected_route(_=Depends(require_jwt)):
    return {"ok": True}


# -------------------------------
# WebSocket sentiment stream
# -------------------------------
@app.websocket("/ws/sentiment/{call_id}")
async def sentiment_stream(ws: WebSocket, call_id: str):
    await ws.accept()
    import asyncio, random

    try:
        for _ in range(30):
            await asyncio.sleep(1.0)
            await ws.send_json({
                "call_id": call_id,
                "sentiment": round(random.uniform(-1, 1), 3),
                "ts": datetime.utcnow().isoformat() + "Z"
            })
    finally:
        await ws.close()
