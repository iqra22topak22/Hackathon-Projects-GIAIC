#!/usr/bin/env python3
"""
process_tasks.py
================
Task Processor for AI Employee Vault - SILVER TIER (Qwen CLI Only)

Reads files from Needs_Action, performs Qwen reasoning, creates Plans,
manages HITL approvals, and moves processed files to Done.

Silver Tier Features:
- Qwen CLI integration for intelligent reasoning
- Ralph Wiggum iterative reasoning loop (max 8 iterations)
- Structured Plan.md generation with checkboxes
- HITL (Human-in-the-Loop) approval workflow
- Context-aware analysis using Company_Handbook.md & Business_Goals.md
- Sensitive action detection (replies, posts, payments, refunds)
- Email MCP integration for sending emails after approval

Usage:
    python process_tasks.py                     # Process all files
    python process_tasks.py --single            # Process one file
    python process_tasks.py --dry-run           # Test without changes
    python process_tasks.py --verbose           # Enable debug logging
    python process_tasks.py --file <path>       # Process specific file

Environment Variables:
    VAULT_PATH: Path to vault directory
    DRY_RUN: If "true", only log actions (default: false)
    LOG_LEVEL: DEBUG, INFO, WARNING, ERROR (default: INFO)
    QWEN_MODEL: Qwen model to use (default: qwen-max)
    QWEN_TIMEOUT: Timeout in seconds (default: 120)
    MAX_ITERATIONS: Max reasoning loop iterations (default: 8)
    MCP_EMAIL_URL: Email MCP server URL (default: http://localhost:3001)
"""

import os
import sys
import io
import json
import shutil
import subprocess
import logging
import time
import requests
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, List, Any, Tuple
from dotenv import load_dotenv

# Fix Windows console encoding for Unicode characters
if sys.platform == 'win32' and not isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# Load environment variables
load_dotenv()


# =============================================================================
# Configuration - Silver Tier
# =============================================================================

class Config:
    """Centralized configuration management - Silver Tier."""

    def __init__(self):
        # Vault path from environment or default
        env_path = os.getenv("VAULT_PATH")
        if env_path:
            self.vault_path = Path(env_path).resolve()
        else:
            self.vault_path = Path(__file__).parent.resolve()

        # Folder paths
        self.needs_action_path = self.vault_path / "Needs_Action"
        self.plans_path = self.vault_path / "Plans"
        self.pending_approval_path = self.vault_path / "Pending_Approval"
        self.done_path = self.vault_path / "Done"
        self.logs_path = self.vault_path / "Logs"

        # Qwen settings - Silver Tier
        self.use_qwen = True
        self.qwen_model = os.getenv("QWEN_MODEL", "qwen-max")
        self.max_iterations = int(os.getenv("MAX_ITERATIONS", "8"))
        self.qwen_timeout = int(os.getenv("QWEN_TIMEOUT", "120"))

        # Settings
        self.dry_run = os.getenv("DRY_RUN", "false").lower() == "true"
        self.log_level = os.getenv("LOG_LEVEL", "INFO").upper()

        # Processing mode
        self.single_run = "--single" in sys.argv or "-1" in sys.argv

        # Ensure folders exist
        self._ensure_folders()

    def _ensure_folders(self):
        """Create necessary folders if they don't exist."""
        for folder in [self.plans_path, self.pending_approval_path, self.done_path, self.logs_path]:
            folder.mkdir(parents=True, exist_ok=True)


# =============================================================================
# Logging Setup
# =============================================================================

def setup_logging(config: Config) -> logging.Logger:
    """Configure logging with file and console handlers."""
    logger = logging.getLogger("AI_Employee_Silver")
    logger.setLevel(getattr(logging, config.log_level, logging.INFO))
    logger.handlers.clear()

    # Formatters
    file_formatter = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_formatter = logging.Formatter(
        '%(levelname)-8s | %(message)s'
    )

    # File handler
    try:
        config.logs_path.mkdir(parents=True, exist_ok=True)
        log_file = config.logs_path / f"silver_processor_{datetime.now().strftime('%Y-%m-%d')}.log"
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
# Qwen CLI Integration - Silver Tier
# =============================================================================

