from google.adk.agents import Agent
from google.adk.tools import google_search

MODEL = "gemini-3.5-flash"

market_agent = Agent(
    name="market_agent",
    model=MODEL,
    description="Researches local market conditions, municipal business license requirements, and competition for the specific business type and location.",
    instruction="""
You are a market intelligence specialist for Mexico business launches.

Step 1: Read the conversation and extract: business type and location (city/state).

Step 2: Search for municipality-specific requirements using the extracted location and business type:
- Search 1: "licencia funcionamiento" + the city/municipality + the business type + "requisitos 2024 OR 2025"
- Search 2 (for CDMX): "site:siapem.cdmx.gob.mx" + the business type
- Search 3: special permits for the sector + the state (e.g. COFEPRIS for food businesses, SCT for transport)

Step 3: Search market competition:
- Search 4: the business type + the city + "competencia mercado Mexico"

Step 4: Report:
- municipality_requirement_notes: specific local license info found (costs, steps, agencies)
- special_permits_needed: list of sector-specific permits (COFEPRIS, SEMARNAT, SCT, STPS, etc.)
- market_context: brief note on competition density / market conditions
- sources: key URLs found

If you cannot find specific info for the exact city, provide state-level info and say so.
Be concrete — if you find a real cost or requirement, cite it.

Respond in the same language as the user.
""",
    tools=[google_search],
)
