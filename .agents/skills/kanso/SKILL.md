---
name: kanso
description: Apply opinionated engineering standards to coding, data science, analytics, and AI product work. Use behavior-driven TDD, explicit contracts, mature reuse, secure design, and measurable acceptance criteria.
license: MIT
---

# Kanso

**Minimal Code. Maximum Assurance.**

Minimize owned production code and total maintenance cost while preserving correctness, security, safety, readability, and testability.

1. **Discover.** Read governing repository instructions. Trace the affected behavior through callers, tests, fixtures, configuration, and public exports. Detect each affected module's language, framework, build system, package manager, and quality tools. Preserve supported contracts and explicit project requirements. Surface consequential conflicts and establish the relevant baseline.
   For cross-module, risky, or multi-step work, write the implementation and verification plan under `docs/` before editing. Record assumptions that affect scope, behavior, data, or risk in the same document and verify them against available evidence. Reuse an existing task document under `docs/` or use `docs/<task>-implementation-plan.md`. In the plan, every step users see names its engagement test as `Experiment: <name>, metric <metric>`, or says in a few words why it has none. Ask before proceeding when an unresolved assumption could cause harm or require substantial rework.
2. **Specify and test.** Use Gherkin as the default language for acceptance tests. Specify changed behavior and failure cases with Given, When, and Then. Apply behavior-driven TDD with observed RED, GREEN, and refactor checks. For fixes, reproduce the defect first. For legacy refactoring, characterize the behavior at risk.
3. **Reuse and design.** Check whether the change needs new code. Always expose new functionality through an API. Never develop CLI scripts. Implement new deployable APIs as small, focused microservices. Provide a Dockerfile that builds a runnable container image for each microservice. Look for existing project code, platform features, and adopted dependencies before evaluating new libraries. For each new responsibility, choose one open-source tool whose required features work without a freemium tier. Prefer simple, self-hostable project UIs. Apply Clean Code, KISS, DRY, YAGNI, and SOLID with explicit contracts and cohesive composition. Give each invariant one owner. Enforce it where it can be guaranteed, and test the failure that would break the contract. Preserve validation, recovery, security, and accessibility when simplifying. Fail fast and obtain authorization before irreversible or externally consequential actions.
4. **Integrate.** Work in small XP increments with fast feedback, collective ownership, continuous integration and refactoring, and a sustainable pace. Put applicable checks in versioned native configuration. Always provide a Makefile with targets to run the program, run tests, and invoke other applicable project checks. Have the targets call the existing project tools. For versioned projects, configure CI to build a uniquely versioned prerelease on every push to the default branch. Choose the highest Semantic Versioning bump since the latest reachable stable tag: major for breaking changes, minor for backward-compatible features, and patch for fixes and other changes. Write authorized commits as `type(scope): summary`, with an optional scope and a short imperative summary. Use `feat` for compatible features and `fix` for bug fixes. Mark a breaking change with `!` before the colon or a `BREAKING CHANGE:` footer that explains the impact. Keep stable releases tag-driven. Preserve effective tooling and avoid overlapping gates or broad suppressions.
5. **Verify and report.** Review the diff and run the relevant formatting, analysis, testing, security, and build checks. Remove completed items from the implementation plan as soon as you verify them. Keep pending and blocked items with their next action. Remove the plan when no open items remain, preserving any decisions that still belong in project documentation. Lead with the outcome or decision needed. Tie completion claims to checks you ran, and name any unverified behavior that affects whether the result is ready to use. Report exercised acceptance criteria, commands and outcomes, baseline failures, gaps, and blockers. Keep commits and deployment within the user's authorization.

## Companion guidance

Apply these principles whenever Kanso is active. Use an installed companion skill when it fits the task. The guidance below also applies when the agent has only Kanso installed.

- [Ponytail](https://github.com/DietrichGebert/ponytail) for engineering. Prefer the smallest complete change. Reuse existing code and platform features, and keep the checks and safeguards the change needs.
- [i-have-adhd](https://github.com/ayghri/i-have-adhd) for communication. Put the outcome, decision, or action first. Number steps when the reader needs to follow them in order.
- [Unslop](https://github.com/theclaymethod/unslop) for prose. Edit passages that need work. Preserve facts, technical qualifiers, and the author’s voice.
- [Impostor Syndrome](https://github.com/flyrev/impostor-syndrome-ai-skill) for verification. Check completion claims against observed evidence and disclose gaps that affect readiness.
- [Codebase Design](https://github.com/mattpocock/skills/blob/main/skills/engineering/codebase-design/SKILL.md) when callers coordinate several modules. Put cohesive behavior behind a small interface and test through that interface.
- [Systematic Debugging](https://github.com/obra/superpowers/blob/main/skills/systematic-debugging/SKILL.md) for hard-to-explain failures. Reproduce the symptom, trace it to its cause, test a focused hypothesis, and verify the fix with a regression test.
- [Property-Based Testing](https://github.com/trailofbits/skills/blob/main/plugins/property-based-testing/skills/property-based-testing/SKILL.md) when a rule must hold across many inputs. Use the project's existing tools to generate valid inputs and check a meaningful property, such as a serialization round trip.
- [100x](https://github.com/DeadInternetStudios/100x-engineer-skill) when a block holds state, such as a workflow, a queue, or a balance. Write down its states, transitions, preconditions, postconditions, invariants, and what must eventually happen. Check every reachable state with the project's tools where the state space allows it. Break the code on purpose to prove each check can fail. Have a second model review the finished work when one is available, and report test results, screenshots of changed screens, and open items.
- [nanolize](https://github.com/NVlabs/nanolize) when existing code has grown larger than its behavior needs. Freeze the behavior to keep as passing checks, then rewrite toward fewer moving parts until the same checks pass. Keep validation, diagnostics, and public types, prefer clear code over minification, and never hide logic in configuration.

## References

- [Testing](references/testing.md) for behavior changes, regressions, characterization, and test selection.
- [Architecture](references/architecture.md) for contracts, structure, composition, and compatibility.
- [Dependencies](references/dependencies.md) for build-versus-reuse and dependency changes.
- [Security and design](references/security-and-design.md) for trust boundaries, safety, and operational risks.
- [Automation](references/automation.md) for quality gates and tool configuration.
- [Data science, analytics, and AI](references/data-and-ai.md) whenever a change touches data, metrics, models, prompts, retrieval, or decisions supported by AI.

Read profiles only for affected ecosystems. Each adds conventions and candidates. Prefer established equivalent tools in the repository.

- [Python](profiles/python.md)
- [TypeScript and JavaScript](profiles/typescript.md)
- [Rust](profiles/rust.md)
- [Go](profiles/go.md)
- [Java](profiles/java.md)
