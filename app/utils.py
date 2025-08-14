from __future__ import annotations
import re

FILLERS = {"um","uh","like","you know","i mean","er","ah"}

def normalize_text(t: str) -> str:
    t = t.lower()
    t = re.sub(r"\s+", " ", t).strip()
    return t

def count_words_excluding_fillers(transcript: str) -> int:
    words = re.findall(r"\b\w+\b", transcript.lower())
    return sum(1 for w in words if w not in FILLERS)

def parse_speaker_lines(transcript: str):
    # Expect lines like "Agent: ..." / "Customer: ..." but handle free-form too.
    agent_words = 0
    total = 0
    for line in transcript.splitlines():
        lw = line.lower()
        words = re.findall(r"\b\w+\b", lw)
        non_fillers = [w for w in words if w not in FILLERS]
        total += len(non_fillers)
        if lw.startswith("agent:") or lw.startswith("a:"):
            agent_words += len(non_fillers)
    if total == 0:
        return 0, 0, 0.0
    return agent_words, total, agent_words / total
