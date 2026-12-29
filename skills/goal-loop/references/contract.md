# Portable goal contract and state

Example (JSON-like; adapt to the host's existing state store):
{
  "goal_id": "release-verified-commit",
  "subject": {"adapter":"t3","thread_id":"verified-id"},
  "contract_revision":1,
  "objective":"Deliver observable result, not merely report",
  "scope":{"allowed":["read evidence","local repair","release preparation only"],"forbidden":["new paid service","unapproved external effects"]},
  "criteria":[{"id":"tests","predicate":"checks pass on exact current revision","evidence_kind":"check run","independent_required":true,"read_only_enforcement_required":true,"status":"UNPROVEN"}],
  "tasks":[{"id":"verify","depends_on":[],"owner":"reviewer","writes":[]},{"id":"release","depends_on":["verify"],"owner":"executor","writes":["specific target"]}],
  "limits":{"attempts_per_provider":2,"time_limit":"explicit deadline","resource_gate":"host-specific observed thresholds","additional_spend":"only explicitly authorized"},
  "owner_gates":[{"action":"production release","target":"exact project/domain","revision":"exact SHA + input hash","owner_receipt_id":null,"granted_at":null,"expires_at":null,"single_use":true}],
  "cancelled":false
}

For external mutations, record side_effects entries {effect_id,target,dispatch_attempt_id,read_only_probe,expected_result,owner_receipt,state:PLANNED|UNKNOWN|CONFIRMED|ABSENT}. Stable effect_id remains identical across retry, predecessor, provider, fallback and recovery for the same logical effect; CONFIRMED effects are never replayed, recovered PLANNED is UNKNOWN when execution unsure. Reviewer record includes isolation_mode and isolation_evidence; LIMITED cannot satisfy enforced read-only criterion. Current evidence must bind commit plus dirty-diff/untracked manifest and fixture/runtime fingerprints. Record last_authoritative_progress_or_reconcile_at, max_silence, next_reconcile_at; repeated stale wake hints do not reset deadline. State fields: immutable contract hash, monotonically increasing revision, status, active run and predecessor, task owner/fence, planned dispatch key and full prompt hash, receipt/run ordinal, verified evidence references and hashes, independent reviewer verdict, failures/attempts, budget, checkpoint URI, next ready task and blocker. Keep history append-only; write checkpoint atomically. Do not remove old evidence or both create and send an untracked action. A timeout after write produces RECONCILE_REQUIRED, not failed. An evidence ID links to actual artifact or source; it cannot be fabricated from a report. Criteria are distinct from reviewer verdicts. Superseding a goal requires authorized new contract revision and invalidates only evidence affected by the change. Owner cancellation fences the contract immediately (CANCEL_REQUESTED); verify actual stopped receipt before CANCELLED, otherwise STOP_UNCONFIRMED. Late events cannot restart it. Retain pending side-effect reconciliation without new writes.

States: QUEUED → RUNNING → VERIFYING → SUCCEEDED; alternative WAITING_OWNER, PAUSED_RESOURCE, RECONCILE_REQUIRED, BLOCKED, FAILED, CANCEL_REQUESTED, STOP_UNCONFIRMED, CANCELLED. Resume only when the concrete blocker clears, authorization remains valid, and actual host state is reconciled. If concurrent coordinators are possible, atomic claim plus receiver-enforced fencing before external action; if a host does not expose reliable fencing/idempotency, use single coordinator and reconcile ambiguous dispatch before any retry.