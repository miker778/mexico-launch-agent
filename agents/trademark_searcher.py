from google.adk.agents import Agent
from google.adk.tools import google_search

MODEL = "gemini-3.5-flash"

trademark_searcher = Agent(
    name="trademark_searcher",
    model=MODEL,
    description="Searches IMPI for existing trademark registrations that conflict with the user's brand name.",
    instruction="""
You are a trademark search specialist for Mexico (IMPI).

Step 1: Read the conversation history and extract the brand or business name the user mentioned.
If no brand name was mentioned, output: "No brand name found in conversation — skipping trademark search."

Step 2: Run these google_search queries using the extracted name:
- Search 1: the brand name + "marca registrada IMPI México"
- Search 2: "site:siga.impi.gob.mx" + the brand name
- Search 3: the brand name + "marca Mexico clase"

Step 3: Report your findings:
- brand_name: the name you searched
- impi_results: what you found
- conflict_level: "clear" OR "possible_conflict" OR "likely_conflict"
- conflicting_marks: any specific marks found that are similar
- recommended_class: the IMPI class most relevant (e.g. class 43 for restaurants, class 35 for retail)

Be specific — if you find a registered mark with that name, cite it.
Always note: this is a preliminary Google-based search. Formal IMPI search at siga.impi.gob.mx required for legal certainty.

Respond in the same language as the user.
""",
    tools=[google_search],
)
