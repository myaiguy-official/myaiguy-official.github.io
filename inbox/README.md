# MyAIGuy Inbox MCP · 0.2.1

Receive encrypted updates and checklists from any AI assistant with a compatible MCP client. Each connection sends to one approved inbox. It cannot read your feed, access email or complete tasks.

[Setup guide](https://myaiguy.com/inbox/) · [Download the Windows kit](https://myaiguy.com/inbox/myaiguy-inbox-mcp.zip) · [SHA-256 checksum](https://myaiguy.com/inbox/SHA256SUMS.txt)

## Connect your client

**Private Streamable HTTP** · If you already have a private sender, enter its verified HTTPS endpoint and bearer token in your client's secure settings, then skip to pairing. The download site has no public MCP endpoint.

**Local stdio** · Use Windows, Python 3.13 with the `py` launcher, PowerShell and a private Windows account.

1. Compare `Get-FileHash .\myaiguy-inbox-mcp.zip -Algorithm SHA256` with the published checksum. Extract the ZIP to a private folder such as `C:\MyAIGuyInbox`.
2. Ask your Inbox administrator for the **0.2.1** `public-client.json`. Save it as `sender\public-client.json` or set `MYAIGUY_PUBLIC_CLIENT` to its absolute path. If upgrading, use the new file in a fresh kit folder and keep the same Windows account and profile name. Existing pairings stay intact.
3. From the extracted folder, run `.\install.ps1` in PowerShell. The installer creates an isolated Python environment, installs the dependencies in `sender\requirements.txt` and prints your client configuration.
4. Merge the printed entry into your client's MCP settings and restart the client. Use a separate profile for each assistant. Adjust both paths in this example if you chose a different folder.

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

## Pair with your phone

1. In MyAIGuy Inbox, tap **Connect an assistant → Copy setup prompt**. Paste the ten-minute invitation only in a private chat with the assistant you trust.
2. The assistant calls `connect_assistant`. Compare all three code groups. Stop if any group differs.
3. Tap **Approve assistant → Copy approval prompt** and send it in the same chat. The assistant calls `verify_connection` and can send a welcome task with `test_notification` when you request it.

Keep tool approvals enabled. The assistant, MCP client and sender can see your input before encryption. Keep credentials, private keys and recovery codes out of chat. To disconnect, revoke access in **Settings → Manage sources** and remove the client entry.

## Send an update

Pass an update directly to `send_update`. Use one item per action, preserve full HTTPS links and omit `items` for information only. This is an example.

```json
{
  "id": "design-review-01",
  "category": "Project",
  "title": "Design review",
  "body": "Choose a cover by Friday.",
  "items": [
    {"id": "cover", "text": "Review the [cover options](https://example.org/covers)."}
  ]
}
```

Use a fresh ID for a new or changed update. Retry uncertain submissions with the same profile, ID and exact content. An `accepted` receipt confirms submission only. Check your phone for delivery and notifications.
