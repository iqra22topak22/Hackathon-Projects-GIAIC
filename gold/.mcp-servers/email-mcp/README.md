# Email MCP Server

Email MCP Server for AI Employee Vault - Silver Tier. Provides Gmail API integration via MCP protocol for Claude Code.

## Features

- ✅ **send_email** - Send emails via Gmail SMTP with OAuth2
- ✅ **create_draft** - Create draft emails in Gmail
- ✅ **list_drafts** - List all draft emails
- ✅ **get_draft** - Get draft email content
- ✅ **delete_draft** - Delete draft emails

## Prerequisites

1. **Node.js 18+** installed
2. **Google Cloud Project** with Gmail API enabled
3. **OAuth2 credentials.json** from Google Cloud Console
4. **OAuth2 tokens** (access token, refresh token)

## Installation

### 1. Install Dependencies

```bash
cd D:\shn\AI_Employee_Vault\.mcp-servers\email-mcp
npm install
```

### 2. Configure Environment

Copy `.env.example` to `.env`:

```bash
copy .env.example .env
```

Edit `.env` with your values:

```env
GMAIL_CREDENTIALS=D:\\shn\\AI_Employee_Vault\\credentials.json
GMAIL_USER=your-email@gmail.com
GMAIL_ACCESS_TOKEN=your-access-token-here
GMAIL_REFRESH_TOKEN=your-refresh-token-here
MCP_PORT=3001
```

### 3. Get OAuth2 Tokens

Run the OAuth2 flow to get access and refresh tokens:

```bash
node auth_gmail.py
```

Or use any OAuth2 playground to get tokens for Gmail API scope:
- Scope: `https://mail.google.com/`

## Running the Server

### Development Mode

```bash
npm run dev
```

### Production Mode

```bash
npm start
```

Server will start on `http://localhost:3001`

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/config` | GET | Configuration status |
| `/mcp/tools` | GET | List available tools |
| `/mcp/call` | POST | Call a tool |

## MCP Tools

### send_email

Send an email via Gmail OAuth2.

```json
{
  "tool": "send_email",
  "arguments": {
    "to": "recipient@example.com",
    "subject": "Task Approved",
    "body": "Your task has been approved.",
    "html": "<p>Your task has been <strong>approved</strong>.</p>",
    "cc": "manager@example.com"
  }
}
```

**Response:**
```json
{
  "success": true,
  "message_id": "<abc123@mail.gmail.com>",
  "response": "250 2.0.0 OK",
  "accepted": ["recipient@example.com"],
  "rejected": []
}
```

### create_draft

Create a draft email without sending.

```json
{
  "tool": "create_draft",
  "arguments": {
    "to": "recipient@example.com",
    "subject": "Pending Review",
    "body": "Please review this task."
  }
}
```

**Response:**
```json
{
  "success": true,
  "draft_id": "r1234567890",
  "thread_id": "t0987654321",
  "snippet": "Please review this task."
}
```

### list_drafts

List draft emails.

```json
{
  "tool": "list_drafts",
  "arguments": {
    "maxResults": 10
  }
}
```

### get_draft

Get a specific draft's content.

```json
{
  "tool": "get_draft",
  "arguments": {
    "draft_id": "r1234567890"
  }
}
```

### delete_draft

Delete a draft email.

```json
{
  "tool": "delete_draft",
  "arguments": {
    "draft_id": "r1234567890"
  }
}
```

## Claude Code Integration

### Option 1: HTTP Mode (Recommended)

Add to your Claude Code settings or `.claude/settings.json`:

```json
{
  "mcpServers": {
    "email": {
      "url": "http://localhost:3001/mcp/call",
      "toolsUrl": "http://localhost:3001/mcp/tools"
    }
  }
}
```

### Option 2: Process Mode

Add to project root `mcp.json`:

```json
{
  "mcpServers": {
    "email": {
      "command": "node",
      "args": [
        "D:\\shn\\AI_Employee_Vault\\.mcp-servers\\email-mcp\\index.js"
      ],
      "cwd": "D:\\shn\\AI_Employee_Vault\\.mcp-servers\\email-mcp",
      "env": {
        "GMAIL_CREDENTIALS": "D:\\shn\\AI_Employee_Vault\\credentials.json",
        "GMAIL_USER": "your-email@gmail.com",
        "GMAIL_ACCESS_TOKEN": "your-access-token",
        "GMAIL_REFRESH_TOKEN": "your-refresh-token",
        "MCP_PORT": "3001"
      }
    }
  }
}
```

## Usage in Claude Code

Once configured, Claude Code can call email tools:

```
@email send_email to="user@example.com" subject="Approved" body="Your task is approved"
```

Or via tool call:
```
Call the send_email tool with:
- to: user@example.com
- subject: Task Approved
- body: Your task has been approved after review.
```

## Integration with Pending_Approval

Use this MCP server in your approval flow:

```python
# After Pending_Approval is confirmed
import requests

response = requests.post('http://localhost:3001/mcp/call', json={
    "tool": "send_email",
    "arguments": {
        "to": approver_email,
        "subject": f"Task Approved: {task_id}",
        "body": f"Task {task_id} has been approved and completed."
    }
})

if response.json()['success']:
    print(f"Email sent! Message ID: {response.json()['message_id']}")
```

## Troubleshooting

### "Credentials file not found"

Ensure `GMAIL_CREDENTIALS` path is correct. Use double backslashes on Windows:
```
GMAIL_CREDENTIALS=D:\\shn\\AI_Employee_Vault\\credentials.json
```

### "Invalid grant" or "Token expired"

Refresh your OAuth2 tokens by running the auth flow again.

### "Access denied" or "Insufficient permissions"

Ensure your Gmail account has granted the required scopes:
- `https://mail.google.com/`

### Server won't start

Check if port 3001 is already in use. Change `MCP_PORT` in `.env`.

## Security Notes

- ⚠️ Never commit `.env` file with tokens
- ⚠️ Keep `credentials.json` secure
- ⚠️ Rotate tokens periodically
- ⚠️ Use refresh tokens instead of storing access tokens long-term

## License

MIT - AI Employee Vault Project
