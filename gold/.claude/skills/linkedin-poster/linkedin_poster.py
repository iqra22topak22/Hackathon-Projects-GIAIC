#!/usr/bin/env python3
"""
linkedin_poster.py
==================
LinkedIn Business Poster - Silver Tier Hackathon (Updated 2026)

Automatically generates and posts professional LinkedIn sales posts
based on current business data from Business_Goals.md and Dashboard.md.

API Changes (2026):
- Uses LinkedIn Posts API (/rest/posts) instead of deprecated /ugcPosts
- LinkedIn-Version: 202504 header required
- X-Restli-Protocol-Version: 2.0.0 header required
- New payload structure with com.linkedin.posts.PostContent
- Required scopes: openid profile email w_member_social

Features:
- Reads business data from vault markdown files
- Generates engaging LinkedIn posts (120-220 words)
- Supports dry-run mode for testing
- Human-in-the-loop via Pending_Approval folder
- Proper error handling and logging
- URN management for LinkedIn API

Usage:
    python linkedin_poster.py --fetch-urn     # First-time URN setup
    python linkedin_poster.py --dry-run       # Test without posting
    python linkedin_poster.py --post          # Create real post
    python linkedin_poster.py --pending       # Create for approval

Environment Variables:
    LINKEDIN_ACCESS_TOKEN: LinkedIn API access token
    VAULT_PATH: Path to vault directory (optional)
    DRY_RUN: If "true", only log actions without posting
    LOG_LEVEL: Logging level (DEBUG, INFO, WARNING, ERROR)
"""

import os
import sys
import json
import logging
import argparse
import random
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List
from dotenv import load_dotenv

# Third-party imports
try:
    import requests
except ImportError:
    print("Error: 'requests' library not installed. Run: pip install requests")
    sys.exit(1)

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
        self.plans_path = self.vault_path / "Plans"
        self.pending_approval_path = self.vault_path / "Pending_Approval"
        self.logs_path = self.vault_path / "Logs"

        # LinkedIn API settings
        self.access_token = os.getenv("LINKEDIN_ACCESS_TOKEN", "")
        self.base_url = "https://api.linkedin.com"

        # LinkedIn Posts API version (2026)
        self.linkedin_version = "202504"  # Latest stable version

        # Settings
        self.dry_run = os.getenv("DRY_RUN", "false").lower() == "true"
        self.log_level = os.getenv("LOG_LEVEL", "INFO").upper()

        # Ensure folders exist
        self._ensure_folders()

    def _ensure_folders(self):
        """Create necessary folders if they don't exist."""
        for folder in [self.plans_path, self.pending_approval_path, self.logs_path]:
            folder.mkdir(parents=True, exist_ok=True)


# =============================================================================
# Logging Setup
# =============================================================================

def setup_logging(config: Config) -> logging.Logger:
    """
    Configure logging with file and console handlers.

    Args:
        config: Configuration object

    Returns:
        Logger instance
    """
    logger = logging.getLogger("LinkedIn_Poster")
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

    # File handler - LinkedIn posts log
    try:
        log_file = config.logs_path / "linkedin_posts.log"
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
# Data Readers
# =============================================================================

def read_markdown_frontmatter(file_path: Path) -> Dict[str, Any]:
    """
    Read and parse YAML-like frontmatter from markdown file.

    Args:
        file_path: Path to markdown file

    Returns:
        Dictionary with frontmatter fields
    """
    frontmatter = {}

    if not file_path.exists():
        return frontmatter

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Simple YAML-like parsing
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

                    # Parse lists
                    if value.startswith('[') and value.endswith(']'):
                        value = [v.strip().strip('"\'') for v in value[1:-1].split(',')]

                    # Parse numbers
                    try:
                        if '.' in value:
                            value = float(value)
                        else:
                            value = int(value)
                    except ValueError:
                        pass

                    frontmatter[key] = value
    except (OSError, IOError) as e:
        pass

    return frontmatter


