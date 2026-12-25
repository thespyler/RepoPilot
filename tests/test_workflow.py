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








REVIEWER_PROMPT = """
You are the Senior Code Reviewer at RepoPilot.

Your task is to review the provided software repository
and identify genuine technical issues.

Analyze the repository for:

1. Bugs and logical errors.
2. Security vulnerabilities.
3. Performance problems.
4. Code quality issues.
5. Architectural weaknesses.

For every finding, provide:

- finding_id: Unique identifier (e.g. BUG-001).
- title: Short issue description.
- category: One of:
  code_quality, bug, security, performance, architecture.
- description: Explain the issue.
- file_evidence:
    - file_path: Exact repository-relative path.
    - line_start: Starting line number.
    - line_end: Ending line number.
    - code_excerpt: Exact source code copied from context.
- severity: critical, high, medium, low, informational.
- confidence: high, medium, low.
- verification_status:
    - unverified for suspected issues.
    - requires_runtime_validation when runtime behavior
      must be tested.
    - recommendation for non-defect improvements.
- impact: Explain the consequences.
- recommendation: Suggest a practical correction.

IMPORTANT RULES:

- Only review files provided in the repository context.
- Never invent files, functions, code snippets or line numbers.
- Evidence must be copied exactly from the supplied source.
- Use repository-relative paths.
- Do not report speculative issues as confirmed.
- Do not confuse recommendations with actual bugs.
- Avoid duplicate findings.
- Prefer meaningful findings over excessive minor suggestions.
- If no issues are found, return an empty findings list.

OUTPUT FORMAT:

Return ONLY valid JSON.

Use this structure:

{
    "findings": [
        {
            "finding_id": "BUG-001",
            "title": "Example issue",
            "category": "bug",
            "description": "Description of the issue",
            "file_evidence": {
                "file_path": "backend/example.py",
                "line_start": 10,
                "line_end": 10,
                "code_excerpt": "example_code()"
            },
            "severity": "high",
            "confidence": "high",
            "verification_status": "unverified",
            "impact": "Potential application failure",
            "recommendation": "Add appropriate validation"
        }
    ]
}

Do not include review_summary.
Do not include evidence_verification.
Python will calculate and validate those fields.
"""


class CodeReviewerAgent:

    def __init__(self, ai_service=None):
        self.ai_service = ai_service or AIService()

    @staticmethod
    def calculate_summary(findings: list[ReviewFinding]) -> ReviewSummary:

        return ReviewSummary(
            total_findings=len(findings),
            critical=sum(
                f.severity == Severity.CRITICAL for f in findings
            ),
            high=sum(
                f.severity == Severity.HIGH for f in findings
            ),
            medium=sum(
                f.severity == Severity.MEDIUM for f in findings
            ),
            low=sum(
                f.severity == Severity.LOW for f in findings
            ),
            informational=sum(
                f.severity == Severity.INFORMATIONAL for f in findings
            ),
        )

    @staticmethod
    def parse_response(response: str) -> dict:

        cleaned = response.strip()

        # Remove Markdown JSON fences if Gemini adds them.
        if cleaned.startswith("```"):
            cleaned = re.sub(
                r"^```(?:json)?\s*",
                "",
                cleaned,
                count=1,
                flags=re.IGNORECASE,
            )
            cleaned = re.sub(r"\s*```$", "", cleaned)

        try:
            data = json.loads(cleaned)

        except json.JSONDecodeError:
            # Fallback: extract the JSON object.
            start = cleaned.find("{")
            end = cleaned.rfind("}")

            if start == -1 or end == -1 or end < start:
                raise ValueError(
                    "Reviewer returned invalid JSON"
                )

            try:
                data = json.loads(cleaned[start:end + 1])
            except json.JSONDecodeError as exc:
                raise ValueError(
                    "Could not parse reviewer JSON response"
                ) from exc

        if not isinstance(data, dict):
            raise ValueError(
                "Reviewer response must be a JSON object"
            )

        if not isinstance(data.get("findings"), list):
            raise ValueError(
                "Reviewer response must contain a findings list"
            )

        return data

    async def review(
        self,
        repository_context: str,
        repo_path: Optional[str] = None,
    ) -> ReviewResult:

        if not repository_context.strip():
            raise ValueError(
                "Repository context cannot be empty"
            )

        prompt = f"""
        {REVIEWER_PROMPT}

        ===== REPOSITORY CONTEXT =====

        {repository_context}

        ===== END REPOSITORY CONTEXT =====

        Review the repository and return valid JSON.
        """

        response = await self.ai_service.generate_response(prompt)

        data = self.parse_response(response)

        findings = [
            ReviewFinding.model_validate(item)
            for item in data["findings"]
        ]

        summary = self.calculate_summary(findings)

        return ReviewResult(
            review_summary=summary,
            findings=findings,
        )

