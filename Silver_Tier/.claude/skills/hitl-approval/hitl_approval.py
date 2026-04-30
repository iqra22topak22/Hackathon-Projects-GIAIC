#!/usr/bin/env python3
"""
hitl_approval.py
================
HITL (Human-In-The-Loop) Approval Handler for Sensitive Actions

This script handles the approval workflow for sensitive actions including:
- Payments and refunds
- External email communications
- LinkedIn/social media posts
- Data operations (bulk exports, deletions)
- Policy exceptions

Workflow:
1. Detect sensitive actions during task analysis
2. Create approval request in Pending_Approval/
3. Wait for human approval (move to Approved/)
4. Execute approved actions via MCP
5. Move to Done/ after successful execution

Usage:
    python hitl_approval.py                    # Process all approvals
    python hitl_approval.py --create <type>    # Create new approval request
    python hitl_approval.py --check            # Check pending approvals
    python hitl_approval.py --execute          # Execute approved actions

Environment Variables:
    VAULT_PATH: Path to vault directory
    MCP_EMAIL_URL: Email MCP server URL (default: http://localhost:3001)
    MCP_LINKEDIN_URL: LinkedIn MCP server URL
    LOG_LEVEL: DEBUG, INFO, WARNING, ERROR
"""

import os
import sys
import json
import shutil
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, List, Any, Tuple
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


# =============================================================================
# Configuration
# =============================================================================

class HITLConfig:
    """HITL Approval configuration."""

    def __init__(self):
        # Vault path
        env_path = os.getenv("VAULT_PATH")
        if env_path:
            self.vault_path = Path(env_path).resolve()
        else:
            self.vault_path = Path(__file__).parent.parent.resolve()

        # Folder paths
        self.pending_approval_path = self.vault_path / "Pending_Approval"
        self.approved_path = self.vault_path / "Approved"
        self.rejected_path = self.vault_path / "Rejected"
        self.done_path = self.vault_path / "Done"
        self.logs_path = self.vault_path / "Logs"

        # MCP server URLs
        self.mcp_email_url = os.getenv("MCP_EMAIL_URL", "http://localhost:3001")
        self.mcp_linkedin_url = os.getenv("MCP_LINKEDIN_URL", "http://localhost:3002")
        self.mcp_timeout = 30

        # Settings
        self.log_level = os.getenv("LOG_LEVEL", "INFO").upper()
        self.dry_run = os.getenv("DRY_RUN", "false").lower() == "true"

        # Amount thresholds (PKR)
        self.payment_threshold = 1000  # Payments above this need approval
        self.refund_threshold = 500    # Refunds above this need approval
        self.invoice_threshold = 5000  # Invoices above this need approval

        # Ensure folders exist
        self._ensure_folders()

    def _ensure_folders(self):
        """Create necessary folders."""
        for folder in [self.pending_approval_path, self.approved_path, 
                       self.rejected_path, self.done_path, self.logs_path]:
            folder.mkdir(parents=True, exist_ok=True)


# =============================================================================
# Logging Setup
# =============================================================================

def setup_logging(config: HITLConfig) -> logging.Logger:
    """Configure logging."""
    logger = logging.getLogger("HITL_Approval")
    logger.setLevel(getattr(logging, config.log_level, logging.INFO))
    logger.handlers.clear()

    # Formatters
    file_formatter = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_formatter = logging.Formatter('%(levelname)-8s | %(message)s')

    # File handler
    try:
        config.logs_path.mkdir(parents=True, exist_ok=True)
        log_file = config.logs_path / f"hitl_approval_{datetime.now().strftime('%Y-%m-%d')}.log"
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
    except (OSError, IOError) as e:
        print(f"Warning: Could not create log file: {e}")

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, config.log_level, logging.INFO))
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    return logger


# =============================================================================
# MCP Client
# =============================================================================

