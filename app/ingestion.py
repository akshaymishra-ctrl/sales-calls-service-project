from __future__ import annotations
import argparse, asyncio, json, random
from datetime import datetime, timedelta, timezone
from pathlib import Path

from faker import Faker
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from .database import AsyncSessionLocal
from .models import Call, Base
from .utils import parse_speaker_lines
from .ai import embed_text, score_sentiment

RAW_DIR = Path("data/raw")

AGENTS = [f"agent_{i:03d}" for i in range(10)]
LANGS = ["en", "en", "en", "es", "fr"]
fake = Faker()

def synth_transcript() -> str:
    # Minimal synthetic dialog
    turns = random.randint(6, 16)
    lines = []
    topic = random.choice(["refund", "delivery delay", "upgrade", "billing error", "cancellation"])
    for t in range(turns):
        if t % 2 == 0:
            lines.append(f"Customer: {fake.sentence(nb_words=random.randint(6,14))}")
        else:
            lines.append(f"Agent: {fake.sentence(nb_words=random.randint(8,16))}")
    # Occasionally inject sentiment
    if random.random() < 0.35:
        lines.append("Customer: I'm really unhappy about this delay.")
    if random.random() < 0.35:
        lines.append("Agent: I completely understand and will fix this today.")
    return "\n".join(lines)

async def ensure_db():
    # Create tables if not exist (useful for SQLite). For Postgres rely on Alembic migrations.
    async with AsyncSessionLocal() as s:
        await s.run_sync(Base.metadata.create_all)

async def ingest_one(session: AsyncSession, idx: int):
    call_id = f"C{int(asyncio.get_running_loop().time()*1e6)%10_000_000:07d}_{idx:04d}"
    agent_id = random.choice(AGENTS)
    customer_id = f"cust_{random.randint(1000,9999)}"
    language = random.choice(LANGS)
    start_time = datetime.now(timezone.utc) - timedelta(days=random.randint(0, 60), minutes=random.randint(0, 1440))
    duration_seconds = random.randint(120, 1800)
    transcript = synth_transcript()

    # persist raw
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    (RAW_DIR / f"{call_id}.json").write_text(json.dumps({
        "call_id": call_id,
        "agent_id": agent_id,
        "customer_id": customer_id,
        "language": language,
        "start_time": start_time.isoformat(),
        "duration_seconds": duration_seconds,
        "transcript": transcript,
    }, indent=2))

    agent_words, total_words, talk_ratio = parse_speaker_lines(transcript)
    sentiment = score_sentiment(transcript)

    emb = embed_text(transcript).tobytes()

    c = Call(
        call_id=call_id, agent_id=agent_id, customer_id=customer_id, language=language,
        start_time=start_time, duration_seconds=duration_seconds, transcript=transcript,
        agent_words=agent_words, total_words=total_words, agent_talk_ratio=talk_ratio,
        customer_sentiment=sentiment, embedding=emb, meta={"source":"synthetic"},
    )
    session.add(c)

async def main(count: int):
    await ensure_db()
    async with AsyncSessionLocal() as session:
        for i in range(count):
            await ingest_one(session, i)
            if i % 20 == 0:
                await session.flush()
        await session.commit()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=220)
    args = parser.parse_args()
    asyncio.run(main(args.count))
