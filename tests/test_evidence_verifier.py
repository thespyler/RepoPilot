import re
import posixpath
from pathlib import Path
from typing import Optional

from backend.agents.reviewer import (
    EvidenceVerifier,
    EvidenceVerification,
    ReviewResult,
    ReviewSummary,
    ReviewFinding,
    FileEvidence,
    FindingCategory,
    Severity,
    Confidence,
    VerificationStatus,
)

import pytest

from backend.agents.reviewer import (
    EvidenceVerifier,
    EvidenceVerification,
)


@pytest.fixture
def verifier():
    return EvidenceVerifier()


def test_normalize_path(verifier):
    assert verifier.normalize_path(
        "./backend\\agents\\reviewer.py"
    ) == "backend/agents/reviewer.py"


def test_extract_files(verifier):
    context = (
        "==========\n"
        "FILE: main.py\n"
        "==========\n"
        "print('hello')\n"
    )

    files = verifier.extract_files(context)

    assert "main.py" in files
    assert "print('hello')" in files["main.py"]["content"]
    assert files["main.py"]["truncated"] is False


def test_extract_truncated_file(verifier):
    context = (
        "==========\n"
        "FILE: main.py\n"
        "==========\n"
        "print('hello')\n"
        "[WARNING: FILE CONTENT TRUNCATED]"
    )

    files = verifier.extract_files(context)

    assert files["main.py"]["truncated"] is True


def test_verify_valid_excerpt(verifier):
    result = verifier.verify_excerpt(
        excerpt="print('hello')",
        file_content="print('hello')",
        line_start=1,
        line_end=1,
    )

    assert result == EvidenceVerification.VERIFIED.value


def test_verify_missing_excerpt(verifier):
    result = verifier.verify_excerpt(
        excerpt="print('missing')",
        file_content="print('hello')",
    )

    assert result == EvidenceVerification.EXCERPT_NOT_FOUND.value


def test_verify_incorrect_line_number(verifier):
    result = verifier.verify_excerpt(
        excerpt="print('hello')",
        file_content="print('hello')",
        line_start=2,
        line_end=2,
    )

    assert result == EvidenceVerification.LINE_NUMBER_MISMATCH.value


def test_verify_without_line_numbers(verifier):
    result = verifier.verify_excerpt(
        excerpt="print('hello')",
        file_content="print('hello')",
    )

    assert result == EvidenceVerification.VERIFIED.value


def test_verify_empty_excerpt(verifier):
    result = verifier.verify_excerpt(
        excerpt="",
        file_content="print('hello')",
    )

    assert result == EvidenceVerification.EXCERPT_NOT_FOUND.value


def make_review_result(file_path, code_excerpt, line_start=None, line_end=None):
    finding = ReviewFinding(
        finding_id="F001",
        title="Potential bug",
        category=FindingCategory.BUG,
        description="A potential bug was detected.",
        file_evidence=FileEvidence(
            file_path=file_path,
            line_start=line_start,
            line_end=line_end,
            code_excerpt=code_excerpt,
        ),
        severity=Severity.MEDIUM,
        confidence=Confidence.HIGH,
        verification_status=VerificationStatus.UNVERIFIED,
        impact="Unexpected application behavior.",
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


# 9. Path traversal protection
def test_path_traversal_protection(verifier, tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()

    outside_file = tmp_path / "outside.py"
    outside_file.write_text(
        "print('secret')",
        encoding="utf-8",
    )

    review = make_review_result(
        file_path="../outside.py",
        code_excerpt="print('secret')",
        line_start=1,
        line_end=1,
    )

    result = verifier.verify(
        review_result=review,
        repository_context="",
        repo_path=str(repo),
    )

    assert (
        result.findings[0].evidence_verification
        == EvidenceVerification.FILE_NOT_IN_CONTEXT
    )


# 10. Duplicate excerpts
def test_duplicate_excerpt_verification(verifier):
    file_content = (
        "return x\n"
        "print('middle')\n"
        "return x\n"
    )

    result = verifier.verify_excerpt(
        excerpt="return x",
        file_content=file_content,
        line_start=3,
        line_end=3,
    )

    assert result == EvidenceVerification.VERIFIED.value


# 11. Multi-line excerpt verification
def test_multiline_excerpt_verification(verifier):
    file_content = (
        "def example():\n"
        "    if x:\n"
        "        return 1\n"
        "    return 0\n"
    )

    result = verifier.verify_excerpt(
        excerpt="    if x:\n        return 1",
        file_content=file_content,
        line_start=2,
        line_end=3,
    )

    assert result == EvidenceVerification.VERIFIED.value


# 12. Missing file verification
def test_missing_file_verification(verifier):
    review = make_review_result(
        file_path="missing.py",
        code_excerpt="print('hello')",
        line_start=1,
        line_end=1,
    )

    result = verifier.verify(
        review_result=review,
        repository_context="",
    )

    assert (
        result.findings[0].evidence_verification
        == EvidenceVerification.FILE_NOT_IN_CONTEXT
    )


# 13. Truncated evidence verification
def test_truncated_evidence_verification(verifier):
    context = (
        "==========\n"
        "FILE: main.py\n"
        "==========\n"
        "print('hello')\n"
        "[WARNING: FILE CONTENT TRUNCATED]"
    )

    review = make_review_result(
        file_path="main.py",
        code_excerpt="print('missing')",
        line_start=1,
        line_end=1,
    )

    result = verifier.verify(
        review_result=review,
        repository_context=context,
    )

    assert (
        result.findings[0].evidence_verification
        == EvidenceVerification.CONTEXT_TRUNCATED
    )


# 14. Full verification using an actual repository file
def test_full_verification(verifier, tmp_path):
    repo = tmp_path / "repo"
    source_dir = repo / "src"
    source_dir.mkdir(parents=True)

    source_file = source_dir / "main.py"

    source_file.write_text(
        "def greet():\n"
        "    print('hello')\n",
        encoding="utf-8",
    )

    review = make_review_result(
        file_path="src/main.py",
        code_excerpt="    print('hello')",
        line_start=2,
        line_end=2,
    )

    result = verifier.verify(
        review_result=review,
        repository_context="",
        repo_path=str(repo),
    )

    assert isinstance(result, ReviewResult)

    assert (
        result.findings[0].evidence_verification
        == EvidenceVerification.VERIFIED
    )

    assert result.review_summary.total_findings == 1
