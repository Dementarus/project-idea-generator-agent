# IT Infrastructure Project Idea Generator Agent

A multi-agent AI application built with the **Google Agent Development Kit (ADK)** that turns personal hobbies, known IT infrastructure platforms/tools, and time constraints into budget-friendly, scoped weekend lab or automation projects—and exports the winning plan to disk.

## Project Goal & Learning Roadmap

This repository is a hands-on learning project designed to explore core agentic engineering concepts in Google ADK, progressing from a multi-agent orchestration pipeline to a guarded, skill-driven, tool-enabled system:

1. **Conversational Routing (`LlmAgent` + `transfer_to_agent`):** Using a front-door `greeter_agent` to gather hobbies, IT infrastructure skills, and time constraints—and reject off-topic requests—before delegating execution to a backend workflow.
2. **Deterministic & Iterative Orchestration (`SequentialAgent` & `LoopAgent`):** Combining a linear pipeline (`profiler` → `refinement_loop` → `planner`) with a bounded critique-and-revise loop (`max_iterations=2`) exited via `tool_context.actions.escalate = True`.
3. **Shared Session State (`output_key` & Optional State `{var?}`):** Passing structured intermediate outputs (`user_profile`, `candidate_ideas`, `critique_feedback?`) across agents.
4. **Actionable Tools (File Output):** Giving `planner_agent` a custom Python function tool (`save_plan_to_markdown`) to write the final MVP plan to a local Markdown file.
5. **Usage & Cost Controls:** Enforcing per-agent token limits (`max_output_tokens`), low thinking budgets (`thinking_level="LOW"`), and per-session model call caps (`MAX_LLM_CALLS_PER_SESSION`).
6. **Safety & Policy Guardrails:** Blocking harmful content across all four Gemini `HarmCategory` filters (`BLOCK_LOW_AND_ABOVE`) and validating inputs, scope boundaries, and file paths with ADK lifecycle callbacks (`before_model_callback`, `before_tool_callback`).
7. **Modular Domain Expertise (`SkillToolset` & `SKILL.md`):** Loading reusable IT infrastructure scoping rubrics and Markdown templates on demand via progressive disclosure.

## Architecture

The diagram below shows the implemented multi-agent workflow alongside the guardrail, skill, and file-output layers:

```mermaid
flowchart TD
    User(["User Prompt: Hobbies, Infra Stack & Time"]) --> InputGuard

    subgraph Guardrails["Guardrails & Usage Controls (guardrails.py & model_configs.py)"]
        InputGuard["before_model_callback: enforce_guardrails()<br/>Session call cap, blocked terms & off-topic check"]
        Safety["GenerateContentConfig<br/>COMPACT (300) / DETAILED (900) + thinking_level=LOW + SafetySettings"]
        ToolGuard["before_tool_callback: validate_output_path()<br/>Blocks traversal & enforces .md inside ./outputs/"]
    end

    InputGuard --> Greeter["root_agent: greeter_agent<br/>Welcomes user, enforces IT infra scope & gathers inputs"]
    Greeter -->|"asks clarifying questions / declines off-topic"| User
    Greeter -->|"transfer_to_agent"| Pipeline

    subgraph Pipeline["SequentialAgent: idea_pipeline"]
        direction TB
        P["1. profiler_agent<br/>Extracts domains, infra platforms & time budget"] -->|"output_key"| S1[("Session State:<br/>user_profile")]

        subgraph Loop["2. LoopAgent: refinement_loop (max_iterations=2)"]
            direction TB
            B["brainstormer_agent<br/>Generates/refines 3 budget IT infra ideas"] -->|"output_key"| S2[("Session State:<br/>candidate_ideas")]
            S2 -->|"reads {candidate_ideas}"| C["critic_agent<br/>Checks profile fit & weekend scope"]
            C -->|"fails check: output_key"| S3[("Session State:<br/>critique_feedback?")]
            S3 -.->|"reads {critique_feedback?}"| B
            C -->|"passes check: approve_ideas()"| Exit(["escalate = True<br/>Exit Loop"])
        end

        S1 -->|"reads {user_profile}"| B
        S1 -.->|"reads {user_profile}"| C

        Exit --> PL["3. planner_agent<br/>Ranks fit, trims scope & writes 4-step MVP checklist"]
        S1 -.->|"reads {user_profile}"| PL
        S2 -.->|"reads {candidate_ideas}"| PL
    end

    Pipeline -->|"governed by"| Safety
    PL -->|"loads rubric & template on demand"| Skills[("SkillToolset<br/>skills/infra-project-scoping/SKILL.md")]
    PL -->|"calls save_plan_to_markdown()"| ToolGuard
    ToolGuard --> OutputFile(["Saved Plan: ./outputs/<project-plan>.md"])
```

### Agent & Tool Roles

