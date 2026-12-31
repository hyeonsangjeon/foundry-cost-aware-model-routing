# Verify a routing record

A ledger saves the inputs behind a decision or a cost calculation along with the result, so you can
check an old result without sending the prompts again. `PASS` means that the recalculated result
matches the record.

## Check measured costs without Azure

Run this from the repository root to verify the five tasks in
[experiment 10](../lab-notebook/10-measured-ledger.md). It reads the saved ledger and a note about its
rates, and it doesn't need credentials.

```bash
cost-router ledger measured-replay \
  --ledger samples/ledger/arena-measured.ledger.jsonl
```

The output includes these lines:

```text
records: 5
replayed: 5
  → each recorded call cost re-derived from its usage × the pinned rate card
  → router arm cost is pricing incomplete — missing Router input markup
```

The command then ends with `status: PASS`, even though the last line shown here is a warning. The
check passes because each cost follows from the token counts and rates saved with it. The rates we
used on July 20, 2026 didn't include the markup that Model Router charges on input tokens, so the
router cost in this ledger is incomplete. You can still use the token counts and the direct calls,
but **don't use the router cost to claim savings**.

Each row covers one task sent four ways, so it holds more than one API call. The last row is `t-0006`,
which asked for tests of `merge_intervals`. Its `outcome.arms` includes these two requests:

| Field | Router request (`router.calls[0]`) | Direct request (`premium.calls[0]`) |
| --- | --- | --- |
| `deployment` sent to Azure | `model-router` | `gpt-5.4` |
| `model` named in the reply | `grok-4-1-fast-reasoning` | `gpt-5.4` |
| `usage.input` (of which cached) | 59 (59) | 65 (0) |
| `usage.output` without reasoning | 0 | 368 |
| `usage.reasoning` | 1,042 | 0 |

Grok's `usage.output` is 0 because
[the tokens in its answers are missing from our records](../lab-notebook/09-live-routing-proof.md#zero-output-tokens-and-a-missing-router-charge).
That doesn't mean the answer was empty.

The verifier checks each row's `record_hash`, its link to the previous row (`previous_hash`) and the
`pricing_hash` of the saved rates. Then it recalculates the cost of each call from `usage` and
`pricing_snapshot`. It doesn't grade the answers or compare the costs with an Azure invoice.

??? note "Recording the missing charge in a separate file"
    A rate card from a later date can't show what applied on the day of the call. We left the
    original files unchanged and documented the missing charge in
    `samples/annotations/legacy-router-pricing.annotation.json`. That note identifies the usage file,
    the four-way report and the ledger by path, byte count and SHA-256. It also records the hashes of
    all five rows and the last hash in the chain.

    If the note is missing or doesn't match those files, the affected router records fail
    verification. Keep the original records as they are. To reprice them, you need evidence of the
    rate that applied and its effective date (`reprice.rate_basis`), and a replacement file with its
    own hash (`reprice.superseding_artifact`).

## Replay a simulated selection

In a simulation, an offline ledger records why each candidate was selected. To check those decisions,
save them to a local file and replay them. Both of these commands run offline.

```bash
cost-router replay --synth --ledger results/local/routing.jsonl
cost-router ledger replay --ledger results/local/routing.jsonl
```

Recording to the same path again adds rows to the file. With a new file, the second command prints
these counts:

```text
records: 100
matched: 100
completeness: 100.0%
status: PASS
```

To try one task with saved check results instead of generated ones, run
`cost-router route-once --task-id t-0003 --ledger results/local/one.jsonl`. In that example
`swift-coder` fails the checks and `balanced-pro` passes them. Both names are placeholders. The cost
covers only the selected candidate (`selected-execution-only`) and leaves out the other answers that
were considered.

??? note "What has to match for a decision to pass"
    The verifier rebuilds the task profile and the budget decision (`gate_decision`). It checks the
    policy, the rates, and the candidate order and signals in `raw_candidates`. It also selects a
    candidate again and compares the result with the stored `final`. To pass, the ledger needs at
    least one record, every decision has to match and the required fields must be at least 99%
    complete. Invalid records can fail before that check.

    In Python, `synth_signal_source()` and `fixture_signal_source(path)` supply the offline checks. An
    offline ledger accepts only `synth` and `fixture` sources from `SignalSource`, never `measured` or
    `live`.

## Verify a benchmark run directory

A benchmark run is saved as a directory. Use the private one that contains `manifest.json`, because
the public summary or a single trace isn't enough. Replace `<run-id>` with the ID of the saved run.

```bash
RUN='results/local/run/<run-id>'
cost-router measure replay --run "$RUN"
```

The output should show `summary byte-identical : yes`, `file fingerprints match: yes` and
`status: PASS`. If something differs, keep the original files and look at `fingerprint_issues` and
`cost_mismatches` in the `--json` output. Don't rerun a paid experiment to fix a failed verification.

| Other record | What to use |
| --- | --- |
| Local proxy ledger | `cost-router ledger proxy-verify --ledger <file>` |
| History of totals, no hash chain | [Read the metrics](metrics.md) |
| Report for sharing | `cost-router measure publish --run "$RUN" --json` prints an export in your terminal and doesn't post it anywhere. Review it for identifiers, prompts and private rates before sharing. Never publish credentials or `raw_outputs`. |

## Building it with the Foundry API {#foundry-api}

You can keep the same kind of record for the calls your own code makes. After each reply, the `record`
function below adds a row to a file. The row holds the model that answered, the token counts and the cost.
The function also copies the previous row's `record_hash` into `previous_hash`, so a later check notices if
a row in the middle was deleted or moved. Prompts and answers aren't saved, because they can contain
private code or data and the check needs only the model and the token counts.

```python title="samples/foundry/record_calls.py"
--8<-- "samples/foundry/record_calls.py:record"
```

```bash
# Makes 3 calls to the stand-in server, saves them and checks the file (free)
python samples/foundry/record_calls.py --out results/local/practice.jsonl
python samples/foundry/record_calls.py --verify results/local/practice.jsonl

# Makes 3 calls to your Azure deployment and saves them (billed)
python samples/foundry/record_calls.py --live --out results/local/calls.jsonl
```

```text title="Output of the second command"
3 rows checked. Every hash, link and cost fits.
last hash: da6c17149634...
```

The last hash is different for every file, because each row includes the time it was saved.

Without `--live`, a small stand-in server on your own machine answers instead of Azure. `--verify` never
contacts Azure, whichever file you give it. If the file after `--out` already exists, the sample adds rows
to it, so keep practice rows and real calls in separate files.

If rows are missing from the end of a file, the remaining rows still fit together and the check passes. To
catch that too, write down the last hash somewhere else. The
[experiment 10 page](../lab-notebook/10-measured-ledger.md#foundry-api) shows the `verify` code and
what it prints when a cost has been changed.

The `cost-router ledger` commands above can't read this file, because its format is different. The full
code is in [`record_calls.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/record_calls.py),
and [Foundry API sample code](foundry-samples.md#live) lists what to set up before you use `--live`.

Replay checks that a record is consistent. It can't tell you whether enough answers were graded or
whether every charge was priced, so read the [measurement protocol](measurement-protocol.md) before
you draw a conclusion.
