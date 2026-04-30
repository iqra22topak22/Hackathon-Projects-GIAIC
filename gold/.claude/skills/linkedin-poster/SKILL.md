# LinkedIn Business Poster Skill

## Overview
Automatically generates and posts professional LinkedIn sales posts based on current business data from `Business_Goals.md` and `Dashboard.md`.

## Purpose
This skill helps promote AI Employee services on LinkedIn by creating engaging, value-driven posts that highlight cost/time savings and include clear calls-to-action.

---

## ⚠️ Important Updates (2026)

### API Changes - Posts API (NEW)
- **Deprecated:** `ugcPosts` endpoint (removed in 2025-2026)
- **New:** `/rest/posts` endpoint (LinkedIn Posts API 2026)
- **LinkedIn-Version Header:** `202504` (or latest 2026 version)
- **X-Restli-Protocol-Version:** `2.0.0`
- **New Payload Structure:** Uses `com.linkedin.posts.PostContent` instead of `com.linkedin.ugc.ShareContent`

### API Changes - User Info
- **Deprecated:** `/v2/me` endpoint
- **New:** `/v2/userinfo` endpoint
- **URN Extraction:** Now uses `sub` field from response
- **URN Format:** `urn:li:person:{sub}`

### Required OAuth Scopes
When generating your LinkedIn access token, ensure these scopes are included:
- `openid`
- `profile`
- `email`
- `w_member_social` ← **Required for posting**

---

## How It Works

### 1. Data Sources
The script reads from:
- `Business_Goals.md` - Revenue targets, active projects, KPIs, bottlenecks
- `Dashboard.md` - Recent activity, task stats, quick metrics

### 2. Post Generation
Generates LinkedIn posts with the following structure:

```
[Hook + Problem Statement]
[AI Employee Solution]
[Cost/Time Saving Highlight]
[Clear Call-to-Action - DM for demo]
[3-5 Relevant Hashtags]
```

### 3. Post Requirements
- **Word Count**: 120-220 words
- **Tone**: Confident, helpful, value-driven
- **Hashtags**: #AI #Automation #Productivity #DigitalEmployee #BusinessGrowth
- **CTA**: "DM for demo" or similar

---

## Files & Folders

```
AI_Employee_Vault/
├── .claude/skills/linkedin-poster/
│   ├── SKILL.md              # This documentation
│   └── linkedin_poster.py    # Main script
├── Plans/
│   └── linkedin_draft_*.md   # Dry-run post drafts
├── Pending_Approval/
│   └── linkedin_post_*.md    # Posts awaiting human approval
├── Logs/
│   └── linkedin_posts.log    # Success/error logs
├── urn.txt                   # Saved LinkedIn Person URN
├── .env                      # Contains LINKEDIN_ACCESS_TOKEN
├── Business_Goals.md         # Business data source
└── Dashboard.md              # Dashboard data source
```

---

## Environment Variables

Add to `.env`:
```env
LINKEDIN_ACCESS_TOKEN=AQXXXXX_your_actual_token_here
```

### Token Generation Steps

