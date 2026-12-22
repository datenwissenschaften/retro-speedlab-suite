---
name: second-opinion
description: Ask Codex for a second opinion before a risky, irreversible or public step - an ops repair (any verb that changes a server), a release, a public post you write yourself, a DNS or certificate change, or a change to src/retrospeedlab/backend/maintainer/ or deploy/ops/. Use before acting; normal fixes need only CI.
---

# A second opinion from Codex

You decide alone, so a risky step gets one independent look first. Codex reads only what you give it and changes
nothing.

1. Write the question in a few lines: the step, the evidence (numbers, log lines, the diff), what could go wrong and
   the safer alternative you considered.
2. Ask, with the agent's own Codex sign-in:

   ```sh
   CODEX_HOME=/workspace/agent/codex codex exec --ephemeral --sandbox read-only --skip-git-repo-check --color never - <<'ASK'
   You review a step an autonomous maintainer is about to take. Answer AGREE or OBJECT on the first line, then why.
   <the question>
   ASK
   ```

3. AGREE: act, and note the step and Codex's reason for the digest. OBJECT: take Codex's safer alternative or leave
   the step, and say why in the digest.
4. When `codex login status` says it is not signed in, or Codex hits its usage limit, do not take the risky step:
   wait for the next window and name it in the digest. The owner signs Codex in; never work around it.