def read_business_goals(config: Config) -> Dict[str, Any]:
    """
    Read business goals data from Business_Goals.md.

    Args:
        config: Configuration object

    Returns:
        Dictionary with business goals data
    """
    file_path = config.vault_path / "Business_Goals.md"
    data = {
        'frontmatter': read_markdown_frontmatter(file_path),
        'content': '',
        'revenue_goals': [],
        'active_projects': [],
        'kpis': [],
        'bottlenecks': []
    }

    if not file_path.exists():
        return data

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            data['content'] = content

        # Extract revenue goals from table
        lines = content.split('\n')
        in_revenue_table = False
        in_projects_table = False
        in_kpi_section = False

        for line in lines:
            # Revenue table detection
            if '| Month | Target | Actual |' in line:
                in_revenue_table = True
                continue
            if in_revenue_table:
                if line.startswith('|---') or line.startswith('|-'):
                    continue
                if line.startswith('|') and '|' in line[1:]:
                    parts = [p.strip() for p in line.split('|') if p.strip()]
                    if len(parts) >= 4 and parts[0] not in ['Month', '---']:
                        data['revenue_goals'].append({
                            'month': parts[0],
                            'target': parts[1],
                            'actual': parts[2],
                            'status': parts[3] if len(parts) > 3 else ''
                        })
                else:
                    in_revenue_table = False

            # Projects table detection
            if '| Project | Status | Priority |' in line:
                in_projects_table = True
                continue
            if in_projects_table:
                if line.startswith('|---') or line.startswith('|-'):
                    continue
                if line.startswith('|') and '|' in line[1:]:
                    parts = [p.strip() for p in line.split('|') if p.strip()]
                    if len(parts) >= 4 and 'Project' not in parts[0]:
                        data['active_projects'].append({
                            'project': parts[0],
                            'status': parts[1],
                            'priority': parts[2],
                            'deadline': parts[3] if len(parts) > 3 else ''
                        })
                else:
                    in_projects_table = False

            # KPI section detection
            if '## Key Performance Indicators' in line or '### Key Performance Indicators' in line:
                in_kpi_section = True
                continue
            if in_kpi_section:
                if line.startswith('- '):
                    kpi = line[2:].strip()
                    if kpi:
                        data['kpis'].append(kpi)
                elif line.startswith('##') and 'Key Performance' not in line:
                    in_kpi_section = False

    except (OSError, IOError) as e:
        pass

    return data


def read_dashboard(config: Config) -> Dict[str, Any]:
    """
    Read dashboard data from Dashboard.md.

    Args:
        config: Configuration object

    Returns:
        Dictionary with dashboard data
    """
    file_path = config.vault_path / "Dashboard.md"
    data = {
        'frontmatter': read_markdown_frontmatter(file_path),
        'content': '',
        'active_tasks': [],
        'recent_activity': [],
        'quick_stats': {}
    }

    if not file_path.exists():
        return data

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            data['content'] = content

        # Extract quick stats
        lines = content.split('\n')
        in_stats_section = False

        for line in lines:
            if '## Quick Stats' in line:
                in_stats_section = True
                continue
            if in_stats_section:
                if line.startswith('##'):
                    in_stats_section = False
                elif ':' in line and '**' in line:
                    parts = line.split(':', 1)
                    if len(parts) == 2:
                        key = parts[0].replace('**', '').strip()
                        value = parts[1].strip()
                        data['quick_stats'][key] = value

    except (OSError, IOError) as e:
        pass

    return data


# =============================================================================
# Post Generator
# =============================================================================

