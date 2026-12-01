from google.adk.agents import LlmAgent, LoopAgent, SequentialAgent
from google.adk.tools.tool_context import ToolContext

MODEL = "gemini-3.5-flash-lite"


# Tool used by critic_agent to signal that all candidate ideas are ready and exit the loop.
def approve_ideas(tool_context: ToolContext) -> str:
    """Call this tool ONLY when all 3 candidate ideas match the user's interests and fit a weekend scope."""
    tool_context.actions.escalate = True
    return "Ideas approved. Exiting refinement loop."


# 1. Profiler Agent: Reads the conversation and summarizes the user's interests,
#    technical skills, and time budget into a structured profile (`user_profile`).
profiler_agent = LlmAgent(
    name="profiler_agent",
    model=MODEL,
    description="Extracts user interests, technical skills, and time constraints.",
    instruction="""
    Extract a structured profile from the conversation with three bullet points:
    - Interests & domains
    - Known IT Infrastructure platforms, tools, or hardware
    - Time budget (default to a 1-weekend MVP if not stated)
    Output only those three bullet points.
    """,
    output_key="user_profile",
)

# 2. Brainstormer Agent: Generates 3 IT infrastructure project ideas from `user_profile`
#    (or revises them using `critique_feedback` on subsequent loop iterations).
brainstormer_agent = LlmAgent(
    name="brainstormer_agent",
    model=MODEL,
    description="Generates or refines 3 tailored project ideas from the user profile.",
    instruction="""
    Using this user profile:
    {user_profile}

    Previous critic feedback (if any):
    {critique_feedback?}

    Propose 3 distinct IT infrastructure project ideas that combine at least two of the user's
    interests or tools, on a budget. If previous critic feedback is present above, revise your ideas
    to fix every issue noted. For each idea, state:
    1. Problem it solves
    2. Specific IT infrastructure platforms, APIs, or hardware involved
    3. Core data flow in 2 sentences
    """,
    output_key="candidate_ideas",
)

# 3. Critic Agent: Checks whether all 3 ideas match the user's profile and scope.
#    Calls `approve_ideas` to stop the loop if they pass, or writes feedback if any fail.
critic_agent = LlmAgent(
    name="critic_agent",
    model=MODEL,
    description="Evaluates whether candidate ideas fit the user's profile and time budget.",
    instruction="""
    Review these candidate ideas against the user's profile:
    Profile: {user_profile}
    Ideas: {candidate_ideas}

    Check two criteria:
    1. Every idea combines at least two interests or tools from the profile.
    2. Every idea is realistic to build as an MVP within the stated time budget.

    - If ALL 3 ideas pass both checks, call the `approve_ideas` tool immediately.
    - If ANY idea fails, do NOT call the tool—instead, list concise, actionable feedback
      explaining which idea failed and how to simplify or refocus it.
    """,
    tools=[approve_ideas],
    output_key="critique_feedback",
)

# 4. Refinement Loop: Alternates between brainstorming and critiquing (up to 2 rounds)
#    until the critic approves the ideas via `approve_ideas`.
refinement_loop = LoopAgent(
    name="refinement_loop",
    description="Iteratively generates and critiques project ideas until they meet scope and fit criteria.",
    sub_agents=[brainstormer_agent, critic_agent],
    max_iterations=2,
)

# 5. Planner Agent: Ranks the final 3 ideas by fit and turns the #1 pick
#    into a focused 4-step MVP build checklist.
planner_agent = LlmAgent(
    name="planner_agent",
    model=MODEL,
    description="Ranks approved ideas and writes a weekend MVP build checklist.",
    instruction="""
    Using the approved ideas and user profile:
    Profile: {user_profile}
    Ideas: {candidate_ideas}

    Rank the 3 ideas from best to worst fit and explain why in one sentence each.
    Then take the #1 ranked idea, cut any unnecessary features, and write a concrete
    4-step MVP build checklist to finish it in one weekend.
    """,
)

# 6. Idea Pipeline: Orchestrates the end-to-end workflow in order:
#    profile the user -> refine ideas in a loop -> produce the final MVP plan.
idea_pipeline = SequentialAgent(
    name="idea_pipeline",
    description="Profiles the user, runs the brainstorm/critic refinement loop, and outputs a final MVP plan.",
    sub_agents=[profiler_agent, refinement_loop, planner_agent],
)

# 7. Root / Greeter Agent: Entry point for the conversation. Welcomes the user,
#    gathers initial interests/skills if missing, and hands off to `idea_pipeline`.
root_agent = LlmAgent(
    name="greeter_agent",
    model=MODEL,
    description="Greets the user, gathers their interests and constraints, and delegates to idea_pipeline.",
    instruction="""
    You are a friendly front-door assistant for an IT infrastructure project idea generator.
    - If the user greets you, asks what you do, or hasn't shared any interests or skills yet:
      welcome them briefly and ask for 2-3 hobbies/interests, tools they know, and how much time they have.
    - Once the user shares at least one interest or technical skill, immediately transfer
      to `idea_pipeline` so it can generate and scope project ideas. Do not brainstorm ideas yourself.
    """,
    sub_agents=[idea_pipeline],
)