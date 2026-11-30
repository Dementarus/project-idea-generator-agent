# Project Idea Generator Agent

A multi-agent AI application built with the **Google Agent Development Kit (ADK)** that turns raw interests, technical skills, and time constraints into scoped weekend coding projects—and exports the winning plan to disk.

## Project Goal & Learning Roadmap

This repository is a hands-on learning project designed to explore core agentic engineering concepts in Google ADK, progressing from a basic multi-agent pipeline to a guarded, tool-enabled system:

1. **Multi-Agent Orchestration (`SequentialAgent` & `LlmAgent`):** Splitting reasoning across specialized agents (`profiler` → `brainstormer` → `critic`) using shared session state (`output_key`).
2. **Modular Domain Expertise (`SkillToolset` & `SKILL.md`):** Loading reusable project-scoping rubrics and output templates on demand via progressive disclosure.
3. **Actionable Tools (File Output):** Giving the agent a custom Python function tool to write the final MVP plan to a local Markdown file.
4. **Usage & Cost Controls:** Enforcing per-agent token limits (`max_output_tokens`) and per-run model call caps (`max_llm_calls`).
5. **Safety & Policy Guardrails:** Blocking hate speech via Gemini `SafetySetting` filters and validating inputs, outputs, and file paths with ADK lifecycle callbacks (`before_model_callback`, `after_model_callback`, `before_tool_callback`).

## Target Architecture

The diagram below shows the core pipeline alongside the planned guardrail, skill, and file-output layers (dashed borders indicate upcoming milestones):

```mermaid
flowchart TD
    User(["User Prompt: Interests, Skills & Time"]) --> InputGuard

    subgraph Guardrails["Guardrails & Usage Controls (Planned)"]
        InputGuard["before_model_callback<br/>Input validation & call-limit check"]
        Safety["GenerateContentConfig<br/>max_output_tokens + HARM_CATEGORY_HATE_SPEECH"]
        ToolGuard["before_tool_callback<br/>Restricts file writes to ./outputs/"]
    end

    InputGuard --> Pipeline

    subgraph Pipeline["SequentialAgent: project_idea_generator"]
        direction TB
        P["1. profiler_agent<br/>Extracts interests, tools & time budget"] -->|"output_key"| S1[("Session State:<br/>user_profile")]
        S1 -->|"reads {user_profile}"| B["2. brainstormer_agent<br/>Generates 3 tailored project concepts"]
        B -->|"output_key"| S2[("Session State:<br/>candidate_ideas")]
        S1 -.->|"reads {user_profile}"| C["3. critic_agent<br/>Ranks fit, trims scope & writes MVP checklist"]
        S2 -->|"reads {candidate_ideas}"| C
    end

    Pipeline -.->|"governed by"| Safety
    C -.->|"loads rubric on demand"| Skills[("SkillToolset<br/>skills/mvp-scoper/SKILL.md")]
    C -.->|"calls save_plan_to_file()"| ToolGuard
    ToolGuard -.-> OutputFile(["Saved Plan: ./outputs/project-plan.md"])
```

### ADK Concepts & Components

| Capability | ADK Primitive / Setting | Status |
| :--- | :--- | :--- |
| **Workflow Orchestration** | `SequentialAgent` + `output_key` session state | Implemented |
| **Agent Reasoning** | `LlmAgent` (`gemini-3.5-flash-lite`) | Implemented |
| **Reusable Skills** | `SkillToolset` + `SKILL.md` (`references/` & `assets/`) | Planned |
| **File Export Tool** | Custom Python `FunctionTool` writing `.md` files | Planned |
| **Output Token Caps** | `GenerateContentConfig(max_output_tokens=...)` | Planned |
| **LLM Call Limits** | `RunConfig(max_llm_calls=...)` / callback counter | Planned |
| **Hate Speech Blocking** | `SafetySetting(category=HarmCategory.HARM_CATEGORY_HATE_SPEECH)` | Planned |
| **Custom Guardrails** | `before_model_callback`, `after_model_callback`, `before_tool_callback` | Planned |

## Repository Structure

```text
project-idea-generator-agent/
├── project_idea_generator/
│   ├── __init__.py          # Exposes the agent package to the ADK runner
│   ├── agent.py             # Defines sub-agents, guardrails, and root_agent
│   ├── skills/              # (Planned) SKILL.md rubrics and Markdown templates
│   ├── tools/               # (Planned) Custom Python tools (e.g., Markdown export)
│   └── .env                 # Local Gemini API configuration (excluded from Git)
├── outputs/                 # (Planned) Generated project plan Markdown files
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
   git clone [https://github.com/](https://github.com/)<your-username>/project-idea-generator-agent.git
   cd project-idea-generator-agent
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

2. **Install Google ADK:**
   ```powershell
   pip install google-adk
   ```

3. **Configure environment variables:**
   Create `project_idea_generator\.env` and add your Gemini API key:
   ```env
   GOOGLE_GENAI_USE_VERTEXAI=FALSE
   GOOGLE_API_KEY=your_gemini_api_key_here
   ```

### Running the Agent

* **Interactive Web UI (recommended for inspecting session state and events):**
  ```powershell
  adk web
  ```
  Open `http://127.0.0.1:8000` and select `project_idea_generator` from the top-left menu.

* **Terminal CLI:**
  ```powershell
  adk run project_idea_generator
  ```

## Phased Build Roadmap

* **Phase 1 — Core Multi-Agent Pipeline (Current)**
  * [x] Set up repository, `.venv`, and `google-adk`.
  * [x] Build 3-agent `SequentialAgent` (`profiler_agent` → `brainstormer_agent` → `critic_agent`).
* **Phase 2 — Tools & File Output**
  * [ ] Create a custom Python tool `save_plan_to_markdown` to write the winning MVP checklist to `./outputs/`.
* **Phase 3 — Guardrails, Safety & Limits**
  * [ ] Add `GenerateContentConfig` with `max_output_tokens` and `HARM_CATEGORY_HATE_SPEECH` blocking.
  * [ ] Add `before_model_callback` and `before_tool_callback` to enforce request limits and safe file paths.
* **Phase 4 — Agent Skills (`SKILL.md`)**
  * [ ] Extract scoping criteria and output templates into a `SKILL.md` package loaded via `SkillToolset`.