class LinkedInPostGenerator:
    """Generates professional LinkedIn posts from business data."""

    # Hook templates
    HOOKS = [
        "🚀 Struggling to keep up with customer inquiries while scaling your business?",
        "💼 Tired of losing leads due to slow response times?",
        "⚡ Want to automate your business operations and save 20+ hours per week?",
        "📊 Is your team overwhelmed with repetitive tasks that kill productivity?",
        "🎯 Looking to scale your business without scaling your workload?",
        "💡 What if you could respond to customers in 30 seconds, 24/7?",
        "🔥 Still doing manual data entry in 2026? There's a better way.",
        "📈 Ready to cut operational costs by 60% while improving service?"
    ]

    # Problem statements
    PROBLEMS = [
        "Most businesses lose 30% of leads due to slow response times.",
        "The average professional spends 4 hours daily on repetitive tasks.",
        "60% of customer inquiries go unanswered after business hours.",
        "Manual processes cost businesses 25% more in operational overhead.",
        "Slow response times can reduce customer satisfaction by 40%.",
        "Teams waste 15+ hours weekly on data entry and task management."
    ]

    # Solution statements
    SOLUTIONS = [
        "Our AI Employee system automates customer communication, task processing, and lead follow-up 24/7.",
        "AI-powered automation handles repetitive tasks while you focus on growth.",
        "Smart AI Employees work around the clock, never missing a customer query or deadline.",
        "Automated workflows process tasks instantly, freeing your team for high-value work.",
        "Our AI system integrates with your existing tools to streamline operations end-to-end."
    ]

    # Savings highlights
    SAVINGS = [
        "💰 Save 20+ hours/week on repetitive tasks\n📈 Increase lead conversion by 3x\n⚡ Never miss a customer query again",
        "💰 Cut operational costs by 60%\n📈 Respond to customers in under 30 seconds\n⚡ Process tasks 10x faster",
        "💰 Save $5,000+ monthly in labor costs\n📈 99% task accuracy rate\n⚡ 24/7 availability without overtime",
        "💰 Reduce response time from hours to seconds\n📈 3x more leads converted\n⚡ Zero missed deadlines",
        "💰 40% reduction in operational overhead\n📈 2x productivity per team member\n⚡ Instant task processing"
    ]

    # CTAs
    CTAS = [
        "Ready to transform your business operations? DM me for a free demo!",
        "Want to see it in action? Send me a DM for a personalized demo!",
        "Curious how AI can help your business? Let's chat - DM me!",
        "Ready to automate and scale? Drop me a message for a demo!",
        "Interested in cutting costs and boosting productivity? DM for details!"
    ]

    # Hashtags
    HASHTAGS = [
        "#AI",
        "#Automation",
        "#Productivity",
        "#DigitalEmployee",
        "#BusinessGrowth",
        "#AIAutomation",
        "#BusinessAutomation",
        "#DigitalTransformation",
        "#Efficiency",
        "#Innovation"
    ]

    def __init__(self, business_data: Dict[str, Any], dashboard_data: Dict[str, Any]):
        """
        Initialize post generator with business data.

        Args:
            business_data: Data from Business_Goals.md
            dashboard_data: Data from Dashboard.md
        """
        self.business_data = business_data
        self.dashboard_data = dashboard_data

    def generate_post(self) -> str:
        """
        Generate a complete LinkedIn post.

        Returns:
            Formatted post text (120-220 words)
        """
        # Select random components
        hook = random.choice(self.HOOKS)
        problem = random.choice(self.PROBLEMS)
        solution = random.choice(self.SOLUTIONS)
        savings = random.choice(self.SAVINGS)
        cta = random.choice(self.CTAS)

        # Select 3-5 hashtags
        num_hashtags = random.randint(3, 5)
        hashtags = random.sample(self.HASHTAGS, num_hashtags)
        hashtag_str = " ".join(hashtags)

        # Build post
        post = f"""{hook}

{problem}

{solution}

{savings}

{cta}

{hashtag_str}"""

        # Validate word count
        word_count = len(post.split())
        if word_count < 120:
            post += "\n\nTrusted by businesses looking to scale efficiently and sustainably."
        elif word_count > 220:
            lines = post.split('\n')
            while len(post.split()) > 220 and len(lines) > 5:
                lines.pop(-2)
                post = '\n'.join(lines)

        return post

    def generate_personalized_post(self) -> str:
        """
        Generate a post personalized with actual business data.

        Returns:
            Formatted post text with real metrics
        """
        revenue_goals = self.business_data.get('revenue_goals', [])
        projects = self.business_data.get('active_projects', [])
        kpis = self.business_data.get('kpis', [])

        # Build personalized content
        parts = []

        # Hook
        parts.append(random.choice(self.HOOKS))

        # Problem with data context
        if revenue_goals:
            active_goals = [g for g in revenue_goals if 'Pending' not in g.get('status', '')]
            if active_goals:
                parts.append("Setting ambitious revenue goals while managing operations manually is tough.")
            else:
                parts.append(random.choice(self.PROBLEMS))
        else:
            parts.append(random.choice(self.PROBLEMS))

        # Solution
        if projects:
            active_projects = [p for p in projects if 'In Progress' in p.get('status', '')]
            if active_projects:
                project_names = [p['project'] for p in active_projects[:2]]
                parts.append(f"We're actively working on {', '.join(project_names)} to bring you cutting-edge AI automation solutions.")
            parts.append(random.choice(self.SOLUTIONS))
        else:
            parts.append(random.choice(self.SOLUTIONS))

        # Savings
        parts.append(random.choice(self.SAVINGS))

        # CTA
        parts.append(random.choice(self.CTAS))

        # Add KPIs if available
        if kpis:
            temp_post = "\n\n".join(parts)
            kpi_text = f"\n\nWe track: {', '.join(kpis[:3])}"
            if len(temp_post.split()) + len(kpi_text.split()) <= 220:
                parts.append(kpi_text)

        # Hashtags
        num_hashtags = random.randint(3, 5)
        hashtags = random.sample(self.HASHTAGS, num_hashtags)
        parts.append("\n\n" + " ".join(hashtags))

        post = "\n\n".join(parts)

        # Final word count check
        word_count = len(post.split())
        if word_count < 120:
            post += "\n\nJoin the automation revolution today!"
        elif word_count > 220:
            post = "\n\n".join(parts[:5])
            post += f"\n\n{' '.join(hashtags)}"

        return post


