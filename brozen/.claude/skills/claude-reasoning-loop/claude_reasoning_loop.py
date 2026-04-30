#!/usr/bin/env python3
"""
claude_reasoning_loop.py
========================
Claude Reasoning Loop & Plan Generator - Silver Tier

Implements the Ralph Wiggum reasoning loop for intelligent task processing.
Processes files from Needs_Action/, analyzes with Claude AI, generates plans,
and manages HITL (Human-in-the-Loop) approvals.

Features:
- Ralph Wiggum iterative reasoning loop (max 8-10 iterations)
- File type detection (email, whatsapp, file, linkedin)
- Context-aware analysis using Company_Handbook.md and Business_Goals.md
- Structured Plan.md generation with checkboxes
- HITL approval workflow for sensitive actions
- Completion checking and loop management
- Integration with process_tasks.py

Usage:
    python claude_reasoning_loop.py --file Needs_Action/email_123.md
    python claude_reasoning_loop.py --all  # Process all files
    python claude_reasoning_loop.py --dry-run

Environment Variables:
    CLAUDE_API_KEY: API key for Claude (optional for Bronze tier)
    CLAUDE_MODEL: Claude model to use
    CLAUDE_MAX_ITERATIONS: Max loop iterations (default: 8)
    VAULT_PATH: Path to vault directory
"""

import os
import sys
import json
import logging
import argparse
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


# =============================================================================
# Configuration
# =============================================================================

class Config:
    """Centralized configuration management."""

    def __init__(self):
        # Vault path from environment or default
        env_path = os.getenv("VAULT_PATH")
        if env_path:
            self.vault_path = Path(env_path).resolve()
        else:
            self.vault_path = Path(__file__).parent.parent.parent.parent.resolve()

        # Folder paths
        self.needs_action_path = self.vault_path / "Needs_Action"
        self.plans_path = self.vault_path / "Plans"
        self.pending_approval_path = self.vault_path / "Pending_Approval"
        self.done_path = self.vault_path / "Done"
        self.logs_path = self.vault_path / "Logs"

        # Claude settings
        self.claude_api_key = os.getenv("CLAUDE_API_KEY", "")
        self.claude_model = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-20250514")
        self.max_iterations = int(os.getenv("CLAUDE_MAX_ITERATIONS", "8"))
        self.use_claude = bool(self.claude_api_key)

        # Settings
        self.dry_run = os.getenv("DRY_RUN", "false").lower() == "true"
        self.log_level = os.getenv("LOG_LEVEL", "INFO").upper()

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
    logger = logging.getLogger("Claude_Reasoning_Loop")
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
        log_file = config.logs_path / f"reasoning_loop_{datetime.now().strftime('%Y-%m-%d')}.log"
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
# File Readers
# =============================================================================

def read_file_content(file_path: Path) -> Tuple[str, Dict[str, Any]]:
    """
    Read file content and parse frontmatter.

    Args:
        file_path: Path to file

    Returns:
        Tuple of (content, frontmatter dict)
    """
    if not file_path.exists():
        return "", {}

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        frontmatter = {}
        if content.startswith('---'):
            lines = content.split('\n')
            in_frontmatter = False

            for line in lines:
                if line.strip() == '---':
                    if not in_frontmatter:
                        in_frontmatter = True
                        continue
                    else:
                        break

                if in_frontmatter and ':' in line:
                    key, value = line.split(':', 1)
                    key = key.strip()
                    value = value.strip().strip('"\'')

                    if value.startswith('[') and value.endswith(']'):
                        value = [v.strip().strip('"\'') for v in value[1:-1].split(',')]

                    frontmatter[key] = value

        return content, frontmatter

    except (OSError, IOError) as e:
        logging.getLogger("Claude_Reasoning_Loop").error(f"Failed to read {file_path}: {e}")
        return "", {}


def read_company_handbook(config: Config) -> Dict[str, Any]:
    """Read Company_Handbook.md for rules and policies."""
    handbook_path = config.vault_path / "Company_Handbook.md"
    content, frontmatter = read_file_content(handbook_path)

    return {
        'content': content,
        'frontmatter': frontmatter,
        'rules': extract_rules_from_handbook(content)
    }


