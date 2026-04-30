---
type: approval_request
status: pending
created: 2026-03-29T12:00:00
source_file: Task_Demo_Service_Request.md
priority: high
action_type: service_demonstration
amount: 25000.00
currency: PKR
requires_mcp: true
mcp_tool: send_email
---

# Approval Request: AI Service Demonstration & Proposal

## Summary
| Field | Value |
|-------|-------|
| **Action Type** | Service Demonstration + Proposal |
| **Potential Value** | PKR 25,000.00 |
| **Client** | Demo Request - Prospective Customer |
| **Purpose** | AI Employee System Demo & Service Proposal |
| **Requested By** | Task_Demo_Service_Request.md |
| **Created** | 2026-03-29T12:00:00 |
| **Priority** | High |

## Details

### Service Information
```
Service: AI Employee Vault System - Silver Tier
Package: Small Business Automation
Proposed Amount: PKR 25,000.00
Payment Terms: 50% advance, 50% on delivery
Timeline: 2 weeks from approval
```

### Proposed Email Content
```
To: prospective.client@example.com
Subject: AI Employee System Demo - Proposal & Next Steps

Dear Valued Prospect,

Thank you for your interest in our AI Employee Vault System.

Based on your requirements, we recommend our Silver Tier package:

✅ Silver Tier Features:
- Qwen/Claude AI reasoning loop
- Email automation with HITL approval
- WhatsApp integration
- LinkedIn post automation
- Task management & planning
- Document processing

💰 Investment: PKR 25,000.00
📅 Timeline: 2 weeks
🔄 Support: 30 days included

Next Steps:
1. Schedule 30-minute demo call
2. Review customized features
3. Discuss integration requirements
4. Finalize contract

Available demo slots:
- March 30, 2026 at 2:00 PM PKT
- March 31, 2026 at 11:00 AM PKT
- April 1, 2026 at 3:00 PM PKT

Please let us know your preferred time.

Best regards,
AI Employee Team
```

### Justification
Prospective client has shown interest in AI Employee system. This is a 
revenue-generating opportunity aligned with Business_Goals.md target of 
$10K/month (PKR 2.8M). Sending professional proposal with demo options.

### Risk Assessment
- **Financial Risk**: None (proposal stage, no payment requested yet)
- **Reputation Risk**: Low (standard sales communication)
- **Compliance**: Compliant with Company_Handbook.md sales guidelines
- **Business Value**: High (potential PKR 25,000 revenue)

## MCP Execution Details

**Tool**: `send_email`  
**Parameters**:
```json
{
  "to": "prospective.client@example.com",
  "subject": "AI Employee System Demo - Proposal & Next Steps",
  "body": "Dear Valued Prospect,\n\nThank you for your interest...\n\n[Full email as above]",
  "html": false
}
```

## Approval Instructions

### To Approve:
1. ✅ Review email content and proposal details
2. ✅ Verify amount (PKR 25,000) is within your authority
3. ✅ Confirm email address is correct
4. ✅ Move this file to `Approved/` folder
5. ✅ Run: `python process_tasks.py`

The system will automatically send the email via MCP server.

### To Reject:
1. ❌ Add rejection reason in Comments section below
2. ❌ Move this file to `Rejected/` folder
3. ❌ Run: `python process_tasks.py`

### To Request Changes:
1. ✏️ Add suggested changes in Comments section below
2. ✏️ Keep file in `Pending_Approval/`
3. ✏️ Notify requester for revision

## Comments
<!-- Human reviewer can add comments here -->

---

## Metadata
- **Created**: 2026-03-29T12:00:00
- **Source**: Task_Demo_Service_Request.md
- **Action Type**: email_send
- **MCP Tool**: send_email
- **Sensitivity Category**: External Communication + Sales Proposal
- **Approval Required**: Yes (per Company_Handbook.md - External communications)

---
**Approval Status**: ⏳ Pending Human Review  
**Created by**: HITL Approval Skill v1.0  
**Vault**: AI_Employee_Vault - Silver Tier
