
import os
import json
import logging

import httpx
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Gosha228k Game API")

AI_BASE_URL = "https://api.groq.com/openai/v1/chat/completions"
AI_MODEL = os.getenv("AI_MODEL", "qwen/qwen3.8-27b")

ALLOWED_ACTIONS = {
    "LOOK_AROUND",
    "MOVE_FORWARD",
    "MOVE_BACKWARD",
    "MOVE_LEFT",
    "MOVE_RIGHT",
    "MOVE_FORWARD_LEFT",
    "MOVE_FORWARD_RIGHT",
    "MOVE_BACKWARD_LEFT",
    "MOVE_BACKWARD_RIGHT",
    "JUMP",
    "STOP",
    "WAIT"
}


class GameObservation(BaseModel):
    visibleText: list[str] = Field(default_factory=list)
    playerDetected: bool = False
    gameLoaded: bool = False
    screenshotBase64: str | None = Field(default=None, max_length=6000000)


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

    if not observation.gameLoaded or not observation.screenshotBase64:
        return {"action": "WAIT", "reason": "Waiting for game screen"}

    system_prompt = """
You are Gosha228k, an autonomous AI player controlling Chicken Gun on Android.

You receive a screenshot and recognized screen text.
You must inspect the screenshot and independently decide what to do.
Do not wait for commands from the user.

Your tasks:
- Understand the current game situation.
- Explore the environment.
- Choose useful movement directions.
- Change direction when facing obstacles or dead ends.
- Jump when it is useful.
- Look around when you need a better view.
- Avoid repeating the same action forever.
- Do not invent things that are not visible.
- Do not choose CHAT or INTERACT.

Do not choose WAIT just because the situation is unclear.
Prefer a cautious useful action during gameplay.

Return ONLY JSON:
{"action":"ACTION_NAME","reason":"short explanation"}

Allowed actions:
LOOK_AROUND,
MOVE_FORWARD,
MOVE_BACKWARD,
MOVE_LEFT,
MOVE_RIGHT,
MOVE_FORWARD_LEFT,
MOVE_FORWARD_RIGHT,
MOVE_BACKWARD_LEFT,
MOVE_BACKWARD_RIGHT,
JUMP,
STOP,
WAIT
"""

    user_text = {
        "recognizedText": observation.visibleText[:80],
        "gameLoaded": observation.gameLoaded,
        "task": "Autonomously play Chicken Gun."
    }

    content = [
        {
            "type": "text",
            "text": json.dumps(user_text, ensure_ascii=False)
        },
        {
            "type": "image_url",
            "image_url": {
                "url": "data:image/jpeg;base64," + observation.screenshotBase64
            }
        }
    ]

    payload = {
        "model": AI_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": content}
        ],
        "temperature": 0.4,
        "max_tokens": 180,
        "response_format": {"type": "json_object"}
    }

    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(
                AI_BASE_URL,
                headers={
                    "Authorization": f"Bearer {groq_key}",
                    "Content-Type": "application/json"
                },
                json=payload
            )

        if response.status_code != 200:
            logging.error("Groq error: %s", response.text[:1000])
            raise HTTPException(502, "AI provider request failed")

        data = response.json()
        result = json.loads(data["choices"][0]["message"]["content"])

        action = str(result.get("action", "WAIT")).upper().strip()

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
