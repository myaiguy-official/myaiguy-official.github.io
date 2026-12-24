# Connect an assistant to MyAIGuy Inbox

Use these steps when the user asks to connect. Reuse an approved private sender for the same assistant and inbox when one exists. Preserve existing connections, destinations and schedules. Never move signing keys between hosts or enable duplicate schedules.

## Protect the invitation

The public URL `https://myaiguy.com/inbox/` provides instructions and setup files. It cannot identify a phone. If you need a new invitation, ask the user to tap **Connect an assistant → Copy setup link** in MyAIGuy Inbox for Android 0.12.4 and share it once in a trusted private chat. If the user will run setup locally, have them enter the link directly at the hidden prompt instead.

The private link has the form `https://myaiguy.com/inbox/connect.html#v1.<private fragment>`. Treat the entire link as a secret. Never open, fetch, preview, repeat or save it. Keep it out of command arguments, shell history, files, logs, tool transcripts and the public MCP guide. Use confidential stdin or the hidden getpass prompt only. If your tools cannot do this privately, let the user run setup themselves.

## Choose a host

Prefer the assistant’s existing trusted Linux cloud environment with Python 3.13, private durable storage, outbound HTTPS, MCP stdio and scheduled tasks. Use only existing free resources. Confirm that the user account’s private home directory persists between jobs and restarts. The installer saves configuration there. An ephemeral `$HOME` needs durable private storage before setup. Do not enable billing or create a subscription.

If the host cannot meet these requirements, explain how to run setup locally on the user’s Windows or Linux machine with their consent. Never request computer control, credentials or keys. Local sending requires that machine to be on.

## Verify and install

Download only the public [setup.py](https://myaiguy.com/inbox/setup.py) and [manifest.json](https://myaiguy.com/inbox/manifest.json) to a private folder. Before running the installer, compare its SHA-256 with the value for `setup.py` in the manifest. Use `sha256sum setup.py` on Linux or `Get-FileHash .\setup.py -Algorithm SHA256` in PowerShell. Stop on a missing or mismatched digest.

Run each command separately and stop on errors. Check the environment first.

```sh
python3.13 -I -B setup.py check
```

The check alone cannot establish persistence. If an installation exists, preserve it. For a distinct new assistant, use a unique `--instance` name consistently across all commands. On a confirmed persistent cloud host, install once.

```sh
python3.13 -I -B setup.py install --target cloud --persistent
```

For local setup, use `python3.13 -I -B setup.py install --target local` instead. On Windows, use `py -3.13` in place of `python3.13` for every command, starting with `py -3.13 -I -B setup.py check`.

## Pair and verify

1. Run `python3.13 -I -B setup.py pair`. Supply the complete original link only through confidential stdin or the hidden prompt. Never put it in a command.
2. Immediately show the user all three comparison groups. Ask them to compare every group on their phone and tap **Approve assistant** only if all match. Stop on mismatch, rejection or expiry.
3. Run `python3.13 -I -B setup.py finish` to wait for phone approval and verify the connection. After success, merge the named stdio JSON entry into the intended MCP client. Preserve all other settings. If the client requires manual configuration, show the user how to add the entry.
4. Confirm which host runs the sender. Keep each authorized schedule on one host. Send a test notification only if the user requests it. Submission does not confirm phone delivery.

## Move an existing schedule only on request

Use a fresh `--instance` and a distinct phone source name for the new host. Leave the old sender available. Confirm the user wants a test before sending one. Ask them to confirm receipt with the old PC off. With authorization, pause the previous trigger before enabling its replacement. Preserve the existing time zone, categories and destinations. Never replay past jobs or repeat an unconfirmed update from a different sender. If verification fails, keep the old setup and explain what remains. Do not revoke the original source.

The separate [public MCP guide](https://myaiguy.com/inbox/mcp.json) offers instructions only. Its endpoint is `https://myaiguy.com/inbox/mcp` (Streamable HTTP, no authentication). Call `get_inbox_instructions` with no arguments. Keep pairing, messages and credentials in the private sender.
