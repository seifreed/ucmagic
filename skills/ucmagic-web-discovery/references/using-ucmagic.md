# Using ucmagic (CLI and library)

Every method and command is listed in `api-reference.md` (generated from the code).

## Install

```bash
pip install ucmagic                 # from PyPI
pip install -e ".[dev]"             # from a checkout, with the dev toolchain
```

Python 3.13+. The `ucmagic` console script and the `ucmagic` package are the same code.

## Credentials and configuration

Precedence, highest first: CLI flags → environment → config file → defaults.

| Source | Keys |
|--------|------|
| Flags (before the group) | `--token`, `--base-url`, `--auth-scheme auto\|bearer\|api_key`, `--timeout`, `--config PATH` |
| Environment | `UCMAGIC` (JWT or group API key), `UCMAGIC_REFRESH_TOKEN`, `UCMAGIC_URL`, `UCMAGIC_JUCY_URL`, `UCMAGIC_AUTH_SCHEME`, `UCMAGIC_TIMEOUT`, `UCMAGIC_CONFIG` |
| Config file | `./.ucmagic.toml`, else `$XDG_CONFIG_HOME/ucmagic/config.toml` (`~/.config/ucmagic/config.toml`); keys `token`, `refresh_token`, `auth_scheme`, `base_url`, `jucy_url`, `timeout` |

- `auto` auth: a JWT-shaped token goes as `Authorization: Bearer`, anything else as
  `X-API-KEY` (group API keys only; regular users need a JWT).
- Get tokens without a password on the command line (the user types it):
  `ucmagic auth login EMAIL --save`. `--save` writes `token` and `refresh_token` to
  the config file (mode 600) and never prints them. `auth refresh --from-config --save`
  renews from the stored refresh token; `auth group-login GROUP_ID --save` acts as a group.
- With a `refresh_token` configured the client renews a JWT that expires within a
  minute before sending a request (never after a 401, so uploads are not re-sent).
- Default API: `https://api.unknowncyber.com`. JUCY sandboxes are per organization;
  `ucmagic info account` shows `jucy_ip`, set it as `jucy_url` if it differs from
  `https://jucy.unknowncyber.com`.
- Agents: never read, print or copy the config file's tokens. Passwords are only typed
  by the user (getpass prompt or `--password-stdin`).

## CLI shape

```text
ucmagic [connection flags] [-o json|toon] [--full] [--out FILE] <group> <command> [args] [flags]
```

- Output: JSON (default) or TOON (`-o toon`), valid before the group or after the
  command. The CLI prints `resource` / `resources` / `data` of the envelope; `--full`
  prints the whole envelope (`meta`, `errors`, `warnings`, paging).
- Binary results (downloads, ZIPs, screenshots, reports) are written raw to stdout or
  to `--out FILE`. Empty API answers (most DELETEs) print nothing.
- Exit codes: 0 success, 1 API/config/network error (message on stderr), 2 usage error.
- Common query flags where the endpoint accepts them: `--read-mask`, `--expand-mask`,
  `--dynamic-mask`, `--order-by`, `--filters`, `--page`, `--page-size` (0 = all),
  `--skip`, `--explain`, `--no-links`, `--uri`, `--dryrun`, `--force`, `--strict`,
  `--unpacked`, `--update-mask`, `--api-format json|csv|xml`, `--download`, `--filename`.
- Values starting with `-` need `=`: `--order-by=-upload_time`.
- `--all` on list commands walks every page (v2 page numbers, v0 cursors).
- Destructive calls require `--force` (the API needs `force=true`; JUCY delete is
  guarded client-side too).
- `--explain` makes the API describe the endpoint's accepted parameters instead of
  running it: the quickest way to learn valid `read_mask` fields.

Groups: `files`, `genomics`, `procedures`, `projects`, `tags`, `search`, `info`, `jobs`,
`reports`, `groups`, `users`, `auth`, `chat`, `ai`, `software`, `jucy`, `v0`, `support`.

Typical flows:

```bash
ucmagic files upload s.exe --tag demo --note "n" --no-skip-unpack --extract --recursive --retain-wrapper
ucmagic files get-status <sha1>                       # pipeline progress
ucmagic files get <sha1> --read-mask sha1,filetype,status,families,categories -o toon
ucmagic files list-similarities <sha1> --method semantic_similarity --min-threshold 0.8
ucmagic genomics list <sha1> --all                   # procedures with start_ea (RVA)
ucmagic procedures create-yara <hard_hash> --name r1  # YARA from procedures
ucmagic files create-yara <sha1> --name r2
ucmagic projects create "Case 1" && ucmagic projects add-member <id> <sha1> --member-type file
ucmagic jucy submit-file s.exe --machine-tag w10 --timeout 120 --route internet
ucmagic jucy status <task_id> && ucmagic jucy report <task_id> --out report.json
ucmagic v0 samples list-similar <sha1-or-sha256> --limit 20
```

## Library

```python
from ucmagic import ApiError, ConfigError, Settings, UCMagic, UCMagicError

with UCMagic.from_env() as magic:  # UCMAGIC + config file
    envelope = magic.files.get(sha1, read_mask="sha1,filetype")
    file = envelope["resource"]
    for item in magic.files.iter_files(read_mask="sha1"):  # every page
        ...

magic = UCMagic(Settings(token="eyJ...", refresh_token="eyJ...", timeout=120))
```

- Attributes: `ai`, `auth`, `chat`, `files`, `genomics`, `groups`, `info`, `jobs`,
  `jucy`, `procedures`, `projects`, `reports`, `search`, `software`, `support`,
  `tags`, `users`, and `v0.{platform,samples,genes,genomes,clusters,rules,projects}`.
- Path ids are positional; endpoint options are keyword-only; common query
  parameters go as `**options` (`QueryOptions`: masks accept a string or a list,
  `filters` a `;`-joined string or a list).
- Returns: the decoded JSON envelope, `bytes` for non-JSON content, `None` for an
  empty body. `iter_*` generators yield the items of every page.
- Errors: `ApiError` (`status`, `message`, `errors`, `request_id`), `ConfigError`,
  JUCY `JucyError` and chat `ChatError` for failures reported inside HTTP 200
  answers; all inherit `UCMagicError`.
- Raw call for anything not wrapped yet (exploration only; add a method afterwards):
  `magic._transport.request(method, path, query=..., form=..., files=..., json=..., service=...)`
  with `service` = `"api"` (`/v2`), `"root"` (host root: `/chat`, `/stix`,
  `/products`), `"auth"` (`/auth`), `"v0"` (`/v0`) or `"jucy"` (`{jucy_url}/apiv2`).
- Pass `http_client=httpx.Client(...)` for proxies or custom TLS.

## Identifiers

- Files: sha1 in v2 (md5/sha256/sha512 are accepted by many routes); the v0
  `sample_hash` is the sha256 (a sha1 also resolves).
- Procedures: `hard_hash` (genomics `procedure_hash`); inside a file, the RVA is the
  procedure's `start_ea` in hex (`0xb9ef`).
- Projects replace tags (a file tag is a project; `tags` per-id routes are gone).
- JUCY tasks: integer ids; reports need the `mongo` format (the CLI default).
