
from langgraph.graph import StateGraph, START, END

from backend.state import RepoPilotState

from backend.agents.analyst import AnalystAgent
from backend.agents.reviewer import CodeReviewerAgent
from backend.agents.synthesizer import SynthesizerAgent


# Initialize agents
analyst = AnalystAgent()
reviewer = CodeReviewerAgent()
synthesizer = SynthesizerAgent()


# Node 1: Technical Analysis
async def analyst_node(state: RepoPilotState) -> dict:

    analysis = await analyst.analyze(
        state["repository_context"]
    )

    return {
        "analysis_report": analysis
    }


# Node 2: Code Review
async def reviewer_node(state: RepoPilotState) -> dict:

    review = await reviewer.review(
        state["repository_context"]
    )

    return {
        "code_review_report": review
    }


# Node 3: Report Synthesis
async def synthesizer_node(state: RepoPilotState) -> dict:

    final_report = await synthesizer.synthesize(
        analysis=state["analysis_report"],
        review_report=state["code_review_report"]
    )

    return {
        "final_report": final_report
    }


# Build LangGraph workflow
def build_workflow():

    graph = StateGraph(RepoPilotState)

    # Register nodes
    graph.add_node("analyst", analyst_node)
    graph.add_node("reviewer", reviewer_node)
    graph.add_node("synthesizer", synthesizer_node)

    # Parallel execution
    graph.add_edge(START, "analyst")
    graph.add_edge(START, "reviewer")

    # Wait for both agents before synthesis
    graph.add_edge(
        ["analyst", "reviewer"],
        "synthesizer"
    )

    graph.add_edge("synthesizer", END)

    return graph.compile()


# Compiled workflow
workflow = build_workflow()
