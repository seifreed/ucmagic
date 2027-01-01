<p align="center">
  <img src="https://img.shields.io/badge/ucmagic-Unknown%20Cyber%20MAGIC-blue?style=for-the-badge" alt="ucmagic">
</p>

<h1 align="center">ucmagic</h1>

<p align="center">
  <strong>Python library and command line client for the Unknown Cyber MAGIC API</strong>
</p>

<p align="center">
  <a href="https://pypi.org/project/ucmagic/"><img src="https://img.shields.io/pypi/v/ucmagic?style=flat-square&logo=pypi&logoColor=white" alt="PyPI Version"></a>
  <a href="https://pypi.org/project/ucmagic/"><img src="https://img.shields.io/pypi/pyversions/ucmagic?style=flat-square&logo=python&logoColor=white" alt="Python Versions"></a>
  <a href="https://github.com/seifreed/ucmagic/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" alt="License"></a>
  <a href="https://github.com/seifreed/ucmagic/actions"><img src="https://img.shields.io/github/actions/workflow/status/seifreed/ucmagic/ci.yml?style=flat-square&logo=github&label=CI" alt="CI Status"></a>
  <a href="https://github.com/seifreed/ucmagic"><img src="https://img.shields.io/badge/coverage-100%25-brightgreen?style=flat-square" alt="Coverage"></a>
</p>

<p align="center">
  <a href="https://github.com/seifreed/ucmagic/stargazers"><img src="https://img.shields.io/github/stars/seifreed/ucmagic?style=flat-square" alt="GitHub Stars"></a>
  <a href="https://github.com/seifreed/ucmagic/issues"><img src="https://img.shields.io/github/issues/seifreed/ucmagic?style=flat-square" alt="GitHub Issues"></a>
  <a href="https://buymeacoffee.com/seifreed"><img src="https://img.shields.io/badge/Buy%20Me%20a%20Coffee-support-yellow?style=flat-square&logo=buy-me-a-coffee&logoColor=white" alt="Buy Me a Coffee"></a>
</p>

---

## Overview

