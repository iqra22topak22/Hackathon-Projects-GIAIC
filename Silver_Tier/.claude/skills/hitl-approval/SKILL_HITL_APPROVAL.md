# HITL Approval Skill - Sensitive Actions

**Tier**: Silver  
**Author**: AI Employee Vault Team  
**Version**: 1.0.0  
**Last Updated**: 2026-03-29  
**Status**: Active

---

## Overview

This skill implements **Human-In-The-Loop (HITL) Approval Workflow** for sensitive actions that require human oversight before execution. It ensures that high-risk operations (payments, external communications, public posts) are reviewed and approved by a human before being executed via MCP servers.

---

## Purpose

**Why HITL Approval is Critical:**

- ✅ Prevents unauthorized financial transactions
- ✅ Ensures quality control for external communications
- ✅ Maintains audit trail for compliance
- ✅ Reduces AI errors in sensitive operations
- ✅ Provides human judgment for edge cases

---

## Sensitive Action Categories

| Category | Examples | Approval Required |
|----------|----------|-------------------|
| **Financial** | Payments, refunds, invoices >$1000 | ✅ Always |
| **External Communications** | Email replies to clients, partners | ✅ Always |
| **Public Content** | LinkedIn posts, social media | ✅ Always |
| **Data Operations** | Bulk exports, deletions, migrations | ✅ Always |
| **Policy Exceptions** | Rule overrides, special cases | ✅ Always |
| **Internal Tasks** | File organization, data entry | ❌ Auto-approved |
| **Status Updates** | Progress reports, logging | ❌ Auto-approved |

---

## Approval Workflow

```
┌─────────────────────────────────────────────────────────────────┐
│                  HITL APPROVAL WORKFLOW                         │
└─────────────────────────────────────────────────────────────────┘

1. TASK ANALYSIS (Qwen/Claude)
   │
   ▼
2. SENSITIVITY DETECTION
   │
   ├── HIGH RISK → Create Approval_request.md in Pending_Approval/
   │               │
   │               ▼
   │           WAIT FOR HUMAN REVIEW
   │               │
   │               ▼
   │           Human: Move to Approved/ or Rejected/
   │               │
   │               ▼
   │           Execute via MCP (if approved)
   │               │
   │               ▼
   │           Move to Done/ + Log
   │
   └── LOW RISK → Auto-execute → Move to Done/
```

---

## File Structure

```
AI_Employee_Vault/
├── .claude/skills/hitl-approval/
│   ├── SKILL_HITL_APPROVAL.md      ← This documentation
│   └── hitl_approval.py            ← Approval handler script
├── Pending_Approval/
│   ├── Approval_request_payment_001.md
│   ├── Approval_request_email_reply_002.md
│   └── Approval_request_linkedin_post_003.md
├── Approved/
│   ├── Approved_payment_001.md     ← Approved + executed
│   └── Approved_email_reply_002.md
├── Rejected/
│   └── Rejected_payment_003.md     ← Rejected (not executed)
├── Logs/
│   └── hitl_approval_2026-03-29.log
├── Company_Handbook.md             ← Rules for sensitivity detection
└── Business_Goals.md               ← Priority guidelines
```

---

## Approval Request File Format

Every sensitive action creates an approval request file with this structure:

```markdown
---
type: approval_request
status: pending
created: 2026-03-29T10:30:00
source_file: Task_Payment_Request_001.md
priority: high
action_type: payment
amount: 15000.00
currency: PKR
requires_mcp: true
mcp_tool: send_payment
---

# Approval Request: Payment Authorization

## Summary
| Field | Value |
|-------|-------|
| **Action Type** | Payment |
| **Amount** | PKR 15,000.00 |
| **Recipient** | ABC Corporation |
| **Purpose** | Consultation Phase 1 |
| **Requested By** | Task_Payment_Request_001.md |
| **Created** | 2026-03-29T10:30:00 |

## Details

### Payment Information
```
Recipient: ABC Corporation
Account: ****1234
Bank: MCB Bank
Amount: PKR 15,000.00
Reference: INV-2026-001
```

### Justification
Client completed consultation phase 1. Invoice generated and verified.
Payment is due per contract terms.

### Risk Assessment
- **Financial Risk**: Medium (within authorized limits)
- **Compliance**: Verified against Company_Handbook.md
- **Documentation**: Invoice attached in source file

## MCP Execution Details

**Tool**: `send_payment`  
**Parameters**:
```json
{
  "recipient": "ABC Corporation",
  "account": "****1234",
  "amount": 15000.00,
  "currency": "PKR",
  "reference": "INV-2026-001"
}
```

## Approval Instructions

### To Approve:
1. Review all details above
2. Verify amount and recipient are correct
3. Move this file to `Approved/` folder
4. Run: `python process_tasks.py`

### To Reject:
1. Add rejection reason in Comments section below
2. Move this file to `Rejected/` folder
3. Run: `python process_tasks.py`

### To Request Changes:
1. Add comments below
2. Keep file in `Pending_Approval/`
3. Notify requester for revision

## Comments
<!-- Human reviewer can add comments here -->

---
**Approval Status**: ⏳ Pending Human Review  
**Created by**: HITL Approval Skill v1.0
```

