# Compute Relay discovery and publishing

## GitHub About

**Description** — Run builds and tests on a Linux computer from Codex on your Mac. Open-source desktop app and MCP server over SSH. The source preview supports Worker status only.

**Topics** — `mcp`, `mcp-server`, `model-context-protocol`, `codex`, `ai-coding-assistant`, `ssh`, `linux`, `macos`, `remote-development`, `self-hosted`, `developer-tools`, `git-worktree`, `python`

Use the [project homepage](https://meharajm.github.io/compute-relay/) in About once Pages is live. GitHub supports [browsing repositories by topic](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/classifying-your-repository-with-topics).

## What readers are looking for

| Reader's question | Reference | What to keep visible |
| --- | --- | --- |
| Can my agent use an existing SSH account? | [ssh-mcp](https://github.com/tufantunc/ssh-mcp) | Explain fingerprint checks, account permissions and how to revoke access before users pair. |
| Does my client work? | [Playwright MCP](https://github.com/microsoft/playwright-mcp) | Keep client-specific setup next to the first working prompt. |
| Which tools are read-only? | [GitHub MCP Server](https://github.com/github/github-mcp-server) | Identify the exact tool, arguments and version. Check the running server before using it. |
| Can I combine computers for inference or distributed jobs? | [EXO](https://github.com/exo-explore/exo) and [Ray](https://github.com/ray-project/ray) | Explain where commands run and where model inference happens. Avoid tags suggesting pooled GPU or RAM support. |

## Publish and maintain

The [static page](../site/index.html) and [agent guide](../site/llms.txt) need no build. Publish only the contents of `site/` to the root of a dedicated `gh-pages` branch from a reviewed revision of main. Use [Pages branch publishing](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site). Check the homepage and its relative `llms.txt` link before adding the homepage to GitHub. The text guide is an optional reading aid. Agents can also reach it directly from the README.

For each release, compare the tagged setup guide, downloadable assets and live tool inventory. Update the README, site copy, software version and download URL in the structured data, and agent guide together. Republish the site after changes.

## Measurement

GitHub reported **8 views and 2 unique visitors** for December 2–15, 2026 UTC. Compare the first complete 14 days after publication against that baseline using [GitHub traffic](https://github.com/meharajM/compute-relay/graphs/traffic). Record referring sites and popular paths alongside the counts. Track Pages impressions and clicks separately if search console access is available. Repository views alone cannot establish search rankings or agent use.
