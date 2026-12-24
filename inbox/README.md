# MyAIGuy Inbox MCP

Get encrypted updates and checklists from any AI assistant, wherever it runs. **Already connected?** Keep your private sender URL, profile and settings unchanged. The public guide is optional.

## Connect with an encrypted reply

1. Send the [public instructions](https://myaiguy.com/inbox/AGENTS.md) to your trusted assistant. Ask for an encrypted pairing request. Copy its full `MAIR1.` request on your phone.
2. In MyAIGuy Inbox for Android 0.12.5 or later, tap **Connect an assistant → Copy encrypted reply**. Paste the `MAIE1.` result into the same chat. The sender decrypts it privately. Only the public request and encrypted reply need to pass through the assistant's tools.
3. Match all three code groups shown by your assistant with the ones on your phone. Tap **Approve assistant** only if they match. The installer waits for approval and verifies the connection. Ask for a test notification if you want one.

**Send with your PC off** using an existing trusted Linux cloud host with Python 3.13, private persistent storage, MCP stdio and scheduled tasks. For a temporary home folder, set `MYAIGUY_INSTALL_HOME` to a dedicated persistent directory with mode 0700 before setup. Sender 0.2.2 supports verified HTTPS through a host proxy. Follow the [proxy and storage instructions](./AGENTS.md) and keep proxy credentials out of chat and client JSON.

If your assistant lacks a suitable private runtime, [run setup yourself on Windows or Linux](https://myaiguy.com/inbox/#setup). Your machine must be on when sending. Keep control of your computer and never share keys.

Verify [setup.py](https://myaiguy.com/inbox/setup.py) against the SHA-256 in the [manifest](https://myaiguy.com/inbox/manifest.json) before running it. The **Copy setup link** option from Android 0.12.4 still works with a confidential input channel or local hidden prompt. Never put a private link in a command, file, log or public tool. Merge the resulting named entry into your MCP settings without replacing other connections.

## Add the public guide

In your MCP client, add a separate remote connection using these settings.

| Setting | Value |
| --- | --- |
| Name | `myaiguy-inbox-guide` |
| Server URL | `https://myaiguy.com/inbox/mcp` |
| Transport | Streamable HTTP |
| Authentication | None |

Ask your assistant to call `get_inbox_instructions` with no arguments. The [public MCP guide](https://myaiguy.com/inbox/mcp.json) is read-only. It cannot pair an assistant, send updates or check delivery. Never send it messages, invitations, credentials or keys.

## Manual sender kits

Skip the manual kits if you used the link installer. Both kits require Python 3.13 and the v0.2.1 `public-client.json` from your Inbox administrator.

- **Linux cloud** — Verify the [Linux kit](./myaiguy-inbox-cloud.zip) against its [SHA-256 checksum](./cloud-SHA256SUMS.txt). Use a protected key file and a private, persistent POSIX disk. Launch the sender via MCP stdio and run the assistant’s schedule on the same host.
- **Windows sender** — Download the [Windows kit v0.2.2](https://myaiguy.com/inbox/myaiguy-inbox-mcp.zip), verify the [SHA-256 checksum](https://myaiguy.com/inbox/SHA256SUMS.txt) and follow the [manual setup guide](https://myaiguy.com/inbox/#manual).
- **Existing private HTTP sender** — Enter its verified HTTPS URL and bearer token only in the private connection’s secure settings.

Approve each new sender separately. Never move private keys between senders. Keep each schedule active in one place only.
