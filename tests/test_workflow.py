from enum import Enum
from pathlib import Path
from typing import Optional
import posixpath
import re
import json
from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.ai_service import AIService

import pytest

from backend.graph.workflow import build_workflow
from backend.graph import workflow as workflow_module

from backend.agents.reviewer import (
    ReviewResult,
    ReviewSummary,
    ReviewFinding,
    FileEvidence,
    FindingCategory,
    Severity,
    Confidence,
    VerificationStatus,
    EvidenceVerification,
)


def create_review_result():
    """Create a realistic reviewer response."""

    finding = ReviewFinding(
        finding_id="BUG-001",
        title="Potential logic issue",
        category=FindingCategory.BUG,
        description="Example issue found during review.",
        file_evidence=FileEvidence(
            file_path="main.py",
            line_start=1,
            line_end=1,
            code_excerpt="x = 1",
        ),
        severity=Severity.MEDIUM,
        confidence=Confidence.HIGH,
        verification_status=VerificationStatus.UNVERIFIED,
        impact="Could affect application behavior.",
        recommendation="Review the implementation.",
    )

    return ReviewResult(
        review_summary=ReviewSummary(
            total_findings=1,
            critical=0,
            high=0,
            medium=1,
            low=0,
            informational=0,
        ),
        findings=[finding],
    )


class MockAnalyst:

    async def analyze(self, repository_context):
        assert repository_context.strip()
        return "Technical analysis completed."


class MockReviewer:

    async def review(self, repository_context, repo_path):
        assert repository_context.strip()
        assert repo_path
        return create_review_result()


class MockSynthesizer:

    async def synthesize(self, analysis, review_report):
        assert analysis
        assert review_report
        return "Final consolidated repository report."


@pytest.fixture
def mock_agents(monkeypatch):

    monkeypatch.setattr(
        workflow_module,
        "analyst",
        MockAnalyst()
    )

    monkeypatch.setattr(
        workflow_module,
        "reviewer",
        MockReviewer()
    )

    monkeypatch.setattr(
        workflow_module,
        "synthesizer",
        MockSynthesizer()
    )


@pytest.fixture
def sample_repository(tmp_path):

    (tmp_path / "main.py").write_text(
        "x = 1\nprint(x)\n",
        encoding="utf-8"
    )

    return tmp_path


@pytest.mark.asyncio
async def test_complete_workflow(
    sample_repository,
    mock_agents
):

    graph = build_workflow()

    result = await graph.ainvoke({
        "repo_path": str(sample_repository)
    })

    # Repository context was generated.
    assert result["repository_context"]

    # Analyst executed.
    assert result["analysis"] == (
        "Technical analysis completed."
    )

    # Reviewer executed and evidence was verified.
    review = result["review_report"]

    assert isinstance(review, ReviewResult)
    assert len(review.findings) == 1

    assert (
        review.findings[0].evidence_verification
        == EvidenceVerification.VERIFIED
    )

    # Synthesizer generated final output.
    assert result["final_response"] == (
        "Final consolidated repository report."
    )


@pytest.mark.asyncio
async def test_workflow_rejects_empty_repository(tmp_path):

    graph = build_workflow()

    with pytest.raises(
        ValueError,
        match="No readable source files found"
    ):

        await graph.ainvoke({
            "repo_path": str(tmp_path)
        })
