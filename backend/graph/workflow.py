
from langgraph.graph import StateGraph, START, END

from backend.graph.state import RepoState
from backend.repository.context_builder import build_repository_context

from backend.agents.analyst import AnalystAgent
from backend.agents.reviewer import (
    CodeReviewerAgent,
    EvidenceVerifier,
)
from backend.agents.synthesizer import SynthesizerAgent


# Initialize agents
analyst = AnalystAgent()
reviewer = CodeReviewerAgent()
synthesizer = SynthesizerAgent()
evidence_verifier = EvidenceVerifier()


# Node 1: Build repository context
def repository_context_node(state: RepoState) -> dict:

    repo_path = state["repo_path"]

    context = build_repository_context(repo_path)

    if not context.strip():
        raise ValueError("No readable source files found")

    return {
        "repository_context": context
    }


# Node 2: Technical analysis
async def analyst_node(state: RepoState) -> dict:

    analysis = await analyst.analyze(
        state["repository_context"]
    )

    return {
        "analysis": analysis
    }


# Node 3: Code review + evidence verification
async def reviewer_node(state: RepoState) -> dict:

    review = await reviewer.review(
        repository_context=state["repository_context"],
        repo_path=state["repo_path"]
    )

    verified_review = evidence_verifier.verify(
        review_result=review,
        repository_context=state["repository_context"],
        repo_path=state["repo_path"],
    )

    return {
        "review_report": verified_review
    }


# Node 4: Consolidate reports
async def synthesizer_node(state: RepoState) -> dict:
    review_report = state["review_report"].model_dump_json(
        indent=2
    )

    final_report = await synthesizer.synthesize(
        analysis=state["analysis"],
        review_report=review_report
    )

    return {
        "final_response": final_report
    }


# Build workflow
def build_workflow():

    builder = StateGraph(RepoState)

    # Register nodes
    builder.add_node(
        "repository_context",
        repository_context_node
    )

    builder.add_node(
        "analyst",
        analyst_node
    )

    builder.add_node(
        "reviewer",
        reviewer_node
    )

    builder.add_node(
        "synthesizer",
        synthesizer_node
    )

    # Start repository processing
    builder.add_edge(
        START,
        "repository_context"
    )

    # Run Analyst and Reviewer in parallel
    builder.add_edge(
        "repository_context",
        "analyst"
    )

    builder.add_edge(
        "repository_context",
        "reviewer"
    )

    # Wait for both agents
    builder.add_edge(
        ["analyst", "reviewer"],
        "synthesizer"
    )

    # Finish after synthesis
    builder.add_edge(
        "synthesizer",
        END
    )

    return builder.compile()


workflow = build_workflow()
