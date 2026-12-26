from enum import Enum
from pathlib import Path
from typing import Optional
import posixpath
import re
import json
from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.ai_service import AIService


class FindingCategory(str, Enum):
    CODE_QUALITY = "code_quality"
    BUG = "bug"
    SECURITY = "security"
    PERFORMANCE = "performance"
    ARCHITECTURE = "architecture"


class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFORMATIONAL = "informational"


class Confidence(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class VerificationStatus(str, Enum):
    CONFIRMED = "confirmed"
    UNVERIFIED = "unverified"
    REQUIRES_RUNTIME_VALIDATION = "requires_runtime_validation"
    RECOMMENDATION = "recommendation"


class EvidenceVerification(str, Enum):
    VERIFIED = "verified"
    FILE_NOT_IN_CONTEXT = "file_not_in_context"
    EXCERPT_NOT_FOUND = "excerpt_not_found"
    LINE_NUMBER_MISMATCH = "line_number_mismatch"
    CONTEXT_TRUNCATED = "context_truncated"
    NOT_CHECKED = "not_checked"


class FileEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    file_path: str = Field(min_length=1)
    line_start: Optional[int] = Field(default=None, ge=1)
    line_end: Optional[int] = Field(default=None, ge=1)
    code_excerpt: str = Field(min_length=1)

    @model_validator(mode="after")
    def validate_line_range(self):
        if (self.line_start is None) != (self.line_end is None):
            raise ValueError(
                "line_start and line_end must both be provided or both be null"
            )

        if (
            self.line_start is not None
            and self.line_end < self.line_start
        ):
            raise ValueError(
                "line_end cannot be smaller than line_start"
            )

        return self


class ReviewFinding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    finding_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    category: FindingCategory
    description: str = Field(min_length=1)

    file_evidence: FileEvidence

    severity: Severity
    confidence: Confidence
    verification_status: VerificationStatus

    impact: str = Field(min_length=1)
    recommendation: str = Field(min_length=1)

    evidence_verification: EvidenceVerification = (
        EvidenceVerification.NOT_CHECKED
    )


class ReviewSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_findings: int = Field(ge=0)
    critical: int = Field(ge=0)
    high: int = Field(ge=0)
    medium: int = Field(ge=0)
    low: int = Field(ge=0)
    informational: int = Field(ge=0)


class ReviewResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    review_summary: ReviewSummary
    findings: list[ReviewFinding]

    @model_validator(mode="after")
    def validate_summary_counts(self):
        findings = self.findings
        summary = self.review_summary

        expected_counts = {
            "total_findings": len(findings),
            "critical": 0,
            "high": 0,
            "medium": 0,
            "low": 0,
            "informational": 0,
        }

        for finding in findings:
            expected_counts[finding.severity.value] += 1

        for field, expected in expected_counts.items():
            actual = getattr(summary, field)

            if actual != expected:
                raise ValueError(
                    f"Summary mismatch for '{field}': "
                    f"expected {expected}, received {actual}"
                )

        finding_ids = [finding.finding_id for finding in findings]

        if len(finding_ids) != len(set(finding_ids)):
            raise ValueError("Duplicate finding IDs detected")

        return self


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
        verified_findings = []

        root = Path(repo_path).resolve() if repo_path else None

        for finding in review_result.findings:
            evidence = finding.file_evidence
            file_path = self.normalize_path(evidence.file_path)

            source_file = files.get(file_path)

            # First priority: supplied repository context.
            if source_file is not None:
                status = EvidenceVerification(
                    self.verify_excerpt(
                        excerpt=evidence.code_excerpt,
                        file_content=source_file["content"],
                        line_start=evidence.line_start,
                        line_end=evidence.line_end,
                    )
                )

                if (
                    status == EvidenceVerification.EXCERPT_NOT_FOUND
                    and source_file["truncated"]
                ):
                    status = EvidenceVerification.CONTEXT_TRUNCATED

            # Fallback: verify against the actual repository.
            elif root is not None:
                try:
                    relative_path = Path(file_path)

                    if relative_path.is_absolute():
                        raise ValueError("Absolute paths are not allowed")

                    candidate = (root / relative_path).resolve()

                    # Ensure the resolved path stays inside the repository.
                    candidate.relative_to(root)

                    if not candidate.is_file():
                        status = EvidenceVerification.FILE_NOT_IN_CONTEXT

                    else:
                        file_content = candidate.read_text(
                            encoding="utf-8"
                        )

                        status = EvidenceVerification(
                            self.verify_excerpt(
                                excerpt=evidence.code_excerpt,
                                file_content=file_content,
                                line_start=evidence.line_start,
                                line_end=evidence.line_end,
                            )
                        )

                except (ValueError, OSError, UnicodeError):
                    status = EvidenceVerification.FILE_NOT_IN_CONTEXT

            else:
                status = EvidenceVerification.FILE_NOT_IN_CONTEXT

            verified_findings.append(
                finding.model_copy(
                    update={"evidence_verification": status}
                )
            )

        return ReviewResult(
            review_summary=review_result.review_summary,
            findings=verified_findings,
        )