1. Go to [LinkedIn Developer Portal](https://www.linkedin.com/developers/)
2. Create/Edit your app
3. Under "Auth" tab, add these scopes:
   - `openid`
   - `profile`
   - `email`
   - `w_member_social`
4. Generate access token with 60-day expiry
5. Copy token to `.env` file

---

## Usage

### First-Time Setup (Fetch URN)
```bash
python linkedin_poster.py --fetch-urn
```
This fetches your LinkedIn Person URN using `/v2/userinfo` and saves it to `urn.txt`.

**Expected output:**
```
INFO | Fetching Person URN from LinkedIn API...
INFO | Using endpoint: /v2/userinfo
INFO | Required scopes: openid profile email w_member_social
INFO | Fetched Person URN: urn:li:person:XXXXX
INFO | ✓ URN fetched and saved successfully
```

### Dry-Run Mode (Test)
```bash
python linkedin_poster.py --dry-run
```
Generates post text and saves to `Plans/linkedin_draft_*.md` without posting.

### Real Post (Production)
```bash
python linkedin_poster.py --post
```
Creates and publishes a LinkedIn post.

### With Human-in-the-Loop (Recommended)
```bash
python linkedin_poster.py --pending
```
Creates post in `Pending_Approval/` for review before publishing.

### Verbose Logging
```bash
python linkedin_poster.py --dry-run --verbose
```
Enables DEBUG level logging for troubleshooting.

---

## Post Types

### 1. Standard Business Post
- Highlights revenue goals and progress
- Mentions active projects
- Shares KPI improvements

### 2. Problem-Solution Post
- Identifies common business bottlenecks
- Presents AI Employee as solution
- Shows cost/time savings

### 3. Success Story Post
- Shares recent achievements from Dashboard
- Quantifies results
- Includes testimonial-style CTA

---

## API Endpoints Used (Updated 2026)

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/v2/userinfo` | GET | Fetch Person URN (uses `sub` field) |
| `/rest/posts` | POST | Create LinkedIn post (Posts API 2026) |

> **Note:** Now using LinkedIn Posts API (2026) instead of deprecated ugcPosts

### Headers Required
```
Authorization: Bearer {LINKEDIN_ACCESS_TOKEN}
LinkedIn-Version: 202504
X-Restli-Protocol-Version: 2.0.0
Content-Type: application/json
```

### Payload Structure (Text-Only Post) - Posts API 2026
```json
{
  "author": "urn:li:person:{PERSON_URN}",
  "lifecycleState": "PUBLISHED",
  "content": {
    "contentEntities": [
      {
        "entityLocation": {
          "onePlatformDto": {
            "com.linkedin.posts.PostContent": {
              "text": "{POST_TEXT}"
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
```

### Example Payload for Text Post
```json
{
  "author": "urn:li:person:ABC123",
  "lifecycleState": "PUBLISHED",
  "content": {
    "contentEntities": [
      {
        "entityLocation": {
          "onePlatformDto": {
            "com.linkedin.posts.PostContent": {
              "text": "🚀 Struggling to keep up with customer inquiries?\n\nOur AI Employee system automates communication 24/7.\n\n💰 Save 20+ hours/week\n📈 3x lead conversion\n\nDM for demo!\n\n#AI #Automation #Productivity"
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
```

---

## Error Handling

### 401 Unauthorized
```
╔════════════════════════════════════════════════════════╗
║  401 Unauthorized - Token expired or invalid           ║
╚════════════════════════════════════════════════════════╝

Action Required:
  1. Your LinkedIn access token has expired
  2. Regenerate token from LinkedIn Developer Portal
  3. Update LINKEDIN_ACCESS_TOKEN in .env file
```

### 403 Forbidden
```
╔════════════════════════════════════════════════════════╗
║  403 Forbidden - Insufficient permissions              ║
╚════════════════════════════════════════════════════════╝

Action Required:
  Token does not have w_member_social scope.
  Regenerate token from LinkedIn Developer Portal with:
    - openid
    - profile
    - email
    - w_member_social
```

### 429 Rate Limit
```
╔════════════════════════════════════════════════════════╗
║  429 Rate Limit - Too many requests                    ║
╚════════════════════════════════════════════════════════╝

Retry-After: {seconds}
Action: Wait before retrying
```

All errors logged to `Logs/linkedin_posts.log`.

---

## Integration with Bronze/Silver Tier

This skill integrates with:
- `process_tasks.py` - Can trigger posts from task completion
- `watcher.py` - Monitor for post triggers
- Dashboard - Update recent activity after posting

---

## Example Generated Post

```markdown
🚀 Struggling to keep up with customer inquiries while scaling your business?

Most businesses lose 30% of leads due to slow response times.

Our AI Employee system automates customer communication, task processing, and 
lead follow-up 24/7. One client reduced response time from 4 hours to 30 seconds 
while cutting operational costs by 60%.

💰 Save 20+ hours/week on repetitive tasks
📈 Increase lead conversion by 3x
⚡ Never miss a customer query again

Ready to transform your business operations? DM me for a free demo!

#AI #Automation #Productivity #DigitalEmployee #BusinessGrowth
```

---

## PM2 Commands

### Start as Background Service
```bash
pm2 start linkedin_poster.py --name "linkedin-poster" --interpreter python
```

### Run on Schedule (via cron/PM2)
```bash
# Add to ecosystem.config.js or use cron:
0 9 * * 1-5 python D:\shn\AI_Employee_Vault\.claude\skills\linkedin-poster\linkedin_poster.py --post
```

### Monitor Logs
```bash
pm2 logs linkedin-poster
```

---

## Testing Checklist

- [ ] Dry-run generates valid post in `Plans/`
- [ ] URN fetched and saved to `urn.txt`
- [ ] Real post appears on LinkedIn profile
- [ ] Errors logged correctly
- [ ] Pending approval flow works
- [ ] Hashtags included (3-5)
- [ ] Word count 120-220
- [ ] CTA present

---

## Troubleshooting

### "URN not found" Error
```bash
# Solution: Re-fetch URN
python linkedin_poster.py --fetch-urn
```

### "403 Forbidden" Error
1. Delete existing token from LinkedIn Developer Portal
2. Create new token with all required scopes:
   - `openid`
   - `profile`
   - `email`
   - `w_member_social`
3. Update `.env` with new token
4. Delete `urn.txt` and re-fetch

### "401 Unauthorized" Error
1. Token has expired (60-day expiry)
2. Regenerate from LinkedIn Developer Portal
3. Update `.env` file

### Post Too Short/Long
- Add more business data to `Business_Goals.md`
- Script auto-adjusts but warns if outside 120-220 range

---

## Security Notes

⚠️ **Never commit `.env` or `urn.txt` to Git**
⚠️ **Rotate tokens regularly (60-day expiry)**
⚠️ **Use Pending_Approval for sensitive business data**
⚠️ **Store tokens securely - they have posting permissions**

---

## Changelog

### v2.0 (2026)
- ✅ Updated to `/v2/userinfo` endpoint (replaces deprecated `/v2/me`)
- ✅ URN extraction now uses `sub` field
- ✅ Improved 403 error messages with clear scope instructions
- ✅ Better logging with DEBUG support (`--verbose` flag)
- ✅ Enhanced error handling for network issues
- ✅ Clearer CLI help and troubleshooting messages

### v1.0 (Initial)
- Basic LinkedIn posting functionality
- Dry-run and pending approval modes
- Business data integration

---

*Created for Silver Tier Hackathon - LinkedIn Business Poster Agent*
*Last updated: 2026-03-24*