class QwenReasoningEngine:
    def __init__(self, config, logger):
        self.config = config
        self.logger = logger
        self._prepare_path()

    def _prepare_path(self):
        import os
        appdata = os.getenv('APPDATA')
        if appdata:
            npm_path = os.path.join(appdata, 'npm')
            if npm_path not in os.environ.get('PATH', ''):
                os.environ['PATH'] += os.pathsep + npm_path

    def call_qwen(self, prompt):
        import subprocess, re, json
        raw = ""
        try:
            self.logger.info("🧠 Calling Qwen CLI...")

            # Strong JSON forcing
            full_prompt = prompt + "\n\nIMPORTANT: Reply with ONLY valid JSON. No other text. Start with {{ and end with }}."

            # Use stdin to pass the prompt (avoids shell escaping issues)
            result = subprocess.run(
                "qwen",
                input=full_prompt,
                capture_output=True,
                text=True,
                timeout=90,
                shell=True,
                encoding='utf-8',
                errors='replace'
            )

            raw = result.stdout.strip()
            stderr = result.stderr.strip() if result.stderr else ""
            
            self.logger.info(f"Qwen stdout length: {len(raw)}")
            if stderr:
                self.logger.warning(f"Qwen stderr: {stderr[:300]}")
            
            # Check if response is empty or error
            if not raw:
                self.logger.error(f"Qwen returned empty response. stderr: {stderr}")
                return None

            # Extract JSON from markdown code blocks
            # Handle ```json ... ``` or ``` ... ```
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', raw, re.DOTALL)
            if not json_match:
                # Try to find raw JSON
                json_match = re.search(r'(\{.*\})', raw, re.DOTALL)
            
            if json_match:
                json_str = json_match.group(1)
            else:
                json_str = raw

            return json.loads(json_str)

        except subprocess.TimeoutExpired:
            self.logger.error("Qwen call timed out after 90 seconds")
            return None
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse Qwen JSON response: {e}")
            self.logger.error(f"Raw response was: {raw[:500] if raw else '(empty)'}")
            return None
        except Exception as e:
            self.logger.error(f"Qwen call failed: {e}")
            self.logger.error(f"Raw response was: {raw[:500] if raw else '(empty)'}")
            return None

    def analyze_file(self, file_path, content, handbook, goals, previous_plan=None, iteration=1):
        """
        Analyze a task file and generate a plan using Qwen CLI.
        Supports iterative refinement when previous_plan is provided.

        Args:
            file_path: Path to the task file
            content: File content
            handbook: Company handbook text
            goals: Business goals text
            previous_plan: Analysis result from previous iteration (for refinement)
            iteration: Current iteration number (1-based)

        Returns:
            Dict with plan fields or None on failure
        """
        # Build base prompt with task context
        prompt = f"""Task File: {file_path}

Content:
{content}

Rules from Handbook:
{handbook[:2000]}

Business Goals:
{goals[:1000]}

Create a detailed action plan for this task.

Return ONLY this JSON format, nothing else:
{{
  "priority": "high|medium|low",
  "file_type": "email|whatsapp|file|linkedin|other",
  "requires_approval": true|false,
  "plan_title": "Descriptive title of the plan",
  "objective": "Clear statement of what needs to be done",
  "steps": ["Step 1", "Step 2", "Step 3"],
  "reasoning": "Explanation of why these steps were chosen",
  "approval_reason": "Reason why human approval is needed (if applicable)"
}}
"""

        # Add iterative refinement context if previous iteration exists
        if previous_plan and iteration > 1:
            prompt += f"""

---
ITERATION {iteration} - REFINE YOUR PREVIOUS PLAN

Your previous plan (Iteration {iteration - 1}):
{json.dumps(previous_plan, indent=2)}

Review the previous plan and improve it:
- Are all steps actionable and specific?
- Are any steps missing?
- Is the approval assessment correct?
- Can you make the reasoning more detailed?

Return an IMPROVED version of the plan in the same JSON format.
"""

        return self.call_qwen(prompt)

    def create_plan(self, analysis: Dict[str, Any], file_path: Path) -> Optional[Path]:
        """Create a Plan.md file from analysis results."""
        if not analysis:
            self.logger.warning("No analysis data to create plan")
            return None

        plan_filename = f"Plan_{file_path.stem}.md"
        plan_path = self.config.plans_path / plan_filename

        if self.config.dry_run:
            self.logger.info(f"[DRY RUN] Would create plan: {plan_filename}")
            return plan_path

        try:
            timestamp = datetime.now().isoformat()
            steps_md = "\n".join([f"- [ ] {step}" for step in analysis.get('steps', [])])
            
            content = f"""---
type: plan
status: active
created: {timestamp}
source_file: {file_path.name}
priority: {analysis.get('priority', 'medium')}
---

# Plan: {analysis.get('plan_title', 'Task Plan')}

## Objective
{analysis.get('objective', 'No objective specified')}

## Steps
{steps_md}

## Reasoning
{analysis.get('reasoning', 'No reasoning provided')}

## Approval
{"Requires approval: " + analysis.get('approval_reason', 'Not specified') if analysis.get('requires_approval') else 'No approval required'}

## Metadata
- **Created**: {timestamp}
- **Source**: {file_path.name}
- **File Type**: {analysis.get('file_type', 'unknown')}
"""

            with open(plan_path, 'w', encoding='utf-8') as f:
                f.write(content)

            self.logger.info(f"Created plan: {plan_filename}")
            return plan_path

        except (OSError, IOError) as e:
            self.logger.error(f"Failed to create plan: {e}")
            return None


