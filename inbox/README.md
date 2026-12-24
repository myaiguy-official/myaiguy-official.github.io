# MyAIGuy Inbox MCP · 0.2.0

Get encrypted updates from any AI assistant, wherever it runs. A trusted Windows sender connects a compatible MCP client to the inbox you approve on Android. It can send information and checklists. It cannot read your inbox or email, inspect checkmarks, change schedules or choose a different recipient.

[Setup and download](https://myaiguy.com/inbox/) · [SHA-256 checksum](https://myaiguy.com/inbox/SHA256SUMS.txt) · [Website repository](https://github.com/myaiguy-official/myaiguy-official.github.io)

**Choose a connection.** If your client can start a local process, use **stdio** below. If your operator has deployed a private **Streamable HTTP** sender, get the verified HTTPS address and authentication settings from them and skip to pairing. GitHub Pages hosts the guide and download only. **There is no public hosted MCP endpoint.** Never send credentials or invitations to the website.

## Install on Windows

You need PowerShell, Python 3.13 with the Windows `py` launcher, a private Windows user account, local NTFS storage and outbound HTTPS. The sender must be online when submitting an update. After submission, cloud delivery, push and expiration run independently. The kit uses the existing Firebase Spark pilot and enables no billing or hosting services.

1. Download the kit, compare `Get-FileHash .\myaiguy-inbox-mcp.zip -Algorithm SHA256` with the published checksum and extract to a private folder outside Git, such as `C:\MyAIGuyInbox`.
2. Ask the operator to supply `sender\public-client.json` privately or set `MYAIGUY_PUBLIC_CLIENT` in the server environment to its absolute path. This file has exactly two fields, `project` (the approved Firebase project ID) and `api` (its public Firebase web API key). Keep it out of GitHub. Without it you can discover tools and run offline tests. Pairing and sending require it.
3. Review and run `.\install.ps1` in PowerShell from the extracted folder as your ordinary user. It creates `.venv`, installs both sets of pinned dependencies, checks the installation and prints your local client configuration. It leaves existing client settings unchanged.

If you need to install manually, run these commands from the extracted folder. Run the last command after provisioning the client file.

```powershell
py -3.13 -I -m venv .venv
.\.venv\Scripts\python.exe -I -B -m pip install --only-binary=:all: --no-deps -r sender\requirements.txt -r sender\mcp-requirements.txt
.\.venv\Scripts\python.exe -I -B -m pip check
.\.venv\Scripts\python.exe -I -B sender\inbox_mcp.py --check
```

### Local client · stdio

Merge the printed entry into your MCP settings, preserve existing entries and restart the client. Use absolute paths. This example starts one sender with the profile `main`.

```json
{
  "mcpServers": {
    "myaiguy-inbox": {
      "command": "C:\\MyAIGuyInbox\\.venv\\Scripts\\python.exe",
      "args": ["-I", "-B", "C:\\MyAIGuyInbox\\sender\\inbox_mcp.py", "--profile", "main"]
    }
  }
}
```

## Pair and test

1. Keep tool approvals enabled. On your phone, choose **Connect an assistant → Copy setup prompt**. To add another source, use **Settings → Manage sources → Start guided setup**. Paste the prompt only into the intended private assistant chat.
2. The assistant calls `connect_assistant` with the ten-minute `invitation` from the prompt. Compare **all three groups** of the code on your phone and in chat. Stop if any group differs.
3. Tap **Approve assistant** and send the copied approval prompt in that chat. The assistant calls `verify_connection` with `{}` to finish pairing.
4. On your request, `test_notification` with `{}` sends a single welcome task. Repeating it returns the same receipt. For another test, pass a fresh `id` of 1–55 ASCII letters, digits, hyphens or underscores. Confirm the task appears in your feed. If the phone stays silent, check Android notification permission, category settings and source settings.

## Send an update

Pass the update directly to `send_update`. Use one item per task, omit `items` for information and preserve full HTTPS links including Gmail fragments. The kit includes `app/src/main/res/raw/assistant_updates.txt` and the `Alert` schema in `sender/openapi.json`.

```json
{
  "id": "demo-briefing-01",
  "category": "Project",
  "title": "Design review",
  "body": "Select a cover by Friday.",
  "items": [{"id": "cover", "text": "Choose a [cover](https://example.org/covers)"}]
}
```

Use a new ID for each new or changed update. The prefix `mcp-test-` and ID `myaiguy-welcome-v1` are reserved. **Retry uncertain sends with exactly the same arguments, ID and profile.** A receipt with `accepted` and an opaque `id` confirms submission only. Delivery, phone alerts and task completion are separate.

## Private HTTP setup for operators

Use one trusted client, Windows identity, profile and private bearer per deployment. Only use this mode behind a customer-controlled HTTPS reverse proxy authorized to serve `myaiguy.com`. There is no OAuth or shared customer login.

1. Generate one random token using Python’s `secrets.token_urlsafe(32)`. Provision it as `MYAIGUY_MCP_BEARER` through your service’s secret manager and configure the matching bearer in the trusted client’s secure settings. Keep secrets out of commands, chat, logs and Git.
2. Start the sender from the extracted folder. It listens only on `127.0.0.1:8765`.

```powershell
.\.venv\Scripts\python.exe -I -B sender\inbox_mcp.py --http --profile main
```

3. Route only HTTPS POSTs for the exact path `/inbox/mcp` to that loopback path. Preserve `Host: myaiguy.com`, authorization and MCP headers. If present, `Origin` must be `https://myaiguy.com`. Disable caching and request logging. The service accepts stateless JSON with no query string or session ID. Send the negotiated `MCP-Protocol-Version` header after initialization.

## Compatibility and limits

Both transports use the MCP Python SDK pinned to `mcp==1.30.0`. Cancellation is best effort on both. Cancelling or disconnecting cannot recall a submitted update.

| Transport | Supported protocol versions |
| --- | --- |
| stdio | `2024-11-05`, `2025-06-18`, `2025-11-25`, `2026-07-28` |
| Streamable HTTP | `2025-06-18`, `2025-11-25` |

Each rolling minute allows 60 tool attempts per server session, including malformed calls. Each profile allows 4 pairing attempts, 10 verifications and 20 sends, including at most 5 tests. Profile limits persist across processes and restarts. Wait a minute before retrying a limited request.

## Protect and recover a connection

- The operator chooses `--profile` at launch. Start with a lowercase letter and use up to 31 additional lowercase letters, digits, hyphens or underscores. The first valid invitation reserves the profile. Retry with the same invitation. If it expired or was rejected or abandoned, revoke any incomplete source on the phone and start with a fresh profile and invitation.
- The assistant, its client and the sender see tool input. Disable input tracing. The sender verifies the grant, signs and encrypts locally. Keep private keys, recovery codes and service account credentials away from third parties. Use separate Windows accounts for different customers.
- Windows DPAPI protects the sender identity and exact retries in `%LOCALAPPDATA%\MyAIGuyInboxAgents\mcp-<profile>` and rate history in `%LOCALAPPDATA%\MyAIGuyInboxLimits`. Keep this state on the trusted host. To retire a sender, stop it, revoke its source in **Manage sources**, verify revocation and remove its client entry.

To run the kit’s offline synthetic tests from the extracted folder, use `.\.venv\Scripts\python.exe -I -B -m unittest discover -s sender -p "test_*.py" -v`.
