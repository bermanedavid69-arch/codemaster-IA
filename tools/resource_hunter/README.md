# CodeMaster Resource Hunter

This component coordinates merge or training jobs across providers in this order:
1. Lightning AI
2. Kaggle
3. Any additional providers appended to the configuration

## Important: provider adapters are required

There is no universal API that can scan every provider's free GPU pool. Lightning AI uses its SDK and account/teamspace access; Kaggle uses authenticated notebook/kernel execution and its own quotas/rate limits. Therefore this repository component uses small provider driver executables rather than pretending that a generic availability probe exists.

Create one driver executable per provider and add it to `resource-hunter.json`:

```json
{
  "name": "lightning",
  "command": ["python", "providers/lightning_driver.py"]
}
```

A driver reads:
- `CODEMASTER_ACTION`: `probe`, `launch`, `status`, or `cancel`
- `CODEMASTER_TASK`: `merge` or `train`
- `CODEMASTER_JOB_ID`: set for status/cancel

It prints exactly one JSON object to stdout:
- probe: `{"available": true, "reason": "GPU quota and account access confirmed"}`
- launch: `{"job_id": "provider-job-id"}`
- status: `{"state": "running", "validated": false, "message": "epoch 1/2"}`
- successful status: `{"state": "succeeded", "validated": true, "message": "artifact checks passed"}`
- failed status: `{"state": "failed", "validated": false, "message": "..." }`
- cancel: `{"cancelled": true}`

Drivers must verify actual account quota/availability before launch, resume from a verified checkpoint where possible, and report success only after artifact validation. Keep API keys in environment secrets (for example GitHub Actions secrets), never in JSON, source code, or logs.

## Running

```bash
python tools/resource_hunter/resource_hunter.py merge
python tools/resource_hunter/resource_hunter.py train
```

## Safety behavior

- Lightning AI is tried first, then Kaggle, then configured fallback providers.
- Polling defaults to 60 seconds, not a one-second busy loop.
- A lock prevents two local hunters from launching duplicate jobs.
- Retries and runtime are bounded; exponential backoff prevents API hammering.
- A job is not marked successful unless the driver reports `succeeded` and `validated: true`.
- The provider is asked to cancel after failure/timeout; cancellation is not assumed successful.
- Paid providers must be opt-in and enforce a spending limit inside their driver. This coordinator does not create paid resources on its own.

## Current implementation status

The coordinator and provider protocol are implemented. Actual Lightning AI, Kaggle, and fallback-provider drivers are not included yet; those require working accounts, credentials, quotas, and provider-specific API behavior. No GPU has been reserved and no training/merge has been started by adding this code.
