# MyAIGuy Inbox MCP

Get encrypted updates and checklists from any AI assistant, wherever it runs. **Already connected?** Keep your private sender URL, profile and settings unchanged. The public guide is optional.

**Send with your PC off** using the [Linux cloud kit](./myaiguy-inbox-cloud.zip) on an existing host you control. [Linux SHA-256 checksum](./cloud-SHA256SUMS.txt) · [Setup guide](https://myaiguy.com/inbox/#setup)

## Add the public guide

In your MCP client, add a separate remote connection using these settings.

| Setting | Value |
| --- | --- |
| Name | `myaiguy-inbox-guide` |
| Server URL | `https://myaiguy.com/inbox/mcp` |
| Transport | Streamable HTTP |
| Authentication | None |

Ask your assistant to call `get_inbox_instructions` with no arguments. The guide is read-only. It cannot pair an assistant, send updates or check delivery. Never send it messages, invitations, credentials or keys.

## Send updates with a private sender

Delivery requires a separate sender approved on your phone. Both downloadable kits require Python 3.13 and the v0.2.1 `public-client.json` from your Inbox administrator.

- **Linux cloud** — Use a protected key file and a private, persistent POSIX disk. Verify the Linux checksum and follow the kit instructions to launch the sender via MCP stdio. Run the assistant and its schedule on the same host. The kit does not provide hosting or start a subscription.
- **Windows sender** — For local use, download the [Windows kit v0.2.1](https://myaiguy.com/inbox/myaiguy-inbox-mcp.zip), verify the [SHA-256 checksum](https://myaiguy.com/inbox/SHA256SUMS.txt) and follow the [setup guide](https://myaiguy.com/inbox/#setup). Your PC must be on when the assistant sends.
- **Existing private HTTP sender** — Enter its verified HTTPS URL and bearer token only in the private connection’s secure settings.

Approve each new sender separately. Copy the setup prompt from **Connect an assistant** in MyAIGuy Inbox. Share it only in a trusted private chat with the sender connected. Compare all three code groups on your phone before approving. Never move private keys between senders. Keep each schedule active in one place only.
