[1mdiff --git a/backend/state.py b/backend/state.py[m
[1mdeleted file mode 100644[m
[1mindex 7dceeb9..0000000[m
[1m--- a/backend/state.py[m
[1m+++ /dev/null[m
[36m@@ -1,14 +0,0 @@[m
[31m-[m
[31m-from typing import TypedDict[m
[31m-[m
[31m-[m
[31m-class RepoPilotState(TypedDict):[m
[31m-    # Input[m
[31m-    repository_context: str[m
[31m-[m
[31m-    # Agent outputs[m
[31m-    analysis_report: str[m
[31m-    code_review_report: str[m
[31m-[m
[31m-    # Final output[m
[31m-    final_report: str[m
[1mdiff --git a/backend/test_context.py b/backend/test_context.py[m
[1mdeleted file mode 100644[m
[1mindex e69de29..0000000[m
[1mdiff --git a/backend/workflow.py b/backend/workflow.py[m
[1mdeleted file mode 100644[m
[1mindex dee4924..0000000[m
[1m--- a/backend/workflow.py[m
[1m+++ /dev/null[m
[36m@@ -1,80 +0,0 @@[m
[31m-[m
[31m-from langgraph.graph import StateGraph, START, END[m
[31m-[m
[31m-from backend.state import RepoPilotState[m
[31m-[m
[31m-from backend.agents.analyst import AnalystAgent[m
[31m-from backend.agents.reviewer import CodeReviewerAgent[m
[31m-from backend.agents.synthesizer import SynthesizerAgent[m
[31m-[m
[31m-[m
[31m-# Initialize agents[m
[31m-analyst = AnalystAgent()[m
[31m-reviewer = CodeReviewerAgent()[m
[31m-synthesizer = SynthesizerAgent()[m
[31m-[m
[31m-[m
[31m-# Node 1: Technical Analysis[m
[31m-async def analyst_node(state: RepoPilotState) -> dict:[m
[31m-[m
[31m-    analysis = await analyst.analyze([m
[31m-        state["repository_context"][m
[31m-    )[m
[31m-[m
[31m-    return {[m
[31m-        "analysis_report": analysis[m
[31m-    }[m
[31m-[m
[31m-[m
[31m-# Node 2: Code Review[m
[31m-async def reviewer_node(state: RepoPilotState) -> dict:[m
[31m-[m
[31m-    review = await reviewer.review([m
[31m-        state["repository_context"][m
[31m-    )[m
[31m-[m
[31m-    return {[m
[31m-        "code_review_report": review[m
[31m-    }[m
[31m-[m
[31m-[m
[31m-# Node 3: Report Synthesis[m
[31m-async def synthesizer_node(state: RepoPilotState) -> dict:[m
[31m-[m
[31m-    final_report = await synthesizer.synthesize([m
[31m-        analysis=state["analysis_report"],[m
[31m-        review_report=state["code_review_report"][m
[31m-    )[m
[31m-[m
[31m-    return {[m
[31m-        "final_report": final_report[m
[31m-    }[m
[31m-[m
[31m-[m
[31m-# Build LangGraph workflow[m
[31m-def build_workflow():[m
[31m-[m
[31m-    graph = StateGraph(RepoPilotState)[m
[31m-[m
[31m-    # Register nodes[m
[31m-    graph.add_node("analyst", analyst_node)[m
[31m-    graph.add_node("reviewer", reviewer_node)[m
[31m-    graph.add_node("synthesizer", synthesizer_node)[m
[31m-[m
[31m-    # Parallel execution[m
[31m-    graph.add_edge(START, "analyst")[m
[31m-    graph.add_edge(START, "reviewer")[m
[31m-[m
[31m-    # Wait for both agents before synthesis[m
[31m-    graph.add_edge([m
[31m-        ["analyst", "reviewer"],[m
[31m-        "synthesizer"[m
[31m-    )[m
[31m-[m
[31m-    graph.add_edge("synthesizer", END)[m
[31m-[m
[31m-    return graph.compile()[m
[31m-[m
[31m-[m
[31m-# Compiled workflow[m
[31m-workflow = build_workflow()[m
[1mdiff --git a/testanalyst.py b/testanalyst.py[m
[1mdeleted file mode 100644[m
[1mindex 187e00d..0000000[m
[1m--- a/testanalyst.py[m
[1m+++ /dev/null[m
[36m@@ -1,30 +0,0 @@[m
[31m-[m
[31m-import asyncio[m
[31m-[m
[31m-from backend.agents.analyst import AnalystAgent[m
[31m-from backend.repository.context_builder import build_repository_context[m
[31m-[m
[31m-[m
[31m-async def main():[m
[31m-[m
[31m-    repo_path = "."[m
[31m-[m
[31m-    print("Building repository context...")[m
[31m-[m
[31m-    context = build_repository_context(repo_path)[m
[31m-[m
[31m-    print("Context generated.")[m
[31m-    print("Context length:", len(context))[m
[31m-[m
[31m-    print("\nRunning Analyst Agent...\n")[m
[31m-[m
[31m-    analyst = AnalystAgent()[m
[31m-[m
[31m-    result = await analyst.analyze(context)[m
[31m-[m
[31m-    print("\n========== ANALYSIS ==========\n")[m
[31m-    print(result)[m
[31m-[m
[31m-[m
[31m-if __name__ == "__main__":[m
[31m-    asyncio.run(main())[m