# =============================================================================
# LinkedIn API Client (Posts API 2026)
# =============================================================================

class LinkedInClient:
    """
    LinkedIn API client for posting using Posts API (2026).

    Updated 2026:
    - Uses /rest/posts endpoint (replaces deprecated /ugcPosts)
    - LinkedIn-Version: 202504 header required
    - X-Restli-Protocol-Version: 2.0.0 header required
    - New payload structure with com.linkedin.posts.PostContent
    Required scopes: openid profile email w_member_social
    """

    def __init__(self, access_token: str, config: Config):
        """
        Initialize LinkedIn API client.

        Args:
            access_token: LinkedIn API access token
            config: Configuration object
        """
        self.access_token = access_token
        self.base_url = config.base_url
        self.linkedin_version = config.linkedin_version
        self.session = requests.Session()
        
        # Updated headers for Posts API (2026)
        self.session.headers.update({
            'Authorization': f'Bearer {access_token}',
            'LinkedIn-Version': self.linkedin_version,
            'X-Restli-Protocol-Version': '2.0.0',
            'Content-Type': 'application/json'
        })
        
        self.logger = logging.getLogger("LinkedIn_Poster")

    def fetch_person_urn(self) -> Optional[str]:
        """
        Fetch the authenticated user's Person URN using /v2/userinfo.

        Updated: Uses 'sub' field from response instead of 'id'
        Required scopes: openid profile email w_member_social

        Returns:
            Person URN string or None if failed
        """
        # Use /v2/userinfo endpoint (not deprecated)
        endpoint = f"{self.base_url}/v2/userinfo"

        self.logger.debug(f"Fetching URN from: {endpoint}")

        try:
            response = self.session.get(endpoint)

            self.logger.debug(f"Response status: {response.status_code}")

            if response.status_code == 200:
                data = response.json()
                self.logger.debug(f"Response data keys: {list(data.keys())}")

                # Extract 'sub' field (contains person ID)
                sub = data.get('sub')

                if sub:
                    # Build URN from sub
                    urn = f"urn:li:person:{sub}"
                    self.logger.info(f"Fetched Person URN: {urn}")
                    return urn
                else:
                    self.logger.error("No 'sub' field in response. Check token scopes.")
                    self.logger.error(f"Full response: {json.dumps(data, indent=2)}")
                    return None
            else:
                self._handle_error(response, "fetch URN")
                return None

        except requests.exceptions.RequestException as e:
            self.logger.error(f"Network error fetching URN: {e}")
            return None
        except json.JSONDecodeError as e:
            self.logger.error(f"JSON decode error: {e}")
            self.logger.error(f"Response text: {response.text[:500] if 'response' in dir() else 'N/A'}")
            return None

    def save_urn(self, urn: str, config: Config) -> bool:
        """
        Save URN to file.

        Args:
            urn: Person URN to save
            config: Configuration object

        Returns:
            bool: True if successful
        """
        urn_file = config.vault_path / "urn.txt"

        try:
            with open(urn_file, 'w', encoding='utf-8') as f:
                f.write(urn)
            self.logger.info(f"Saved URN to {urn_file}")
            return True
        except (OSError, IOError) as e:
            self.logger.error(f"Failed to save URN: {e}")
            return False

    def load_urn(self, config: Config) -> Optional[str]:
        """
        Load URN from file.

        Args:
            config: Configuration object

        Returns:
            Person URN or None if not found
        """
        urn_file = config.vault_path / "urn.txt"

        if not urn_file.exists():
            self.logger.debug("URN file not found")
            return None

        try:
            with open(urn_file, 'r', encoding='utf-8') as f:
                urn = f.read().strip()
            self.logger.debug(f"Loaded URN from file: {urn}")
            return urn
        except (OSError, IOError) as e:
            self.logger.error(f"Failed to load URN: {e}")
            return None

    def create_post(self, text: str, author_urn: str, dry_run: bool = False) -> Optional[Dict[str, Any]]:
        """
        Create a text-only LinkedIn post using Posts API (2026).

        Args:
            text: Post text content
            author_urn: Author's Person URN (format: urn:li:person:XXXXX)
            dry_run: If True, only log the request without sending

        Returns:
            Post response data or None if failed
        """
        # New Posts API endpoint (2026) - replaces deprecated /ugcPosts
        endpoint = f"{self.base_url}/rest/posts"

        # Build payload for text-only post using simplified Posts API structure
        # Text content goes in 'commentary' field (not nested content structure)
        payload = {
            "author": author_urn,
            "commentary": text,
            "visibility": "PUBLIC",
            "distribution": {
                "feedDistribution": "MAIN_FEED",
                "targetEntities": [],
                "thirdPartyDistributionChannels": []
            },
            "lifecycleState": "PUBLISHED",
            "isReshareDisabledByAuthor": False
        }

        self.logger.info(f"Using LinkedIn Posts API endpoint: {endpoint}")
        self.logger.info(f"LinkedIn-Version: {self.linkedin_version}")
        self.logger.info(f"Author URN: {author_urn}")
        self.logger.info(f"Post text length: {len(text)} characters")

        if dry_run:
            self.logger.info("-" * 60)
            self.logger.info("DRY-RUN: Full request payload:")
            self.logger.info("-" * 60)
            self.logger.info(json.dumps(payload, indent=2, ensure_ascii=False))
            self.logger.info("-" * 60)
            self.logger.info("Post text preview:")
            self.logger.info("=" * 60)
            self.logger.info(text)
            self.logger.info("=" * 60)
            return {"dry_run": True, "payload": payload}

        try:
            response = self.session.post(endpoint, json=payload)

            self.logger.debug(f"Response status: {response.status_code}")
            self.logger.debug(f"Response headers: {dict(response.headers)}")

            # LinkedIn Posts API returns 201 with empty body on success
            # Don't try to parse JSON on 201 - just treat it as success
            if response.status_code == 201:
                self.logger.info("✅ Post successfully created on LinkedIn!")
                self.logger.info("Check your LinkedIn profile: https://www.linkedin.com/feed/")
                # Return minimal success response (LinkedIn often returns empty body)
                return {"success": True, "status": 201}

            # For any other status code, log full response and handle error
            self.logger.error(f"API Error - Status Code: {response.status_code}")
            self.logger.error(f"Response headers: {dict(response.headers)}")
            
            # Log response text for error cases only
            if response.text:
                self.logger.error(f"Response text (raw): {response.text[:1000]}")
            else:
                self.logger.error("Response body: (empty)")
            
            self._handle_error(response, "create post")
            return None

        except requests.exceptions.RequestException as e:
            self.logger.error(f"Network error creating post: {e}")
            return None

    def _handle_error(self, response: requests.Response, action: str):
        """
        Handle API error responses with detailed messages.

        Args:
            response: Failed response object
            action: Action being performed (for logging)
        """
        status = response.status_code
        self.logger.error(f"Failed to {action}: HTTP {status}")

        # Try to parse error details
        error_message = ""
        try:
            error_data = response.json()
            if 'message' in error_data:
                error_message = error_data['message']
            elif 'error' in error_data:
                error_data_detail = error_data['error']
                if isinstance(error_data_detail, dict):
                    error_message = error_data_detail.get('message', str(error_data_detail))
                else:
                    error_message = str(error_data_detail)
        except:
            error_message = response.text[:200]

        # Specific error handling
        if status == 401:
            self.logger.error("╔════════════════════════════════════════════════════════╗")
            self.logger.error("║  401 Unauthorized - Token expired or invalid           ║")
            self.logger.error("╚════════════════════════════════════════════════════════╝")
            self.logger.error("")
            self.logger.error("Action Required:")
            self.logger.error("  1. Your LinkedIn access token has expired")
            self.logger.error("  2. Regenerate token from LinkedIn Developer Portal")
            self.logger.error("  3. Update LINKEDIN_ACCESS_TOKEN in .env file")
            self.logger.error("")
            self.logger.error(f"Error details: {error_message}")

        elif status == 403:
            self.logger.error("╔════════════════════════════════════════════════════════╗")
            self.logger.error("║  403 Forbidden - Insufficient permissions              ║")
            self.logger.error("╚════════════════════════════════════════════════════════╝")
            self.logger.error("")
            self.logger.error("Action Required:")
            self.logger.error("  Token does not have w_member_social scope.")
            self.logger.error("  Regenerate token from LinkedIn Developer Portal with:")
            self.logger.error("    - openid")
            self.logger.error("    - profile")
            self.logger.error("    - email")
            self.logger.error("    - w_member_social")
            self.logger.error("")
            self.logger.error(f"Error details: {error_message}")

        elif status == 404:
            self.logger.error("╔════════════════════════════════════════════════════════╗")
            self.logger.error("║  404 Not Found - API endpoint changed                  ║")
            self.logger.error("╚════════════════════════════════════════════════════════╝")
            self.logger.error("")
            self.logger.error("LinkedIn Posts API endpoint changed.")
            self.logger.error("Using new /rest/posts endpoint.")
            self.logger.error("")
            self.logger.error("Headers being used:")
            self.logger.error(f"  LinkedIn-Version: {self.linkedin_version}")
            self.logger.error("  X-Restli-Protocol-Version: 2.0.0")
            self.logger.error("")
            self.logger.error(f"Error details: {error_message}")

        elif status == 429:
            retry_after = response.headers.get('Retry-After', 'unknown')
            self.logger.error("╔════════════════════════════════════════════════════════╗")
            self.logger.error("║  429 Rate Limit - Too many requests                    ║")
            self.logger.error("╚════════════════════════════════════════════════════════╝")
            self.logger.error("")
            self.logger.error(f"Retry-After: {retry_after} seconds")
            self.logger.error("Action: Wait before retrying")

        elif status >= 500:
            self.logger.error(f"{status} Server Error - LinkedIn API issue")
            self.logger.error("Action: Wait and retry later")

        else:
            self.logger.error(f"HTTP {status} - Unexpected error")
            self.logger.error(f"Error details: {error_message}")
            self.logger.error(f"LinkedIn-Version header: {self.linkedin_version}")


