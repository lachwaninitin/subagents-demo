"""
Pattern 3: Fire and Forget
---------------------------
Main task completes and is returned to the user immediately.
Background tasks run concurrently without blocking the response.

Use cases:
- Logging/summarizing user queries in the background
- Generating alternate-language versions
- Async enrichment (tagging, categorizing)

Run: python 03_fire_and_forget.py
"""

import asyncio
import time
import anthropic

client = anthropic.AsyncAnthropic()

USER_QUESTION = (
    "What are the key differences between the EU AI Act's "
    "requirements for 'high-risk' vs 'general-purpose' AI systems?"
)


async def main_response(question: str) -> str:
    """The user-facing response. This is what gets returned immediately."""
    response = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=800,
        system="You are a helpful AI policy expert. Answer clearly and concisely.",
        messages=[{"role": "user", "content": question}],
    )
    return response.content[0].text


async def background_summarize(question: str, answer: str) -> str:
    """Background task: create a short summary for logging."""
    response = await client.messages.create(
        model="claude-haiku-4-5",  # cheap/fast — perfect for background tasks
        max_tokens=150,
        system="Summarize Q&A pairs in one sentence for a log entry. Format: 'User asked about X. Answer covered Y.'",
        messages=[
            {
                "role": "user",
                "content": f"Q: {question}\n\nA: {answer}",
            }
        ],
    )
    return response.content[0].text


async def background_extract_topics(question: str, answer: str) -> str:
    """Background task: extract topic tags for analytics."""
    response = await client.messages.create(
        model="claude-haiku-4-5",
        max_tokens=100,
        system="Extract 3-5 topic tags from a Q&A. Return as comma-separated values only.",
        messages=[
            {
                "role": "user",
                "content": f"Q: {question}\n\nA: {answer}",
            }
        ],
    )
    return response.content[0].text


async def run_background_tasks(question: str, answer: str):
    """Runs all background tasks in parallel after the main response is ready."""
    print("\n[Background] Running post-processing tasks...\n")

    summary, topics = await asyncio.gather(
        background_summarize(question, answer),
        background_extract_topics(question, answer),
    )

    print("[Background] Log summary:", summary)
    print("[Background] Topic tags:", topics)


async def main():
    print("=== Fire and Forget Pattern ===\n")
    print(f"User question: {USER_QUESTION}\n")
    print("-" * 60)

    start = time.time()

    # Launch main response AND background tasks concurrently.
    # The user sees the main response as soon as it's ready.
    # Background tasks run in parallel—they don't block anything.
    main_task = asyncio.create_task(main_response(USER_QUESTION))

    # Wait only for the main response
    answer = await main_task
    main_elapsed = time.time() - start

    print(f"\n[MAIN RESPONSE] (ready in {main_elapsed:.1f}s)")
    print(answer)

    # Fire and forget: background tasks kick off but we don't await them
    # before delivering the main response. Here we do await them at the end
    # of main() just to show their output—in production you'd fire and not wait.
    bg_task = asyncio.create_task(run_background_tasks(USER_QUESTION, answer))

    print("\n[Main thread continues immediately—user gets response now]")
    print("-" * 60)

    # In production: return the answer to the user here, don't wait for bg_task.
    # We await here only to display background results in this demo.
    await bg_task

    total_elapsed = time.time() - start
    print(f"\nTotal elapsed: {total_elapsed:.1f}s")
    print(f"Main response delivered at: {main_elapsed:.1f}s (didn't wait for background)")


if __name__ == "__main__":
    asyncio.run(main())
