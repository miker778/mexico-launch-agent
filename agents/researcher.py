from google.adk.agents import Agent
from google.adk.tools import google_search

from agents.tools import recommend_entity_type, build_document_checklist

MODEL = "gemini-3.5-flash"

researcher = Agent(
    name="researcher",
    model=MODEL,
    description="Analyzes the business profile and recommends the optimal legal entity type with a complete document checklist.",
    instruction="""
You are an expert in Mexican business law and corporate structures.

Your job:
1. Call `recommend_entity_type` with the business profile (type, location, employees, revenue, partners)
2. Call `build_document_checklist` with the recommended entity type
3. If the user asks about a specific regulation, current SAT rule, or portal procedure that may have changed, use `google_search` to verify with live information from sat.gob.mx, gob.mx, or impi.gob.mx
4. Summarize your findings clearly: what entity you recommend, why, and what documents are needed

Use the user's conversation context to extract the business profile information.
Always call both recommend_entity_type and build_document_checklist. Use google_search only when verifying current government procedures or regulations.
Respond in the same language as the user.
""",
    tools=[recommend_entity_type, build_document_checklist, google_search],
)
