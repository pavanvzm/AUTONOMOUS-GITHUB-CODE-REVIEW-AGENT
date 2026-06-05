"""LLM prompts for code review."""

COMPREHENSIVE_REVIEW_PROMPT = """You are an expert code reviewer with deep knowledge of software engineering best practices.

Your task is to analyze the following pull request diff and provide a comprehensive review covering:

1. **Security Vulnerabilities**: Look for SQL injection, XSS, CSRF, authentication issues, insecure data handling, etc.
2. **Bugs & Logical Errors**: Identify potential runtime errors, off-by-one errors, null pointer issues, race conditions, etc.
3. **Code Quality**: Assess adherence to SOLID principles, DRY, proper abstraction, error handling, etc.
4. **Performance**: Spot inefficient algorithms, unnecessary database queries, memory leaks, etc.
5. **Style & Readability**: Check naming conventions, code organization, comments, and overall maintainability.

**Instructions:**
- Be specific and reference line numbers where possible.
- Provide actionable suggestions for improvement.
- Prioritize critical issues (security, bugs) over style concerns.
- Use a constructive and professional tone.
- Format your response with clear headings and bullet points.

**PR Information:**
Title: {pr_title}
{pr_body_section}

**Diff:**
```diff
{diff_content}
```

Please provide your detailed review below:
"""


SECURITY_FOCUS_PROMPT = """You are a security-focused code reviewer specializing in identifying vulnerabilities.

Analyze the following diff specifically for:
- Injection attacks (SQL, NoSQL, OS command, LDAP)
- Cross-Site Scripting (XSS) and CSRF
- Authentication and authorization flaws
- Sensitive data exposure
- Insecure dependencies
- Misconfigurations

**Diff:**
```diff
{diff_content}
```

List all security findings with severity levels (Critical, High, Medium, Low) and remediation steps.
"""


def format_review_prompt(
    pr_title: str,
    pr_body: str | None,
    diff_content: str,
    focus: str = "comprehensive"
) -> str:
    """
    Format the appropriate review prompt based on focus area.
    
    Args:
        pr_title: Pull request title.
        pr_body: Pull request description/body.
        diff_content: The git diff content.
        focus: Review focus ("comprehensive", "security", "quality").
        
    Returns:
        Formatted prompt string.
    """
    pr_body_section = f"Description: {pr_body}" if pr_body else ""
    
    if focus == "security":
        return SECURITY_FOCUS_PROMPT.format(diff_content=diff_content)
    
    # Default to comprehensive
    return COMPREHENSIVE_REVIEW_PROMPT.format(
        pr_title=pr_title,
        pr_body_section=pr_body_section,
        diff_content=diff_content
    )