| Component | Type | Responsibility | State / Action |
| :--- | :--- | :--- | :--- |
| **`greeter_agent`** (`root_agent`) | `LlmAgent` | Conversational entry point; enforces IT infrastructure scope, asks for hobbies/skills/time, and delegates once ready. | Transfers to `idea_pipeline` |
| **`idea_pipeline`** | `SequentialAgent` | Orchestrates profiling, iterative refinement, and final MVP planning in sequence. | — |
| **`profiler_agent`** | `LlmAgent` | Extracts domains, known IT infrastructure platforms/tools/hardware, and time budget. | Writes `user_profile` |
| **`refinement_loop`** | `LoopAgent` | Runs `brainstormer_agent` and `critic_agent` up to 2 iterations until ideas pass review. | Exits on `escalate = True` |
| **`brainstormer_agent`** | `LlmAgent` | Proposes 3 budget-conscious IT infrastructure ideas combining user interests/tools. | Writes `candidate_ideas` |
| **`critic_agent`** | `LlmAgent` | Evaluates profile alignment and weekend feasibility; approves or emits revision notes. | Calls `approve_ideas` or writes `critique_feedback` |
| **`approve_ideas`** | Python `FunctionTool` | Sets `tool_context.actions.escalate = True` to exit `refinement_loop` early. | Loop termination signal |
| **`planner_agent`** | `LlmAgent` | Loads `infra-project-scoping` skill, ranks the 3 approved ideas, strips scope creep, and produces a 4-step MVP checklist. | Calls `save_plan_to_markdown` & outputs final plan |
| **`save_plan_to_markdown`** | Python `FunctionTool` | Writes the completed Markdown MVP plan to `./outputs/<filename>.md`. | Saved file path confirmation |
| **`infra-project-scoping`** | `SkillToolset` (`SKILL.md`) | Provides architectural restraint rules (free-tier/teardown, secret handling) and `assets/mvp_plan_template.md`. | Loaded on demand by `planner_agent` |

## Repository Structure

```text
project-idea-generator-agent/
├── project_idea_generator/
│   ├── __init__.py                        # Exposes the agent package to the ADK runner
│   ├── agent.py                           # Defines sub-agents, loop, SkillToolset, and root_agent
│   ├── guardrails.py                      # before_model_callback & before_tool_callback policies
│   ├── model_configs.py                   # Token caps, thinking_level="LOW", and SafetySettings
│   ├── skills/
│   │   └── infra-project-scoping/
│   │       ├── SKILL.md                   # IT infrastructure scoping rubric and rules
│   │       └── assets/
│   │           └── mvp_plan_template.md   # Standardized Markdown MVP checklist template
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── file_writer.py                 # save_plan_to_markdown tool
│   │   └── loop_tools.py                  # approve_ideas loop exit tool
│   ├── .env-example                       # Template environment variables committed to Git
│   └── .env                               # Local Gemini API configuration (excluded from Git)
├── outputs/                               # Generated project plan Markdown files (excluded from Git)
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites

* Python 3.11 or newer
* A Google AI Studio API key (`aistudio.google.com`)

### Local Setup (Windows PowerShell)

1. **Clone the repository and create a virtual environment:**
   ```powershell
   git clone https://github.com/Dementarus/project-idea-generator-agent.git
   cd project-idea-generator-agent
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

2. **Install Google ADK:**
   ```powershell
   pip install google-adk
   ```

3. **Configure environment variables:**
   Copy `.env-example` to `project_idea_generator\.env` and add your Gemini API key:
   ```env
   GOOGLE_GENAI_USE_VERTEXAI=FALSE
   GOOGLE_API_KEY=your_gemini_api_key_here
   ```

### Running the Agent

* **Interactive Web UI (recommended for inspecting session state, transfers, skill calls, and loop iterations):**
  ```powershell
  adk web
  ```
  Open `[http://127.0.0.1:8000](http://127.0.0.1:8000)` and select `project_idea_generator` from the top-left menu.

* **Terminal CLI:**
  ```powershell
  adk run project_idea_generator
  ```

## Phased Build Roadmap

* **Phase 1 — Conversational Routing & Iterative Multi-Agent Pipeline (Complete)**
  * [x] Set up repository, `.venv`, and `google-adk` using `gemini-3.5-flash-lite`.
  * [x] Add `greeter_agent` (`root_agent`) for conversational intake and delegation (`transfer_to_agent`).
  * [x] Build `idea_pipeline` (`SequentialAgent`) with `profiler_agent`, `refinement_loop` (`LoopAgent` + `approve_ideas` escalation), and `planner_agent`.
* **Phase 2 — Tools & File Output (Complete)**
  * [x] Create a custom Python tool `save_plan_to_markdown` in `tools/file_writer.py` for `planner_agent` to write the winning MVP checklist to `./outputs/`.
* **Phase 3 — Guardrails, Safety & Usage Limits (Complete)**
  * [x] Separate `model_configs.py` (`COMPACT_CONFIG`, `DETAILED_CONFIG`, `thinking_level="LOW"`, and `BLOCK_LOW_AND_ABOVE` `SafetySetting` filters across Harassment, Hate Speech, Sexually Explicit, and Dangerous Content).
  * [x] Separate `guardrails.py` with `enforce_guardrails` (`before_model_callback` for call limits, blocked terms, and front-door scope checks) and `validate_output_path` (`before_tool_callback` to restrict file writes to `.md` files inside `./outputs/`).
* **Phase 4 — Agent Skills (`SKILL.md`) (Complete)**
  * [x] Extract IT infrastructure scoping criteria and output templates into `project_idea_generator/skills/infra-project-scoping/` (`SKILL.md` + `assets/mvp_plan_template.md`) loaded via `SkillToolset`.
* **Phase 5 — Automated Testing & CI (Planned)**
  * [ ] Add offline `pytest` unit tests for `guardrails.py`, `file_writer.py`, and `SkillToolset` loading, plus a GitHub Actions PR workflow.