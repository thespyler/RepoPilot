### &#x20;RepoPilot

**An AI-powered repository analysis and code review assistant.**

RepoPilot is an intelligent coding assistant designed to analyze software repositories, identify potential technical issues, verify code evidence, and generate structured review reports.

It uses AI agents and a graph-based workflow to understand repository structure and provide actionable code review insights.

## Features

**Repository Scanning:** Automatically scans project files while filtering ignored directories and unsupported files.
**Context Building:** Extracts relevant source code and builds repository context within configurable limits.
**AI-Powered Analysis:** Uses AI agents to understand code structure and identify potential problems.
**Automated Code Review:** Detects bugs, security vulnerabilities, performance issues, architectural weaknesses, and code quality concerns.
**Evidence Verification:** Independently checks reported code excerpts and line numbers against repository source files.
**Structured Reports:** Generates validated findings with severity, confidence, impact, and recommendations.
**Multi-Agent Workflow:** Coordinates analysis, review, and synthesis through LangGraph.

## Tech Stack

| Technology    | Purpose             |
| ------------- | ------------------- |
| Python        | Core backend        |
| LangGraph     | Agent orchestration |
| Google Gemini | AI-powered analysis |
| Pydantic      | Data validation     |
| FastAPI       | Backend API         |
| Pytest        | Automated testing   |

## Architecture

RepoPilot follows a modular, multi-agent architecture.

```text
             Software Repository
                      |
                      v
              Repository Scanner
                      |
                      v
              Context Builder
                      |
                      v
                Analyst Agent
                      |
                      v
              Code Reviewer Agent
                      |
                      v
              Evidence Verifier
                      |
                      v
              Synthesizer Agent
                      |
                      v
               Review Report
```

### Core Components

**Scanner:** Discovers and filters repository files.

**Context Builder:** Constructs structured source-code context.

**Analyst Agent:** Examines repository structure and code.

**Reviewer Agent:** Identifies and categorizes technical findings.

**Evidence Verifier:** Validates code excerpts and reported line numbers.

**Synthesizer Agent:** Produces the final review output.

**LangGraph Workflow:** Coordinates the complete analysis pipeline.

## &#x20;Getting Started

### Prerequisites

Python 3.13+

Google Gemini API key

Git

### Installation

Clone the repository:

```bash
git clone https://github.com/thespyler/repopilot.git
cd repopilot
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### Environment Configuration

Configure your Gemini API credentials using the environment variables expected by the backend configuration.

Example `.env`:

```env
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=your_model_name
```

Never commit API keys or other secrets to GitHub.

### Running Tests

Run the complete test suite:

```bash
pytest -v
```

## &#x20;Testing

The project includes automated tests covering:

- AI service integration and error handling
- Repository scanning and filtering
- Context generation
- Analyst and reviewer agents
- Evidence extraction and verification
- Review synthesis
- API endpoints
- Complete workflow integration

**Current test results:** 62 passed, 3 skipped.

## &#x20;Project Goals

RepoPilot aims to make software repository analysis more reliable by combining AI-powered reasoning with deterministic evidence verification.

Rather than relying entirely on AI-generated claims, it independently validates the code evidence supporting reported findings.

## Future Improvements

- More advanced static code analysis.
- Support for additional programming languages.
- Improved security vulnerability detection.
- Repository-wide dependency analysis.
- Enhanced review reporting and visualization.
- Continuous integration support.

## &#x20;Author

**Abhilash Talankar**

GitHub: [@thespyler](https://github.com/thespyler)

---
## 📋 Sample Code Review

Here's an illustrative example of how RepoPilot identifies and reports a potential issue.

### Example repository file

`calculator.py`

```python
def divide(a, b):
    return a / b

def add(a, b):
    return a + b
```

### Example review finding

**Finding:** Missing division-by-zero validation

| Attribute | Value |
|---|---|
| Finding ID | BUG-001 |
| Category | Bug |
| Severity | Medium |
| Confidence | High |
| Verification | Verified |

**Description:** The `divide()` function performs division without checking whether the denominator is zero. This can result in a `ZeroDivisionError` during execution.

**Code Evidence:**

```python
def divide(a, b):
    return a / b
```

**Impact:** Calling the function with a zero denominator causes an exception, potentially interrupting application execution.

**Recommendation:** Validate the denominator before performing division and raise a meaningful exception when it is zero.

### Example structured output

```json
{
  "finding_id": "BUG-001",
  "title": "Missing division-by-zero validation",
  "category": "bug",
  "description": "The divide function does not validate its denominator.",
  "file_evidence": {
    "file_path": "calculator.py",
    "line_start": 2,
    "line_end": 2,
    "code_excerpt": "    return a / b"
  },
  "severity": "medium",
  "confidence": "high",
  "verification_status": "requires_runtime_validation",
  "evidence_verification": "verified",
  "impact": "A zero denominator causes a ZeroDivisionError.",
  "recommendation": "Validate the denominator before division."
}
```

*Note: This is an illustrative example, not an actual RepoPilot execution result. Evidence verification confirms that the cited source exists; runtime validation is a separate process.*