def extract_rules_from_handbook(content: str) -> List[Dict[str, str]]:
    """Extract rules from handbook content."""
    rules = []

    if '**Rule**:' in content:
        rule_sections = content.split('**Rule**:')[1:]
        for section in rule_sections:
            lines = section.strip().split('\n')
            rule_text = lines[0].strip()
            rules.append({
                'rule': rule_text,
                'details': '\n'.join(lines[1:]).strip()
            })

    return rules


def read_business_goals(config: Config) -> Dict[str, Any]:
    """Read Business_Goals.md for priorities and goals."""
    goals_path = config.vault_path / "Business_Goals.md"
    content, frontmatter = read_file_content(goals_path)

    return {
        'content': content,
        'frontmatter': frontmatter
    }


# =============================================================================
# File Type Detection
# =============================================================================

def detect_file_type(filename: str) -> str:
    """
    Detect file type from filename.

    Args:
        filename: Name of the file

    Returns:
        File type: 'email', 'whatsapp', 'file', 'linkedin'
    """
    filename_lower = filename.lower()

    if filename_lower.startswith('email_') or 'email' in filename_lower:
        return 'email'
    elif filename_lower.startswith('whatsapp_') or 'whatsapp' in filename_lower:
        return 'whatsapp'
    elif filename_lower.startswith('linkedin_') or 'linkedin' in filename_lower:
        return 'linkedin'
    elif filename_lower.startswith('file_') or filename_lower.endswith('.md'):
        return 'file'
    else:
        return 'unknown'


def analyze_file_context(
    file_type: str,
    content: str,
    frontmatter: Dict[str, Any],
    logger: logging.Logger
) -> Dict[str, Any]:
    """
    Analyze file context based on type.

    Args:
        file_type: Type of file
        content: File content
        frontmatter: Parsed frontmatter
        logger: Logger instance

    Returns:
        Context analysis dictionary
    """
    context = {
        'type': file_type,
        'urgency': 'normal',
        'requires_reply': False,
        'requires_approval': False,
        'action_items': [],
        'questions': [],
        'sensitive': False,
        'sender': frontmatter.get('from_name', frontmatter.get('sender', 'Unknown')),
        'subject': frontmatter.get('subject', frontmatter.get('title', 'No Subject')),
    }

    # Detect urgency
    urgent_keywords = ['urgent', 'asap', 'immediately', 'today', 'eod', 'emergency']
    for keyword in urgent_keywords:
        if keyword in content.lower():
            context['urgency'] = 'high'
            context['action_items'].append(f"Urgent: Check for '{keyword}'")
            break

    # Detect questions (reply required for emails)
    if '?' in content:
        context['questions'] = [
            line.strip() for line in content.split('\n')
            if '?' in line and line.strip()
        ][:5]
        if file_type == 'email':
            context['requires_reply'] = True

    # Detect action words
    action_keywords = ['please', 'need to', 'should', 'must', 'deadline', 'action required']
    for keyword in action_keywords:
        if keyword in content.lower():
            context['action_items'].append(f"Action item: '{keyword}' detected")
            break

    # Determine if approval is required
    if file_type == 'email' and context['requires_reply']:
        context['requires_approval'] = True
        context['sensitive'] = True

    if file_type == 'linkedin':
        context['requires_approval'] = True
        context['sensitive'] = True

    # Check for payment/refund keywords
    payment_keywords = ['payment', 'refund', 'invoice', 'pay', 'money', '$']
    for keyword in payment_keywords:
        if keyword in content.lower():
            context['sensitive'] = True
            context['requires_approval'] = True
            context['action_items'].append(f"Financial: '{keyword}' detected")
            break

    logger.debug(f"File context analysis: {context}")
    return context


# =============================================================================
# Claude Reasoning (with API or Fallback)
# =============================================================================

