
from enum import Enum
from pathlib import Path
from typing import Optional
import json
import posixpath
import re

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)

from backend.ai_service import AIService

class FindingCategory(str, Enum):
    CODE_QUALITY = "code_quality"
    BUG = "bug"
    SECURITY = "security"
    PERFORMANCE = "performance"
    ARCHITECTURE = "architecture"


class FindingClassification(str, Enum):
    VERIFIED_BUG = "verified_bug"
    POTENTIAL_RISK = "potential_risk"
    DESIGN_WEAKNESS = "design_weakness"
    VERIFICATION_LIMITATION = "verification_limitation"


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
    REJECTED = "rejected"


class EvidenceVerification(str, Enum):
    VERIFIED = "verified"
    FILE_NOT_IN_CONTEXT = "file_not_in_context"
    EXCERPT_NOT_FOUND = "excerpt_not_found"
    LINE_NUMBER_MISMATCH = "line_number_mismatch"
    CONTEXT_TRUNCATED = "context_truncated"
    NOT_CHECKED = "not_checked"


# ============================================================
# PYDANTIC MODELS
# ============================================================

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
                "line_start and line_end must both be "
                "provided or both be null"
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

    classification: FindingClassification = (
        FindingClassification.POTENTIAL_RISK
    )

    description: str = Field(min_length=1)
    file_evidence: FileEvidence
    severity: Severity
    confidence: Confidence
    verification_status: VerificationStatus

    technical_reasoning: str = (
        "Technical reasoning was not supplied by the legacy reviewer."
    )

    conditions: str = (
        "Conditions have not been established."
    )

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

        finding_ids = [
            finding.finding_id
            for finding in findings
        ]

        if len(finding_ids) != len(set(finding_ids)):
            raise ValueError(
                "Duplicate finding IDs detected"
            )

        return self


# ============================================================
# REVIEWER PROMPT
# ============================================================

