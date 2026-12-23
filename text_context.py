
from backend.repository.context_builder import build_repository_context

context = build_repository_context(".")

print("CONTEXT GENERATED")
print("=" * 60)

print(context[:5000])

print("\nTotal characters:", len(context))