**ucmagic** is a Python library and CLI for [Unknown Cyber MAGIC](https://unknowncyber.com/):
upload samples, query genomics, similarities and YARA, manage projects and groups,
drive the JUCY sandbox, and script everything the web app does, from the terminal
or from Python.

It covers the documented v2 API (`/v2/schema`), the auth API (`/auth/schema/`)
and the endpoints the MAGIC web app uses without documenting them (genomics,
search, groups, Ask Bo chat, AI analysis, JUCY sandbox and the v0 "alpha" API).

### Key Features

| Feature | Description |
|---------|-------------|
| **Full API coverage** | One method per endpoint: v2, auth, v0 alpha, JUCY sandbox, chat and AI, 18 command groups |
| **CLI + Library** | `ucmagic` command line tool and a typed Python package (`py.typed`) |
| **JSON and TOON output** | JSON by default, [TOON](https://toonformat.dev) with `-o toon` for compact, LLM-friendly output |
| **Flexible credentials** | `UCMAGIC` environment variable or a local TOML config file, JWT or group API key |
| **Token renewal** | A stored refresh token renews an expiring JWT automatically |
| **Pagination helpers** | `iter_*` generators and `--all` walk every page (v2 pages and v0 cursors) |
| **Safe by default** | Passwords are never command-line flags; destructive calls need `--force` |

### Supported Outputs

```text
API results     JSON (default), TOON
Envelope        resource / resources / data, or the whole envelope with --full
Downloads       raw bytes to stdout or --out FILE (samples, ZIPs, reports, screenshots)
API formats     json, csv, xml through --api-format
```

---

## Installation

### From PyPI (Recommended)

```bash
pip install ucmagic
```

### From Source

```bash
git clone https://github.com/seifreed/ucmagic.git
cd ucmagic
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -e .
```

### Optional Extras

The regular package includes the library and the `ucmagic` CLI. Install the
development tooling with `pip install -e '.[dev]'`.

---

## Quick Start

```bash
# Log in once: prompts for the password and saves the tokens (mode 600)
ucmagic auth login you@example.com --save

# Upload a sample with the same options as Unknown Cyber's reference script
ucmagic files upload sample.exe --tag demo --note "first upload" \
    --no-skip-unpack --extract --recursive --retain-wrapper

# Inspect it
ucmagic files get <sha1> --read-mask sha1,filetype,status -o toon
ucmagic files list-similarities <sha1> --page-size 10

# Download it as a password-protected ZIP
ucmagic files download <sha1> --zipped --out sample.zip
```

---

## Configuration

By default the client talks to `https://api.unknowncyber.com`; point it
elsewhere only if you need to. Settings are resolved with this precedence
(highest first):

1. Command line flags: `--token`, `--base-url`, `--auth-scheme`, `--timeout`, `--config`.
2. Environment variables.
3. Config file: `./.ucmagic.toml`, else `$XDG_CONFIG_HOME/ucmagic/config.toml`
   (`~/.config/ucmagic/config.toml`).

| Variable | Meaning |
|----------|---------|
| `UCMAGIC` | API credential: a JWT or a group API key |
| `UCMAGIC_REFRESH_TOKEN` | JWT refresh token: renews an expiring JWT automatically |
| `UCMAGIC_URL` | API root (default `https://api.unknowncyber.com`) |
| `UCMAGIC_JUCY_URL` | JUCY sandbox root (default `https://jucy.unknowncyber.com`; each organization may have its own) |
| `UCMAGIC_AUTH_SCHEME` | `auto` (default), `bearer` or `api_key` |
| `UCMAGIC_TIMEOUT` | Request timeout in seconds (default 60) |
| `UCMAGIC_CONFIG` | Path of the config file to use |

```toml
token = "eyJhbGciOi..."      # JWT or group API key
refresh_token = "eyJ..."     # optional: JWT refresh token (valid 24 h)
auth_scheme = "auto"         # auto | bearer | api_key
base_url = "https://api.unknowncyber.com"
jucy_url = "https://jucy.unknowncyber.com"
timeout = 60
```

Keep this file private (`chmod 600`); `ucmagic auth login --save` creates it
with that mode.

### Authentication

MAGIC accepts a **JWT** (`Authorization: Bearer …`, all users and groups) or a
**group API key** (`X-API-KEY`, groups only). With `auth_scheme = "auto"` a
JWT-shaped token is sent as a Bearer token and anything else as an API key.

```bash
ucmagic auth login you@example.com --save     # prompts for the password
ucmagic auth refresh --from-config --save     # new access token from the stored refresh token
ucmagic auth group-login GROUP_ID --save      # act as a group
```

With `--save` the tokens go to the config file and are never printed. Access
tokens are short-lived and refresh tokens last 24 hours; with a `refresh_token`
configured, the client renews the JWT shortly before it expires, before sending
the request, so uploads are never sent twice.

---

## Usage

### Command Line Interface

```bash
ucmagic --help
ucmagic <group> --help
ucmagic <group> <command> --help

ucmagic files list --all --order-by=-upload_time -o toon
ucmagic projects create "Campaign X" --color "#ff0000"
ucmagic projects add-member <project_id> <sha1> --member-type file
ucmagic search query emotet --type family
ucmagic jucy submit-file sample.exe --machine-tag w10 --timeout 120 --route internet
ucmagic jucy report <task_id> --out report.json
ucmagic v0 samples list-similar <sha1> --limit 20
ucmagic files remove <sha1> --force
```

### Command Groups

| Command | Description |
|--------|-------------|
| `ucmagic files` | Upload, list, get, download, remove, jobs, notes, tags, families, categories, children, parents, procedures, similarities, matches, strings, YARA, bulk, public/group sharing |
| `ucmagic genomics` | A file's procedures (genomics): details, notes and tags |
| `ucmagic procedures` | Procedures by hash: files, notes, tags, YARA |
| `ucmagic projects` | Projects and their members |
| `ucmagic tags` | Tags (the per-id routes were removed by the server; use projects) |
| `ucmagic search` | Global search and counts |
| `ucmagic info` | Account info, counts, labels, YARA configs, subscriptions |
| `ucmagic jobs` | Job status and results, service logs |
| `ucmagic reports` | HTML file contents and STIX bundles |
| `ucmagic groups` | Groups, members, group login/logout |
| `ucmagic users` | Your account, preferences, notifications, groups |
| `ucmagic auth` | JWT login/refresh, group tokens, account and password flows |
| `ucmagic chat` | Ask Bo conversations |
| `ucmagic ai` | AI analysis |
| `ucmagic software` | Software scan |
| `ucmagic jucy` | JUCY sandbox: file/URL tasks, status, reports, screenshots, YARA |
| `ucmagic v0` | v0 "alpha" API: samples, genes, genomes, clusters, rules, projects, platform |
| `ucmagic support` | Bug reports |

### Global Options

| Option | Description |
|--------|-------------|
| `-o, --output json\|toon` | Output format (default `json`), before the group or after the command |
| `--full` | Print the whole API envelope instead of `resource` / `resources` / `data` |
| `--out <file>` | Write the result to a file (binary downloads too) |
| `--token`, `--base-url`, `--auth-scheme`, `--timeout`, `--config` | Connection settings (before the group) |

Common API query options are exposed on the commands that accept them:
`--read-mask`, `--expand-mask`, `--dynamic-mask`, `--order-by`, `--filters`,
`--page`, `--page-size`, `--skip`, `--explain`, `--no-links`, `--uri`,
`--dryrun`, `--force`, `--api-format json|csv|xml`, `--download`, `--filename`.
List commands accept `--all` to walk every page. Pass values that start with a
dash with `=`: `--order-by=-upload_time`. Destructive calls need `--force`.

---

## Python Library

### Basic Usage

```python
from ucmagic import UCMagic

with UCMagic.from_env() as magic:  # UCMAGIC / config file
    me = magic.users.me()["resource"]
    upload = magic.files.upload(["sample.exe"], tags=["demo"], extract=True)
    for item in magic.files.iter_files(read_mask="sha1,filename"):
        print(item["sha1"])
```

### Explicit Settings and Errors

```python
from ucmagic import ApiError, Settings, UCMagic

settings = Settings(token="eyJ...", refresh_token="eyJ...", timeout=120)
with UCMagic(settings) as magic:
    try:
        magic.files.get("ff9790d7902fea4c910b182f6e0b00221a40d616")
    except ApiError as error:
        print(error.status, error.message, error.errors, error.request_id)
```

Every method returns the decoded JSON envelope (`resource` / `resources`,
`meta`, `errors`, `warnings`), `bytes` for binary downloads, or `None` when the
API answers with an empty body (most `DELETE` calls). HTTP errors raise
`ucmagic.ApiError`, configuration problems `ucmagic.ConfigError`; all inherit
`ucmagic.UCMagicError`. Pass `http_client=` to supply your own `httpx.Client`
(proxies, custom TLS, tests).

---

## Requirements

- Python 3.13+
- See [pyproject.toml](pyproject.toml) for dependencies and extras

---

## Contributing

Contributions are welcome.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## Support the Project

If this project is useful in your workflows, you can support development:

<a href="https://buymeacoffee.com/seifreed" target="_blank">
  <img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" height="50">
</a>

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).

**Attribution**
- Author: **Marc Rivero López** | [@seifreed](https://github.com/seifreed)
- Repository: [github.com/seifreed/ucmagic](https://github.com/seifreed/ucmagic)

---

<p align="center">
  <sub>Built for practical malware analysis and threat intelligence automation with Unknown Cyber MAGIC</sub>
</p>
