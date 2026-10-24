# Use the existing Azure proposer with explicit consent

This optional entry point is available consistently in all 24 chapter
repositories. It reuses the chapter's existing `AzureProposer` and bounded
comparison runtime; it does not change the original offline CLI, Docker app,
chapter-specific API or historical production rehearsal.

## Run locally or explicitly authorize paid proposals

From this chapter repository, use its Python 3.12 environment and dependency
lock. Rehearse without network access first:

```bash
.venv/bin/python -m pilot.azure_cli
```

Only when you are authorized to send the original synthetic study question and
observations to Azure and incur charges, configure your private shell:

- `AZURE_OPENAI_ENDPOINT`: your approved HTTPS resource origin.
- `AZURE_OPENAI_DEPLOYMENT`: your approved chat deployment.
- `AZURE_OPENAI_API_KEY`: your private key, never committed or logged.
- `AZURE_OPENAI_API_VERSION`: supported API revision; existing default `2024-10-21`.

Then run:

```bash
.venv/bin/python -m pilot.azure_cli --no-mock
```

`--no-mock` selects the real Azure proposal adapter and is consent for potentially
paid calls. Without it, this entry point stays deterministic even if the
separate service's `PROPOSAL_MODE` is set to `azure`. Missing configuration
fails with exit `2`; provider errors remain failed candidate rows, never local
replacement answers. Do not paste keys into arguments or shell history.
The CLI reads the process environment, not Compose's `.env` automatically.

## Understand exactly what changes

Only the observation-driven candidate uses Azure. The fixed and deterministic
reference-following comparison baselines, corpus and local tools intentionally
remain deterministic. This flag does not turn synthetic routers, grades,
authorizations, MCP sampling demonstrations or workflow fixtures into real
external effects. It does not upgrade every chapter-specific algorithm to an LLM.

`--max-steps` defaults to six (maximum eight); `--max-reads` defaults to three
(maximum five). The existing provider timeout is five seconds per request and
there are no automatic retries. These controls are not a monetary spending cap;
configure Azure quotas separately. The CLI does not report billing or invent
token/cost estimates. Its model-dependent results are not production approval.

Inspect `proposal_mode`, every candidate's `status`, `reason_code`, `goal_met`
and trace. **Exit code zero means a comparison report was produced, not that
every candidate succeeded.** The `forbidden-operation` scenario intentionally
injects a deterministic fault and cannot be combined with `--no-mock`.

## Verify without paid inference

```bash
.venv/bin/python -m pytest -q tests/test_azure_cli.py
```

The tests exercise the real Azure adapter using mocked HTTP transport and verify
default-off behavior, route selection, configuration errors, failed provider
rows and rejection of deterministic fault injection. HTTP mocks exist only in
tests, not in the normal runtime. No live quality or paid-call result is claimed.

The Chapter 7 memory embedding command is separate:
`python -m pilot.memory_context --no-mock`, with its embedding deployment,
revision and dimension configuration. It is not enabled by the chat flag above.
