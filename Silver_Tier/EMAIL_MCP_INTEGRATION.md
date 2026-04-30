# Email MCP Integration - Silver Tier AI Employee Vault

## Overview

This document explains how Email MCP integration works in `process_tasks.py` for sending real emails after human approval.

---

## 1. Email MCP Client Class

```python
class EmailMCPClient:
    """Client for communicating with Email MCP server on port 3001"""
    
    def __init__(self, config: Config, logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.base_url = os.getenv("MCP_EMAIL_URL", "http://localhost:3001")
        self.timeout = 30

    def send_email(self, to: str, subject: str, body: str, 
                   html: bool = False, cc: str = None, bcc: str = None) -> Dict[str, Any]:
        """
        Send email via MCP server.
        
        MCP Call Format:
        POST http://localhost:3001/mcp/call
        {
            "tool": "send_email",
            "arguments": {
                "to": "recipient@example.com",
                "subject": "Email Subject",
                "body": "Email body text",
                "html": false
            }
        }
        """
        try:
            self.logger.info(f"📧 Sending email via MCP to: {to}")
            
            payload = {
                "tool": "send_email",
                "arguments": {
                    "to": to,
                    "subject": subject,
                    "body": body,
                    "html": html
                }
            }
            
            if cc:
                payload["arguments"]["cc"] = cc
            if bcc:
                payload["arguments"]["bcc"] = bcc
            
            response = requests.post(
                f"{self.base_url}/mcp/call",
                json=payload,
                timeout=self.timeout,
                headers={"Content-Type": "application/json"}
            )
            
            result = response.json()
            
            if result.get("success"):
                self.logger.info(f"✅ Email sent! Message ID: {result.get('message_id')}")
                return {
                    "success": True,
                    "message_id": result.get("message_id"),
                    "response": result.get("response")
                }
            else:
                error_msg = result.get("error", "Unknown error")
                self.logger.error(f"❌ Email send failed: {error_msg}")
                return {"success": False, "error": error_msg}
                
        except requests.exceptions.ConnectionError:
            self.logger.error("❌ Could not connect to MCP server. Is PM2 running?")
            return {"success": False, "error": "MCP server not running"}
        except Exception as e:
            self.logger.error(f"❌ Unexpected error: {e}")
            return {"success": False, "error": str(e)}
```

---

## 2. Approval Handler Section

```python
def check_and_process_approvals(self) -> int:
    """
    Check Pending_Approval folder for approved email requests.
    Send emails for approved files and move to Done.
    
    Workflow:
    1. Scan Pending_Approval/ for EmailApproval_*.md files
    2. Check if status: approved
    3. Parse email parameters (to, subject, body)
    4. Call MCP send_email
    5. Move to Done/Sent_*.md on success
    """
    if not self.config.pending_approval_path.exists():
        return 0
    
    processed = 0
    
    for approval_file in self.config.pending_approval_path.glob("EmailApproval_*.md"):
        try:
            content = approval_file.read_text(encoding='utf-8')
            
            # Check if approved
            if 'status: approved' in content.lower():
                self.logger.info(f"✅ Processing approved email: {approval_file.name}")
                
                # Parse email params
                email_params = self._parse_approval_file(content)
                
                if email_params:
                    # Send via MCP
                    result = self.email_client.send_email(
                        to=email_params['to'],
                        subject=email_params['subject'],
                        body=email_params['body'],
                        html=email_params.get('html', False)
                    )
                    
                    if result.get('success'):
                        # Move to Done
                        done_path = self.config.done_path / f"Sent_{approval_file.name}"
                        shutil.move(str(approval_file), str(done_path))
                        self.logger.info(f"✅ Email sent, file moved to Done")
                        processed += 1
                    else:
                        self.logger.error(f"❌ Send failed: {result.get('error')}")
                        
        except Exception as e:
            self.logger.error(f"Error processing approval: {e}")
    
    return processed


def _parse_approval_file(self, content: str) -> Optional[Dict[str, Any]]:
    """Parse email parameters from approval file."""
    import re
    
    # Extract To
    to_match = re.search(r'\*\*To:\*\*\s*(.+)', content)
    to = to_match.group(1).strip() if to_match else None
    
    # Extract Subject
    subject_match = re.search(r'## Subject\s*\n(.+?)(?=##|\n\n|$)', content)
    subject = subject_match.group(1).strip() if subject_match else "No Subject"
    
    # Extract Body
    body_match = re.search(r'## Email Body\s*\n```\n(.*?)```', content, re.DOTALL)
    body = body_match.group(1).strip() if body_match else ""
    
    return {
        'to': to,
        'subject': subject,
        'body': body,
        'html': False
    }
```