---

## Usage

### 1. Create Approval Request (Automated)

When a sensitive action is detected, the system automatically creates an approval request:

```python
from hitl_approval import HITLApprovalHandler

handler = HITLApprovalHandler()

# Create approval request
approval_path = handler.create_approval_request(
    action_type='payment',
    amount=15000.00,
    recipient='ABC Corporation',
    purpose='Consultation Phase 1',
    source_file='Task_Payment_Request_001.md',
    mcp_tool='send_payment',
    mcp_params={'recipient': '...', 'amount': 15000.00}
)
```

### 2. Human Review Process

**Step 1**: Open file in `Pending_Approval/`

```bash
# List pending approvals
ls Pending_Approval/Approval_request_*.md

# View approval request
cat Pending_Approval/Approval_request_payment_001.md
```

**Step 2**: Review details carefully
- ✅ Verify amount is correct
- ✅ Confirm recipient is valid
- ✅ Check justification makes sense
- ✅ Ensure compliance with Company_Handbook.md

**Step 3**: Take action

| Decision | Action |
|----------|--------|
| **Approve** | Move file to `Approved/` folder |
| **Reject** | Move file to `Rejected/` folder + add reason |
| **Request Changes** | Add comments, keep in `Pending_Approval/` |

### 3. Execute Approved Actions

```bash
# Process all approved actions
python process_tasks.py

# Or run approval handler directly
python .claude/skills/hitl-approval/hitl_approval.py
```

---

## MCP Integration

### Supported MCP Tools

| MCP Tool | Purpose | Approval Required |
|----------|---------|-------------------|
| `send_email` | Send external emails | ✅ Yes |
| `send_payment` | Process payments | ✅ Yes |
| `create_invoice` | Generate invoices | ✅ Yes (>$1000) |
| `post_linkedin` | Publish LinkedIn posts | ✅ Yes |
| `send_whatsapp` | Send WhatsApp messages | ⚠️ Context-dependent |
| `create_draft` | Create email drafts | ❌ No (draft only) |
| `read_email` | Read emails | ❌ No |
| `search_files` | Search vault files | ❌ No |

### MCP Execution Flow

```python
def execute_approved_action(approval_file: Path) -> Dict[str, Any]:
    """
    Execute approved action via MCP server.
    
    Returns:
        Dict with execution status and result
    """
    # Parse approval file
    params = parse_approval_file(approval_file)
    
    # Verify approval status
    if params['status'] != 'approved':
        return {'success': False, 'error': 'Not approved'}
    
    # Execute via MCP
    mcp_client = MCPClient()
    result = mcp_client.call_tool(
        tool=params['mcp_tool'],
        arguments=params['mcp_params']
    )
    
    # Move to Done on success
    if result['success']:
        move_to_done(approval_file)
        log_execution(approval_file, result)
    
    return result
```

---

## API Reference

### HITLApprovalHandler Class

```python
class HITLApprovalHandler:
    """Handle HITL approval workflow for sensitive actions."""

    def __init__(self, vault_path: str = None):
        """
        Initialize HITL Approval Handler.

        Args:
            vault_path: Path to vault directory
        """

    def create_approval_request(
        self,
        action_type: str,
        amount: float = None,
        currency: str = 'PKR',
        recipient: str = None,
        purpose: str = None,
        source_file: str = None,
        mcp_tool: str = None,
        mcp_params: Dict = None,
        priority: str = 'medium'
    ) -> Path:
        """
        Create approval request file in Pending_Approval/.

        Args:
            action_type: payment, email, linkedin_post, etc.
            amount: Transaction amount (if financial)
            currency: Currency code (default: PKR)
            recipient: Recipient/payee name
            purpose: Reason/justification
            source_file: Original task file
            mcp_tool: MCP tool to execute after approval
            mcp_params: Parameters for MCP tool
            priority: high, medium, low

        Returns:
            Path to created approval file
        """

    def check_and_process_approvals(self) -> int:
        """
        Scan Approved/ folder for approved actions.
        Execute via MCP and move to Done/.

        Returns:
            Number of actions processed
        """

    def parse_approval_file(self, file_path: Path) -> Dict[str, Any]:
        """
        Parse approval request file and extract parameters.

        Args:
            file_path: Path to approval file

        Returns:
            Dict with all approval parameters
        """

    def detect_sensitivity(self, content: str, handbook: str) -> Dict[str, Any]:
        """
        Analyze content to detect if approval is required.

        Args:
            content: Task content
            handbook: Company handbook text

        Returns:
            Dict with sensitivity analysis:
            {
                'requires_approval': bool,
                'category': str,
                'risk_level': str,
                'reason': str
            }
        """
```