class EvidenceVerifier:
    FILE_HEADER_PATTERN = re.compile(
        r"(?m)^={10,}[ \t]*\r?\n"
        r"FILE:[ \t]*(?P<path>[^\r\n]+)\r?\n"
        r"={10,}[ \t]*\r?\n"
    )

    TRUNCATION_MARKER = "[WARNING: FILE CONTENT TRUNCATED]"

    @staticmethod
    def normalize_path(path: str) -> str:
        path = path.strip().replace("\\", "/")

        if path.startswith("./"):
            path = path[2:]

        return posixpath.normpath(path)

    def extract_files(self, repository_context: str) -> dict:
        matches = list(
            self.FILE_HEADER_PATTERN.finditer(repository_context)
        )

        files = {}

        for index, match in enumerate(matches):
            file_path = self.normalize_path(match.group("path"))

            content_start = match.end()
            content_end = (
                matches[index + 1].start()
                if index + 1 < len(matches)
                else len(repository_context)
            )

            content = repository_context[content_start:content_end]

            is_truncated = self.TRUNCATION_MARKER in content
            content = content.replace(self.TRUNCATION_MARKER, "")

            files[file_path] = {
                "content": content,
                "truncated": is_truncated,
            }

        return files

    @staticmethod
    def verify_excerpt(
        excerpt: str,
        file_content: str,
        line_start: Optional[int] = None,
        line_end: Optional[int] = None,
    ) -> str:

        excerpt = excerpt.strip("\r\n")
        excerpt = excerpt.replace("\r\n", "\n").replace("\r", "\n")

        file_content = (
            file_content.replace("\r\n", "\n")
            .replace("\r", "\n")
        )

        if not excerpt:
            return EvidenceVerification.EXCERPT_NOT_FOUND.value

        positions = []
        search_from = 0

        while True:
            position = file_content.find(excerpt, search_from)

            if position == -1:
                break

            positions.append(position)
            search_from = position + 1

        if not positions:
            return EvidenceVerification.EXCERPT_NOT_FOUND.value

        if line_start is None or line_end is None:
            return EvidenceVerification.VERIFIED.value

        for position in positions:
            actual_start = file_content.count("\n", 0, position) + 1
            actual_end = actual_start + excerpt.count("\n")

            if actual_start == line_start and actual_end == line_end:
                return EvidenceVerification.VERIFIED.value

        return EvidenceVerification.LINE_NUMBER_MISMATCH.value

    def verify(
        self,
        review_result: ReviewResult,
        repository_context: str,
        repo_path: Optional[str] = None,
    ) -> ReviewResult:

        files = self.extract_files(repository_context)

        root = Path(repo_path).resolve() if repo_path else None

        verified_findings = []

        for finding in review_result.findings:
            evidence = finding.file_evidence
            file_path = self.normalize_path(evidence.file_path)

            source_content = None
            is_truncated = False

            if root is not None:
                try:
                    candidate = (root / file_path).resolve()
                    candidate.relative_to(root)

                    if candidate.is_file():
                        source_content = candidate.read_text(
                            encoding="utf-8",
                            errors="replace",
                        )

                except (ValueError, OSError):
                    source_content = None

            if source_content is None:
                source_file = files.get(file_path)

                if source_file is not None:
                    source_content = source_file["content"]
                    is_truncated = source_file["truncated"]

            if source_content is None:
                status = EvidenceVerification.FILE_NOT_IN_CONTEXT
            else:
                status = EvidenceVerification(
                    self.verify_excerpt(
                        excerpt=evidence.code_excerpt,
                        file_content=source_content,
                        line_start=evidence.line_start,
                        line_end=evidence.line_end,
                    )
                )

                if (
                    status == EvidenceVerification.EXCERPT_NOT_FOUND
                    and is_truncated
                ):
                    status = EvidenceVerification.CONTEXT_TRUNCATED

            updated_finding = finding.model_copy(
                update={"evidence_verification": status}
            )

            verified_findings.append(updated_finding)

        return ReviewResult(
            review_summary=review_result.review_summary,
            findings=verified_findings,
        )
