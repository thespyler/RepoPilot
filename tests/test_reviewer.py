import pytest
from unittest.mock import AsyncMock

from backend.agents.reviewer import (
    CodeReviewerAgent,
    Severity,
    VerificationStatus,
    make_review_finding,
    FindingClassification,
    EvidenceVerifier,
    EvidenceVerification,
    ReviewFinding,
    FileEvidence,
    FindingCategory,
    Confidence,
    ReviewResult,
    ReviewSummary,
)
@pytest.fixture
def verifier():
    return EvidenceVerifier()


@pytest.mark.parametrize(
    ("input_path", "expected"),
    [
        ("backend/main.py", "backend/main.py"),
        (" backend/main.py ", "backend/main.py"),
        ("backend\\main.py", "backend/main.py"),
        ("./backend/main.py", "backend/main.py"),
        ("./backend\\agents\\reviewer.py",
         "backend/agents/reviewer.py"),
        ("backend/../main.py", "main.py"),
        ("", "."),
    ],
)
def test_normalize_path(verifier, input_path, expected):
    assert verifier.normalize_path(input_path) == expected
@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def reviewer():
    mock_ai = AsyncMock()
    return CodeReviewerAgent(ai_service=mock_ai)


@pytest.fixture
def valid_response():
    return """
    {
        "findings": [
            {
                "finding_id": "F001",
                "title": "Unused variable",
                "category": "code_quality",
                "description": "Variable is declared but never used.",
                "file_evidence": {
                    "file_path": "main.py",
                    "line_start": 1,
                    "line_end": 1,
                    "code_excerpt": "unused = 10"
                },
                "severity": "low",
                "confidence": "high",
                "verification_status": "confirmed",
                "impact": "Reduces code readability.",
                "recommendation": "Remove the unused variable."
            }
        ]
    }
    """


@pytest.mark.anyio

async def test_valid_response(reviewer, valid_response):
    reviewer.ai_service.generate_response.return_value = valid_response

    result = await reviewer.review("print('Hello')")

    assert len(result.findings) == 1
    assert result.findings[0].finding_id == "F001"
    assert result.findings[0].severity == Severity.LOW


@pytest.mark.anyio

async def test_empty_repository_context(reviewer):
    with pytest.raises(ValueError, match="Repository context cannot be empty"):
        await reviewer.review("")


@pytest.mark.anyio

async def test_invalid_json(reviewer):
    reviewer.ai_service.generate_response.return_value = "This is not JSON"

    with pytest.raises(ValueError, match="Reviewer returned invalid JSON"):
        await reviewer.review("print('Hello')")


@pytest.mark.anyio

async def test_missing_findings_field(reviewer):
    reviewer.ai_service.generate_response.return_value = '{"result": []}'

    with pytest.raises(ValueError, match="findings list"):
        await reviewer.review("print('Hello')")


@pytest.mark.anyio

async def test_invalid_severity(reviewer):
    response = """
    {
        "findings": [
            {
                "finding_id": "F001",
                "title": "Test",
                "category": "bug",
                "description": "Test description",
                "file_evidence": {
                    "file_path": "main.py",
                    "line_start": 1,
                    "line_end": 1,
                    "code_excerpt": "x = 1"
                },
                "severity": "extreme",
                "confidence": "high",
                "verification_status": "confirmed",
                "impact": "Test impact",
                "recommendation": "Fix it."
            }
        ]
    }
    """

    reviewer.ai_service.generate_response.return_value = response

    with pytest.raises(ValueError):
        await reviewer.review("x = 1")


@pytest.mark.anyio

