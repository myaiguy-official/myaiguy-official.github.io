# MyAIGuy Inbox MCP

Get encrypted updates and checklists from any AI assistant, wherever it runs. **Already connected?** Keep your private sender URL, profile and settings unchanged. The public guide is optional.

## Connect with a private link

1. In MyAIGuy Inbox for Android 0.12.4, tap **Connect an assistant → Copy setup link**.
2. Share the complete link once in a trusted private chat. Ask your assistant to follow the [assistant setup instructions](https://myaiguy.com/inbox/AGENTS.md). The [public setup page](https://myaiguy.com/inbox/) alone cannot identify your phone.
3. Match all three code groups shown by your assistant with the ones on your phone. Tap **Approve assistant** only if they match. The installer waits for approval and verifies the connection. Ask for a test notification if you want one.

**Send with your PC off** using an existing trusted Linux cloud host with Python 3.13, private persistent storage, MCP stdio and scheduled tasks. Use existing free resources. A temporary workspace cannot keep the sender connected.

If your assistant lacks these capabilities or confidential input, [run setup yourself on Windows or Linux](https://myaiguy.com/inbox/#setup). Your machine must be on when sending. Keep control of your computer and never share keys.

Verify [setup.py](https://myaiguy.com/inbox/setup.py) against the SHA-256 in the [manifest](https://myaiguy.com/inbox/manifest.json) before running it. Enter the private link only at the hidden pairing prompt. Never put it in a command, file, log or public tool. Merge the resulting named entry into your MCP settings without replacing other connections.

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
- **Windows sender** — Download the [Windows kit v0.2.1](https://myaiguy.com/inbox/myaiguy-inbox-mcp.zip), verify the [SHA-256 checksum](https://myaiguy.com/inbox/SHA256SUMS.txt) and follow the [manual setup guide](https://myaiguy.com/inbox/#manual).
- **Existing private HTTP sender** — Enter its verified HTTPS URL and bearer token only in the private connection’s secure settings.

Approve each new sender separately. Never move private keys between senders. Keep each schedule active in one place only.
