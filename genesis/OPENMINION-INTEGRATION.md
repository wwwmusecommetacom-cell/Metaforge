# OpenMinion integration guide

## What is connected

Genesis 6.0 connects to the official [OpenMinion repository](https://github.com/OpenMinion/openminion) using its documented loopback HTTP API. OpenMinion's package is Apache-2.0 licensed and currently describes itself as a public preview. Genesis does not copy its runtime into this repository.

The bridge inspects:
- `GET /v1/health`
- `GET /v1/runtime/posture`
- `GET /v1/tools/exposure`

For a model-backed turn it calls:
- `POST /v1/turn`

Genesis forwards a durable session ID, a task, `deliver: false`, a bounded timeout, and an empty `forced_tools` list. The result panel displays final text, tool-call summaries, artifacts and errors. The bridge does not execute returned artifacts or follow-on actions.

## Install OpenMinion separately

OpenMinion documents Python 3.11+ and installation through pipx, uv, or pip. In Termux, first check whether your installed Python version and dependencies are compatible:

```sh
python --version
python -m venv ~/openminion-venv
source ~/openminion-venv/bin/activate
python -m pip install --upgrade pip
python -m pip install openminion
openminion --version
```

If Termux cannot build or install a dependency, stop there and inspect the reported dependency requirement rather than bypassing it. The Genesis Node.js app does not require Python or OpenMinion to run.

For a credential-free smoke test, OpenMinion documents:

```sh
openminion config init --provider echo
openminion run "hello"
openminion status readiness
```

For a real model provider, use OpenMinion's setup flow and provider documentation. Keep provider credentials in environment variables or OpenMinion's supported secret/configuration mechanism, not in Genesis memory, browser storage, or source files.

## Configure the permission boundary first

Before starting the API:

1. Open the OpenMinion CLI and inspect `/permissions`.
2. Keep the effective permission mode at Read only for the initial integration.
3. Do not enable unsandboxed host command execution.
4. Keep write actions set to Ask/approval-required; do not configure a bypass policy.
5. Inspect `openminion tools list --verbose`, `openminion status readiness`, and the runtime posture/exposure endpoints.
6. Use a dedicated project workspace with only the minimum files required.

OpenMinion's own documentation states that host commands run with the process's OS permissions when unsandboxed execution is explicitly enabled. Genesis cannot override that. The UI attestation only records that the operator says the policy was reviewed; it is not a technical enforcement layer.

## Start both local services

In one Termux session, start OpenMinion's HTTP API:

```sh
source ~/openminion-venv/bin/activate
openminion api run --host 127.0.0.1 --port 18789
```

In another Termux session, start Genesis with turns still disabled for the first health check:

```sh
cd ~/genesis-6.0
node genesis-server.cjs
```

Open `http://127.0.0.1:8765`, choose **Inspect OpenMinion connection**, and confirm that health, posture and tool-exposure endpoints respond. Read the effective posture; an HTTP 200 response alone does not mean the runtime is safely configured.

Only after reviewing the configuration, restart Genesis with turn submission enabled:

```sh
cd ~/genesis-6.0
GENESIS_OPENMINION_URL="http://127.0.0.1:18789" \
GENESIS_OPENMINION_ALLOW_TURNS=true \
node genesis-server.cjs
```

The Genesis UI will require the per-turn operator attestation checkbox before enabling **Send one bounded turn**.

## Troubleshooting

- **Offline:** check that `openminion api run` is still running on port 18789 and bound to `127.0.0.1`.
- **Turns disabled:** restart Genesis with `GENESIS_OPENMINION_ALLOW_TURNS=true` after reviewing OpenMinion permissions.
- **403 attestation required:** tick the operator confirmation in Genesis for that turn.
- **Turn fails:** inspect OpenMinion's own logs and provider readiness; the Genesis bridge returns a bounded error, not a full diagnostic of OpenMinion internals.
- **Termux dependency failure:** check Python version, package build logs and OpenMinion's supported install matrix. Do not disable OS protections or install unknown binary wheels.

## Official references

- Repository and installation: https://github.com/OpenMinion/openminion
- Documentation: https://www.openminion.com/docs/
- HTTP API reference: https://www.openminion.com/docs/reference/http-api/
- Python API reference: https://www.openminion.com/docs/reference/openminion-api/
- Environment variables: https://www.openminion.com/docs/reference/environment-variables/
- Runtime modes: https://www.openminion.com/docs/concepts/runtime-modes/