async def test_severity_summary(reviewer):
    response = """
    {
        "findings": [
            {
                "finding_id": "F001",
                "title": "Bug",
                "category": "bug",
                "description": "A bug.",
                "file_evidence": {
                    "file_path": "main.py",
                    "line_start": 1,
                    "line_end": 1,
                    "code_excerpt": "x = 1"
                },
                "severity": "high",
                "confidence": "high",
                "verification_status": "confirmed",
                "impact": "Application may fail.",
                "recommendation": "Fix the bug."
            },
            {
                "finding_id": "F002",
                "title": "Style",
                "category": "code_quality",
                "description": "Naming could improve.",
                "file_evidence": {
                    "file_path": "main.py",
                    "line_start": 2,
                    "line_end": 2,
                    "code_excerpt": "y = 2"
                },
                "severity": "low",
                "confidence": "medium",
                "verification_status": "recommendation",
                "impact": "Readability.",
                "recommendation": "Use a descriptive name."
            }
        ]
    }
    """

    reviewer.ai_service.generate_response.return_value = response

    result = await reviewer.review("x = 1\ny = 2")

    assert result.review_summary.total_findings == 2
    assert result.review_summary.high == 1
    assert result.review_summary.low == 1
    assert result.review_summary.critical == 0

def test_extract_single_file(verifier):
    context = (
        "==========\n"
        "FILE: backend/main.py\n"
        "==========\n"
        "print('hello')\n"
    )

    result = verifier.extract_files(context)

    assert "backend/main.py" in result
    assert result["backend/main.py"]["content"] == "print('hello')\n"
    assert result["backend/main.py"]["truncated"] is False


def test_extract_multiple_files(verifier):
    context = (
        "==========\n"
        "FILE: backend/main.py\n"
        "==========\n"
        "print('main')\n"
        "==========\n"
        "FILE: backend/utils.py\n"
        "==========\n"
        "print('utils')\n"
    )

    result = verifier.extract_files(context)

    assert len(result) == 2
    assert result["backend/main.py"]["content"] == "print('main')\n"
    assert result["backend/utils.py"]["content"] == "print('utils')\n"


def test_extract_file_with_windows_path(verifier):
    context = (
        "==========\n"
        "FILE: backend\\agents\\reviewer.py\n"
        "==========\n"
        "class Reviewer:\n"
    )

    result = verifier.extract_files(context)

    assert "backend/agents/reviewer.py" in result


def test_extract_truncated_file(verifier):
    context = (
        "==========\n"
        "FILE: backend/main.py\n"
        "==========\n"
        "print('hello')\n"
        "[WARNING: FILE CONTENT TRUNCATED]\n"
    )

    result = verifier.extract_files(context)

    assert result["backend/main.py"]["truncated"] is True
    assert "[WARNING: FILE CONTENT TRUNCATED]" not in (
        result["backend/main.py"]["content"]
    )


def test_extract_empty_context(verifier):
    assert verifier.extract_files("") == {}


def test_extract_context_without_file_headers(verifier):
    context = "Some repository context without file headers."

    assert verifier.extract_files(context) == {}

@pytest.mark.parametrize(
    ("excerpt", "content", "line_start", "line_end", "expected"),
    [
        (
            "print('hello')",
            "print('hello')\n",
            1,
            1,
            "verified",
        ),
        (
            "def main():\n    return True",
            "import os\ndef main():\n    return True\n",
            2,
            3,
            "verified",
        ),
        (
            "missing_code()",
            "print('hello')\n",
            1,
            1,
            "excerpt_not_found",
        ),
        (
            "print('hello')",
            "print('hello')\n",
            2,
            2,
            "line_number_mismatch",
        ),
        (
            "print('hello')",
            "print('hello')\n",
            None,
            None,
            "verified",
        ),
        (
            "   \n",
            "print('hello')\n",
            1,
            1,
            "excerpt_not_found",
        ),
    ],
)
def test_verify_excerpt(
    excerpt,
    content,
    line_start,
    line_end,
    expected,
):
    result = EvidenceVerifier.verify_excerpt(
        excerpt=excerpt,
        file_content=content,
        line_start=line_start,
        line_end=line_end,
    )

    assert result == expected

