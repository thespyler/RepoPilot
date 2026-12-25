from typing import TypedDict, NotRequired


class RepoState(TypedDict):
    # Input
    repo_path: str
    question: NotRequired[str]

    # Repository processing
    repository_context: NotRequired[str]

    # Agent outputs
    analysis: NotRequired[str]
    review_report: NotRequired[str]

    # Synthesizer output
    final_response: NotRequired[str]