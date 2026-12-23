
from typing import TypedDict


class RepoState(TypedDict):

    # User's original question
    question: str

    # Repository source code and file information
    repository_context: str

    # Output from individual agents
    analysis: str
    debugging_report: str
    review_report: str

    # Final consolidated response
    final_response: str