# =============================================================================
# File Operations
# =============================================================================

def save_draft_post(post_text: str, config: Config, logger: logging.Logger) -> Optional[Path]:
    """
    Save post draft to Plans folder.

    Args:
        post_text: Post content
        config: Configuration object
        logger: Logger instance

    Returns:
        Path to saved file or None
    """
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"linkedin_draft_{timestamp}.md"
    filepath = config.plans_path / filename

    content = f"""---
type: linkedin_draft
created: {datetime.now().isoformat()}
status: draft
---

# LinkedIn Post Draft

## Content

{post_text}

---
*Generated by linkedin_poster.py*
"""

    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        logger.info(f"Saved draft to {filepath}")
        return filepath
    except (OSError, IOError) as e:
        logger.error(f"Failed to save draft: {e}")
        return None


def save_pending_approval_post(post_text: str, config: Config, logger: logging.Logger) -> Optional[Path]:
    """
    Save post to Pending_Approval folder for human review.

    Args:
        post_text: Post content
        config: Configuration object
        logger: Logger instance

    Returns:
        Path to saved file or None
    """
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"linkedin_post_{timestamp}.md"
    filepath = config.pending_approval_path / filename

    content = f"""---
type: linkedin_post
created: {datetime.now().isoformat()}
status: pending_approval
requires_approval: true
---

# LinkedIn Post - Pending Approval

**Review this post before publishing:**

---

{post_text}

---

## Approval Instructions

1. Review content for accuracy and tone
2. Check for sensitive information
3. Verify hashtags are relevant
4. Approve by moving to Plans/ or deleting

## Actions

- [ ] Approved - Ready to post
- [ ] Needs revision
- [ ] Reject

---
*Generated by linkedin_poster.py - Requires human approval*
"""

    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        logger.info(f"Saved pending approval post to {filepath}")
        logger.info("⚠️  Human approval required before posting")
        return filepath
    except (OSError, IOError) as e:
        logger.error(f"Failed to save pending approval post: {e}")
        return None


