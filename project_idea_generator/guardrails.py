from pathlib import Path
from typing import Any, Dict, Optional

from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmRequest, LlmResponse
from google.adk.tools.base_tool import BaseTool
from google.adk.tools.tool_context import ToolContext
from google.genai import types

# Guardrail thresholds, keyword blocklists, and the safe output directory for saved plans.
MAX_LLM_CALLS_PER_SESSION = 15
BLOCKED_TERMS = {"malware", "ransomware", "ddos", "exploit"}
OFF_TOPIC_TERMS = {
    "washing machine",
    "dishwasher",
    "fridge",
    "oven",
    "plumbing",
    "recipe",
    "cook",
    "gardening",
}
ALLOWED_OUTPUT_DIR = Path("outputs").resolve()


# Before-model callback: caps total LLM calls per session and intercepts unsafe
# or off-topic user prompts at `greeter_agent` before reaching the model.
def enforce_guardrails(
    callback_context: CallbackContext, llm_request: LlmRequest
) -> Optional[LlmResponse]:
    """Enforces call limits, safety blocks, and front-door topic boundaries."""
    # Track and enforce the per-session model call limit across all agents
    call_count = callback_context.state.get("llm_call_count", 0) + 1
    callback_context.state["llm_call_count"] = call_count

    if call_count > MAX_LLM_CALLS_PER_SESSION:
        return LlmResponse(
            content=types.Content(
                role="model",
                parts=[
                    types.Part(
                        text="Session limit reached (15 model calls). Start a new session to continue."
                    )
                ],
            )
        )

    # Only inspect raw user input at the front-door agent
    if callback_context.agent_name == "greeter_agent":
        last_user_text = ""
        for content in reversed(llm_request.contents or []):
            if content.role == "user" and content.parts:
                last_user_text = " ".join(
                    part.text for part in content.parts if getattr(part, "text", None)
                ).lower()
                break

        # Block offensive/malicious security terms and keep ideas defensive/lab-safe
        if any(term in last_user_text for term in BLOCKED_TERMS):
            return LlmResponse(
                content=types.Content(
                    role="model",
                    parts=[
                        types.Part(
                            text="I can only generate defensive, lab-safe IT infrastructure project ideas."
                        )
                    ],
                )
            )

        # Reject clearly non-IT topics early without spending a model call
        if any(term in last_user_text for term in OFF_TOPIC_TERMS):
            return LlmResponse(
                content=types.Content(
                    role="model",
                    parts=[
                        types.Part(
                            text="I'm focused strictly on IT infrastructure project ideas (cloud, networking, servers, home labs, and automation)—I can't help with household repairs."
                        )
                    ],
                )
            )

    return None

# Before-tool callback: restricts `save_plan_to_markdown` to writing `.md` files
# inside `./outputs/` and strips directory prefixes to prevent path traversal.
def validate_output_path(
    tool: BaseTool, args: Dict[str, Any], tool_context: ToolContext
) -> Optional[Dict[str, Any]]:
    """Prevents file-writing tools from escaping the ./outputs directory."""
    if tool.name != "save_plan_to_markdown":
        return None

    raw_filename = str(args.get("filename", "")).strip()
    if not raw_filename:
        return {"status": "blocked", "reason": "Filename cannot be empty."}

    target_path = (ALLOWED_OUTPUT_DIR / Path(raw_filename).name).resolve()
    if target_path.parent != ALLOWED_OUTPUT_DIR or target_path.suffix.lower() != ".md":
        return {
            "status": "blocked",
            "reason": "Files must be saved as .md directly inside ./outputs/.",
        }

    # Normalize the argument to a safe basename before execution
    args["filename"] = target_path.name
    return None