def test_verify_excerpt_with_repeated_occurrences():
    content = (
        "print('hello')\n"
        "print('world')\n"
        "print('hello')\n"
    )

    result = EvidenceVerifier.verify_excerpt(
        excerpt="print('hello')",
        file_content=content,
        line_start=3,
        line_end=3,
    )

    assert result == EvidenceVerification.VERIFIED.value


def test_verify_excerpt_with_repeated_occurrence_wrong_lines():
    content = (
        "print('hello')\n"
        "print('world')\n"
        "print('hello')\n"
    )

    result = EvidenceVerifier.verify_excerpt(
        excerpt="print('hello')",
        file_content=content,
        line_start=2,
        line_end=2,
    )

    assert result == EvidenceVerification.LINE_NUMBER_MISMATCH.value


def test_verify_excerpt_with_crlf_newlines():
    content = "def main():\r\n    return True\r\n"

    result = EvidenceVerifier.verify_excerpt(
        excerpt="def main():\r\n    return True",
        file_content=content,
        line_start=1,
        line_end=2,
    )

    assert result == EvidenceVerification.VERIFIED.value


def test_verify_excerpt_with_cr_newlines():
    content = "def main():\r    return True\r"

    result = EvidenceVerifier.verify_excerpt(
        excerpt="def main():\r    return True",
        file_content=content,
        line_start=1,
        line_end=2,
    )

    assert result == EvidenceVerification.VERIFIED.value

def test_read_repository_file_success(tmp_path):
    file = tmp_path / "main.py"
    file.write_text("print('hello')", encoding="utf-8")

    result = EvidenceVerifier.read_repository_file(
        tmp_path,
        "main.py",
    )

    assert result == "print('hello')"


def test_read_repository_file_nested_path(tmp_path):
    directory = tmp_path / "backend"
    directory.mkdir()

    file = directory / "main.py"
    file.write_text("print('nested')", encoding="utf-8")

    result = EvidenceVerifier.read_repository_file(
        tmp_path,
        "backend/main.py",
    )

    assert result == "print('nested')"


def test_read_repository_file_missing_file(tmp_path):
    result = EvidenceVerifier.read_repository_file(
        tmp_path,
        "missing.py",
    )

    assert result is None


def test_read_repository_file_absolute_path(tmp_path):
    file = tmp_path / "main.py"
    file.write_text("print('hello')", encoding="utf-8")

    result = EvidenceVerifier.read_repository_file(
        tmp_path,
        str(file.resolve()),
    )

    assert result is None


def test_read_repository_file_path_traversal(tmp_path):
    outside_file = tmp_path.parent / "outside.py"
    outside_file.write_text("secret", encoding="utf-8")

    result = EvidenceVerifier.read_repository_file(
        tmp_path,
        "../outside.py",
    )

    assert result is None


def test_read_repository_file_directory_instead_of_file(tmp_path):
    directory = tmp_path / "backend"
    directory.mkdir()

    result = EvidenceVerifier.read_repository_file(
        tmp_path,
        "backend",
    )

    assert result is None


def test_read_repository_file_invalid_encoding(tmp_path):
    file = tmp_path / "invalid.py"
    file.write_bytes(b"\xff\xfe\xfa")

    result = EvidenceVerifier.read_repository_file(
        tmp_path,
        "invalid.py",
    )

    assert result is None

def test_apply_evidence_policy_verified_finding():
    finding = make_review_finding()

    result = EvidenceVerifier.apply_evidence_policy(
        finding,
        EvidenceVerification.VERIFIED,
    )

    assert result.evidence_verification == EvidenceVerification.VERIFIED
    assert result.verification_status == VerificationStatus.CONFIRMED
    assert result.classification == FindingClassification.VERIFIED_BUG
    assert result.confidence == Confidence.HIGH