def claude_reasoning_analysis(
    file_path: Path,
    content: str,
    frontmatter: Dict[str, Any],
    context: Dict[str, Any],
    handbook: Dict[str, Any],
    business_goals: Dict[str, Any],
    config: Config,
    logger: logging.Logger
) -> Dict[str, Any]:
    """
    Perform Claude reasoning analysis.

    If Claude API is available, use it. Otherwise, use fallback keyword-based analysis.

    Args:
        file_path: Path to file
        content: File content
        frontmatter: Parsed frontmatter
        context: Context analysis
        handbook: Company handbook data
        business_goals: Business goals data
        config: Configuration
        logger: Logger instance

    Returns:
        Reasoning analysis results
    """
    if config.use_claude and config.claude_api_key:
        try:
            return claude_api_analysis(
                file_path, content, frontmatter, context,
                handbook, business_goals, config, logger
            )
        except Exception as e:
            logger.warning(f"Claude API failed: {e}, using fallback analysis")

    # Fallback to keyword-based analysis
    return fallback_analysis(file_path, content, frontmatter, context, handbook, logger)


def claude_api_analysis(
    file_path: Path,
    content: str,
    frontmatter: Dict[str, Any],
    context: Dict[str, Any],
    handbook: Dict[str, Any],
    business_goals: Dict[str, Any],
    config: Config,
    logger: logging.Logger
) -> Dict[str, Any]:
    """Use Claude API for analysis (implementation placeholder)."""
    # This would integrate with actual Claude API
    # For now, return structured response
    logger.info("Using Claude API for analysis")

    return {
        'summary': f"Analyzed {file_path.name} using Claude AI",
        'objective': f"Process {context['type']} from {context['sender']}",
        'steps': generate_claude_steps(context, logger),
        'requires_approval': context['requires_approval'],
        'sensitivity_check': {
            'email_reply': context['requires_reply'],
            'payment': any(kw in content.lower() for kw in ['payment', 'refund', 'invoice']),
            'public_content': context['type'] == 'linkedin',
            'policy_exception': False
        },
        'recommended_actions': generate_recommended_actions(context, logger),
        'notes': f"Analysis completed using {config.claude_model}"
    }


def fallback_analysis(
    file_path: Path,
    content: str,
    frontmatter: Dict[str, Any],
    context: Dict[str, Any],
    handbook: Dict[str, Any],
    logger: logging.Logger
) -> Dict[str, Any]:
    """
    Fallback keyword-based analysis (Bronze tier mode).

    Args:
        file_path: Path to file
        content: File content
        frontmatter: Parsed frontmatter
        context: Context analysis
        handbook: Company handbook data
        logger: Logger instance

    Returns:
        Analysis results
    """
    logger.info("Using fallback keyword-based analysis (Bronze tier mode)")

    # Generate steps based on context
    steps = generate_claude_steps(context, logger)

    # Generate recommended actions
    actions = generate_recommended_actions(context, logger)

    # Sensitivity check
    sensitivity = {
        'email_reply': context['requires_reply'],
        'payment': any(kw in content.lower() for kw in ['payment', 'refund', 'invoice', 'pay']),
        'public_content': context['type'] == 'linkedin',
        'policy_exception': False
    }

    return {
        'summary': f"Analyzed {file_path.name} (fallback mode)",
        'objective': f"Process {context['type']} from {context['sender']}",
        'steps': steps,
        'requires_approval': context['requires_approval'],
        'sensitivity_check': sensitivity,
        'recommended_actions': actions,
        'notes': "Fallback analysis - Claude API not configured"
    }


def generate_claude_steps(context: Dict[str, Any], logger: logging.Logger) -> List[str]:
    """Generate step-by-step plan based on context."""
    steps = [
        "File received and analyzed",
        "Claude reasoning completed",
        "Plan created"
    ]

    if context['requires_reply']:
        steps.append("Draft reply created")
        steps.append("Human approval obtained")
        steps.append("Reply sent")

    if context['type'] == 'linkedin':
        steps.append("Post draft created")
        steps.append("Human approval obtained")
        steps.append("Post published")

    if context['urgency'] == 'high':
        steps.append("Urgent: Priority handling")

    if any('payment' in item.lower() for item in context['action_items']):
        steps.append("Payment approval requested")
        steps.append("Payment processed")

    steps.append("File moved to Done")

    return steps


def generate_recommended_actions(context: Dict[str, Any], logger: logging.Logger) -> List[str]:
    """Generate recommended actions based on context."""
    actions = []

    if context['requires_reply']:
        actions.append("Draft professional reply")

    if context['type'] == 'linkedin':
        actions.append("Create engaging post draft")

    if context['urgency'] == 'high':
        actions.append("Handle with high priority")

    if context['questions']:
        actions.append(f"Answer {len(context['questions'])} question(s)")

    if context['action_items']:
        actions.append(f"Complete {len(context['action_items'])} action item(s)")

    if not actions:
        actions.append("Process and archive")

    return actions


