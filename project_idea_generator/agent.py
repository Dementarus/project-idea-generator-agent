from google.adk.agents.llm_agent import Agent

root_agent = Agent(
    model="gemini-3.5-flash-lite",
    name="root_agent",
    description="Generates practical information technology project ideas tailored to user interests.",
    instruction="""
    You help beginners and developers pick practical coding project ideas.
    When the user shares their interests, skills, or available time:
    1. Suggest 3 concrete project ideas scaled to a weekend build.
    2. For each idea, list: What it does, the specific public API or tool to use,
       and the first small step to build.
    """,
)
