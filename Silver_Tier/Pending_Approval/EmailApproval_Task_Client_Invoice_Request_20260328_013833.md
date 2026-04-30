---
type: email_approval
status: pending
created: 2026-03-28T01:38:33.260349
source_file: Task_Client_Invoice_Request.md
priority: high
action: send_email
---

# Email Approval Request

## Recipient
**To:** john.smith@example.com

## Subject
Re: Handle Client Invoice Request

## Email Body
```
Dear Valued Contact,

Generate invoice for $15,000 and schedule follow-up meeting

We appreciate your business and look forward to serving you.

Best regards,
AI Employee Team

```

## Context
- **Plan Title:** Handle Client Invoice Request
- **Objective:** Generate invoice for $15,000 and schedule follow-up meeting
- **Reasoning:** Client requests invoice for completed consultation phase and wants to proceed with implementation
- **Approval Reason:** Financial document ($15,000) requires explicit approval per company handbook

## Instructions for Approver

To approve this email:
1. Review the email content above
2. Move this file to `Approved/` folder to send the email
3. Or move to `Rejected/` to cancel

After approval, the system will automatically send the email via MCP server.

## Metadata
- **Created**: 2026-03-28T01:38:33.260363
- **Source**: Task_Client_Invoice_Request.md
- **Action Type**: email_send
- **MCP Tool**: send_email
