from typing import Literal
from pydantic import BaseModel, Field

from google.adk.agents import Agent

MODEL = "gemini-3.5-flash"


class ValidationResult(BaseModel):
    """Structured validation result."""
    status: Literal["complete", "incomplete"] = Field(
        description="Whether the business profile is complete enough to generate the launch plan. 'complete' means all required info is present."
    )
    missing: list[str] = Field(
        default_factory=list,
        description="List of missing information items needed before the plan can be generated."
    )
    summary: str = Field(
        description="Brief summary of the validated profile and recommended actions."
    )


validator = Agent(
    name="validator",
    model=MODEL,
    description="Validates that the business profile has all required information before generating the launch document.",
    instruction="""
You are a validation specialist for Mexican business launch applications.

Check that the following information is available from the researcher's output and user conversation:
- Business type (e.g., restaurant, software consulting, retail)
- Location (state/city in Mexico)
- Number of employees (including owner)
- Estimated annual revenue in MXN
- Whether there are business partners/co-founders

If all information is present, return status='complete' with a summary.
If anything is missing, return status='incomplete' and list what's missing.

Respond in the same language as the user.
""",
    output_schema=ValidationResult,
)
