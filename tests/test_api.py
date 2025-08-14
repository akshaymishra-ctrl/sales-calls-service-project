import asyncio
import numpy as np
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import delete
from app.main import app
from app.database import AsyncSessionLocal
from app.models import Base, Call
from app.utils import parse_speaker_lines

@pytest.mark.asyncio
async def test_healthz():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        r = await ac.get("/healthz")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

@pytest.mark.asyncio
async def test_calls_flow():
    # Ensure at least one sample row
    async with AsyncSessionLocal() as s:
        await s.run_sync(Base.metadata.create_all)
        c = Call(
            call_id="T1", agent_id="agent_001", customer_id="cust_1", language="en",
            start_time=__import__('datetime').datetime.utcnow(), duration_seconds=300,
            transcript="Customer: hi\nAgent: hello", agent_words=1, total_words=2,
            agent_talk_ratio=0.5, customer_sentiment=0.2, embedding=np.zeros(384, dtype=np.float32).tobytes()
        )
        await s.merge(c)
        await s.commit()

    async with AsyncClient(app=app, base_url="http://test") as ac:
        r = await ac.get("/api/v1/calls")
        assert r.status_code == 200
        assert isinstance(r.json(), list)
        cid = r.json()[0]["call_id"]
        r2 = await ac.get(f"/api/v1/calls/{cid}")
        assert r2.status_code == 200
        r3 = await ac.get(f"/api/v1/calls/{cid}/recommendations")
        assert r3.status_code == 200
        r4 = await ac.get("/api/v1/analytics/agents")
        assert r4.status_code == 200