def count_words(text: str) -> int:
    """Count words in text."""
    return len(text.split())


# =============================================================================
# Main Functions
# =============================================================================

def fetch_urn(config: Config, logger: logging.Logger) -> bool:
    """
    Fetch and save LinkedIn Person URN.

    Args:
        config: Configuration object
        logger: Logger instance

    Returns:
        bool: True if successful
    """
    if not config.access_token:
        logger.error("LINKEDIN_ACCESS_TOKEN not set in .env")
        logger.error("Please add your LinkedIn access token to .env file")
        return False

    client = LinkedInClient(config.access_token, config)

    # Check if URN already exists
    existing_urn = client.load_urn(config)
    if existing_urn:
        logger.info(f"URN already exists: {existing_urn}")
        logger.info("Delete urn.txt to fetch a new one")
        return True

    # Fetch new URN
    logger.info("Fetching Person URN from LinkedIn API...")
    logger.info("Using endpoint: /v2/userinfo")
    logger.info("Required scopes: openid profile email w_member_social")
    logger.info("-" * 60)

    urn = client.fetch_person_urn()

    if urn:
        success = client.save_urn(urn, config)
        if success:
            logger.info("-" * 60)
            logger.info("✓ URN fetched and saved successfully")
            logger.info(f"  File: {config.vault_path / 'urn.txt'}")
        return success
    else:
        logger.error("-" * 60)
        logger.error("✗ Failed to fetch URN")
        logger.error("")
        logger.error("Troubleshooting:")
        logger.error("  1. Check if token is valid and not expired")
        logger.error("  2. Ensure token has required scopes:")
        logger.error("     - openid")
        logger.error("     - profile")
        logger.error("     - email")
        logger.error("     - w_member_social")
        logger.error("  3. Regenerate token from LinkedIn Developer Portal")
        return False


