# Connect an assistant to MyAIGuy Inbox

Use these steps when the user asks to connect. Reuse an approved private sender for the same assistant and inbox when one exists. Preserve existing connections, destinations and schedules. Never move signing keys between hosts or enable duplicate schedules.

## Protect the invitation

The public URL `https://myaiguy.com/inbox/` provides instructions and setup files. It cannot identify a phone. For a new sender, prefer **encrypted replies** on Android 0.12.5 or later. This works even when tool arguments and stdin are logged. You need a trusted private runtime that can keep its own files, keys and process memory private.

The private link has the form `https://myaiguy.com/inbox/connect.html#v1.<private fragment>`. Treat the entire link as a secret. Never open, fetch, preview, repeat or save it. Keep it out of command arguments, shell history, files, logs, tool transcripts and the public MCP guide. **If you already received a private link and lack confidential input**, leave it unused. Ask the user to cancel that attempt on the phone. Use a fresh encrypted reply below. Never encode or transform a raw invitation through a logged tool.

## Choose a host

Prefer the assistant’s existing trusted Linux cloud environment with Python 3.13, private durable storage, outbound HTTPS, MCP stdio and scheduled tasks. Use only existing free resources. Do not enable billing or create a subscription.

If `$HOME` is temporary, set `MYAIGUY_INSTALL_HOME` for every setup command to the same existing absolute path on a verified persistent volume. Use an owner-only directory (0700) with safe parents and no symlinks, outside shared workspaces. The installer creates a separate subdirectory for each instance. Confirm it persists across restarts and supports execution, locks and atomic writes. Never move a live sender to another host or copy its keys.

## Networks that require a proxy

Use the current installer and sender 0.2.2. Preserve the host’s `HTTPS_PROXY`, `ALL_PROXY` and `NO_PROXY` settings, including lowercase equivalents. HTTP and HTTPS proxies use CONNECT. The proxy resolves the destination name, so a direct DNS failure alone does not rule out a cloud install. Leave TLS and hostname verification on. Never print proxy URLs, export credentials into a command, or store them in the generated client JSON.

The MCP launcher and scheduled jobs must also inherit the runtime’s proxy settings securely. Some launchers filter the environment. Use the host’s native secure environment passthrough. If unavailable, stop and report the limitation. Do not silently switch to a local machine.

If the host cannot meet these requirements, explain how to run setup locally on the user’s Windows or Linux machine with their consent. Never request computer control, credentials or keys. Local sending requires that machine to be on.

## Verify and install

Download only the public [setup.py](https://myaiguy.com/inbox/setup.py) and [manifest.json](https://myaiguy.com/inbox/manifest.json) to a private folder. Before running the installer, compare its SHA-256 with the value for `setup.py` in the manifest. Use `sha256sum setup.py` on Linux or `Get-FileHash .\setup.py -Algorithm SHA256` in PowerShell. Stop on a missing or mismatched digest.

Run each command separately and stop on errors. Check the environment first.

```sh
python3.13 -I -B setup.py check
python3.13 -I -B setup.py check-download
```

The first check shows the storage choice and network route without printing secrets. The second fetches and verifies the public kit in memory without pairing or installing. It does not test private delivery. If direct DNS fails and the route says `direct`, check environment inheritance and NO_PROXY before proceeding. If an installation exists or an earlier attempt left a partial directory, preserve it and use a unique `--instance` consistently across all commands. On a confirmed persistent cloud host, install once.

```sh
python3.13 -I -B setup.py install --target cloud --persistent
```

For local setup, use `python3.13 -I -B setup.py install --target local` instead. On Windows, use `py -3.13` in place of `python3.13` for every command, starting with `py -3.13 -I -B setup.py check`.

## Pair with an encrypted phone reply

1. On the verified private sender, run `python3.13 -I -B setup.py request`. If this is a new host for an existing assistant, use a fresh `--instance` on every command including installation. Never overwrite the old sender.
2. Show the user the entire public `MAIR1.` request on one copyable line. Ask them to copy it on their phone, open **Connect an assistant → Copy encrypted reply** and paste the resulting `MAIE1.` reply back into this chat. The public request expires in ten minutes. Get a new request if it expires.
3. Run `python3.13 -I -B setup.py pair-encrypted` with only that encrypted reply as one line on stdin. An ordinary logged input channel is OK for this ciphertext. Use a literal data input, never execute pasted text. Stop if the text is a URL, a private invitation, or anything except the compact encrypted reply. Keep the reply out of the public MCP guide. If this command is missing, refresh the installer and check its digest against the current manifest.
4. Proceed to phone approval immediately. The user never needs to share a private link with this flow.

## Alternative for confidential input

For Android 0.12.4 or later, use **Connect an assistant → Copy setup link** only when the sender can accept a private link safely. Run `python3.13 -I -B setup.py pair`. Supply the complete original link only through confidential stdin or the hidden prompt. Never put it in a command. With local setup, have the user enter it themselves. Older phones without encrypted replies and without confidential input need an app update or local setup.

## Approve and verify

1. Show the user all three comparison groups. Ask them to compare every group on their phone and tap **Approve assistant** only if all match. Stop on mismatch, rejection or expiry.
2. Run `python3.13 -I -B setup.py finish` to wait for phone approval and verify the connection. After success, merge the named stdio JSON entry into the intended MCP client. Preserve all other settings. If the client requires manual configuration, show the user how to add the entry.
3. Confirm which host runs the sender. Keep each authorized schedule on one host. Send a test notification only if the user requests it. Submission does not confirm phone delivery.

## Move an existing schedule only on request

Use a fresh `--instance` and a distinct phone source name for the new host. Leave the old sender available. Confirm the user wants a test before sending one. Ask them to confirm receipt with the old PC off. With authorization, pause the previous trigger before enabling its replacement. Preserve the existing time zone, categories and destinations. Never replay past jobs or repeat an unconfirmed update from a different sender. If verification fails, keep the old setup and explain what remains. Do not revoke the original source.

The separate [public MCP guide](https://myaiguy.com/inbox/mcp.json) offers instructions only. Its endpoint is `https://myaiguy.com/inbox/mcp` (Streamable HTTP, no authentication). Call `get_inbox_instructions` with no arguments. Keep pairing, messages and credentials in the private sender.