---

## Detection Rules

### Automatic Approval Required Detection

The system detects sensitive actions using these rules:

```python
SENSITIVE_PATTERNS = {
    'payment': [
        r'payment.*\$\d+',
        r'pay.*\d+',
        r'transfer.*money',
        r'refund',
        r'invoice.*amount'
    ],
    'email_reply': [
        r'send.*email',
        r'reply.*to.*email',
        r'email.*response',
        r'contact.*client'
    ],
    'public_post': [
        r'linkedin.*post',
        r'social.*media',
        r'public.*announcement',
        r'publish'
    ],
    'data_operation': [
        r'delete.*data',
        r'export.*bulk',
        r'migrate',
        r'bulk.*update'
    ]
}

AMOUNT_THRESHOLDS = {
    'payment': 1000,      # PKR - requires approval above this
    'refund': 500,        # PKR - requires approval above this
    'invoice': 5000       # PKR - requires approval above this
}
```

---

## Example Scenarios

### Scenario 1: Payment Authorization

**Input**: `Needs_Action/Task_Payment_Request_001.md`

```markdown
---
type: payment_request
amount: 15000
recipient: ABC Corporation
---

Please process payment for consultation phase 1.
```

**Output**: `Pending_Approval/Approval_request_payment_001.md`

**Human Action**: Move to `Approved/`

**Result**: Payment sent via MCP `send_payment` tool

---

### Scenario 2: Email Reply

**Input**: `Needs_Action/Task_Client_Email_Reply.md`

```markdown
---
type: email_task
from: client@example.com
subject: Project Update Request
---

Client asking for project status update. Please reply.
```

**Output**: `Pending_Approval/Approval_request_email_reply_002.md`

**Human Action**: Review draft reply, move to `Approved/`

**Result**: Email sent via MCP `send_email` tool

---

### Scenario 3: LinkedIn Post

**Input**: `Needs_Action/Task_LinkedIn_Post_Draft.md`

```markdown
---
type: linkedin_post
topic: AI Employee Launch
---

Draft: "Excited to announce our new AI Employee system..."
```

**Output**: `Pending_Approval/Approval_request_linkedin_post_003.md`

**Human Action**: Review post content, move to `Approved/`

**Result**: Post published via MCP `post_linkedin` tool

---

## Error Handling

| Error | Cause | Solution |
|-------|-------|----------|
| `Not approved` | File status != 'approved' | Move to Approved/ folder first |
| `MCP server not running` | PM2 process stopped | `pm2 start email-mcp` |
| `Invalid amount` | Amount parsing failed | Check approval file format |
| `Missing mcp_tool` | MCP tool not specified | Update approval request template |
| `Execution timeout` | MCP server timeout | Retry or check server logs |

---

## Logging

All approval actions are logged:

```
2026-03-29 10:30:00 | INFO | Created approval request: Approval_request_payment_001.md
2026-03-29 10:35:00 | INFO | Approval detected: payment_001
2026-03-29 10:35:01 | INFO | Executing via MCP: send_payment
2026-03-29 10:35:05 | INFO | Payment sent successfully: TXN-2026-001
2026-03-29 10:35:06 | INFO | Moved to Done: Approved_payment_001.md
```

---

## Security Notes

⚠️ **Critical Security Rules:**

1. **Never bypass approval** for sensitive actions
2. **Always verify** recipient/account details for payments
3. **Double-check** email content before sending
4. **Review** public posts for brand compliance
5. **Maintain audit trail** - keep all files in Done/

🔒 **Access Control:**

- Only authorized humans can approve payments
- Email approvals require manager-level access
- Public posts need marketing team review

---

## Testing Checklist

- [ ] Approval request created with correct format
- [ ] Amount and recipient parsed correctly
- [ ] MCP tool parameters extracted
- [ ] Human can move file to Approved/
- [ ] System detects approved files
- [ ] MCP execution works
- [ ] File moved to Done/ after success
- [ ] Logs written correctly
- [ ] Rejected files handled properly

---

## Future Enhancements

- [ ] Multi-level approval (amount-based escalation)
- [ ] Email notifications for pending approvals
- [ ] Approval timeout/escalation
- [ ] Bulk approval for similar actions
- [ ] Mobile approval interface
- [ ] Integration with Slack/Teams

---

## Related Documents

- [EMAIL_MCP_INTEGRATION.md](../../EMAIL_MCP_INTEGRATION.md) - Email MCP setup
- [Company_Handbook.md](../../Company_Handbook.md) - Company rules
- [Business_Goals.md](../../Business_Goals.md) - Business priorities
- [CHANGELOG.md](../../CHANGELOG.md) - Version history

---

*HITL Approval Skill - Ensuring Safe AI Operations*  
*Created for Silver Tier AI Employee Vault*