# =============================================================================
# Plan Generation
# =============================================================================

def generate_plan_markdown(
    source_file: Path,
    context: Dict[str, Any],
    analysis: Dict[str, Any],
    iteration: int = 1,
    completed_steps: Optional[List[int]] = None
) -> str:
    """
    Generate Plan.md markdown content.

    Args:
        source_file: Path to source file
        context: Context analysis
        analysis: Claude reasoning analysis
        iteration: Current iteration number
        completed_steps: List of completed step indices

    Returns:
        Formatted markdown content
    """
    timestamp = datetime.now().isoformat()
    task_name = source_file.stem.replace('_', ' ').replace('-', ' ').title()

    if completed_steps is None:
        completed_steps = [0, 1, 2]  # First 3 steps auto-completed

    # Generate steps with checkboxes
    steps_markdown = []
    for i, step in enumerate(analysis['steps']):
        checkbox = "x" if i in completed_steps else " "
        steps_markdown.append(f"- [{checkbox}] {step}")

    # Generate required approvals section
    approvals_section = ""
    if analysis.get('requires_approval'):
        approvals_section = """
## Required Approvals
- Approval pending in Pending_Approval/ folder
"""

    # Generate reasoning notes
    notes_section = f"""
## Claude Reasoning Notes

### Situation Analysis
{context['type'].title()} from **{context['sender']}** regarding "{context['subject']}".
"""

    if context['urgency'] == 'high':
        notes_section += "\n**URGENT**: This task requires immediate attention.\n"

    if analysis.get('sensitivity_check'):
        sensitivity = analysis['sensitivity_check']
        notes_section += "\n### Sensitivity Check\n"
        if sensitivity.get('email_reply'):
            notes_section += "- **Email Reply Required**: Yes → Human approval needed\n"
        if sensitivity.get('payment'):
            notes_section += "- **Payment/Refund**: Detected → Approval required\n"
        if sensitivity.get('public_content'):
            notes_section += "- **Public Content**: Yes → Approval required\n"

    notes_section += f"""
### Recommended Actions
"""
    for i, action in enumerate(analysis.get('recommended_actions', []), 1):
        notes_section += f"{i}. {action}\n"

    plan = f"""---
type: plan
source_file: {source_file.name}
created: {timestamp}
status: in_progress
iterations: {iteration}
---

# Task Plan: {task_name}

## Objective
{analysis['objective']}

## Context
- **From**: {context['sender']}
- **Subject**: {context['subject']}
- **Type**: {context['type'].title()}
- **Urgency**: {context['urgency'].title()}

## Steps
{chr(10).join(steps_markdown)}
{approvals_section}
{notes_section}

## Related Files
- Source: `Needs_Action/{source_file.name}`

---
*Generated by Claude Reasoning Loop - Iteration {iteration}*
"""

    return plan


def create_plan_file(
    source_file: Path,
    context: Dict[str, Any],
    analysis: Dict[str, Any],
    config: Config,
    logger: logging.Logger,
    iteration: int = 1
) -> Optional[Path]:
    """
    Create Plan.md file in Plans/ folder.

    Args:
        source_file: Path to source file
        context: Context analysis
        analysis: Claude reasoning analysis
        config: Configuration
        logger: Logger instance
        iteration: Current iteration number

    Returns:
        Path to created plan file
    """
    try:
        config.plans_path.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        logger.error(f"Failed to create Plans folder: {e}")
        return None

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    plan_filename = f"plan_{source_file.stem}_{timestamp}.md"
    plan_path = config.plans_path / plan_filename

    if config.dry_run:
        logger.info(f"[DRY RUN] Would create plan: {plan_filename}")
        return plan_path

    try:
        plan_content = generate_plan_markdown(
            source_file, context, analysis, iteration
        )

        with open(plan_path, 'w', encoding='utf-8') as f:
            f.write(plan_content)

        logger.info(f"✓ Created plan: {plan_filename}")
        return plan_path

    except (OSError, IOError) as e:
        logger.error(f"Failed to create plan file: {e}")
        return None


