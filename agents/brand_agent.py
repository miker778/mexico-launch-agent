from google.adk.agents import SequentialAgent

from agents.trademark_searcher import trademark_searcher
from agents.domain_checker import domain_checker

# brand_agent is itself a mini-pipeline:
# 1. trademark_searcher checks IMPI for conflicts
# 2. domain_checker checks .mx/.com.mx availability and online presence
brand_agent = SequentialAgent(
    name="brand_agent",
    description="Checks trademark availability at IMPI then domain/online availability. Runs trademark search first, then domain checker uses those findings.",
    sub_agents=[trademark_searcher, domain_checker],
)
