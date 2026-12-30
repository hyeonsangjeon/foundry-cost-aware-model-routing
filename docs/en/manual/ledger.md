# Verify a routing record

You can check an old result without sending the prompts again. A ledger saves
the inputs to a decision or a cost calculation, not just the total. **`PASS`
means the calculation matches the record.** Even a price missing a charge can
pass that check.

## Check a measured call without Azure

From the repository root, verify the five tasks in [experiment 10](../lab-notebook/10-measured-ledger.md).
This reads the existing ledger and its pricing note. It needs no credentials.

```bash
cost-router ledger measured-replay \
  --ledger samples/ledger/arena-measured.ledger.jsonl
```

Look for these lines in the output:

```text
records: 5
replayed: 5
  → each recorded call cost re-derived from its usage × the pinned rate card
  → router arm cost is pricing incomplete — missing Router input markup
```

The command ends with `status: PASS` **and** a pricing warning. Each row is
one task across four strategies, not one API call. For `t-0006`, the task
about testing `merge_intervals`, follow `outcome.arms` in the last row:

| Field | Router request (`router.calls[0]`) | Direct request (`premium.calls[0]`) |
| --- | --- | --- |
| `deployment` sent to Azure | `model-router` | `gpt-5.4` |
| `model` reported in the response | `grok-4-1-fast-reasoning` | `gpt-5.4` |
| `usage.input` (of which cached) | 59 (59) | 65 (0) |
| `usage.output` excluding reasoning | 0 | 368 |
| `usage.reasoning` | 1,042 | 0 |

The verifier checks each row's `record_hash`, its link to the preceding row
(`previous_hash`) and the `pricing_hash` of the stored rates. Then it
recalculates each call's cost from `usage` and `pricing_snapshot`. It neither
regrades the answers nor checks an invoice.

The 2026-07-20 rates omitted the router fee on input tokens. The usage and
direct calls are still useful. **Do not use the router amount to claim savings.**

??? note "Why the original rates stay in the ledger"
    Later rates cannot establish what applied on the day of the call.
    `samples/annotations/legacy-router-pricing.annotation.json` documents
    the omission without changing the original files. It identifies the usage
    capture, four-way report and ledger by path, byte count and SHA-256, and
    records all five row hashes and the last hash in the chain.

    If the note is unavailable or inconsistent, verification of the affected
    router records fails. Keep the original records intact. Repricing requires
    evidence of the applicable rate and effective date (`reprice.rate_basis`)
    and a separately hashed replacement (`reprice.superseding_artifact`).

## Recheck a simulated selection instead

To verify *why a candidate was selected*, write a new local file and replay
its decisions. Both steps are offline. Use a fresh path for the counts below;
another recording appends rows.

```bash
cost-router replay --synth --ledger results/local/routing.jsonl
cost-router ledger replay --ledger results/local/routing.jsonl
```

```text
records: 100
matched: 100
completeness: 100.0%
status: PASS
```

For a single example with saved checks instead of generated ones, use
`cost-router route-once --task-id t-0003 --ledger results/local/one.jsonl`.
The checks reject `swift-coder` and accept `balanced-pro`. These are
placeholders. The cost counts the selected candidate only
(`selected-execution-only`), not every answer considered.

??? note "What has to match for a decision to pass?"
    The verifier rebuilds the task profile and budget decision (`gate_decision`),
    checks the policy, rates, candidate order and signals in `raw_candidates`,
    and compares the recomputed `final` selection with the stored one. It
    requires a nonempty ledger, every decision to match and at least 99%
    required-field completeness. Invalid records can fail before that check.

    In Python, `synth_signal_source()` and `fixture_signal_source(path)` supply
    the offline checks. The ledger accepts only `synth` and `fixture` sources
    from `SignalSource`, never `measured` or `live`.

## Have a benchmark directory, not a JSONL file?

Use the private run directory containing `manifest.json`, not the public
summary or an individual trace. Replace `<run-id>` with the saved run ID.

```bash
RUN='results/local/run/<run-id>'
cost-router measure replay --run "$RUN"
```

Expect `summary byte-identical : yes`, `file fingerprints match: yes` and
`status: PASS`. If anything differs, keep the originals and inspect
`--json` for `fingerprint_issues` or `cost_mismatches`. Do not rerun a paid
experiment to fix a verification failure.

| Other record | Use |
| --- | --- |
| Local proxy ledger | `cost-router ledger proxy-verify --ledger <file>` |
| History of totals, no hash chain | [Read the metrics](metrics.md) |
| Report for sharing | `cost-router measure publish --run "$RUN" --json` builds a local export, not a public post. Review it for identifiers, prompts and private pricing before sharing. Never publish credentials or `raw_outputs`. |

Replay checks consistency, not whether enough answers were graded or all
charges were priced. [Check the evidence rules](measurement-protocol.md)
before drawing a conclusion.