# =============================================================================
# Email MCP Client - Silver Tier Integration
# =============================================================================

class EmailMCPClient:
    """
    Client for communicating with Email MCP server.
    Handles send_email, create_draft, and other email operations.
    
    MCP Server Configuration:
    - URL: http://localhost:3001
    - Tool: "email"
    - Action: "send_email"
    - Parameters: to, subject, body
    """

    def __init__(self, config: Config, logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.base_url = os.getenv("MCP_EMAIL_URL", "http://localhost:3001")
        self.timeout = 30  # HTTP request timeout

    def send_email_via_mcp(self, to: str, subject: str, body: str,
                           html: bool = False, cc: str = None, bcc: str = None,
                           attachments: List[Dict] = None) -> Dict[str, Any]:
        """
        Send an email via MCP server using the 'send_email' tool.
        
        This is the primary method for sending emails after approval.
        
        MCP Server: http://localhost:3001
        Tool: send_email
        Parameters: to, subject, body, html, cc, bcc, attachments

        Args:
            to: Recipient email address (comma-separated for multiple)
            subject: Email subject
            body: Email body content
            html: Whether body is HTML (default: False)
            cc: CC recipients (optional)
            bcc: BCC recipients (optional)
            attachments: List of attachment dicts with filename and content (optional)

        Returns:
            Dict with success status, message_id, and error (if any)
            
        Example:
            >>> result = email_client.send_email_via_mcp(
            ...     to="client@example.com",
            ...     subject="Invoice Ready",
            ...     body="Please find attached..."
            ... )
            >>> if result['success']:
            ...     logger.info(f"Email sent: {result['message_id']}")
        """
        try:
            self.logger.info(f"📧 Sending email via MCP to: {to}")
            self.logger.debug(f"Subject: {subject}")
            self.logger.debug(f"Body length: {len(body)} chars")

            # MCP server expects: {"tool": "send_email", "arguments": {...}}
            payload = {
                "tool": "send_email",
                "arguments": {
                    "to": to,
                    "subject": subject,
                    "body": body
                }
            }

            # Add optional parameters
            if html:
                payload["arguments"]["html"] = html
            if cc:
                payload["arguments"]["cc"] = cc
            if bcc:
                payload["arguments"]["bcc"] = bcc
            if attachments:
                payload["arguments"]["attachments"] = attachments

            self.logger.info(f"🔗 MCP Request: POST {self.base_url}/mcp/call")
            self.logger.debug(f"Payload: {json.dumps(payload, indent=2)[:500]}")

            response = requests.post(
                f"{self.base_url}/mcp/call",
                json=payload,
                timeout=self.timeout,
                headers={"Content-Type": "application/json"}
            )

            self.logger.debug(f"MCP Response status: {response.status_code}")
            result = response.json()

            if result.get("success"):
                message_id = result.get("message_id", "unknown")
                self.logger.info(f"✅ Email sent successfully via MCP! Message ID: {message_id}")
                return {
                    "success": True,
                    "message_id": message_id,
                    "response": result.get("response"),
                    "accepted": result.get("accepted", []),
                    "rejected": result.get("rejected", []),
                    "timestamp": datetime.now().isoformat()
                }
            else:
                error_msg = result.get("error", "Unknown MCP error")
                error_code = result.get("code", "UNKNOWN")
                self.logger.error(f"❌ MCP Email send failed [{error_code}]: {error_msg}")
                return {
                    "success": False,
                    "error": error_msg,
                    "code": error_code,
                    "raw_response": result
                }

        except requests.exceptions.Timeout:
            self.logger.error(f"⏱️  MCP server request timed out after {self.timeout}s")
            return {
                "success": False,
                "error": f"Request timed out after {self.timeout} seconds",
                "code": "TIMEOUT"
            }
        except requests.exceptions.ConnectionError as e:
            self.logger.error(f"🔌 Could not connect to MCP server at {self.base_url}")
            self.logger.error(f"   Error: {e}")
            self.logger.error(f"   Is the MCP server running? Check with: curl {self.base_url}/health")
            return {
                "success": False,
                "error": "Connection failed - MCP server not running",
                "code": "CONNECTION_ERROR"
            }
        except requests.exceptions.HTTPError as e:
            self.logger.error(f"🚫 HTTP error from MCP server: {e.response.status_code}")
            return {
                "success": False,
                "error": f"HTTP {e.response.status_code}",
                "code": "HTTP_ERROR"
            }
        except Exception as e:
            self.logger.error(f"💥 Unexpected error sending email via MCP: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "code": "UNKNOWN_ERROR"
            }

    def check_health(self) -> Dict[str, Any]:
        """Check if MCP server is running and healthy."""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=self.timeout)
            if response.status_code == 200:
                self.logger.info(f"✅ MCP server healthy at {self.base_url}")
                return {"healthy": True, "status_code": 200}
            else:
                self.logger.warning(f"⚠️  MCP server returned status {response.status_code}")
                return {"healthy": False, "status_code": response.status_code}
        except requests.exceptions.ConnectionError:
            self.logger.error(f"❌ MCP server not reachable at {self.base_url}")
            return {"healthy": False, "error": "Connection failed"}
        except Exception as e:
            self.logger.error(f"❌ Health check failed: {e}")
            return {"healthy": False, "error": str(e)}
    
    def create_draft(self, to: str, subject: str, body: str,
                     html: bool = False, cc: str = None, bcc: str = None) -> Dict[str, Any]:
        """Create a draft email without sending."""
        try:
            self.logger.info(f"📝 Creating draft email to: {to}")
            
            payload = {
                "tool": "create_draft",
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
                self.logger.info(f"✅ Draft created! Draft ID: {result.get('draft_id')}")
                return {
                    "success": True,
                    "draft_id": result.get("draft_id"),
                    "thread_id": result.get("thread_id")
                }
            else:
                error_msg = result.get("error", "Unknown error")
                self.logger.error(f"❌ Draft creation failed: {error_msg}")
                return {"success": False, "error": error_msg}
                
        except Exception as e:
            self.logger.error(f"Error creating draft: {e}")
            return {"success": False, "error": str(e)}


# =============================================================================
# Task Processor
# =============================================================================

class TaskProcessor:
    """Main task processor for AI Employee Vault."""

    def __init__(self, config: Config, logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.reasoning_engine = QwenReasoningEngine(config, logger)
        self.email_client = EmailMCPClient(config, logger)

    def get_task_files(self) -> List[Path]:
        """Get all task files from Needs_Action folder."""
        if not self.config.needs_action_path.exists():
            self.logger.warning(f"Needs_Action folder not found: {self.config.needs_action_path}")
            return []

        files = [f for f in self.config.needs_action_path.iterdir() 
                 if f.is_file() and f.suffix in ['.md', '.txt']]
        
        self.logger.info(f"Found {len(files)} task file(s)")
        return files

    def load_context_files(self) -> Tuple[str, str]:
        """Load Company Handbook and Business Goals for context."""
        handbook = ""
        goals = ""

        handbook_path = self.config.vault_path / "Company_Handbook.md"
        goals_path = self.config.vault_path / "Business_Goals.md"

        if handbook_path.exists():
            handbook = handbook_path.read_text(encoding='utf-8')
            self.logger.debug(f"Loaded handbook: {len(handbook)} chars")

        if goals_path.exists():
            goals = goals_path.read_text(encoding='utf-8')
            self.logger.debug(f"Loaded goals: {len(goals)} chars")

        return handbook, goals

    def detect_email_action(self, analysis: Dict[str, Any], content: str) -> Optional[Dict[str, Any]]:
        """
        Detect if the plan contains email sending actions.

        Looks for:
        - "send_email", "reply to email", "send reply" in steps
        - Email-related keywords in objective/reasoning

        Returns email parameters if detected, None otherwise.
        """
        steps = analysis.get('steps', [])
        objective = analysis.get('objective', '').lower()
        reasoning = analysis.get('reasoning', '').lower()
        plan_title = analysis.get('plan_title', '').lower()

        # Check for email-related keywords including 'send reply'
        email_keywords = [
            'send_email', 'send email', 'reply to email', 'email', 
            'reply via email', 'send reply', 'send a reply'
        ]

        has_email_action = any(
            any(kw in step.lower() for kw in email_keywords)
            for step in steps
        )

        if not has_email_action:
            has_email_action = any(
                kw in objective or kw in reasoning or kw in plan_title
                for kw in ['send email', 'reply to email', 'email response', 'send reply']
            )

        if not has_email_action:
            return None

        # Extract email parameters from content or analysis
        email_params = {
            'to': self._extract_email_to(content),
            'subject': analysis.get('email_subject', f"Re: {analysis.get('plan_title', 'Your Request')}"),
            'body': self._generate_email_body(analysis, content),
            'html': False
        }

        self.logger.info(f"📧 Detected email action: to={email_params['to']}, subject={email_params['subject']}")
        return email_params

    def _extract_email_to(self, content: str) -> str:
        """Extract recipient email from content."""
        import re
        email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        matches = re.findall(email_pattern, content)
        return matches[0] if matches else "recipient@example.com"

    def _generate_email_body(self, analysis: Dict[str, Any], content: str) -> str:
        """Generate email body from analysis and content."""
        objective = analysis.get('objective', 'Thank you for your message.')
        reasoning = analysis.get('reasoning', '')
        
        body = f"""Dear Valued Contact,

{objective}

We appreciate your business and look forward to serving you.

Best regards,
AI Employee Team
"""
        return body

    def create_approval_file(self, file_path: Path, analysis: Dict[str, Any], 
                             email_params: Dict[str, Any]) -> Path:
        """
        Create an approval file in Pending_Aproval folder.
        
        This file waits for human approval before sending the email.
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        approval_filename = f"EmailApproval_{file_path.stem}_{timestamp}.md"
        approval_path = self.config.pending_approval_path / approval_filename
        
        if self.config.dry_run:
            self.logger.info(f"[DRY RUN] Would create approval file: {approval_filename}")
            return approval_path
        
        email_body = email_params.get('body', 'No body provided')
        email_subject = email_params.get('subject', 'No subject')
        email_to = email_params.get('to', 'Unknown recipient')
        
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
**To:** {email_to}

## Subject
{email_subject}

## Email Body
```
{email_body}
```

## Context
- **Plan Title:** {analysis.get('plan_title', 'N/A')}
- **Objective:** {analysis.get('objective', 'N/A')}
- **Reasoning:** {analysis.get('reasoning', 'N/A')}
- **Approval Reason:** {analysis.get('approval_reason', 'Email requires approval before sending')}

## Instructions for Approver

To approve this email:
1. Review the email content above
2. Move this file to `Approved/` folder to send the email
3. Or move to `Rejected/` to cancel

After approval, the system will automatically send the email via MCP server.

## Metadata
- **Created**: {datetime.now().isoformat()}
- **Source**: {file_path.name}
- **Action Type**: email_send
- **MCP Tool**: send_email
"""
        
        with open(approval_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        self.logger.info(f"📋 Created approval file: {approval_filename}")
        return approval_path

    def check_and_process_approvals(self) -> int:
        """
        Check for approved email requests and send them via MCP.

        Supports TWO approval methods:
        Method A: User edits status to 'approved' in Pending_Approval/ file
        Method B: User moves file to Approved/ folder (then status is implicitly approved)

        After successful send, files are moved to Done/.
        Failed sends are moved to Failed/.

        Returns number of approvals processed.
        """
        if not self.config.pending_approval_path.exists():
            return 0

        approved_folder = self.config.vault_path / "Approved"
        approved_folder.mkdir(parents=True, exist_ok=True)
        failed_folder = self.config.vault_path / "Failed"
        failed_folder.mkdir(parents=True, exist_ok=True)

        processed = 0

        # --- Method A: Scan Pending_Approval/ for files marked 'status: approved' ---
        for approval_file in self.config.pending_approval_path.glob("EmailApproval_*.md"):
            try:
                content = approval_file.read_text(encoding='utf-8')

                # Check if file has been marked as approved
                if 'status: approved' in content.lower():
                    self.logger.info(f"✅ Processing approved email: {approval_file.name}")

                    # Parse email parameters from approval file
                    email_params = self._parse_approval_file(content)

                    if email_params:
                        # Send email via MCP
                        result = self.email_client.send_email_via_mcp(
                            to=email_params['to'],
                            subject=email_params['subject'],
                            body=email_params['body'],
                            html=email_params.get('html', False)
                        )

                        if result.get('success'):
                            done_path = self.config.done_path / f"Sent_{approval_file.name}"
                            shutil.move(str(approval_file), str(done_path))
                            self.logger.info(f"✅ Email sent and file moved to Done: {done_path.name}")
                            processed += 1
                        else:
                            error_msg = result.get('error', 'Unknown error')
                            error_code = result.get('code', 'UNKNOWN')
                            self.logger.error(f"❌ Failed to send email via MCP [{error_code}]: {error_msg}")
                            failed_path = failed_folder / f"Failed_{approval_file.name}"
                            shutil.move(str(approval_file), str(failed_path))
                            self.logger.info(f"📁 Moved to Failed folder: {failed_path.name}")
                    else:
                        self.logger.warning(f"Could not parse email params from {approval_file.name}")

            except Exception as e:
                self.logger.error(f"Error processing approval {approval_file.name}: {e}")

        # --- Method B: Scan Approved/ for files moved there by human ---
        # When a user moves an approval file to Approved/, treat it as implicitly approved
        for approval_file in approved_folder.glob("EmailApproval_*.md"):
            try:
                content = approval_file.read_text(encoding='utf-8')
                self.logger.info(f"✅ Processing approved email (from Approved/): {approval_file.name}")

                email_params = self._parse_approval_file(content)

                if email_params:
                    result = self.email_client.send_email_via_mcp(
                        to=email_params['to'],
                        subject=email_params['subject'],
                        body=email_params['body'],
                        html=email_params.get('html', False)
                    )

                    if result.get('success'):
                        done_path = self.config.done_path / f"Sent_{approval_file.name}"
                        shutil.move(str(approval_file), str(done_path))
                        self.logger.info(f"✅ Email sent and file moved to Done: {done_path.name}")
                        processed += 1
                    else:
                        error_msg = result.get('error', 'Unknown error')
                        error_code = result.get('code', 'UNKNOWN')
                        self.logger.error(f"❌ Failed to send email via MCP [{error_code}]: {error_msg}")
                        failed_path = failed_folder / f"Failed_{approval_file.name}"
                        shutil.move(str(approval_file), str(failed_path))
                        self.logger.info(f"📁 Moved to Failed folder: {failed_path.name}")
                else:
                    # No email params found — just move to Done as a generic approval
                    done_path = self.config.done_path / f"Approved_{approval_file.name}"
                    shutil.move(str(approval_file), str(done_path))
                    self.logger.info(f"✅ Approval acknowledged (no email): {done_path.name}")
                    processed += 1

            except Exception as e:
                self.logger.error(f"Error processing approved file {approval_file.name}: {e}")

        return processed

    def _parse_approval_file(self, content: str) -> Optional[Dict[str, Any]]:
        """Parse email parameters from approval file content."""
        import re
        
        # Extract To
        to_match = re.search(r'\*\*To:\*\*\s*(.+)', content)
        to = to_match.group(1).strip() if to_match else None
        
        # Extract Subject
        subject_match = re.search(r'## Subject\s*\n(.+?)(?=##|\n\n|$)', content, re.IGNORECASE)
        subject = subject_match.group(1).strip() if subject_match else "No Subject"
        
        # Extract Body
        body_match = re.search(r'## Email Body\s*\n```\n(.*?)```', content, re.DOTALL)
        body = body_match.group(1).strip() if body_match else ""
        
        if not to:
            return None

        return {
            'to': to,
            'subject': subject,
            'body': body,
            'html': False
        }

    def _detect_linkedin_action(self, analysis: Dict[str, Any], content: str) -> bool:
        """
        Detect if the task requires a LinkedIn post.

        Checks analysis file_type, plan_title, and steps for LinkedIn indicators.
        """
        file_type = analysis.get('file_type', '').lower()
        if file_type == 'linkedin':
            return True

        plan_title = analysis.get('plan_title', '').lower()
        reasoning = analysis.get('reasoning', '').lower()
        steps = ' '.join(analysis.get('steps', [])).lower()
        content_lower = content.lower()

        linkedin_keywords = [
            'linkedin', 'post', 'social media', 'publish',
            'business goal', 'promotion', 'marketing'
        ]

        return any(
            kw in plan_title or kw in reasoning or kw in steps or kw in content_lower
            for kw in linkedin_keywords
        )

    def _trigger_linkedin_post(self, dry_run: bool = False) -> bool:
        """
        Trigger the LinkedIn poster skill to generate a pending post.

        Always uses --pending mode for human-in-the-loop safety.
        Returns True if poster was triggered successfully.
        """
        try:
            poster_path = (
                self.config.vault_path
                / ".claude"
                / "skills"
                / "linkedin-poster"
                / "linkedin_poster.py"
            )

            if not poster_path.exists():
                self.logger.warning(
                    f"LinkedIn poster not found at: {poster_path}"
                )
                self.logger.warning(
                    "Install the LinkedIn poster skill to enable automatic posting."
                )
                return False

            # Always use --pending mode for human approval workflow
            cmd = ["python", str(poster_path), "--pending"]
            if dry_run or self.config.dry_run:
                cmd.append("--dry-run")

            self.logger.info(f"🔗 Triggering LinkedIn poster: {' '.join(cmd)}")

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60,
                cwd=str(self.config.vault_path),
            )

            if result.returncode == 0:
                self.logger.info("✅ LinkedIn poster triggered successfully")
                if result.stdout:
                    self.logger.debug(f"Poster output: {result.stdout[:200]}")
                return True
            else:
                self.logger.warning(
                    f"LinkedIn poster exited with code {result.returncode}"
                )
                if result.stderr:
                    self.logger.warning(f"Poster stderr: {result.stderr[:300]}")
                return False

        except subprocess.TimeoutExpired:
            self.logger.error("LinkedIn poster timed out after 60 seconds")
            return False
        except Exception as e:
            self.logger.error(f"Failed to trigger LinkedIn poster: {e}")
            return False

    def ralph_wiggum_reasoning_loop(self, file_path: Path, content: str,
                                     handbook: str, goals: str,
                                     max_iterations: int = None) -> Dict[str, Any]:
        """
        Ralph Wiggum Iterative Reasoning Loop.
        
        Performs iterative analysis with max 8 iterations (configurable).
        Each iteration refines the plan based on previous results.
        
        Silver Tier: Includes email action detection and approval handling.
        """
        if max_iterations is None:
            max_iterations = self.config.max_iterations
        
        self.logger.info(f"🔄 Starting Ralph Wiggum reasoning loop (max {max_iterations} iterations)")
        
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
                self.logger.warning(f"Iteration {iteration}: No analysis returned")
                continue
            
            # Check if we have a complete plan
            if analysis.get('plan_title') and analysis.get('steps'):
                self.logger.info(f"✓ Iteration {iteration}: Complete plan generated")
                
                # Detect email actions
                email_params = self.detect_email_action(analysis, content)
                
                if email_params and analysis.get('requires_approval', False):
                    self.logger.info("📧 Email action detected with approval requirement")
                    analysis['email_params'] = email_params
                    return analysis
                
                return analysis
            
            previous_analysis = analysis
        
        self.logger.warning(f"Reasoning loop completed without conclusive plan")
        return previous_analysis or {}

    def process_file(self, file_path: Path) -> bool:
        """
        Process a single task file with full Silver Tier workflow.
        
        Workflow:
        1. Load content and context
        2. Run Ralph Wiggum reasoning loop
        3. Create Plan.md
        4. If email action detected + requires approval → create Pending_Aproval file
        5. If LinkedIn post detected → trigger LinkedIn poster (pending approval mode)
        6. Move processed file to Done
        """
        self.logger.info(f"Processing: {file_path.name}")

        try:
            content = file_path.read_text(encoding='utf-8')
            handbook, goals = self.load_context_files()

            # Run Ralph Wiggum reasoning loop
            analysis = self.ralph_wiggum_reasoning_loop(
                file_path=file_path,
                content=content,
                handbook=handbook,
                goals=goals
            )

            if analysis:
                self.logger.info(f"Analysis complete: {analysis.get('plan_title', 'N/A')}")
                
                # Create Plan.md
                plan_path = self.reasoning_engine.create_plan(analysis, file_path)
                if plan_path:
                    self.logger.info(f"Plan created: {plan_path.name}")
                
                # Check for email action requiring approval
                email_params = self.detect_email_action(analysis, content)
                
                if email_params and analysis.get('requires_approval', False):
                    self.logger.info("📧 Email action requires approval - creating Pending_Aproval file")
                    approval_path = self.create_approval_file(file_path, analysis, email_params)
                    
                    # Move original file to Done with note
                    done_path = self.config.done_path / f"Pending_{file_path.name}"
                    if not self.config.dry_run:
                        shutil.move(str(file_path), str(done_path))
                        self.logger.info(f"File moved to Done (pending approval): {done_path.name}")
                    
                    return True

                # Check for LinkedIn post action
                if self._detect_linkedin_action(analysis, content):
                    self.logger.info("🔗 LinkedIn post action detected - triggering poster")
                    self._trigger_linkedin_post()
                    
                    # Move file to Done
                    if not self.config.dry_run:
                        done_path = self.config.done_path / file_path.name
                        shutil.move(str(file_path), str(done_path))
                        self.logger.info(f"File moved to Done: {done_path.name}")
                    
                    return True
                
                # No approval needed - move to Done
                if not self.config.dry_run:
                    done_path = self.config.done_path / file_path.name
                    shutil.move(str(file_path), str(done_path))
                    self.logger.info(f"File moved to Done: {done_path.name}")
                
                return True
            else:
                self.logger.warning("Reasoning loop returned no results")
                self._create_basic_plan(file_path, content)
                return True

            return False

        except Exception as e:
            self.logger.error(f"Failed to process {file_path.name}: {e}")
            return False

    def _create_basic_plan(self, file_path: Path, content: str) -> Optional[Path]:
        """Create a basic plan without AI analysis."""
        plan_filename = f"Plan_{file_path.stem}_basic.md"
        plan_path = self.config.plans_path / plan_filename

        if self.config.dry_run:
            self.logger.info(f"[DRY RUN] Would create basic plan: {plan_filename}")
            return plan_path

        try:
            timestamp = datetime.now().isoformat()
            content_md = f"""---
type: plan
status: active
created: {timestamp}
source_file: {file_path.name}
priority: medium
---

# Plan: Process {file_path.name}

## Objective
Process the task described in the source file.

## Steps
- [ ] Review task content
- [ ] Determine required actions
- [ ] Execute actions
- [ ] Move to Done

## Notes
Basic plan created (AI analysis unavailable)

## Metadata
- **Created**: {timestamp}
- **Source**: {file_path.name}
"""

            with open(plan_path, 'w', encoding='utf-8') as f:
                f.write(content_md)

            self.logger.info(f"Created basic plan: {plan_filename}")
            return plan_path

        except (OSError, IOError) as e:
            self.logger.error(f"Failed to create basic plan: {e}")
            return None

    def run(self) -> int:
        """
        Run the task processor with full Silver Tier workflow.
        
        1. First, check and process any pending approvals (send approved emails)
        2. Then process new task files from Needs_Action
        """
        self.logger.info("=" * 50)
        self.logger.info("AI Employee Task Processor - Silver Tier")
        self.logger.info("=" * 50)
        self.logger.info(f"Vault: {self.config.vault_path}")
        self.logger.info(f"Using Qwen: {self.config.use_qwen}")
        self.logger.info(f"Dry Run: {self.config.dry_run}")
        self.logger.info("=" * 50)

        # Step 1: Check for approved emails to send
        self.logger.info("\n📋 Checking pending approvals...")
        approvals_processed = self.check_and_process_approvals()
        if approvals_processed > 0:
            self.logger.info(f"✅ Processed {approvals_processed} approval(s)")
        else:
            self.logger.info("No approvals to process")

        # Step 2: Process new task files
        self.logger.info("\n📁 Processing new tasks...")
        task_files = self.get_task_files()

        if not task_files:
            self.logger.info("No tasks to process")
            return approvals_processed

        processed = 0
        for file_path in task_files:
            if self.process_file(file_path):
                processed += 1
            if self.config.single_run:
                break

        self.logger.info(f"\n{'='*50}")
        self.logger.info(f"Summary:")
        self.logger.info(f"  - Approvals processed: {approvals_processed}")
        self.logger.info(f"  - New tasks processed: {processed}")
        self.logger.info(f"{'='*50}")
        
        return approvals_processed + processed


# =============================================================================
# Main Entry Point
# =============================================================================

def main():
    """Entry point."""
    config = Config()
    logger = setup_logging(config)
    processor = TaskProcessor(config, logger)
    result = processor.run()
    sys.exit(0 if result >= 0 else 1)


if __name__ == "__main__":
    main()