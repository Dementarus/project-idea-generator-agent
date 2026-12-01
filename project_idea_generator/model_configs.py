from google.genai import types

# Shared strict safety settings applied to all agents (blocks low-and-above harm levels).
BASE_SAFETY_SETTINGS = [
    types.SafetySetting(
        category=types.HarmCategory.HARM_CATEGORY_HARASSMENT,
        threshold=types.HarmBlockThreshold.BLOCK_LOW_AND_ABOVE,
    ),
    types.SafetySetting(
        category=types.HarmCategory.HARM_CATEGORY_HATE_SPEECH,
        threshold=types.HarmBlockThreshold.BLOCK_LOW_AND_ABOVE,
    ),
    types.SafetySetting(
        category=types.HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT,
        threshold=types.HarmBlockThreshold.BLOCK_LOW_AND_ABOVE,
    ),
    types.SafetySetting(
        category=types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
        threshold=types.HarmBlockThreshold.BLOCK_LOW_AND_ABOVE,
    ),
]

# Compact config (300-token cap, low thinking): used for short, structured tasks
# like greeting/routing, profiling, and critiquing.
COMPACT_CONFIG = types.GenerateContentConfig(
    max_output_tokens=300,
    thinking_config=types.ThinkingConfig(
        thinking_level="LOW",
    ),
    safety_settings=BASE_SAFETY_SETTINGS,
)

# Detailed config (900-token cap, low thinking): used for longer responses
# like brainstorming 3 full project ideas and writing the MVP build checklist.
DETAILED_CONFIG = types.GenerateContentConfig(
    max_output_tokens=900,
    thinking_config=types.ThinkingConfig(
        thinking_level="LOW",
    ),
    safety_settings=BASE_SAFETY_SETTINGS,
)