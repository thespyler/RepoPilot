import json
from textwrap import dedent

from backend.ai_service import AIService


SYNTHESIZER_PROMPT = """
You are the Principal Software Architect at RepoPilot.

Your task is to synthesize two reports about the same repository:

1. Technical Analysis Report
2. Structured Code Review Report

Produce one consolidated engineering report.

SOURCE-OF-TRUTH RULES:

1. The structured Code Review Report is authoritative for:
   - Finding classification.
   - Verification status.
   - Evidence verification status.
   - Severity.
   - Confidence.
   - File paths and line numbers.
   - Technical reasoning and recommendations.

2. The Technical Analysis Report provides architectural and
   implementation context. It must not override the reviewer's
   structured finding metadata.

3. Never upgrade an unverified finding into a verified bug.

4. Evidence verification and defect verification are different:
   - VERIFIED evidence means the cited source excerpt was located.
   - It does NOT automatically mean the alleged defect is confirmed.

5. Preserve these finding classifications exactly:
   - verified_bug
   - potential_risk
   - design_weakness
   - verification_limitation

6. Do not silently change a finding's classification.
   Do not convert a potential risk or design weakness into a bug.

7. Preserve verification statuses exactly as supplied.
   If a finding is unverified, describe it as unverified.

8. Do not invent:
   - Bugs or vulnerabilities.
   - Files, line numbers, dependencies or technologies.
   - Runtime behavior that was not established.
   - Conditions or impacts not supported by the reports.

9. If the reports disagree, explicitly describe the disagreement.
   Do not resolve uncertainty by guessing.

10. Do not omit relevant findings merely because they are uncertain.
    Explain their limitations instead.

REPORT STRUCTURE:

# 1. EXECUTIVE SUMMARY
- Explain what the repository does, based on the available analysis.
- Give an overall technical assessment.
- State the most important confirmed concerns and potential risks.
- Clearly distinguish confirmed issues from unverified observations.

# 2. ARCHITECTURE SUMMARY
- Describe the important architectural components.
- Explain how the components interact.
- Mention relevant technologies and dependencies only when supported
  by the input reports.

# 3. CONSOLIDATED FINDINGS

Organize findings into these four subsections:

## 3.1 Verified Bugs
Include only findings classified as verified_bug.
Preserve their severity, confidence, verification status and evidence.

## 3.2 Potential Risks
Include findings classified as potential_risk.
Explain what could go wrong and what conditions would make the risk
relevant. Do not present possibilities as established behavior.

## 3.3 Design Weaknesses
Include findings classified as design_weakness.
Explain the architectural or maintainability concern without
misrepresenting it as a confirmed runtime bug.

## 3.4 Verification Limitations
Include findings classified as verification_limitation.
Explain what could not be verified and why.

For every finding, preserve when available:
- Finding ID.
- Title.
- Classification.
- Severity.
- Confidence.
- Verification status.
- Evidence verification status.
- File path and line range.
- Technical reasoning.
- Impact.
- Recommendation.

Do not merge findings if doing so would lose distinct evidence,
conditions, classifications or verification statuses.

# 4. PRIORITY MATRIX

Group findings by their original severity:
- Critical
- High
- Medium
- Low
- Informational

Do not invent or increase severity.

If a finding's severity is not supplied, state that it was not specified.

Keep classification and verification status visible in this section.

# 5. ACTION PLAN

Recommend an implementation order based on the findings.

For each action:
- Identify the finding it addresses.
- Describe the recommended change.
- Explain why it matters.
- Avoid presenting an unverified recommendation as a mandatory fix.

Prioritize confirmed high-impact defects, then justified risks,
then design improvements.

# 6. FINAL ASSESSMENT

Summarize:
- Repository strengths.
- Confirmed weaknesses.
- Potential risks.
- Important verification gaps.
- Recommended next steps.

FINAL QUALITY RULES:

- Use technically precise language.
- Be concise but sufficiently detailed.
- Preserve original file paths and line references.
- Avoid duplicate findings.
- Do not hide uncertainty.
- Do not claim that tests passed unless the input reports establish it.
- Do not claim that a vulnerability is exploitable without evidence.
- Do not manufacture a numerical quality score.
"""


class SynthesizerAgent:

    def __init__(self, ai_service=None):
        self.ai_service = ai_service or AIService()

    async def synthesize(
        self,
        analysis: str,
        review_report: str,
    ) -> str:

        if not isinstance(analysis, str):
            raise TypeError("Analysis report must be a string")

        if not isinstance(review_report, str):
            raise TypeError("Review report must be a string")

        if not analysis.strip():
            raise ValueError("Analysis report cannot be empty")

        if not review_report.strip():
            raise ValueError("Review report cannot be empty")

        # Identify structured review JSON when available.
        # Keep the original content intact as the source of truth.
        try:
            parsed_review = json.loads(review_report)

            if isinstance(parsed_review, dict):
                review_format = (
                    "The review report below is structured JSON. "
                    "Use its finding fields as authoritative metadata."
                )
            else:
                review_format = (
                    "The review report is not a JSON object. "
                    "Treat it as supplied report text."
                )

        except json.JSONDecodeError:
            review_format = (
                "The review report is plain text. "
                "Do not invent missing structured metadata."
            )

        prompt = dedent(f"""
            {SYNTHESIZER_PROMPT}

            REVIEW FORMAT:
            {review_format}

            ===== TECHNICAL ANALYSIS REPORT =====

            {analysis}

            ===== CODE REVIEW REPORT =====

            {review_report}

            ===== END OF INPUT REPORTS =====

            Generate the consolidated engineering report.

            Before finalizing, check that:
            1. No unverified finding was upgraded to a verified bug.
            2. Evidence verification was not confused with defect verification.
            3. Original classifications and severity were preserved.
            4. No unsupported files, line numbers or technical claims
               were introduced.
        """)

        response = await self.ai_service.generate_response(prompt)

        if not isinstance(response, str) or not response.strip():
            raise ValueError(
                "AI returned an empty or invalid response"
            )

        return response.strip()