
from pathlib import Path
import logging

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from backend.ai_service import AIService
from backend.graph.workflow import workflow
import asyncio
import tempfile

from fastapi.middleware.cors import CORSMiddleware

from backend.repository.github import (
    clone_repository,
    validate_github_url,
)


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


app = FastAPI(
    title="RepoPilot",
    description="Multi-Agent AI Software Engineer",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
ai_service = AIService()


# Request and response models

class AskRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=10000)


class AskResponse(BaseModel):
    answer: str
    status: str


class AnalyzeRequest(BaseModel):
    repo_path: str = Field(min_length=1, max_length=1000)

class GitHubAnalyzeRequest(BaseModel):
    repo_url: str = Field(min_length=1, max_length=500)

class AnalyzeResponse(BaseModel):
    analysis: str
    review_report: str
    final_response: str
    status: str


# Basic endpoints

@app.get("/")
def home():
    return {
        "project": "RepoPilot",
        "message": "Multi-Agent AI Software Engineer",
        "status": "running",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


# AI question endpoint

@app.post("/api/v1/ask", response_model=AskResponse)
async def ask_ai(request: AskRequest):
    try:
        answer = await ai_service.generate_response(request.prompt)

        return AskResponse(
            answer=answer,
            status="success",
        )

    except Exception:
        logger.exception("AI request failed")

        raise HTTPException(
            status_code=502,
            detail="AI service request failed",
        )


async def run_repository_analysis(repo_path: Path):
    result = await workflow.ainvoke({
        "repo_path": str(repo_path),
    })

    if not isinstance(result, dict):
        raise RuntimeError("Workflow returned an invalid result")

    analysis = result.get("analysis", "")
    review_report = result.get("review_report", "")
    final_response = result.get("final_response", "")

    if isinstance(review_report, BaseModel):
        review_report = review_report.model_dump_json()

    elif isinstance(review_report, dict):
        import json
        review_report = json.dumps(review_report)

    if not isinstance(review_report, str):
        raise RuntimeError("Invalid review report format")

    if not isinstance(analysis, str):
        raise RuntimeError("Invalid analysis format")

    if not isinstance(final_response, str) or not final_response.strip():
        raise RuntimeError("Workflow completed without producing a final report")

    return AnalyzeResponse(
        analysis=analysis,
        review_report=review_report,
        final_response=final_response,
        status="success",
    )
# Repository analysis endpoint

@app.post("/api/v1/analyze", response_model=AnalyzeResponse)
async def analyze_repository(request: AnalyzeRequest):
    try:
        repo_path = Path(request.repo_path).expanduser().resolve()

        if not repo_path.exists():
            raise HTTPException(
                status_code=404,
                detail="Repository path does not exist",
            )

        if not repo_path.is_dir():
            raise HTTPException(
                status_code=400,
                detail="Provided path is not a directory",
            )

        return await run_repository_analysis(repo_path)

    except HTTPException:
        raise

    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    except Exception:
        logger.exception("Repository analysis failed")

        raise HTTPException(
            status_code=500,
            detail="Repository analysis failed. Check server logs.",
        )

@app.post(
    "/api/v1/analyze/github",
    response_model=AnalyzeResponse,
)
async def analyze_github_repository(
    request: GitHubAnalyzeRequest,
):
    try:
        repo_url = validate_github_url(request.repo_url)

        with tempfile.TemporaryDirectory(
            prefix="repopilot-"
        ) as temp_dir:

            repo_path = Path(temp_dir) / "repository"

            await asyncio.to_thread(
                clone_repository,
                repo_url,
                str(repo_path),
            )

            if not repo_path.is_dir():
                raise RuntimeError("Repository cloning failed")

            return await run_repository_analysis(repo_path)

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        )

    except TimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail=str(exc),
        )

    except RuntimeError as exc:
        logger.warning("GitHub repository operation failed: %s", exc)

        raise HTTPException(
            status_code=502,
            detail=str(exc),
        )

    except Exception:
        logger.exception("GitHub repository analysis failed")

        raise HTTPException(
            status_code=500,
            detail="Repository analysis failed. Check server logs.",
        )