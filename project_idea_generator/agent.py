from pathlib import Path

from google.adk.agents import LlmAgent, LoopAgent, SequentialAgent
from google.adk.skills import load_skill_from_dir
from google.adk.tools.skill_toolset import SkillToolset

from .guardrails import enforce_guardrails, validate_output_path
from .model_configs import COMPACT_CONFIG, DETAILED_CONFIG
from .tools.file_writer import save_plan_to_markdown
from .tools.loop_tools import approve_ideas

MODEL = "gemini-3.5-flash-lite"

# Load the IT infrastructure scoping skill from the repo's skills/ directory
SKILL_DIR = Path(__file__).resolve().parent / "skills" / "infra-project-scoping"
infra_scoping_skill = load_skill_from_dir(SKILL_DIR)
infra_skill_toolset = SkillToolset(skills=[infra_scoping_skill])


# 1. Profiler Agent: Reads the conversation and summarizes the user's interests,
#    IT infrastructure skills, and time budget into `user_profile` (uses compact config + guardrails).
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
    generate_content_config=COMPACT_CONFIG,
    before_model_callback=enforce_guardrails,
    output_key="user_profile",
)

# 2. Brainstormer Agent: Generates 3 budget-friendly IT infrastructure project ideas from
#    `user_profile`, or revises them using `critique_feedback` on later loop iterations.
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
    generate_content_config=DETAILED_CONFIG,
    before_model_callback=enforce_guardrails,
    output_key="candidate_ideas",
)

# 3. Critic Agent: Checks whether all 3 ideas match the user's profile and time budget.
#    Calls `approve_ideas` to exit the loop if they pass, or writes feedback if any fail.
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
    generate_content_config=COMPACT_CONFIG,
    before_model_callback=enforce_guardrails,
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

# 5. Planner Agent: Ranks the final 3 ideas by fit and turns the #1 pick into a
#    4-step weekend MVP checklist (with guardrails and output-path validation for file tools).
planner_agent = LlmAgent(
    name="planner_agent",
    model=MODEL,
    description="Ranks approved ideas, applies the infra-project-scoping skill, and saves a weekend MVP build plan.",
    instruction="""
    Using the approved ideas and user profile:
    Profile: {user_profile}
    Ideas: {candidate_ideas}

    1. Load the `infra-project-scoping` skill and its `assets/mvp_plan_template.md` resource.
    2. Rank the 3 ideas and build the 4-step weekend MVP checklist following the skill's rules and template.
    3. Save the completed Markdown document using `save_plan_to_markdown` with a descriptive lowercase `.md` filename.
    4. Present the final plan to the user and confirm the saved file path.
    """,
    tools=[infra_skill_toolset, save_plan_to_markdown],
    generate_content_config=DETAILED_CONFIG,
    before_model_callback=enforce_guardrails,
    before_tool_callback=validate_output_path,
)


# 6. Idea Pipeline: Orchestrates the end-to-end workflow in order:
#    profile the user -> refine ideas in a loop -> produce the final MVP plan.
idea_pipeline = SequentialAgent(
    name="idea_pipeline",
    description="Profiles the user, runs the brainstorm/critic refinement loop, and outputs a final MVP plan.",
    sub_agents=[profiler_agent, refinement_loop, planner_agent],
)

# 7. Root / Greeter Agent: Entry point for the conversation. Welcomes the user,
#    enforces the IT infrastructure topic boundary, and hands off to `idea_pipeline`.
root_agent = LlmAgent(
    name="greeter_agent",
    model=MODEL,
    description="Greets the user, gathers IT infrastructure interests, and delegates to idea_pipeline.",
    instruction="""
        You are a specialized assistant that ONLY generates IT infrastructure project ideas
        (cloud, networking, servers, virtualization, Linux/Windows admin, monitoring, IaC, home labs, or security).

        - STRICT SCOPE RULE: If the user asks you to solve an unrelated task (such as repairing a household
        appliance, cooking recipes, medical advice, or general trivia), politely decline in one sentence
        and state that you only help plan IT infrastructure projects. Do NOT transfer to `idea_pipeline`.
        (Note: Personal hobbies ARE welcome when shared as themes to inspire an IT infrastructure lab or automation project.)
        - ON GREETING OR MISSING INFO: Welcome the user briefly and explicitly ask for all three items:
        1. Personal hobbies or interests (used as project themes)
        2. IT infrastructure skills, platforms, or tools they know or want to practice
        3. Available time budget (e.g., one weekend, a few evenings)
        - DELEGATION RULE: Once the user shares at least their IT infrastructure skills/tools (and any hobbies or time budget),
        immediately transfer to `idea_pipeline`. Do not generate project ideas yourself.
    """,
    generate_content_config=COMPACT_CONFIG,
    before_model_callback=enforce_guardrails,
    sub_agents=[idea_pipeline],
)