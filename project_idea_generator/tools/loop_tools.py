from google.adk.tools.tool_context import ToolContext


# Tool used by `critic_agent` to approve the candidate ideas and break out of
# `refinement_loop` early by setting `tool_context.actions.escalate = True`.
def approve_ideas(tool_context: ToolContext) -> str:
    """Call this tool ONLY when all 3 candidate ideas match the user's interests and fit a weekend scope."""
    tool_context.actions.escalate = True
    return "Ideas approved. Exiting refinement loop."