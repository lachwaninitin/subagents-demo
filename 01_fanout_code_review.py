"""
Pattern 1: Fan-out + Consolidate
---------------------------------
Three specialist subagents review code in parallel.
Parent consolidates into a unified report.

Run: python 01_fanout_code_review.py
"""

import asyncio
import anthropic

client = anthropic.AsyncAnthropic()

CODE_TO_REVIEW = """
def get_user(user_id: str) -> dict:
    import sqlite3
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    query = f"SELECT * FROM users WHERE id = '{user_id}'"
    cursor.execute(query)
    result = cursor.fetchone()
    conn.close()
    return {"user": result}
"""


async def run_subagent(role: str, system_prompt: str, task: str) -> tuple[str, str]:
    """Run a single specialist subagent and return (role, result)."""
    print(f"  [{role}] Starting review...")

    response = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system=system_prompt,
        messages=[{"role": "user", "content": task}],
    )

    result = response.content[0].text
    print(f"  [{role}] Done. ({response.usage.output_tokens} tokens)")
    return role, result


async def consolidate(reviews: dict[str, str]) -> str:
    """Orchestrator agent synthesizes all subagent results."""
    print("\n[Orchestrator] Consolidating reviews...")

    combined = "\n\n".join(
        f"=== {role.upper()} REVIEW ===\n{review}"
        for role, review in reviews.items()
    )

    response = await client.messages.create(
        model="claude-opus-4-7",
        max_tokens=2048,
        thinking={"type": "adaptive"},
        system=(
            "You are a senior engineering lead. You receive parallel code reviews "
            "from specialists and produce a single, prioritized action list. "
            "Be concrete. Use: [CRITICAL], [HIGH], [MEDIUM], [LOW] severity tags."
        ),
        messages=[
            {
                "role": "user",
                "content": (
                    f"Here are three specialist reviews of this code:\n\n"
                    f"```python\n{CODE_TO_REVIEW}\n```\n\n"
                    f"{combined}\n\n"
                    "Write a consolidated review with a prioritized fix list."
                ),
            }
        ],
    )

    return response.content[-1].text  # last block is text (adaptive thinking may add thinking block)


async def main():
    print("=== Fan-out Code Review ===\n")
    print("Code under review:")
    print(CODE_TO_REVIEW)
    print("\nLaunching 3 specialist agents in parallel...\n")

    # Define the three specialists
    agents = [
        (
            "Security",
            "You are a security engineer. Review code for vulnerabilities: "
            "SQL injection, XSS, insecure deserialization, hardcoded secrets, etc. "
            "Be specific about the attack vector and impact.",
            f"Review this code for security issues:\n```python\n{CODE_TO_REVIEW}\n```",
        ),
        (
            "Style",
            "You are a Python code quality expert. Review for: PEP8 compliance, "
            "type hints, error handling, naming conventions, and maintainability. "
            "Be specific and constructive.",
            f"Review this code for style and quality issues:\n```python\n{CODE_TO_REVIEW}\n```",
        ),
        (
            "Testing",
            "You are a QA engineer. Review code for testability: "
            "what tests are missing, what edge cases aren't handled, "
            "what would be hard to mock/test. Suggest specific test cases.",
            f"Review this code for testing concerns:\n```python\n{CODE_TO_REVIEW}\n```",
        ),
    ]

    # Fan-out: launch all three in parallel
    tasks = [run_subagent(role, system, task) for role, system, task in agents]
    results = await asyncio.gather(*tasks)

    reviews = dict(results)

    # Print individual reviews
    print("\n" + "=" * 60)
    for role, review in reviews.items():
        print(f"\n[{role.upper()} REVIEW]")
        print(review)

    # Consolidate: parent synthesizes
    print("\n" + "=" * 60)
    final = await consolidate(reviews)
    print("\n[CONSOLIDATED REVIEW]")
    print(final)


if __name__ == "__main__":
    asyncio.run(main())
