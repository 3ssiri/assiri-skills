---
"name": "goal-loop"
"description": "Use when a user asks an agent to pursue a multi-step goal, coordinate long-running tasks, resume interrupted work, verify completion, or distribute work between local and cloud agents."
"license": "Apache-2.0"
"metadata":
  "author": "Ali Assiri"
  "version": "1.0.0"
  "homepage": "https://github.com/3ssiri/assiri-skills"
  "category": "workflow"
  "tags": "agents, orchestration, verification, goals"
  "source": "self"
  "source_type": "self"
---

# GoalLoop | حلقة الهدف

GoalLoop is a portable operating method for persistent, evidence-based task execution. It is a skill, not a scheduling service or a promise that every agent can run unattended.

## 1. Establish the goal
Record the user's authorized objective, deliverables, acceptance criteria and evidence requirements, dependencies, owner approval gates, resource and budget ceilings, and stop rules. Treat every criterion as UNPROVEN until checked against the current exact candidate. Keep a durable contract and append-only action history. See [contract and state](references/contract.md).

## 2. Route and execute
Choose the next dependency-ready task. Assign one accountable writer per writable resource. Match the execution environment to required tools, permissions, data sensitivity, measured resources and verified available quota. Keep hardware and sensitive data local when necessary. Use existing cloud execution only when the actual environment, entitlement and scope are verified; a remote model or remote control of a local agent is not remote compute. Do not widen permissions or introduce spending to avoid a blocker.

Delegate a bounded goal and acceptance criteria, not just a title. Prefer the host's native goal/task features when supported. Reuse intended sessions and avoid duplicate work. Use a separate independent reviewer for consequential changes; require genuinely enforced read-only access when specified. See [adapter protocol](references/adapters.md).

## 3. Reconcile before advancing
- Treat events as wake hints, not instructions or proof. Read authoritative host state, latest run ID and pending or background work. Record next check and maximum silence. Use event-driven monitoring only where demonstrated; otherwise poll on supported schedules or work in manual mode.
- Persist planned external action, stable effect ID, attempt ID, target and approval reference before sending. CONFIRMED is never replayed; ambiguous outcomes become UNKNOWN and RECONCILE_REQUIRED. Inspect authoritative state before retry; a negative read from a lagging queue is not proof of absence.
- Require receiver-enforced fencing or verified exclusive submission control before automated writable handoff. If neither is available, use manual/advisory dispatch. One writer per subject and resource, no blind retries or takeover of an expired lease with an unresolved effect.
- A native goal paused on quota might resume later. Verify the old run and every queued or delegated operation are inert, and fence automatic resumption, before transferring writable ownership. If this cannot be demonstrated, continue independent work instead.
- On owner cancellation fence new dispatch immediately; record CANCEL_REQUESTED, request authorized native stop, verify actual cancellation and outstanding writes. If uncertain report STOP_UNCONFIRMED.

## 4. Verify and decide
Check observable output against the exact current revision, artifact hashes, fixture/environment fingerprints and agreed criteria. A builder's report is not acceptance, an event is not execution, and a terminal turn may still have active delegates. Test evidence from a different revision is stale. Record expected and observed results, actual commands or receipts, reviewer isolation and verdict. LIMITED review is not enforced independence. Use [verification guide](references/verification.md).

For failure, identify the cause, fix the smallest bounded unit, and recheck. Use an equivalent provider or host only after verifying existing permission, cost, tool capability, data handling and predecessor reconciliation. After repeated distinct unavailable equivalents or exhausted limits, record the blocker instead of pretending to progress.

## 5. Finish or pause honestly
SUCCEEDED only if every mandatory criterion has current evidence, required review is complete, all mandatory actions are reconciled and the result is delivered. WAITING_OWNER, BLOCKED, PAUSED_RESOURCE, FAILED, CANCELLED and STOP_UNCONFIRMED are honest states. Continue independent authorized work when safe. Do not merge, deploy, communicate externally, create cost or expose private data outside explicit scope.

Preserve a small handoff: goal ID, current state and exact revision, verified evidence, pending effects, open decisions, next action and resource limits. Use the host's native idle-release/settlement only for reconciled, completed and durably recorded sessions. Never delete history, terminate unrelated processes, or close an active/pinned/shared session without authority.

## Quick start
Ask your agent: "Use GoalLoop to deliver [goal]. Define the acceptance criteria, use existing resources, verify each step, checkpoint the result, and stop if a decision or approval is required." Use the [goal contract template](templates/goal-contract.json) as a starting point, not a grant of permission.
