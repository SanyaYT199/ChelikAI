import os
import json
import logging

import httpx
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Gosha228k Game API")

AI_BASE_URL = "https://api.groq.com/openai/v1/chat/completions"
AI_MODEL = os.getenv("AI_MODEL", "openai/gpt-oss-20b")

ALLOWED_ACTIONS = {
    "LOOK_AROUND", "MOVE_FORWARD", "MOVE_BACKWARD",
    "MOVE_LEFT", "MOVE_RIGHT", "STOP", "CHAT",
    "INTERACT", "WAIT"
}


class GameObservation(BaseModel):
    visibleText: list[str] = Field(default_factory=list)
    playerDetected: bool = False
    gameLoaded: bool = False


@app.get("/health")
async def health():
    return {"status": "ok", "service": "gosha-game-api"}


@app.post("/game/observe")
async def observe_game(
    observation: GameObservation,
    x_api_key: str | None = Header(default=None, alias="X-API-Key")
):
    expected_key = os.getenv("GGC_API_KEY")

    if not expected_key:
        raise HTTPException(503, "GGC_API_KEY is not configured")

    if x_api_key != expected_key:
        raise HTTPException(401, "Invalid API key")

    groq_key = os.getenv("GROQ_API_KEY")

    if not groq_key:
        raise HTTPException(503, "AI provider is not configured")

    if not observation.gameLoaded:
        return {"action": "WAIT", "reason": "Game is not loaded"}

    system_prompt = """
You are Gosha228k, an AI game assistant.
Analyze the provided game observation.
Return ONLY JSON with keys action and reason.
Allowed actions:
LOOK_AROUND, MOVE_FORWARD, MOVE_BACKWARD,
MOVE_LEFT, MOVE_RIGHT, STOP, CHAT, INTERACT, WAIT.
Use only provided information.
If uncertain, choose WAIT.
"""

    user_data = {
        "visibleText": observation.visibleText[:80],
        "playerDetected": observation.playerDetected,
        "gameLoaded": observation.gameLoaded
    }

    payload = {
        "model": AI_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": json.dumps(user_data, ensure_ascii=False)
            }
        ],
        "temperature": 0.2,
        "max_tokens": 120,
        "response_format": {"type": "json_object"}
    }

    try:
        async with httpx.AsyncClient(timeout=35) as client:
            response = await client.post(
                AI_BASE_URL,
                headers={
                    "Authorization": f"Bearer {groq_key}",
                    "Content-Type": "application/json"
                },
                json=payload
            )

        if response.status_code != 200:
            logging.error("Groq error: %s", response.text[:500])
            raise HTTPException(502, "AI provider request failed")

        data = response.json()
        result = json.loads(
            data["choices"][0]["message"]["content"]
        )

        action = str(result.get("action", "WAIT")).upper()

        if action not in ALLOWED_ACTIONS:
            action = "WAIT"

        return {
            "action": action,
            "reason": str(result.get("reason", ""))[:240]
        }

    except HTTPException:
        raise
    except Exception:
        logging.exception("Game decision failed")
        raise HTTPException(502, "Could not get a game decision")