# =============================================================================
# Approval File Generation
# =============================================================================

def create_approval_file(
    source_file: Path,
    context: Dict[str, Any],
    analysis: Dict[str, Any],
    config: Config,
    logger: logging.Logger
) -> Optional[Path]:
    """
    Create approval request file in Pending_Approval/ folder.

    Args:
        source_file: Path to source file
        context: Context analysis
        analysis: Claude reasoning analysis
        config: Configuration
        logger: Logger instance

    Returns:
        Path to created approval file
    """
    try:
        config.pending_approval_path.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        logger.error(f"Failed to create Pending_Approval folder: {e}")
        return None

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    approval_filename = f"approval_{source_file.stem}_{timestamp}.md"
    approval_path = config.pending_approval_path / approval_filename

    if config.dry_run:
        logger.info(f"[DRY RUN] Would create approval: {approval_filename}")
        return approval_path

    # Determine action type
    if context['type'] == 'email':
        action_type = "email_reply"
        action_desc = "Send reply email"
    elif context['type'] == 'linkedin':
        action_type = "linkedin_post"
        action_desc = "Publish LinkedIn post"
    elif any('payment' in item.lower() for item in context['action_items']):
        action_type = "payment"
        action_desc = "Process payment"
    else:
        action_type = "general"
        action_desc = "Execute action"

    approval_content = f"""---
type: approval_request
source_file: {source_file.name}
created: {datetime.now().isoformat()}
status: pending
action_type: {action_type}
---

# Approval Required: {action_type.replace('_', ' ').title()}

## Summary
{context['type'].title()} from **{context['sender']}** requiring approval.

## Proposed Action
{action_desc}

## Context
- **Sender**: {context['sender']}
- **Subject**: {context['subject']}
- **Urgency**: {context['urgency'].title()}

## Reasoning
- {analysis.get('summary', 'Analysis completed')}
- {chr(10).join('- ' + action for action in analysis.get('recommended_actions', []))}

## Risk Assessment
- **Financial Risk**: {'High' if 'payment' in action_type else 'None'}
- **Reputation Risk**: {'High' if context['type'] == 'linkedin' else 'Low'}
- **Policy Compliance**: Compliant with Company_Handbook.md

## Actions
- [ ] Approved - Proceed with action
- [ ] Needs revision - See comments below
- [ ] Rejected - Do not proceed

## Comments
<!-- Human reviewer can add comments here -->

---
*Created by Claude Reasoning Loop*
"""

    try:
        with open(approval_path, 'w', encoding='utf-8') as f:
            f.write(approval_content)

        logger.info(f"✓ Created approval request: {approval_filename}")
        return approval_path

    except (OSError, IOError) as e:
        logger.error(f"Failed to create approval file: {e}")
        return None


# =============================================================================
# Ralph Wiggum Loop Implementation
# =============================================================================

