# Python MCP Starter

## Purpose

An open-source starting point for anyone to build a local MCP server with guidance from Codex or Claude Code.
Describe your idea; your coding agent helps investigate it, asks the necessary
questions, builds the integration, tests it, and connects it to your app.

**This starter contains no ready-made tools.** It provides a runnable Python
server, a guided workflow, and installation helpers. No model API key is needed
for the server itself; your chosen coding agent has its own access requirements.

## What is MCP?

MCP (Model Context Protocol) is a shared way for AI applications to discover and
call tools. Your coding agent is the assistant; this Python server provides the
tools; an external API, website, or database supplies the data or actions.
The local app starts this server and communicates over **stdio** (standard input
and output). You do not need a public URL, web server, or cloud deployment.
External services may still require an internet connection and authentication.

## Start here

### Install and run

1. Install Git, Python 3.11+ and uv using [Preparation](docs/preparation.md).
2. Clone this repository into your own working folder:

   ```sh
   git clone https://github.com/SAAF-Project/python-mcp-framework.git my-mcp
   cd my-mcp
   ```

3. Sign in to Codex or Claude Code. In Codex, add/open the cloned folder as a
   project and start a task in it. In Claude Code, open a terminal in this folder
   and run `claude`. The agent must see this repository's `AGENTS.md`. Send:

   > Read AGENTS.md and guide me through building my own MCP server. Start by
   > checking prerequisites and cloning the required SDK reference. My idea is: …

4. The agent runs the preparation steps below, asks about your needs, and builds
   only your chosen integration. You can also run preparation yourself:

   ```sh
   python3 scripts/bootstrap.py
   uv sync --locked
   uv run python scripts/smoke_test.py --expect-empty
   ```

   On Windows PowerShell, use `python` instead of `python3` for the first command.
   Success prints `Connected to <name>; tools: []`. The process exits
   nonzero if `--expect-empty` finds a tool or the 20-second check times out.
   The empty tool list is expected until you build your integration.

5. Once your integration passes its tests, follow [Install locally](docs/installation.md).
   That guide explains naming, user versus project setup, connection checks and removal.

## What you will do together

Prepare → clone the SDK → describe your use case → verify access → agree on
tools and permissions → build and test → install → try your own example questions.
The agent saves non-secret progress in the ignored `.local/` folder so you can
continue later. You do not need to answer everything at once.

Ideas include checking public weather data, reading selected records from your
database, or looking up information behind an authenticated API. These are intake
examples, not implemented features. Writes are disabled by design until you and
the agent explicitly agree on them and implement appropriate restrictions.

## What's inside

- `AGENTS.md`: step-by-step instructions for your coding agent.
- `src/usecase_mcp/`: the empty server, settings, and places for tools/clients.
- `scripts/`: preparation, protocol check, config output and bundle builder.
- `reference.json`: pinned official SDK revision and example paths.
- `packaging/`: optional Claude Desktop bundle template and launcher.
- `docs/`: [intake](docs/intake-template.md), [security](docs/security.md),
  [installation](docs/installation.md), [bundles](docs/bundles.md),
  [testing](docs/testing.md), and [example scenarios](docs/scenarios.md).

The official SDK is installed as a locked dependency. Its separate Git clone is
mandatory learning/reference material and is excluded from your repository.
No external integrations, hosted services, Git repository, or GitHub remote are
created automatically by the preparation scripts.

## Develop and check

```sh
uv sync --locked
uv run pytest
uv run ruff check .
uv run python scripts/smoke_test.py --expect-empty
```

`uv run mcp-starter` starts the stdio server and waits for protocol input; it does
not open a web page. Use the smoke test or a connected client to interact with it.
Press Ctrl+C to stop a manually started server.

## SAAF maintenance and evidence

The [manifest](agent.yaml) describes this empty infrastructure starter with
`confirmed: false`; a named maintainer has not yet accepted ownership. Candidate
[audit criteria](AUDIT-CRITERIA.md) map to actual tests. The [Security notes](#security-notes)
and [verification record](docs/verification.md) distinguish local protocol checks
from desktop installation, bundle builds and future integrations.

PR and main CI install the committed `uv.lock`, run tests and lint, and verify
stdio initialization from source and from the extracted platform bundle on
Python 3.11/3.12 on Linux and Python 3.12 on Windows. Dependency installation
uses the network; the checks themselves use no provider, external connector or
customer data. CI tooling is separately hash-locked in `requirements-ci.txt`.
The existing runtime/test lock and SDK reference pin are preserved.
Each successful packaged check retains a JSON evidence artifact for 14 days with
the tested commit, platform, Python version and SHA-256 digests of the verified
archive, lockfile and source manifest. The artifact contains metadata only.

## Input and output

Input is MCP protocol traffic plus the optional process variable `MCP_SERVER_NAME`.
Output is protocol initialization/tool-list responses, printed configuration, or
an explicitly requested local bundle. No model processes data in this starter.

## Limitations

Do not interpret an empty tool list as authorization or safety evidence for a
future connector. Bundle source selection rejects symlinked files/directories
and missing/empty source; builders still require trusted source with no hardcoded
secrets and no concurrent changes.

## References

- [Official Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [Python SDK documentation](https://py.sdk.modelcontextprotocol.io/)
- [Codex MCP configuration](https://developers.openai.com/codex/mcp)
- [Claude Code MCP configuration](https://code.claude.com/docs/en/mcp)
- [MCP Bundles specification](https://github.com/modelcontextprotocol/mcpb)

MIT licensed. See [LICENSE](LICENSE).

## Security notes

Follow the [SAAF organization security policy](https://github.com/SAAF-Project/.github/blob/main/SECURITY.md) for private vulnerability reporting and response commitments. Keep credentials, customer records and private exploit details out of public issues and fixtures. Repository-specific technical boundaries follow below; accepted maintenance ownership remains a separate decision.

The current starter exposes zero tools over local stdio. It has no model client,
network listener, authentication service or external data connector. Local code
and its dependencies run with the launching user's permissions; this is not a
sandbox. A client connection is not authorization to an external service.

Read [access and safety](docs/security.md) before adding an integration. The
manifest is a declaration, not an enforcement engine. Source, reference and
packaging files must be trusted and unchanged during checks/builds. The source
allowlist rejects symlinks and omits non-Python data, but cannot identify secrets
hardcoded in Python or defend against a concurrent filesystem attacker. Review
all source and bundle contents before sharing. Existing output archives are not
removed by a failed build; check its exit status before using an archive.

Preparation and package installation use GitHub/PyPI. Runtime protocol tests use
local subprocesses and synthetic values; they do not verify any API credentials,
provider processing region, desktop client installation or future write tool.
