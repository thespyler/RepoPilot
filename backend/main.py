from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from openai import OpenAIError

from backend.ai_service import AIService

app = FastAPI(
    title="RepoPilot",
    description="Multi-Agent AI Software Engineer",
    version="0.1.0"
)

ai_service = AIService()


class AskRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=10000)


class AskResponse(BaseModel):
    answer: str
    status: str


@app.get("/")
def home():
    return {
        "project": "RepoPilot",
        "message": "Multi-Agent AI Software Engineer",
        "status": "running"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/api/v1/ask", response_model=AskResponse)
async def ask_ai(request: AskRequest):
    try:
        answer = await ai_service.generate_response(request.prompt)

        return AskResponse(
            answer=answer,
            status="success"
        )


    except OpenAIError as e:

        print(f"OpenAI API Error: {type(e).__name__}: {e}")

        raise HTTPException(

            status_code=502,

            detail=f"OpenAI error: {type(e).__name__}: {e}"

        )