REVIEWER_PROMPT = """
You are the Senior Code Reviewer at RepoPilot.

Your responsibility is to identify genuine technical
issues in the supplied software repository.

You must distinguish actual defects from theoretical
possibilities and architectural recommendations.

------------------------------------------------------------
1. FINDING CATEGORIES
------------------------------------------------------------

Choose one technical category:

- code_quality
- bug
- security
- performance
- architecture

------------------------------------------------------------
2. FINDING CLASSIFICATIONS
------------------------------------------------------------

Every finding MUST have exactly one classification:

verified_bug:
A concrete defect supported by sufficient source
evidence and technically justified reasoning.

potential_risk:
A plausible technical problem that has not been
demonstrated conclusively.

design_weakness:
An architectural, maintainability, scalability,
or structural concern that is not necessarily
a runtime defect.

verification_limitation:
The available repository context is insufficient
to reliably assess the suspected issue.

------------------------------------------------------------
3. VERIFICATION STATUS
------------------------------------------------------------

Choose one:

confirmed:
The defect is directly demonstrated by the
available source and its technical reasoning.

unverified:
The issue is plausible but not sufficiently proven.

requires_runtime_validation:
The suspected behavior cannot be established
through static source inspection alone.

recommendation:
An improvement that is not necessarily a defect.

rejected:
The claim is demonstrably incorrect or unsupported.

IMPORTANT:

Do not classify a theoretical possibility as confirmed.

A source excerpt existing does not automatically prove
that the claimed defect exists.

------------------------------------------------------------
4. TECHNICAL REASONING
------------------------------------------------------------

For every finding, explain:

1. What exact code causes the issue?
2. Under what conditions can it occur?
3. Why does this constitute a technical problem?
4. What is the expected impact?
5. Is the conclusion established or speculative?

Do not invent execution behavior.

Do not infer vulnerabilities merely from the absence
of validation without establishing an exploitable path.

Do not report theoretical performance problems
without explaining the relevant workload or complexity.

------------------------------------------------------------
5. RECURSION AND RESOURCE USAGE
------------------------------------------------------------

Do not automatically classify recursion as a defect.

Consider:

- Maximum recursion depth.
- Input constraints.
- Algorithm structure.
- Python recursion limits where applicable.
- Whether an actual failure is demonstrated.

For example, a conventional 9x9 Sudoku backtracking
solver has search depth bounded by its unassigned cells.

The existence of recursive calls alone does not
establish a recursion-depth vulnerability.

------------------------------------------------------------
6. EVIDENCE REQUIREMENTS
------------------------------------------------------------

For every finding, provide:

- Exact repository-relative file path.
- Exact line_start and line_end.
- Exact source code excerpt.
- Technical reasoning.
- Conditions under which the issue occurs.
- Impact.
- Practical recommendation.

Never invent:

- Files.
- Functions.
- Dependencies.
- Source code.
- Line numbers.

Only reference code available in the supplied context.

If the required code is unavailable, explain the
verification limitation instead of inventing evidence.

------------------------------------------------------------
7. CLASSIFICATION RULES
------------------------------------------------------------

A design recommendation must not be presented
as a confirmed bug.

A potential risk must not be presented as a
verified vulnerability.

A finding requiring execution must not be presented
as runtime-confirmed without execution evidence.

Do not inflate severity to make a report appear
more important.

Do not use confidence as a substitute for evidence.

Avoid duplicate findings.

Prefer fewer, well-supported findings.

------------------------------------------------------------
8. OUTPUT FORMAT
------------------------------------------------------------

Return ONLY valid JSON.

Use this structure:

{
    "findings": [
        {
            "finding_id": "BUG-001",
            "title": "Example issue",
            "category": "bug",
            "classification": "verified_bug",
            "description": "Description of the issue",
            "file_evidence": {
                "file_path": "backend/example.py",
                "line_start": 10,
                "line_end": 12,
                "code_excerpt": "exact source code"
            },
            "severity": "high",
            "confidence": "high",
            "verification_status": "confirmed",
            "technical_reasoning": "Why this code causes the issue",
            "conditions": "Conditions required for the issue",
            "impact": "Potential consequences",
            "recommendation": "Practical correction"
        }
    ]
}

For missing line numbers, use null for BOTH
line_start and line_end.

Do not include review_summary.
Do not include evidence_verification.
Python calculates these fields.

If no meaningful findings exist, return:

{
    "findings": []
}
"""


# ============================================================
# CODE REVIEWER AGENT
# ============================================================

class CodeReviewerAgent:

    def __init__(self, ai_service=None):
        self.ai_service = ai_service or AIService()

    @staticmethod
    def calculate_summary(
        findings: list[ReviewFinding]
    ) -> ReviewSummary:

        return ReviewSummary(
            total_findings=len(findings),

            critical=sum(
                f.severity == Severity.CRITICAL
                for f in findings
            ),

            high=sum(
                f.severity == Severity.HIGH
                for f in findings
            ),

            medium=sum(
                f.severity == Severity.MEDIUM
                for f in findings
            ),

            low=sum(
                f.severity == Severity.LOW
                for f in findings
            ),

            informational=sum(
                f.severity == Severity.INFORMATIONAL
                for f in findings
            ),
        )

    @staticmethod
    def parse_response(response: str) -> dict:

        if not isinstance(response, str):
            raise TypeError(
                "Reviewer response must be a string"
            )

        cleaned = response.strip()

        # Remove Markdown JSON fences.
        if cleaned.startswith("```"):
            cleaned = re.sub(
                r"^```(?:json)?\s*",
                "",
                cleaned,
                count=1,
                flags=re.IGNORECASE,
            )

            cleaned = re.sub(
                r"\s*```$",
                "",
                cleaned,
            )

        try:
            data = json.loads(cleaned)

        except json.JSONDecodeError:

            start = cleaned.find("{")
            end = cleaned.rfind("}")

            if start == -1 or end == -1 or end < start:
                raise ValueError(
                    "Reviewer returned invalid JSON"
                )

            try:
                data = json.loads(
                    cleaned[start:end + 1]
                )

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

        if not isinstance(repository_context, str):
            raise TypeError(
                "Repository context must be a string"
            )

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

        response = await self.ai_service.generate_response(
            prompt
        )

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


