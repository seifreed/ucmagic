# The MAGIC web app as an API reference

## Sources, in the order to try them

1. `GET https://api.unknowncyber.com/` lists the doc links. Specs:
   v2 `…/v2/schema?format=json` (OpenAPI 3), auth `…/auth/schema/?format=json`.
2. `GET /v0/platform/capabilities` (authenticated): every v0 operation with its
   parameters and a `coming_soon` flag (those answer 501).
3. `?explain=true` on any v2 endpoint: the accepted parameters. A 400
   `INVALID_PARAMETER_VALUE` lists the valid values (e.g. `read_mask` fields).
4. Official examples: https://github.com/Unknown-Cyber-Inc/magic-scripts (curl
   scripts and `docs/Unknown Cyber API Access.pdf`: auth flow, JUCY and upload
   fields). `magic-tools` is an old client of the previous API; ignore it.
5. The web app itself: live in Chrome (SKILL.md step 2a) or its public bundle
   (step 2b). Its config is `https://unknowncyber.com/config.js` (`API_URL`, `JUCY_URL`).
6. The user guide: `https://unknowncyber.com/docs/` (what each page does).

## Which page makes which call

| Page / action | Calls (v2 unless noted) |
|---------------|-------------------------|
| `/files` dashboard | `GET /files/?page_count&page_size&read_mask&order_by=-upload_time&filters=object_class__regex(binary.*)`, `GET /info/account/`, `GET /projects/?page_size=0` |
| File report `/files/<sha1>` and its tabs | `GET /files/{id}/`, `/status/`, `/details/`, `/avscan/`, `/genomics/`, `/matches/`, `/similarities/`, `/children/`, `/parents/`, `/strings/`, `/notes/`, `/logs/{id}/{juice\|unpacker}`, `GET /stix/bundle/{id}/` (host root) |
| "Generate Yara" dialog | `GET /yara/configs`, `POST /files/yara/`, `POST /files/yara/executable` (JSON) |
| Procedure page `/procedures/<hash>` | `GET /procedures/{hash}/`, `/notes/?expand_mask=notes`, `/tags/?expand_mask=tags`, `/files/` |
| Projects and Groups pages | `/projects/…`, `/users/me/groups/?read_mask=…&expand_mask=members,admins&page_size=0`, `/groups/…` |
| Search box | `GET /search/?search_query&search_exact&search_type`, `GET /search/count/?query&exact` |
| Ask Bo `/chat/` | `GET /chat/agents`, `/chat/prompts?agent=…`, `/chat/conversations`, `POST /chat/conversations/` (JSON, streamed; new id in `X-Request-Id`) |
| Insights `/insights?current=<sha1>` | `GET /ai/{sha1}/?current=…&llm=…` or `…&code=…&report_type=code` (only on Submit) |
| JUCY `/jucy/` | `{jucy}/apiv2/tasks/list/{limit}/{offset}/`, `/tasks/status/{id}/`, `/tasks/get/report/{id}/mongo/`, `/tasks/get/screenshot/{id}/`, `POST /tasks/create/{file\|url}/`, `/yara/` |
| Settings | `PATCH /users/me/`, `/users/me/preferences/`, `/users/me/preferences/notifications/` |
| Notifications bell | `GET /users/me/notifications/`, `PATCH /users/me/notifications/{id}/` |
| Alpha (v0) UI | Only when the client-side "alpha" tier is on in Settings (don't switch it without asking). Calls `/v0/samples/…`, `/v0/genomes/…`, `/v0/projects/…` |
| Admin pages `/admin/…` | superadmin only: `/info/counts/`, `/users/{id}/`, `/users/{id}/usage/` |

## How the app talks to the API

- axios client, base `API_URL`, header `Authorization: Bearer <JWT>` (plus
  `x-uc-app: true`). Plain-object bodies are `application/x-www-form-urlencoded`;
  JSON only where the code sets it; `FormData` means multipart.
- PATCH sends `update_mask` = the body keys. DELETE sends `force=true`.
- Lists: `page_count`, `page_size` (0 = everything), `read_mask`, `expand_mask`,
  `order_by`, `filters` (`field__op(value)` joined with ` AND `/` OR `, optional `NOT `).
- Multi-id bodies are comma-joined (`ids: "a,b"`), never repeated fields.
- v2 envelope: `resource` / `resources` + `meta` (`has_next`, `total`…); errors in
  `errors[{code, message}]`. `/info/account/` returns its fields at the top level.
- v0 envelope: `{data, meta: {has_more, next_cursor, total}}`; errors are RFC 7807
  (`detail`, `title`); `202 {computing: true}` + `Retry-After` means "poll again"
  (the app retries every 5 s). Array params are comma-joined.
- JUCY answers HTTP 200 with `{"error": true, ...}` on failure; tasks need the
  machine tag `tags=w10`; reports need the `mongo` format segment.
- Server caching: some lists (e.g. genomics notes) are cached for ~10 minutes
  (`meta.caching.ttl`), so a deleted item can still be listed for a while.

## Known server behaviour (don't "fix" the client for these)

- Tag PATCHes accept only `update_mask=public`; `/tags/{id}/…` per-id routes are 404.
- `/files/similarities/` rejects its own default `read_mask` (send `detected`).
- Genomics lists return `{}` items without a `read_mask`.
- `reports/{id}/html/` is only for files whose `object_class` is `source.html`.
- 500s on `procedures/{h}/notes|tags/`, `chat/prompts`, `ai/…`, `files/{id}/families|categories/`, `groups/{id}/` DELETE; hangs on `files/{id}/yara/matches/`.
- `users/{id}/notifications/` PATCH and v0 `projects/{id}` PATCH answer
  "update_mask missing" even with a mask.
- A regular account gets 403 on labels (families/categories), `toggle_public`, avscan
  reprocess, genomics procedure edits, note deletes, `jobs` logs, yara configs, chat
  (stream error "MCP 403") and the admin endpoints; v0 rules/clusters and several
  sample sub-resources answer 501.
