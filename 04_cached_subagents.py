"""
Pattern: Fan-out with Prompt Caching
--------------------------------------
When multiple subagents analyze the same large document,
caching the shared context dramatically cuts cost.

First call writes the cache (~1.25x cost).
Subsequent calls read from cache (~0.1x cost = 90% savings).

This example simulates 4 agents each analyzing an AI governance framework.
All 4 share the same document—cached once, read 3 more times.

Run: python 04_cached_subagents.py
"""

import asyncio
import anthropic

client = anthropic.AsyncAnthropic()

# Simulated large shared document (in production this would be a real PDF/doc)
SHARED_DOCUMENT = """
IAPP AI GOVERNANCE PROFESSIONAL (AIGP) FRAMEWORK SUMMARY

1. FOUNDATIONAL PRINCIPLES
The AIGP framework is built on five pillars:
- Accountability: Organizations must designate responsible AI owners
- Transparency: AI systems must be explainable to affected stakeholders
- Fairness: Systems must be tested for bias across protected categories
- Privacy: Personal data processed by AI must follow data minimization
- Safety: High-stakes AI must undergo risk assessments before deployment

2. RISK CLASSIFICATION
The framework uses a four-tier risk model:
- Unacceptable risk: Banned outright (social scoring, real-time biometric surveillance)
- High risk: Requires conformity assessment, human oversight, documentation
- Limited risk: Transparency obligations (chatbots must identify as AI)
- Minimal risk: No obligations (spam filters, AI in video games)

High-risk categories include: critical infrastructure, education, employment,
essential services, law enforcement, migration, and administration of justice.

3. GOVERNANCE REQUIREMENTS FOR HIGH-RISK AI
Organizations deploying high-risk AI must:
a) Establish a risk management system (ongoing, not one-time)
b) Implement data governance covering training, validation, testing datasets
c) Maintain technical documentation demonstrating compliance
d) Enable human oversight with ability to stop/override the system
e) Ensure accuracy, robustness, and cybersecurity throughout lifecycle
f) Register systems in the EU database before deployment

4. CONFORMITY ASSESSMENT
- Self-assessment allowed for most high-risk systems
- Third-party assessment required for: biometric identification,
  critical infrastructure AI, and general-purpose AI with systemic risk
- CE marking required for systems placed on EU market

5. GENERAL PURPOSE AI (GPAI) MODELS
GPAI models (like LLMs) face additional obligations:
- Technical documentation and transparency to downstream providers
- Copyright compliance for training data
- Models with "systemic risk" (>10^25 FLOPs): adversarial testing,
  incident reporting to EU AI Office, cybersecurity measures

6. ENFORCEMENT
- EU AI Office: oversees GPAI and high-risk AI
- National authorities: market surveillance in member states
- Penalties: up to €35M or 7% global turnover for unacceptable risk violations
- Codes of practice expected by mid-2025

7. TIMELINE
- August 2024: Regulation entered into force
- February 2025: Prohibited AI practices ban applies
- August 2025: GPAI rules, governance, penalties apply
- August 2026: High-risk AI obligations apply (Annex I systems)
- August 2027: High-risk AI obligations apply (Annex III systems)
"""

# The four analysis angles
ANALYSIS_TASKS = [
    {
        "role": "Compliance Officer",
        "system": (
            "You are a compliance officer at a large enterprise. "
            "Focus on what your organization must DO to comply: "
            "processes, documentation, timelines, registrations."
        ),
        "question": "What are the top 5 compliance actions my organization must take, and by when?",
    },
    {
        "role": "Risk Manager",
        "system": (
            "You are an enterprise risk manager. "
            "Focus on risk classification, risk thresholds, and what triggers "
            "high-risk designation. Be precise about categories."
        ),
        "question": "How do I determine if our AI system is 'high-risk'? What's the decision process?",
    },
    {
        "role": "Legal Counsel",
        "system": (
            "You are in-house legal counsel. Focus on legal obligations, "
            "penalties, liability, and enforcement mechanisms. "
            "Flag the highest-stakes legal risks."
        ),
        "question": "What are the legal obligations and penalty exposure for non-compliance?",
    },
    {
        "role": "Product Manager",
        "system": (
            "You are a product manager building AI features. "
            "Focus on practical implications for product design, "
            "user experience, and launch timelines."
        ),
        "question": "What do I need to build into my AI product to comply, and what's my launch timeline?",
    },
]


async def run_cached_subagent(task: dict, call_number: int) -> tuple[str, str, dict]:
    """Run one subagent with cached shared document."""

    # The shared document is marked with cache_control.
    # First call: writes cache (1.25x cost).
    # Calls 2-4: reads from cache (0.1x cost).
    response = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=800,
        system=[
            {
                "type": "text",
                "text": task["system"],
            },
            {
                "type": "text",
                "text": f"Reference document:\n\n{SHARED_DOCUMENT}",
                "cache_control": {"type": "ephemeral"},  # Cache this shared content
            },
        ],
        messages=[
            {
                "role": "user",
                "content": task["question"],
            }
        ],
    )

    usage = {
        "input_tokens": response.usage.input_tokens,
        "cached_read": response.usage.cache_read_input_tokens,
        "cached_write": response.usage.cache_creation_input_tokens,
        "output_tokens": response.usage.output_tokens,
    }

    print(
        f"  [{task['role']}] Done. "
        f"Input: {usage['input_tokens']} | "
        f"Cache write: {usage['cached_write']} | "
        f"Cache read: {usage['cached_read']}"
    )

    return task["role"], response.content[0].text, usage


async def main():
    print("=== Prompt Caching with Parallel Subagents ===\n")
    print(f"Shared document: {len(SHARED_DOCUMENT.split())} words")
    print(f"Running {len(ANALYSIS_TASKS)} subagents in parallel...\n")
    print("Token tracking:")
    print("  Cache write = tokens written to cache (1.25x cost, happens once)")
    print("  Cache read  = tokens served from cache (0.1x cost, subsequent calls)")
    print()

    # All 4 subagents launch in parallel. They all reference the same cached document.
    tasks = [
        run_cached_subagent(task, i)
        for i, task in enumerate(ANALYSIS_TASKS)
    ]
    results = await asyncio.gather(*tasks)

    # Print results
    print("\n" + "=" * 60)
    total_cache_reads = 0
    total_cache_writes = 0
    total_input = 0

    for role, answer, usage in results:
        print(f"\n[{role.upper()}]")
        print(f"Q: {next(t['question'] for t in ANALYSIS_TASKS if t['role'] == role)}")
        print(f"\n{answer}")
        print()
        total_cache_reads += usage["cached_read"]
        total_cache_writes += usage["cached_write"]
        total_input += usage["input_tokens"]

    print("=" * 60)
    print("\n[CACHING SUMMARY]")
    print(f"  Total cache writes (paid 1.25x): {total_cache_writes:,} tokens")
    print(f"  Total cache reads  (paid 0.1x):  {total_cache_reads:,} tokens")
    print(f"  Total uncached input:            {total_input:,} tokens")

    if total_cache_reads > 0:
        # Cost comparison: cached reads at 0.1x vs full price
        savings_pct = (1 - 0.1) * total_cache_reads / (total_cache_reads + total_input) * 100
        print(f"\n  Estimated savings from caching:  ~{savings_pct:.0f}% on cached tokens")
        print("  (First call pays the write premium; remaining 3 calls read cheaply)")


if __name__ == "__main__":
    asyncio.run(main())
