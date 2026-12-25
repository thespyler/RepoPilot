
from typing import TypedDict


class RepoPilotState(TypedDict):
    # Input
    repository_context: str

    # Agent outputs
    analysis_report: str
    code_review_report: str

    # Final output
    final_report: str