def test_apply_evidence_policy_downgrades_confirmed_finding():
    finding = make_review_finding()

    result = EvidenceVerifier.apply_evidence_policy(
        finding,
        EvidenceVerification.EXCERPT_NOT_FOUND,
    )

    assert result.evidence_verification == EvidenceVerification.EXCERPT_NOT_FOUND
    assert result.verification_status == VerificationStatus.UNVERIFIED
    assert result.classification == FindingClassification.VERIFICATION_LIMITATION
    assert result.confidence == Confidence.LOW


def test_apply_evidence_policy_preserves_non_confirmed_finding():
    finding = make_review_finding(
        VerificationStatus.UNVERIFIED
    )

    result = EvidenceVerifier.apply_evidence_policy(
        finding,
        EvidenceVerification.EXCERPT_NOT_FOUND,
    )

    assert result.evidence_verification == EvidenceVerification.EXCERPT_NOT_FOUND
    assert result.verification_status == VerificationStatus.UNVERIFIED
    assert result.classification == FindingClassification.VERIFIED_BUG
    assert result.confidence == Confidence.HIGH


def test_apply_evidence_policy_does_not_modify_original_finding():
    finding = make_review_finding()

    original_status = finding.verification_status
    original_confidence = finding.confidence
    original_classification = finding.classification

    result = EvidenceVerifier.apply_evidence_policy(
        finding,
        EvidenceVerification.FILE_NOT_IN_CONTEXT,
    )

    assert finding.verification_status == original_status
    assert finding.confidence == original_confidence
    assert finding.classification == original_classification

    assert result is not finding
    assert result.verification_status == VerificationStatus.UNVERIFIED


# ============================================================
# ADDITIONAL REVIEWER REGRESSION TESTS
# ============================================================


# ------------------------------------------------------------
# FILE EVIDENCE VALIDATION
# ------------------------------------------------------------

def test_file_evidence_rejects_missing_line_start():
    with pytest.raises(ValueError, match="both be provided"):
        FileEvidence(
            file_path="main.py",
            line_start=None,
            line_end=5,
            code_excerpt="x = 1",
        )


def test_file_evidence_rejects_missing_line_end():
    with pytest.raises(ValueError, match="both be provided"):
        FileEvidence(
            file_path="main.py",
            line_start=1,
            line_end=None,
            code_excerpt="x = 1",
        )


def test_file_evidence_rejects_reversed_line_range():
    with pytest.raises(ValueError, match="line_end cannot be smaller"):
        FileEvidence(
            file_path="main.py",
            line_start=10,
            line_end=5,
            code_excerpt="x = 1",
        )


# ------------------------------------------------------------
# REVIEW RESULT VALIDATION
# ------------------------------------------------------------

def test_review_result_rejects_incorrect_summary():
    finding = make_review_finding()

    summary = ReviewSummary(
        total_findings=5,
        critical=0,
        high=1,
        medium=0,
        low=0,
        informational=0,
    )

    with pytest.raises(ValueError, match="Summary mismatch"):
        ReviewResult(
            review_summary=summary,
            findings=[finding],
        )


def test_review_result_rejects_duplicate_finding_ids():
    finding1 = make_review_finding()
    finding2 = make_review_finding()

    findings = [finding1, finding2]

    summary = CodeReviewerAgent.calculate_summary(findings)

    with pytest.raises(ValueError, match="Duplicate finding IDs"):
        ReviewResult(
            review_summary=summary,
            findings=findings,
        )


# ------------------------------------------------------------
# RESPONSE PARSING
# ------------------------------------------------------------

def test_parse_response_rejects_non_string():
    with pytest.raises(TypeError, match="must be a string"):
        CodeReviewerAgent.parse_response(None)


def test_parse_response_with_json_markdown_fence():
    response = '''```json
    {
        "findings": []
    }
    ```'''

    result = CodeReviewerAgent.parse_response(response)

    assert result == {"findings": []}


def test_parse_response_with_plain_markdown_fence():
    response = '''```
    {
        "findings": []
    }
    ```'''

    result = CodeReviewerAgent.parse_response(response)

    assert result == {"findings": []}


