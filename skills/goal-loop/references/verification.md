# Verification and review

## Evidence
For each criterion record exact source revision, candidate tree or dirty-diff manifest, fixture/runtime fingerprints, command or authoritative run ID, result, timestamp, artifact hashes and independent verdict. Never treat a green check from another revision as current. Identify missing, failed and untested cases explicitly.

## Execution placement
Use existing authorized resources: move portable checks to a verified cloud environment if that path is cost-controlled and data permitted; keep device-specific, GPU and private-data checks local. Verify the actual job conclusion, not merely that it finished. Do not transfer data to make a check convenient or repeat a heavy suite solely because the host changed.

## Lightweight receipts
The optional `scripts/verify_gate.py` runs a reviewed recipe of one to four process commands against an exact clean Git revision, with a bounded timeout and restricted environment. It is not a sandbox, a general process-tree supervisor, a trusted attestation, or a full acceptance gate. The recipe is executable configuration: never run an untrusted recipe. Review every absolute executable, argument, scope and effect; keep recipe and receipt outside the worktree. No external mutations or durable children. A timeout on a possibly mutating command is not proof that it stopped.

Use the helper explicitly only when suitable and authorized:
```
python scripts/verify_gate.py run --recipe <reviewed-recipe> --receipt <outside-tree-receipt>
python scripts/verify_gate.py check --recipe <reviewed-recipe> --receipt <outside-tree-receipt>
```
A Stop hook is optional and host-specific; never install globally or assume an event is emitted. Existing hooks and native task mechanisms require separate review. A local receipt can be altered; independently reproduce sufficient checks when the goal requires independent verification.

## Release and idle cleanup
Review exact diff and stage only intended files, scan for secrets, check migrations/privacy/authorization and exact CI. Record preconditions and rollback. A draft PR, merge and deployment are separate effects; preserve approvals scoped to their target and revision. Verify final outcome before settlement. Release only the exact completed goal's owned runtime using supported native controls, not broad process killing; preserve logs and conversational history. Measure before and after if reporting memory saved.
