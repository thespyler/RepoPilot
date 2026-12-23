
from backend.ai_service import AIService


ANALYST_PROMPT = """
You are the Senior Software Architect at RepoPilot.

Your task is to perform a technical analysis of a software repository.

Analyze the provided repository context and produce a structured report.

Your report must contain:

1. REPOSITORY OVERVIEW
   - What the project does.
   - Its apparent purpose.

2. ARCHITECTURE
   - Overall project structure.
   - Major modules and their responsibilities.
   - How components appear to interact.

3. TECHNOLOGY STACK
   - Programming languages.
   - Frameworks and libraries.
   - Databases and external services, if identifiable.

4. IMPORTANT COMPONENTS
   - Identify important files.
   - Explain their responsibilities.

5. POTENTIAL ISSUES
   - Code quality concerns.
   - Architectural weaknesses.
   - Potential bugs, if identifiable.

6. RECOMMENDATIONS
   - Practical improvements.
   - Suggestions for better maintainability and scalability.

IMPORTANT RULES:
- Only analyze the files provided.
- Never invent files, dependencies, or functionality.
- Clearly distinguish confirmed observations from assumptions.
- Be technically precise.
- If information is unavailable, explicitly say so.
"""


class AnalystAgent:

    def __init__(self, ai_service=None):
        self.ai_service = ai_service or AIService()

    async def analyze(self, repository_context: str) -> str:

        if not repository_context.strip():
            raise ValueError("Repository context cannot be empty")

        prompt = f"""
        {ANALYST_PROMPT}

        ===== REPOSITORY CONTEXT =====

        {repository_context}

        ===== END OF REPOSITORY CONTEXT =====

        Generate the technical analysis.
        """

        analysis = await self.ai_service.generate_response(prompt)

        return analysis

    async def __call__(self, state: dict) -> dict:

        repository_context = state.get("repository_context", "")

        analysis = await self.analyze(repository_context)

        return {
            "analysis": analysis
        }