# ============================================================
# EVIDENCE VERIFIER
# ============================================================

class EvidenceVerifier:

    FILE_HEADER_PATTERN = re.compile(
        r"(?m)^={10,}[ \t]*\r?\n"
        r"FILE:[ \t]*(?P<path>[^\r\n]+)\r?\n"
        r"={10,}[ \t]*\r?\n"
    )

    TRUNCATION_MARKER = (
        "[WARNING: FILE CONTENT TRUNCATED]"
    )

    # --------------------------------------------------------
    # PATH NORMALIZATION
    # --------------------------------------------------------

    @staticmethod
    def normalize_path(path: str) -> str:

        path = path.strip().replace("\\", "/")

        if path.startswith("./"):
            path = path[2:]

        return posixpath.normpath(path)

    # --------------------------------------------------------
    # EXTRACT FILES FROM REPOSITORY CONTEXT
    # --------------------------------------------------------

    def extract_files(
        self,
        repository_context: str
    ) -> dict:

        matches = list(
            self.FILE_HEADER_PATTERN.finditer(
                repository_context
            )
        )

        files = {}

        for index, match in enumerate(matches):

            file_path = self.normalize_path(
                match.group("path")
            )

            content_start = match.end()

            content_end = (
                matches[index + 1].start()
                if index + 1 < len(matches)
                else len(repository_context)
            )

            content = repository_context[
                content_start:content_end
            ]

            is_truncated = (
                self.TRUNCATION_MARKER in content
            )

            content = content.replace(
                self.TRUNCATION_MARKER,
                ""
            )

            files[file_path] = {
                "content": content,
                "truncated": is_truncated,
            }

        return files

    # --------------------------------------------------------
    # EXACT EXCERPT VERIFICATION
    # --------------------------------------------------------

    @staticmethod
    def verify_excerpt(
        excerpt: str,
        file_content: str,
        line_start: Optional[int] = None,
        line_end: Optional[int] = None,
    ) -> str:

        excerpt = excerpt.strip("\r\n")

        excerpt = (
            excerpt.replace("\r\n", "\n")
            .replace("\r", "\n")
        )

        file_content = (
            file_content.replace("\r\n", "\n")
            .replace("\r", "\n")
        )

        if not excerpt:
            return EvidenceVerification.EXCERPT_NOT_FOUND.value

        positions = []
        search_from = 0

        while True:

            position = file_content.find(
                excerpt,
                search_from
            )

            if position == -1:
                break

            positions.append(position)

            search_from = position + 1

        if not positions:
            return EvidenceVerification.EXCERPT_NOT_FOUND.value

        if line_start is None or line_end is None:
            return EvidenceVerification.VERIFIED.value

        for position in positions:

            actual_start = (
                file_content.count("\n", 0, position) + 1
            )

            actual_end = (
                actual_start + excerpt.count("\n")
            )

            if (
                actual_start == line_start
                and actual_end == line_end
            ):
                return EvidenceVerification.VERIFIED.value

        return EvidenceVerification.LINE_NUMBER_MISMATCH.value

    # --------------------------------------------------------
    # SAFE REPOSITORY FILE ACCESS
    # --------------------------------------------------------

    @staticmethod
    def read_repository_file(
        root: Path,
        file_path: str
    ) -> Optional[str]:

        relative_path = Path(file_path)

        if relative_path.is_absolute():
            return None

        try:

            candidate = (
                root / relative_path
            ).resolve()

            # Prevent path traversal.
            candidate.relative_to(root)

            if not candidate.is_file():
                return None

            return candidate.read_text(
                encoding="utf-8"
            )

        except (
            ValueError,
            OSError,
            UnicodeError,
        ):
            return None

    # --------------------------------------------------------
    # FINDING DOWNGRADE POLICY
    # --------------------------------------------------------

    @staticmethod
    def apply_evidence_policy(
        finding: ReviewFinding,
        status: EvidenceVerification,
    ) -> ReviewFinding:

        updates = {
            "evidence_verification": status
        }

        if status != EvidenceVerification.VERIFIED:

            # Evidence failure does not automatically prove
            # the underlying technical claim is false.

            if finding.verification_status == VerificationStatus.CONFIRMED:

                updates["verification_status"] = (
                    VerificationStatus.UNVERIFIED
                )

                updates["classification"] = (
                    FindingClassification.VERIFICATION_LIMITATION
                )

                updates["confidence"] = Confidence.LOW

        return finding.model_copy(
            update=updates
        )

    # --------------------------------------------------------
    # VERIFY ALL FINDINGS
    # --------------------------------------------------------

    def verify(
        self,
        review_result: ReviewResult,
        repository_context: str,
        repo_path: Optional[str] = None,
    ) -> ReviewResult:

        files = self.extract_files(
            repository_context
        )

        verified_findings = []

        root = (
            Path(repo_path).resolve()
            if repo_path
            else None
        )

        for finding in review_result.findings:

            evidence = finding.file_evidence

            file_path = self.normalize_path(
                evidence.file_path
            )

            source_file = files.get(file_path)

            status = EvidenceVerification.FILE_NOT_IN_CONTEXT

            # ------------------------------------------------
            # STEP 1: CHECK SUPPLIED CONTEXT
            # ------------------------------------------------

            if source_file is not None:

                context_status = EvidenceVerification(
                    self.verify_excerpt(
                        excerpt=evidence.code_excerpt,
                        file_content=source_file["content"],
                        line_start=evidence.line_start,
                        line_end=evidence.line_end,
                    )
                )

                if context_status == EvidenceVerification.VERIFIED:

                    status = EvidenceVerification.VERIFIED

                else:

                    status = context_status

            # ------------------------------------------------
            # STEP 2: FALL BACK TO ACTUAL REPOSITORY
            # ------------------------------------------------

            # Attempt repository verification when:
            # - The file is missing from context.
            # - The excerpt is missing.
            # - Line numbers do not match.
            # - Context is truncated.

            if (
                status != EvidenceVerification.VERIFIED
                and root is not None
            ):

                actual_content = self.read_repository_file(
                    root,
                    file_path
                )

                if actual_content is not None:

                    actual_status = EvidenceVerification(
                        self.verify_excerpt(
                            excerpt=evidence.code_excerpt,
                            file_content=actual_content,
                            line_start=evidence.line_start,
                            line_end=evidence.line_end,
                        )
                    )

                    if actual_status == EvidenceVerification.VERIFIED:

                        status = EvidenceVerification.VERIFIED

                    elif actual_status == EvidenceVerification.LINE_NUMBER_MISMATCH:

                        status = EvidenceVerification.LINE_NUMBER_MISMATCH

                    else:

                        status = EvidenceVerification.EXCERPT_NOT_FOUND

            # ------------------------------------------------
            # STEP 3: PRESERVE CONTEXT LIMITATION
            # ------------------------------------------------

            if (
                status == EvidenceVerification.EXCERPT_NOT_FOUND
                and source_file is not None
                and source_file["truncated"]
            ):

                status = EvidenceVerification.CONTEXT_TRUNCATED

            # ------------------------------------------------
            # STEP 4: APPLY EVIDENCE POLICY
            # ------------------------------------------------

            updated_finding = self.apply_evidence_policy(
                finding,
                status
            )

            verified_findings.append(
                updated_finding
            )

        # Severity counts remain consistent because evidence
        # verification does not modify severity.

        return ReviewResult(
            review_summary=review_result.review_summary,
            findings=verified_findings,
        )

def make_review_finding(
    verification_status=VerificationStatus.CONFIRMED,
):
    return ReviewFinding(
        finding_id="BUG-001",
        title="Potential null pointer issue",
        category=FindingCategory.BUG,
        classification=FindingClassification.VERIFIED_BUG,
        description="A possible null pointer issue.",
        file_evidence=FileEvidence(
            file_path="backend/main.py",
            line_start=10,
            line_end=11,
            code_excerpt="result = process(data)",
        ),
        severity=Severity.HIGH,
        confidence=Confidence.HIGH,
        verification_status=verification_status,
        impact="Application may fail.",
        recommendation="Validate the input.",
    )