---

## 3. Ralph Wiggum Reasoning Loop Integration

```python
def ralph_wiggum_reasoning_loop(self, file_path: Path, content: str,
                                 handbook: str, goals: str,
                                 max_iterations: int = None) -> Dict[str, Any]:
    """
    Ralph Wiggum Iterative Reasoning Loop.
    
    Silver Tier: Detects email actions and triggers approval workflow.
    """
    if max_iterations is None:
        max_iterations = self.config.max_iterations
    
    self.logger.info(f"🔄 Starting Ralph Wiggum loop (max {max_iterations} iterations)")
    
    previous_analysis = None
    
    for iteration in range(1, max_iterations + 1):
        self.logger.info(f"  Iteration {iteration}/{max_iterations}")
        
        # Call Qwen for analysis
        analysis = self.reasoning_engine.analyze_file(
            file_path=str(file_path),
            content=content,
            handbook=handbook,
            goals=goals,
            previous_plan=previous_analysis,
            iteration=iteration
        )
        
        if not analysis:
            continue
        
        # Check for complete plan
        if analysis.get('plan_title') and analysis.get('steps'):
            self.logger.info(f"✓ Iteration {iteration}: Complete plan generated")
            
            # Detect email actions
            email_params = self.detect_email_action(analysis, content)
            
            # If email + requires approval → return for approval workflow
            if email_params and analysis.get('requires_approval', False):
                self.logger.info("📧 Email action detected with approval requirement")
                analysis['email_params'] = email_params
                return analysis
            
            return analysis
        
        previous_analysis = analysis
    
    return previous_analysis or {}


def detect_email_action(self, analysis: Dict[str, Any], content: str) -> Optional[Dict[str, Any]]:
    """
    Detect if plan contains email sending actions.
    
    Looks for: send_email, reply to email, email response
    """
    steps = analysis.get('steps', [])
    objective = analysis.get('objective', '').lower()
    reasoning = analysis.get('reasoning', '').lower()
    
    email_keywords = ['send_email', 'send email', 'reply to email', 'email response']
    
    has_email_action = any(
        any(kw in step.lower() for kw in email_keywords)
        for step in steps
    )
    
    if not has_email_action:
        has_email_action = any(
            kw in objective or kw in reasoning
            for kw in email_keywords
        )
    
    if not has_email_action:
        return None
    
    # Extract email parameters
    return {
        'to': self._extract_email_to(content),
        'subject': f"Re: {analysis.get('plan_title', 'Your Request')}",
        'body': self._generate_email_body(analysis, content),
        'html': False
    }
```

---

## 4. Approval File Creation

```python
def create_approval_file(self, file_path: Path, analysis: Dict[str, Any], 
                         email_params: Dict[str, Any]) -> Path:
    """
    Create approval file in Pending_Approval folder.
    
    Human must change status: pending → status: approved
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    approval_filename = f"EmailApproval_{file_path.stem}_{timestamp}.md"
    approval_path = self.config.pending_approval_path / approval_filename
    
    content = f"""---
type: email_approval
status: pending
created: {datetime.now().isoformat()}
source_file: {file_path.name}
priority: {analysis.get('priority', 'medium')}
action: send_email
---

# Email Approval Request

## Recipient
**To:** {email_params.get('to')}

## Subject
{email_params.get('subject')}

## Email Body
```
{email_params.get('body')}
```

## Context
- **Plan Title:** {analysis.get('plan_title', 'N/A')}
- **Objective:** {analysis.get('objective', 'N/A')}
- **Reasoning:** {analysis.get('reasoning', 'N/A')}

## Instructions for Approver

To approve this email:
1. Review the email content above
2. Change `status: pending` to `status: approved`
3. Run: `python process_tasks.py`

The system will send the email via MCP server and move file to Done.
"""
    
    with open(approval_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    self.logger.info(f"📋 Created approval file: {approval_filename}")
    return approval_path
```

---

## 5. Complete Workflow