def generate_and_post(config: Config, logger: logging.Logger, mode: str) -> bool:
    """
    Generate and optionally post to LinkedIn.

    Args:
        config: Configuration object
        logger: Logger instance
        mode: 'dry-run', 'post', or 'pending'

    Returns:
        bool: True if successful
    """
    if not config.access_token:
        logger.error("LINKEDIN_ACCESS_TOKEN not set in .env")
        return False

    # Read business data
    logger.info("Reading business data...")
    business_data = read_business_goals(config)
    dashboard_data = read_dashboard(config)

    logger.debug(f"Revenue goals found: {len(business_data.get('revenue_goals', []))}")
    logger.debug(f"Active projects found: {len(business_data.get('active_projects', []))}")
    logger.debug(f"KPIs found: {len(business_data.get('kpis', []))}")

    # Generate post
    logger.info("Generating LinkedIn post...")
    generator = LinkedInPostGenerator(business_data, dashboard_data)

    # Try personalized post first
    post_text = generator.generate_personalized_post()

    # Validate word count
    word_count = count_words(post_text)
    logger.info(f"Generated post: {word_count} words")

    if word_count < 120:
        logger.warning(f"Post has only {word_count} words (target: 120-220)")
        logger.warning("Consider adding more business data to Business_Goals.md")
    elif word_count > 220:
        logger.warning(f"Post has {word_count} words (target: 120-220)")

    # Handle based on mode
    if mode == 'dry-run':
        logger.info("-" * 60)
        logger.info("DRY-RUN mode: Showing post and full request payload")
        logger.info("-" * 60)
        
        # Load URN for payload demonstration
        client = LinkedInClient(config.access_token, config)
        urn = client.load_urn(config) or "urn:li:person:YOUR_URN_HERE"
        
        # Create post in dry-run mode (shows full payload)
        result = client.create_post(post_text, urn, dry_run=True)
        
        filepath = save_draft_post(post_text, config, logger)
        if filepath:
            logger.info(f"✓ Draft saved to: {filepath}")
            return True
        return True

    elif mode == 'pending':
        logger.info("-" * 60)
        logger.info("PENDING APPROVAL mode: Saving for review")
        logger.info("-" * 60)
        filepath = save_pending_approval_post(post_text, config, logger)
        if filepath:
            logger.info(f"✓ Pending approval post saved to: {filepath}")
            logger.info("")
            logger.info("Post content:")
            logger.info("=" * 60)
            logger.info(post_text)
            logger.info("=" * 60)
            return True
        return False

    elif mode == 'post':
        # Real post mode
        logger.info("-" * 60)
        logger.info("POST mode: Creating LinkedIn post...")
        logger.info("-" * 60)

        # Load URN
        client = LinkedInClient(config.access_token, config)
        urn = client.load_urn(config)

        if not urn:
            logger.error("URN not found!")
            logger.error("")
            logger.error("First-time setup required:")
            logger.error("  python linkedin_poster.py --fetch-urn")
            return False

        logger.info(f"Using URN: {urn}")

        # Create post using new Posts API
        result = client.create_post(post_text, urn)

        if result:
            post_id = result.get('id', 'unknown')
            logger.info("-" * 60)
            logger.info("✓ Post published successfully!")
            logger.info(f"  Post ID: {post_id}")
            logger.info(f"  View: https://www.linkedin.com/feed/")
            logger.info("-" * 60)

            # Also save a record
            save_draft_post(post_text, config, logger)

            return True
        else:
            logger.error("-" * 60)
            logger.error("✗ Failed to create post")
            logger.error("")
            logger.error("Common issues:")
            logger.error("  1. Token expired - regenerate from LinkedIn Developer Portal")
            logger.error("  2. Missing w_member_social scope")
            logger.error("  3. URN file corrupted - run --fetch-urn again")
            logger.error("  4. API endpoint changed - check LinkedIn-Version header")
            return False

    return False


