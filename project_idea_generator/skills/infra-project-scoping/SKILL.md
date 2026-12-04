---
name: infra-project-scoping
description: Scopes, ranks, and formats IT infrastructure lab and automation project ideas into lean, zero-waste weekend MVP build plans.
---

# IT Infrastructure Project Scoping Standards

Apply these rules whenever ranking candidate ideas and writing the final weekend MVP build plan:

## 1. Architectural Restraint (Lean MVP Rules)
- **Zero-cost / free-tier first:** Prefer local containers, Linux VMs, Terraform local/free-tier providers, or existing home-lab hardware over paid cloud resources. If cloud resources are required, explicitly enforce teardown steps (`terraform destroy` or resource-group deletion) in Step 4.
- **Security boundaries by default:** Never hardcode credentials, API keys, or static secrets in scripts—specify environment variables, local secret managers (e.g., Bitwarden Secrets Manager / CLI), or managed identities.
- **Single-responsibility MVP:** Strip out secondary features (custom web UIs, multi-region HA, complex CI/CD) unless they are the core learning goal.

## 2. Ranking Criteria
Score each of the 3 candidate ideas against:
1. **Profile alignment:** Combines the user's stated hobby/theme with their target infrastructure tools.
2. **Weekend feasibility:** Can reach a working, verifiable proof-of-concept in 8–12 hours.
3. **Portfolio / operational value:** Produces reproducible Infrastructure-as-Code, runbooks, or observability configs rather than throwaway click-ops.

## 3. Output Formatting
Load `assets/mvp_plan_template.md` using `load_skill_resource` and structure the final Markdown plan to match its sections before calling `save_plan_to_markdown`.