class MCPClient:
    """Client for MCP server communication."""

    def __init__(self, config: HITLConfig, logger: logging.Logger):
        self.config = config
        self.logger = logger

    def call_tool(self, tool: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Call MCP tool.

        Args:
            tool: Tool name (send_email, send_payment, post_linkedin, etc.)
            arguments: Tool parameters

        Returns:
            Dict with success status and result
        """
        try:
            # Determine MCP server URL based on tool
            if tool in ['send_email', 'create_draft']:
                base_url = self.config.mcp_email_url
            elif tool in ['post_linkedin', 'linkedin_share']:
                base_url = self.config.mcp_linkedin_url
            else:
                base_url = self.config.mcp_email_url  # Default

            self.logger.info(f"🔧 Calling MCP tool: {tool}")
            self.logger.debug(f"   URL: {base_url}")
            self.logger.debug(f"   Arguments: {json.dumps(arguments, indent=2)}")

            # For now, simulate MCP call (replace with actual HTTP call)
            if self.config.dry_run:
                self.logger.info(f"[DRY RUN] Would call MCP tool: {tool}")
                return {
                    'success': True,
                    'message_id': 'DRY_RUN_' + datetime.now().strftime('%Y%m%d%H%M%S'),
                    'dry_run': True
                }

            # Actual MCP call would go here
            # For integration with process_tasks.py, see EmailMCPClient class
            self.logger.warning("MCP call not implemented in standalone mode")
            self.logger.info("   Use process_tasks.py for full MCP integration")
            return {
                'success': False,
                'error': 'MCP call requires process_tasks.py integration',
                'code': 'NOT_IMPLEMENTED'
            }

        except Exception as e:
            self.logger.error(f"❌ MCP tool call failed: {e}", exc_info=True)
            return {
                'success': False,
                'error': str(e),
                'code': 'UNKNOWN_ERROR'
            }


# =============================================================================
# HITL Approval Handler
# =============================================================================

class HITLApprovalHandler:
    """Main HITL approval handler."""

    def __init__(self, config: HITLConfig = None, logger: logging.Logger = None):
        self.config = config or HITLConfig()
        self.logger = logger or setup_logging(self.config)
        self.mcp_client = MCPClient(self.config, self.logger)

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
        priority: str = 'medium',
        email_content: str = None,
        subject: str = None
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
            email_content: Email body (for email approvals)
            subject: Email subject (for email approvals)

        Returns:
            Path to created approval file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"Approval_request_{action_type}_{timestamp}.md"
        approval_path = self.config.pending_approval_path / filename

        if self.config.dry_run:
            self.logger.info(f"[DRY RUN] Would create approval request: {filename}")
            return approval_path

        try:
            # Build approval request content
            content = self._build_approval_content(
                action_type=action_type,
                amount=amount,
                currency=currency,
                recipient=recipient,
                purpose=purpose,
                source_file=source_file,
                mcp_tool=mcp_tool,
                mcp_params=mcp_params,
                priority=priority,
                email_content=email_content,
                subject=subject
            )

            # Write file
            with open(approval_path, 'w', encoding='utf-8') as f:
                f.write(content)

            self.logger.info(f"✅ Created approval request: {filename}")
            return approval_path

        except (OSError, IOError) as e:
            self.logger.error(f"❌ Failed to create approval request: {e}")
            return None

    def _build_approval_content(
        self,
        action_type: str,
        amount: float = None,
        currency: str = 'PKR',
        recipient: str = None,
        purpose: str = None,
        source_file: str = None,
        mcp_tool: str = None,
        mcp_params: Dict = None,
        priority: str = 'medium',
        email_content: str = None,
        subject: str = None
    ) -> str:
        """Build approval request markdown content."""
        timestamp = datetime.now().isoformat()

        # Frontmatter
        frontmatter = f"""---
type: approval_request
status: pending
created: {timestamp}
source_file: {source_file or 'N/A'}
priority: {priority}
action_type: {action_type}
"""

        # Add amount if financial
        if amount:
            frontmatter += f"amount: {amount:.2f}\ncurrency: {currency}\n"

        # Add MCP info
        if mcp_tool:
            frontmatter += f"requires_mcp: true\nmcp_tool: {mcp_tool}\n"

        frontmatter += "---\n\n"

        # Header
        content = frontmatter
        content += f"# Approval Request: {purpose or action_type.replace('_', ' ').title()}\n\n"

        # Summary table
        content += "## Summary\n"
        content += "| Field | Value |\n"
        content += "|-------|-------|\n"
        content += f"| **Action Type** | {action_type.replace('_', ' ').title()} |\n"

        if amount:
            content += f"| **Amount** | {currency} {amount:,.2f} |\n"

        if recipient:
            content += f"| **Recipient** | {recipient} |\n"

        content += f"| **Purpose** | {purpose or 'N/A'} |\n"
        content += f"| **Source File** | {source_file or 'N/A'} |\n"
        content += f"| **Created** | {timestamp} |\n"
        content += f"| **Priority** | {priority.upper()} |\n\n"

        # Details section
        content += "## Details\n\n"

        # For email actions
        if action_type in ['email', 'email_reply'] and email_content:
            content += "### Email Content\n"
            content += f"**To:** {recipient or 'TBD'}\n"
            content += f"**Subject:** {subject or 'TBD'}\n\n"
            content += "```\n"
            content += email_content + "\n"
            content += "```\n\n"

        # Justification
        content += "### Justification\n"
        content += f"{purpose or 'Action requires human approval per Company_Handbook.md'}\n\n"

        # Risk assessment
        content += "### Risk Assessment\n"
        if amount:
            if amount > 10000:
                risk = "High"
            elif amount > 1000:
                risk = "Medium"
            else:
                risk = "Low"
            content += f"- **Financial Risk**: {risk} (amount: {currency} {amount:,.2f})\n"
        else:
            content += f"- **Risk Level**: Medium (external {action_type.replace('_', ' ')})\n"

        content += "- **Compliance**: Per Company_Handbook.md guidelines\n"
        content += "- **Documentation**: Source file attached\n\n"

        # MCP execution details
        if mcp_tool and mcp_params:
            content += "## MCP Execution Details\n\n"
            content += f"**Tool**: `{mcp_tool}`\n"
            content += "**Parameters**:\n"
            content += "```json\n"
            content += json.dumps(mcp_params, indent=2) + "\n"
            content += "```\n\n"

        # Approval instructions
        content += "## Approval Instructions\n\n"
        content += "### To Approve:\n"
        content += "1. ✅ Review all details above\n"
        content += "2. ✅ Verify information is correct\n"
        content += "3. ✅ Move this file to `Approved/` folder\n"
        content += "4. ✅ Run: `python process_tasks.py`\n\n"

        content += "### To Reject:\n"
        content += "1. ❌ Add rejection reason in Comments section below\n"
        content += "2. ❌ Move this file to `Rejected/` folder\n"
        content += "3. ❌ Run: `python process_tasks.py`\n\n"

        content += "### To Request Changes:\n"
        content += "1. ✏️ Add suggested changes in Comments section below\n"
        content += "2. ✏️ Keep file in `Pending_Approval/`\n"
        content += "3. ✏️ Notify requester for revision\n\n"

        # Comments section
        content += "## Comments\n"
        content += "<!-- Human reviewer can add comments here -->\n\n"

        # Metadata
        content += "---\n"
        content += f"**Approval Status**: ⏳ Pending Human Review\n"
        content += f"**Created by**: HITL Approval Skill v1.0\n"
        content += f"**Timestamp**: {timestamp}\n"

        return content

    def check_and_process_approvals(self) -> int:
        """
        Scan Approved/ folder for approved actions.
        Execute via MCP and move to Done/.

        Returns:
            Number of actions processed
        """
        if not self.config.approved_path.exists():
            self.logger.debug("Approved folder not found")
            return 0

        processed = 0

        self.logger.info("🔍 Scanning Approved/ folder for pending executions...")

        for approval_file in self.config.approved_path.glob("Approval_request_*.md"):
            try:
                content = approval_file.read_text(encoding='utf-8')

                # Check if already executed
                if 'status: executed' in content.lower():
                    self.logger.debug(f"⏭️  Already executed: {approval_file.name}")
                    continue

                self.logger.info(f"✅ Processing approved action: {approval_file.name}")

                # Parse approval file
                params = self.parse_approval_file(content)

                if not params:
                    self.logger.error(f"❌ Failed to parse: {approval_file.name}")
                    continue

                # Execute via MCP
                if params.get('mcp_tool'):
                    self.logger.info(f"🔧 Executing via MCP: {params['mcp_tool']}")

                    result = self.mcp_client.call_tool(
                        tool=params['mcp_tool'],
                        arguments=params.get('mcp_params', {})
                    )

                    if result.get('success'):
                        self.logger.info(f"✅ MCP execution successful!")

                        # Update file status
                        self._update_approval_status(approval_file, 'executed', result)

                        # Move to Done
                        done_path = self.config.done_path / f"Executed_{approval_file.name}"
                        shutil.move(str(approval_file), str(done_path))
                        self.logger.info(f"📁 Moved to Done: {done_path.name}")

                        processed += 1
                    else:
                        error_msg = result.get('error', 'Unknown error')
                        self.logger.error(f"❌ MCP execution failed: {error_msg}")

                else:
                    self.logger.warning(f"⚠️  No MCP tool specified, moving to Done")
                    done_path = self.config.done_path / f"Executed_{approval_file.name}"
                    shutil.move(str(approval_file), str(done_path))
                    processed += 1

            except Exception as e:
                self.logger.error(f"❌ Error processing {approval_file.name}: {e}", exc_info=True)

        return processed

    def parse_approval_file(self, content: str) -> Optional[Dict[str, Any]]:
        """
        Parse approval request file and extract parameters.

        Args:
            content: File content

        Returns:
            Dict with approval parameters
        """
        try:
            params = {
                'status': 'pending',
                'action_type': None,
                'amount': None,
                'currency': 'PKR',
                'recipient': None,
                'purpose': None,
                'mcp_tool': None,
                'mcp_params': {},
                'priority': 'medium'
            }

            # Parse frontmatter (YAML between ---)
            frontmatter_match = re.search(r'---\n(.*?)\n---', content, re.DOTALL)
            if frontmatter_match:
                frontmatter = frontmatter_match.group(1)

                # Extract fields
                for line in frontmatter.split('\n'):
                    if ':' in line:
                        key, value = line.split(':', 1)
                        key = key.strip()
                        value = value.strip()

                        if key == 'status':
                            params['status'] = value
                        elif key == 'action_type':
                            params['action_type'] = value
                        elif key == 'amount':
                            params['amount'] = float(value) if value else None
                        elif key == 'currency':
                            params['currency'] = value
                        elif key == 'mcp_tool':
                            params['mcp_tool'] = value
                        elif key == 'priority':
                            params['priority'] = value

            # Extract recipient from content
            recipient_match = re.search(r'\*\*Recipient\*\*:\s*(.+)', content)
            if recipient_match:
                params['recipient'] = recipient_match.group(1).strip()

            # Extract purpose
            purpose_match = re.search(r'\*\*Purpose\*\*:\s*(.+)', content)
            if purpose_match:
                params['purpose'] = purpose_match.group(1).strip()

            # Extract email parameters if email action
            if params['action_type'] in ['email', 'email_reply']:
                # Extract To
                to_match = re.search(r'\*\*To:\*\*\s*(.+)', content)
                if to_match:
                    params['mcp_params']['to'] = to_match.group(1).strip()

                # Extract Subject
                subject_match = re.search(r'\*\*Subject:\*\*\s*(.+)', content)
                if subject_match:
                    params['mcp_params']['subject'] = subject_match.group(1).strip()

                # Extract Body
                body_match = re.search(r'### Email Content\n.*?```\n(.*?)```', content, re.DOTALL)
                if body_match:
                    params['mcp_params']['body'] = body_match.group(1).strip()

            self.logger.debug(f"Parsed approval params: {params}")
            return params

        except Exception as e:
            self.logger.error(f"Failed to parse approval file: {e}", exc_info=True)
            return None

    def _update_approval_status(self, file_path: Path, status: str, result: Dict = None):
        """Update approval file with execution status."""
        try:
            content = file_path.read_text(encoding='utf-8')

            # Update status
            content = re.sub(
                r'status:\s*\w+',
                f'status: {status}',
                content
            )

            # Add execution info
            if result:
                execution_info = f"\n## Execution Result\n"
                execution_info += f"- **Status**: {status}\n"
                execution_info += f"- **Executed At**: {datetime.now().isoformat()}\n"

                if result.get('message_id'):
                    execution_info += f"- **Message ID**: {result['message_id']}\n"

                content += execution_info

            file_path.write_text(content, encoding='utf-8')
            self.logger.debug(f"Updated {file_path.name} with status: {status}")

        except Exception as e:
            self.logger.error(f"Failed to update approval status: {e}")

    def get_pending_approvals(self) -> List[Path]:
        """Get list of pending approval files."""
        if not self.config.pending_approval_path.exists():
            return []

        pending = []
        for file in self.config.pending_approval_path.glob("Approval_request_*.md"):
            content = file.read_text(encoding='utf-8')
            if 'status: pending' in content.lower():
                pending.append(file)

        return pending

    def detect_sensitivity(self, content: str, handbook: str = "") -> Dict[str, Any]:
        """
        Analyze content to detect if approval is required.

        Args:
            content: Task content
            handbook: Company handbook text (optional)

        Returns:
            Dict with sensitivity analysis
        """
        result = {
            'requires_approval': False,
            'category': None,
            'risk_level': 'low',
            'reason': '',
            'amount_detected': None
        }

        content_lower = content.lower()

        # Check for financial actions
        financial_patterns = [
            (r'payment.*?[\$₨]?(\d+(?:,\d{3})*(?:\.\d+)?)', 'payment'),
            (r'pay.*?[\$₨]?(\d+(?:,\d{3})*(?:\.\d+)?)', 'payment'),
            (r'refund.*?[\$₨]?(\d+(?:,\d{3})*(?:\.\d+)?)', 'refund'),
            (r'invoice.*?[\$₨]?(\d+(?:,\d{3})*(?:\.\d+)?)', 'invoice')
        ]

        for pattern, action_type in financial_patterns:
            match = re.search(pattern, content_lower)
            if match:
                amount_str = match.group(1).replace(',', '')
                try:
                    amount = float(amount_str)
                    result['amount_detected'] = amount
                    result['requires_approval'] = True
                    result['category'] = 'financial'
                    result['risk_level'] = 'high' if amount > 10000 else 'medium'
                    result['reason'] = f'Financial transaction detected: {action_type} of PKR {amount:,.2f}'
                    return result
                except ValueError:
                    pass

        # Check for email communications
        email_patterns = [
            r'send.*email',
            r'reply.*email',
            r'email.*response',
            r'contact.*client',
            r'external.*communication'
        ]

        if any(re.search(pattern, content_lower) for pattern in email_patterns):
            result['requires_approval'] = True
            result['category'] = 'external_communication'
            result['risk_level'] = 'medium'
            result['reason'] = 'External email communication detected'
            return result

        # Check for public posts
        public_patterns = [
            r'linkedin.*post',
            r'social.*media',
            r'public.*announcement',
            r'publish'
        ]

        if any(re.search(pattern, content_lower) for pattern in public_patterns):
            result['requires_approval'] = True
            result['category'] = 'public_content'
            result['risk_level'] = 'medium'
            result['reason'] = 'Public content publication detected'
            return result

        return result


# =============================================================================
# CLI Interface
# =============================================================================

def main():
    """Main CLI entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description='HITL Approval Handler for Sensitive Actions',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python hitl_approval.py --check              # Check pending approvals
  python hitl_approval.py --execute            # Execute approved actions
  python hitl_approval.py --create email       # Create email approval request
  python hitl_approval.py --dry-run            # Test without changes
        """
    )

    parser.add_argument(
        '--check',
        action='store_true',
        help='Check pending approvals'
    )

    parser.add_argument(
        '--execute',
        action='store_true',
        help='Execute approved actions'
    )

    parser.add_argument(
        '--create',
        type=str,
        metavar='TYPE',
        help='Create new approval request (payment, email, linkedin_post)'
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Test without making changes'
    )

    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )

    args = parser.parse_args()

    # Setup
    config = HITLConfig()
    if args.dry_run:
        config.dry_run = True
    if args.verbose:
        config.log_level = 'DEBUG'

    logger = setup_logging(config)
    handler = HITLApprovalHandler(config, logger)

    # Execute command
    if args.check:
        pending = handler.get_pending_approvals()
        logger.info(f"📋 Found {len(pending)} pending approval(s):")
        for p in pending:
            logger.info(f"   - {p.name}")

    elif args.execute:
        processed = handler.check_and_process_approvals()
        logger.info(f"✅ Processed {processed} approved action(s)")

    elif args.create:
        logger.info(f"Creating {args.create} approval request...")
        # This would need additional parameters in real usage
        logger.warning("Use create_approval_request() method with full parameters")

    else:
        # Default: check and execute
        pending = handler.get_pending_approvals()
        logger.info(f"📋 Found {len(pending)} pending approval(s)")

        processed = handler.check_and_process_approvals()
        logger.info(f"✅ Processed {processed} approved action(s)")


if __name__ == '__main__':
    main()