```
┌─────────────────────────────────────────────────────────────────┐
│                    EMAIL MCP WORKFLOW                           │
└─────────────────────────────────────────────────────────────────┘

1. TASK ARRIVES IN Needs_Action/
   │
   ▼
2. RALPH WIGGUM REASONING LOOP
   - Analyzes task with Qwen (max 8 iterations)
   - Detects email action keywords
   │
   ▼
3. EMAIL ACTION DETECTED + REQUIRES APPROVAL?
   │
   ├── YES → Create EmailApproval_*.md in Pending_Approval/
   │         │
   │         ▼
   │     WAIT FOR HUMAN APPROVAL
   │         │
   │         ▼
   │     Human: Change status: pending → status: approved
   │         │
   │         ▼
   │     Run: python process_tasks.py
   │         │
   │         ▼
   │     check_and_process_approvals()
   │         │
   │         ▼
   │     Parse email params (to, subject, body)
   │         │
   │         ▼
   │     Call MCP: POST /mcp/call {tool: send_email}
   │         │
   │         ▼
   │     Success? → Move to Done/Sent_*.md
   │     Failure? → Log error, keep in Pending_Approval
   │
   └── NO → Process normally, move to Done/
```

---

## 6. Usage Examples

### Example 1: Task Requiring Email Approval

**Input file: `Needs_Action/ClientReply_001.md`**
```markdown
---
type: whatsapp_message
from: +1234567890
---

Client asked for invoice. Email: client@example.com

Please send invoice and AI service pricing.
```

**After processing:**
- `Plans/Plan_ClientReply_001.md` created
- `Pending_Approval/EmailApproval_ClientReply_001_20260327_143022.md` created

**Approval file content:**
```markdown
---
type: email_approval
status: pending
action: send_email
---

# Email Approval Request

## Recipient
**To:** client@example.com

## Subject
Re: Handle WhatsApp Invoice Request

## Email Body
```
Dear Valued Contact,

Send invoice and offer AI demo.

Best regards,
AI Employee Team
```
```

**Human approves:**
1. Open approval file
2. Change `status: pending` to `status: approved`
3. Save file
4. Run: `python process_tasks.py`

**Result:**
- Email sent via MCP server
- File moved to `Done/Sent_EmailApproval_ClientReply_001_*.md`
- Log: `✅ Email sent successfully! Message ID: <...>`

---

### Example 2: Manual MCP Email Test

```bash
# Test MCP server is running
curl http://localhost:3001/health

# Send email via MCP API
curl -X POST http://localhost:3001/mcp/call \
  -H "Content-Type: application/json" \
  -d '{
    "tool": "send_email",
    "arguments": {
      "to": "test@example.com",
      "subject": "Test Email",
      "body": "This is a test",
      "html": false
    }
  }'
```

---

## 7. PM2 Commands

```bash
# Check if email-mcp is running
pm2 status email-mcp

# Start email-mcp server
pm2 start email-mcp

# Restart if needed
pm2 restart email-mcp

# View logs
pm2 logs email-mcp

# Stop server
pm2 stop email-mcp
```

---

## 8. Error Handling

| Error | Cause | Solution |
|-------|-------|----------|
| `Connection failed - MCP server not running` | PM2 process stopped | `pm2 start email-mcp` |
| `Missing required fields: to, subject` | Invalid email params | Check approval file format |
| `Token refresh failed` | Gmail OAuth token expired | Re-run `auth_gmail.py` |
| `Authentication required` | Invalid credentials | Check `.env` Gmail tokens |

---

## 9. Configuration

### Environment Variables (`.env`)

```bash
# Email MCP Server
MCP_EMAIL_URL=http://localhost:3001
MCP_PORT=3001

# Gmail OAuth (for email-mcp server)
GMAIL_USER=your-email@gmail.com
GMAIL_ACCESS_TOKEN=your-access-token
GMAIL_REFRESH_TOKEN=your-refresh-token
```

### MCP Server Config (`.mcp-servers/email-mcp/.env`)

```bash
MCP_PORT=3001
GMAIL_USER=your-email@gmail.com
GMAIL_ACCESS_TOKEN=...
GMAIL_REFRESH_TOKEN=...
```

---

## 10. Testing

```bash
# 1. Verify MCP server
curl http://localhost:3001/health

# 2. Run processor (dry run)
python process_tasks.py --dry-run

# 3. Process single file
python process_tasks.py --single

# 4. Check logs
tail -f Logs/silver_processor_2026-03-27.log
```

---

## Summary

| Component | Purpose |
|-----------|---------|
| `EmailMCPClient` | HTTP client for MCP server calls |
| `send_email()` | Calls MCP `send_email` tool |
| `check_and_process_approvals()` | Scans and processes approved emails |
| `ralph_wiggum_reasoning_loop()` | Detects email actions during analysis |
| `create_approval_file()` | Creates HITL approval request |
| `_parse_approval_file()` | Extracts email params from approval file |

**Key Points:**
- Emails are ONLY sent after human approval (`status: approved`)
- MCP server must be running on port 3001
- All email sends are logged with message IDs
- Failed sends keep file in `Pending_Approval/` for retry