def test_parse_response_with_surrounding_text():
    response = '''
    Here is the review result:

    {
        "findings": []
    }

    Review completed.
    '''

    result = CodeReviewerAgent.parse_response(response)

    assert result == {"findings": []}


def test_parse_response_with_malformed_embedded_json():
    response = '''
    Here is the result:
    {"findings": [invalid JSON]}
    '''

    with pytest.raises(
        ValueError,
        match="Could not parse reviewer JSON response",
    ):
        CodeReviewerAgent.parse_response(response)


def test_parse_response_rejects_json_array():
    with pytest.raises(
        ValueError,
        match="must be a JSON object",
    ):
        CodeReviewerAgent.parse_response('[]')


def test_parse_response_rejects_json_string():
    with pytest.raises(
        ValueError,
        match="must be a JSON object",
    ):
        CodeReviewerAgent.parse_response('"hello"')


# ------------------------------------------------------------
# REVIEW INPUT VALIDATION
# ------------------------------------------------------------

@pytest.mark.anyio
async def test_review_rejects_non_string_context(reviewer):
    with pytest.raises(
        TypeError,
        match="Repository context must be a string",
    ):
        await reviewer.review(None)


# ------------------------------------------------------------
# EVIDENCE VERIFICATION FALLBACK
# ------------------------------------------------------------

def test_verify_uses_repository_fallback_when_context_missing(
    verifier,
    tmp_path,
):
    directory = tmp_path / "backend"
    directory.mkdir()

    source_file = directory / "main.py"
    source_file.write_text(
        "result = process(data)\n",
        encoding="utf-8",
    )

    finding = make_review_finding()
    finding = finding.model_copy(
        update={
            "file_evidence": FileEvidence(
                file_path="backend/main.py",
                line_start=1,
                line_end=1,
                code_excerpt="result = process(data)",
            )
        }
    )
    result = ReviewResult(
        review_summary=CodeReviewerAgent.calculate_summary(
            [finding]
        ),
        findings=[finding],
    )

    verified = verifier.verify(
        review_result=result,
        repository_context="No file headers available.",
        repo_path=str(tmp_path),
    )

    assert (
        verified.findings[0].evidence_verification
        == EvidenceVerification.VERIFIED
    )


def test_verify_fallback_preserves_line_number_mismatch(
    verifier,
    tmp_path,
):
    directory = tmp_path / "backend"
    directory.mkdir()

    source_file = directory / "main.py"
    source_file.write_text(
        "result = process(data)\n",
        encoding="utf-8",
    )

    finding = make_review_finding()

    result = ReviewResult(
        review_summary=CodeReviewerAgent.calculate_summary(
            [finding]
        ),
        findings=[finding],
    )

    context = (
        "==========\n"
        "FILE: backend/main.py\n"
        "==========\n"
        "result = process(data)\n"
    )

    verified = verifier.verify(
        review_result=result,
        repository_context=context,
        repo_path=str(tmp_path),
    )

    assert (
        verified.findings[0].evidence_verification
        == EvidenceVerification.LINE_NUMBER_MISMATCH
    )


def test_verify_fallback_handles_missing_excerpt(
    verifier,
    tmp_path,
):
    directory = tmp_path / "backend"
    directory.mkdir()

    source_file = directory / "main.py"
    source_file.write_text(
        "print('different code')\n",
        encoding="utf-8",
    )

    finding = make_review_finding()

    result = ReviewResult(
        review_summary=CodeReviewerAgent.calculate_summary(
            [finding]
        ),
        findings=[finding],
    )

    context = (
        "==========\n"
        "FILE: backend/main.py\n"
        "==========\n"
        "print('different code')\n"
    )

    verified = verifier.verify(
        review_result=result,
        repository_context=context,
        repo_path=str(tmp_path),
    )

    assert (
        verified.findings[0].evidence_verification
        == EvidenceVerification.EXCERPT_NOT_FOUND
    )
