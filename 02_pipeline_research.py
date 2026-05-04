"""
Pattern 2: Pipeline (Sequential)
----------------------------------
Research → Draft → Edit
Each stage receives the prior stage's output.

This pattern is useful when steps are dependent:
you can't draft before you research,
you can't edit before you draft.

Run: python 02_pipeline_research.py
"""

import anthropic

client = anthropic.Anthropic()

TOPIC = "How the EU AI Act defines 'high-risk AI systems' and what obligations it imposes"


def research_agent(topic: str) -> str:
    """Stage 1: Gather and organize key facts."""
    print("[Stage 1/3] Research agent working...")

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1500,
        system=(
            "You are a research analyst. Given a topic, extract and organize "
            "the key facts, definitions, and requirements. Be precise and thorough. "
            "Output structured bullet points—no prose paragraphs."
        ),
        messages=[
            {
                "role": "user",
                "content": f"Research this topic and extract key facts:\n\n{topic}",
            }
        ],
    )

    result = response.content[0].text
    print(f"  Research complete. ({response.usage.output_tokens} tokens)")
    return result


def draft_agent(research_notes: str, topic: str) -> str:
    """Stage 2: Write a first draft based on research notes."""
    print("[Stage 2/3] Draft agent working...")

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2000,
        system=(
            "You are a technical writer. You receive research notes and write "
            "a clear, well-structured explanation for a business audience. "
            "Use headers, keep it accessible, avoid jargon where possible."
        ),
        messages=[
            {
                "role": "user",
                "content": (
                    f"Topic: {topic}\n\n"
                    f"Research notes:\n{research_notes}\n\n"
                    "Write a clear explanation based on these notes."
                ),
            }
        ],
    )

    result = response.content[0].text
    print(f"  Draft complete. ({response.usage.output_tokens} tokens)")
    return result


def edit_agent(draft: str) -> str:
    """Stage 3: Polish and tighten the draft."""
    print("[Stage 3/3] Editor agent working...")

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2000,
        system=(
            "You are a senior editor. Polish the draft: "
            "tighten sentences, fix awkward phrasing, ensure logical flow, "
            "add a strong opening sentence and a clear takeaway at the end. "
            "Do NOT change the facts or structure significantly."
        ),
        messages=[
            {
                "role": "user",
                "content": f"Edit and polish this draft:\n\n{draft}",
            }
        ],
    )

    result = response.content[0].text
    print(f"  Edit complete. ({response.usage.output_tokens} tokens)")
    return result


def main():
    print("=== Pipeline: Research → Draft → Edit ===\n")
    print(f"Topic: {TOPIC}\n")
    print("-" * 60)

    # Stage 1
    research_notes = research_agent(TOPIC)
    print("\n[RESEARCH NOTES]")
    print(research_notes)

    print("\n" + "-" * 60)

    # Stage 2 — receives Stage 1 output
    draft = draft_agent(research_notes, TOPIC)
    print("\n[FIRST DRAFT]")
    print(draft)

    print("\n" + "-" * 60)

    # Stage 3 — receives Stage 2 output
    final = edit_agent(draft)
    print("\n[FINAL POLISHED ARTICLE]")
    print(final)


if __name__ == "__main__":
    main()