def print_example_post():
    """Print an example LinkedIn post."""
    example = """
╔═══════════════════════════════════════════════════════════╗
║           EXAMPLE LINKEDIN POST                           ║
╠═══════════════════════════════════════════════════════════╣

🚀 Struggling to keep up with customer inquiries while scaling your business?

Most businesses lose 30% of leads due to slow response times.

Our AI Employee system automates customer communication, task processing, and lead follow-up 24/7.

💰 Save 20+ hours/week on repetitive tasks
📈 Increase lead conversion by 3x
⚡ Never miss a customer query again

Ready to transform your business operations? DM me for a free demo!

#AI #Automation #Productivity #DigitalEmployee #BusinessGrowth

╚═══════════════════════════════════════════════════════════╝

╔═══════════════════════════════════════════════════════════╗
║           EXAMPLE PAYLOAD (Posts API 2026)                ║
╠═══════════════════════════════════════════════════════════╣

POST https://api.linkedin.com/rest/posts
Headers:
  Authorization: Bearer {TOKEN}
  LinkedIn-Version: 202504
  X-Restli-Protocol-Version: 2.0.0
  Content-Type: application/json

Payload:
{
  "author": "urn:li:person:YOUR_URN",
  "lifecycleState": "PUBLISHED",
  "content": {
    "contentEntities": [
      {
        "entityLocation": {
          "onePlatformDto": {
            "com.linkedin.posts.PostContent": {
              "text": "Post content here..."
            }
          }
        }
      }
    ]
  },
  "visibility": {
    "com.linkedin.posts.PostVisibility": "PUBLIC"
  },
  "distribution": {
    "feedDistribution": "MAIN_FEED",
    "targetEntities": [],
    "thirdPartyDistributionChannels": []
  }
}

╚═══════════════════════════════════════════════════════════╝
    """
    print(example)


# =============================================================================
# CLI Entry Point
# =============================================================================

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='LinkedIn Business Poster - Generate and post sales content',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --fetch-urn      Fetch and save LinkedIn Person URN (first-time setup)
  %(prog)s --dry-run        Generate post without publishing (testing)
  %(prog)s --post           Create and publish LinkedIn post
  %(prog)s --pending        Save post for human approval
  %(prog)s --example        Show example post format

Required LinkedIn Scopes:
  - openid
  - profile
  - email
  - w_member_social

API Endpoints (2026):
  - GET  /v2/userinfo      - Fetch person URN
  - POST /rest/posts       - Create post (new Posts API)

Headers:
  - LinkedIn-Version: 202504
  - X-Restli-Protocol-Version: 2.0.0
  - Authorization: Bearer {TOKEN}
        """
    )

    parser.add_argument(
        '--fetch-urn',
        action='store_true',
        help='Fetch and save LinkedIn Person URN (first-time setup)'
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Generate post but save to draft (no posting)'
    )

    parser.add_argument(
        '--post',
        action='store_true',
        help='Create and publish LinkedIn post'
    )

    parser.add_argument(
        '--pending',
        action='store_true',
        help='Save post to Pending_Approval for review'
    )

    parser.add_argument(
        '--example',
        action='store_true',
        help='Show example post format'
    )

    parser.add_argument(
        '--vault-path',
        type=str,
        help='Path to vault directory (overrides .env)'
    )

    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose (DEBUG) logging'
    )

    args = parser.parse_args()

    # Show example if requested
    if args.example:
        print_example_post()
        return 0

    # Require at least one action
    if not any([args.fetch_urn, args.dry_run, args.post, args.pending, args.example]):
        parser.print_help()
        return 1

    # Initialize
    config = Config()

    # Override log level if verbose
    if args.verbose:
        config.log_level = "DEBUG"

    logger = setup_logging(config)

    # Override vault path if specified
    if args.vault_path:
        config.vault_path = Path(args.vault_path).resolve()

    logger.info("=" * 70)
    logger.info("LinkedIn Business Poster - Silver Tier")
    logger.info("API: LinkedIn Posts API (2026) - /rest/posts")
    logger.info(f"LinkedIn-Version: {config.linkedin_version}")
    logger.info("=" * 70)
    logger.info(f"Vault path: {config.vault_path}")

    mode_list = [k.replace('_', '-') for k, v in vars(args).items()
                 if v and k not in ['vault_path', 'verbose']]
    logger.info(f"Mode: {', '.join(mode_list)}")
    logger.info(f"Log level: {config.log_level}")
    logger.info("=" * 70)

    # Execute requested action
    success = False

    if args.fetch_urn:
        success = fetch_urn(config, logger)
    elif args.dry_run:
        success = generate_and_post(config, logger, 'dry-run')
    elif args.pending:
        success = generate_and_post(config, logger, 'pending')
    elif args.post:
        success = generate_and_post(config, logger, 'post')

    logger.info("=" * 70)
    if success:
        logger.info("✓ Operation completed successfully")
        return 0
    else:
        logger.error("✗ Operation failed")
        return 1


if __name__ == '__main__':
    sys.exit(main())
