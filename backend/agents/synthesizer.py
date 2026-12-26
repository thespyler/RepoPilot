
from textwrap import dedent

from backend.ai_service import AIService


SYNTHESIZER_PROMPT = """
You are the Principal Software Architect at RepoPilot.

Your task is to synthesize two reports about the same
software repository:

1. Technical Analysis Report
2. Code Review Report

Produce one consolidated engineering report.

Your report must contain:

1. EXECUTIVE SUMMARY
   - What the repository does.
   - Overall technical assessment.

2. ARCHITECTURE SUMMARY
   - Important architectural components.
   - How the components interact.

3. CONSOLIDATED FINDINGS
   - Combine overlapping observations.
   - Identify bugs, security concerns, and design weaknesses.
   - Avoid repeating the same issue.

4. PRIORITY MATRIX
   - Critical: Immediate attention required.
   - High: Significant risk or impact.
   - Medium: Worth addressing soon.
   - Low: Minor improvements.

5. ACTION PLAN
   - Specific improvements.
   - Recommended implementation order.
   - Explain why each improvement matters.

6. FINAL ASSESSMENT
   - Overall strengths.
   - Main weaknesses.
   - Most important next steps.

IMPORTANT RULES:
- Use only information contained in the two reports.
- Never invent files, bugs, vulnerabilities, or dependencies.
- Do not treat speculative findings as confirmed issues.
- If the reports disagree, explicitly mention the disagreement.
- Do not assign Critical or High priority without justification.
- Preserve relevant file paths from the original reports.
- Be concise, structured, and technically precise.
"""


class SynthesizerAgent:

    def __init__(self, ai_service=None):
        self.ai_service = ai_service or AIService()

    async def synthesize(
        self,
        analysis: str,
        review_report: str
    ) -> str:

        if not isinstance(analysis, str):
            raise TypeError("Analysis report must be a string")

        if not isinstance(review_report, str):
            raise TypeError("Review report must be a string")

        if not analysis.strip():
            raise ValueError("Analysis report cannot be empty")

        if not review_report.strip():
            raise ValueError("Review report cannot be empty")

        prompt = dedent(f"""
            {SYNTHESIZER_PROMPT}

            ===== TECHNICAL ANALYSIS REPORT =====

            {analysis}

            ===== CODE REVIEW REPORT =====

            {review_report}

            ===== END OF INPUT REPORTS =====

            Generate the consolidated engineering report.
        """)

        response = await self.ai_service.generate_response(prompt)

        if not isinstance(response, str) or not response.strip():
            raise ValueError("AI returned an empty or invalid response")

        return response.strip()