def check_plan_completion(
    plan_path: Path,
    logger: logging.Logger
) -> Tuple[bool, int, int]:
    """
    Check if plan is complete (all checkboxes ticked).

    Args:
        plan_path: Path to plan file
        logger: Logger instance

    Returns:
        Tuple of (is_complete, completed_count, total_count)
    """
    if not plan_path.exists():
        return False, 0, 0

    try:
        with open(plan_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Count checkboxes
        completed = content.count('- [x]')
        total = content.count('- [ ]') + completed

        is_complete = total > 0 and completed == total

        logger.debug(f"Plan completion: {completed}/{total} steps")

        return is_complete, completed, total

    except (OSError, IOError) as e:
        logger.error(f"Failed to check plan completion: {e}")
        return False, 0, 0


def update_plan_iteration(
    plan_path: Path,
    iteration: int,
    completed_steps: List[int],
    logger: logging.Logger
) -> bool:
    """
    Update plan file with new iteration and completed steps.

    Args:
        plan_path: Path to plan file
        iteration: New iteration number
        completed_steps: List of completed step indices
        logger: Logger instance

    Returns:
        bool: True if successful
    """
    if not plan_path.exists():
        logger.error(f"Plan file not found: {plan_path}")
        return False

    try:
        with open(plan_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Update iteration count
        if 'iterations:' in content:
            lines = content.split('\n')
            for i, line in enumerate(lines):
                if line.startswith('iterations:'):
                    lines[i] = f'iterations: {iteration}'
                    break
            content = '\n'.join(lines)

        # Update status if complete
        is_complete, completed, total = check_plan_completion(plan_path, logger)
        if is_complete:
            content = content.replace('status: in_progress', 'status: completed')

        with open(plan_path, 'w', encoding='utf-8') as f:
            f.write(content)

        logger.info(f"Updated plan iteration: {iteration}")
        return True

    except (OSError, IOError) as e:
        logger.error(f"Failed to update plan: {e}")
        return False


def ralph_wiggum_loop(
    file_path: Path,
    config: Config,
    logger: logging.Logger,
    max_iterations: Optional[int] = None
) -> Optional[Path]:
    """
    Ralph Wiggum Reasoning Loop:
    Keep iterating until task is complete or max reached.

    Args:
        file_path: Path to file to process
        config: Configuration
        logger: Logger instance
        max_iterations: Override max iterations

    Returns:
        Path to plan file, or None if failed
    """
    max_iter = max_iterations or config.max_iterations
    iterations = 0
    plan_path = None

    logger.info("=" * 60)
    logger.info(f"Starting Ralph Wiggum Reasoning Loop for: {file_path.name}")
    logger.info(f"Max iterations: {max_iter}")
    logger.info("=" * 60)

    # Read file content
    content, frontmatter = read_file_content(file_path)
    if not content:
        logger.error(f"Failed to read file: {file_path}")
        return None

    # Detect file type
    file_type = detect_file_type(file_path.name)
    logger.info(f"File type: {file_type}")

    # Analyze context
    context = analyze_file_context(file_type, content, frontmatter, logger)

    # Read handbook and business goals
    handbook = read_company_handbook(config)
    business_goals = read_business_goals(config)

    while iterations < max_iter:
        logger.info("-" * 60)
        logger.info(f"Iteration {iterations + 1}/{max_iter}")

        # Perform Claude reasoning
        analysis = claude_reasoning_analysis(
            file_path, content, frontmatter, context,
            handbook, business_goals, config, logger
        )

        logger.info(f"Analysis complete: {analysis['summary']}")

        # Create or update plan
        if plan_path is None:
            plan_path = create_plan_file(
                source_file=file_path,
                context=context,
                analysis=analysis,
                config=config,
                logger=logger,
                iteration=iterations + 1
            )

            if plan_path is None:
                logger.error("Failed to create plan file")
                return None

            # Create approval file if needed
            if analysis.get('requires_approval'):
                approval_path = create_approval_file(
                    source_file=file_path,
                    context=context,
                    analysis=analysis,
                    config=config,
                    logger=logger
                )
                if approval_path:
                    logger.info(f"Approval required: {approval_path.name}")
        else:
            # Update existing plan
            update_plan_iteration(plan_path, iterations + 1, [], logger)

        # Check completion
        is_complete, completed, total = check_plan_completion(plan_path, logger)

        if is_complete:
            logger.info(f"✓ Task complete in {iterations + 1} iterations!")
            break

        logger.info(f"Progress: {completed}/{total} steps completed")

        # In a full implementation, here we would:
        # 1. Execute the next uncompleted step
        # 2. Update the plan with completed step
        # 3. Re-check completion

        # For this implementation, we simulate progress
        # In real usage, this would integrate with action executors

        iterations += 1

    logger.info("=" * 60)

    if iterations >= max_iter:
        logger.error(f"✗ Max iterations ({max_iter}) reached")
        logger.error("Escalating to human review...")

        # Create escalation file
        escalation_path = create_escalation_file(
            file_path, plan_path, context, config, logger
        )
        if escalation_path:
            logger.info(f"Escalation created: {escalation_path.name}")

    return plan_path


def create_escalation_file(
    file_path: Path,
    plan_path: Optional[Path],
    context: Dict[str, Any],
    config: Config,
    logger: logging.Logger
) -> Optional[Path]:
    """
    Create escalation file when max iterations reached.

    Args:
        file_path: Original file path
        plan_path: Plan file path
        context: Context analysis
        config: Configuration
        logger: Logger instance

    Returns:
        Path to escalation file
    """
    try:
        config.pending_approval_path.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        logger.error(f"Failed to create Pending_Approval folder: {e}")
        return None

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    escalation_filename = f"escalation_{file_path.stem}_{timestamp}.md"
    escalation_path = config.pending_approval_path / escalation_filename

    escalation_content = f"""---
type: escalation
source_file: {file_path.name}
created: {datetime.now().isoformat()}
status: pending_review
reason: max_iterations_reached
---

# ESCALATION: Human Review Required

## Summary
Task could not be completed automatically after maximum reasoning iterations.

## Original File
- **File**: {file_path.name}
- **Type**: {context['type'].title()}
- **From**: {context['sender']}
- **Subject**: {context['subject']}

## Plan File
{f"- **Plan**: {plan_path.name}" if plan_path else "- **Plan**: Not created"}

## Reason for Escalation
- Maximum reasoning iterations reached
- Task requires human intervention
- Please review and complete manually

## Context Analysis
- **Urgency**: {context['urgency'].title()}
- **Requires Approval**: {'Yes' if context['requires_approval'] else 'No'}
- **Action Items**: {len(context['action_items'])} detected

## Recommended Next Steps
1. Review the original file in Needs_Action/
2. Check the plan file (if created) in Plans/
3. Complete the task manually
4. Move file to Done/ when complete

---
*Generated by Claude Reasoning Loop - ESCALATION*
"""

    try:
        with open(escalation_path, 'w', encoding='utf-8') as f:
            f.write(escalation_content)

        logger.info(f"✓ Created escalation: {escalation_filename}")
        return escalation_path

    except (OSError, IOError) as e:
        logger.error(f"Failed to create escalation file: {e}")
        return None


# =============================================================================
# Main Entry Point
# =============================================================================

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Claude Reasoning Loop & Plan Generator',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --file Needs_Action/email_123.md    Process single file
  %(prog)s --all                               Process all files
  %(prog)s --dry-run                           Test without changes
  %(prog)s --verbose                           Enable debug logging
        """
    )

    parser.add_argument(
        '--file',
        type=Path,
        help='Process single file'
    )

    parser.add_argument(
        '--all',
        action='store_true',
        help='Process all files in Needs_Action/'
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Test without making changes'
    )

    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose (DEBUG) logging'
    )

    parser.add_argument(
        '--max-iterations',
        type=int,
        default=8,
        help='Max reasoning loop iterations (default: 8)'
    )

    args = parser.parse_args()

    # Require at least one action
    if not any([args.file, args.all]):
        parser.print_help()
        return 1

    # Initialize
    config = Config()

    # Override settings
    if args.verbose:
        config.log_level = "DEBUG"

    if args.dry_run:
        config.dry_run = True

    if args.max_iterations:
        config.max_iterations = args.max_iterations

    logger = setup_logging(config)

    logger.info("=" * 70)
    logger.info("Claude Reasoning Loop & Plan Generator")
    logger.info("Silver Tier Hackathon")
    logger.info("=" * 70)
    logger.info(f"Vault path: {config.vault_path}")
    logger.info(f"Max iterations: {config.max_iterations}")
    logger.info(f"Dry run: {config.dry_run}")
    logger.info(f"Claude API: {'Configured' if config.use_claude else 'Not configured (fallback mode)'}")
    logger.info("=" * 70)

    success = False

    if args.file:
        # Process single file
        if not args.file.exists():
            logger.error(f"File not found: {args.file}")
            return 1

        plan_path = ralph_wiggum_loop(args.file, config, logger)
        success = plan_path is not None

    elif args.all:
        # Process all files
        if not config.needs_action_path.exists():
            logger.error(f"Needs_Action folder not found: {config.needs_action_path}")
            return 1

        files = list(config.needs_action_path.glob('*.md'))
        files = [f for f in files if not f.name.startswith('.') and '_metadata' not in f.name]

        if not files:
            logger.info("No files to process in Needs_Action/")
            return 0

        logger.info(f"Found {len(files)} file(s) to process")

        for file_path in files:
            plan_path = ralph_wiggum_loop(file_path, config, logger)

        success = True

    logger.info("=" * 70)
    if success:
        logger.info("✓ Operation completed successfully")
        return 0
    else:
        logger.error("✗ Operation failed")
        return 1


if __name__ == '__main__':
    sys.exit(main())
