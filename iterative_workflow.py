
import os
from typing import TypedDict, Annotated

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_tavily import TavilySearch

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    ToolMessage
)

from langgraph.graph.message import add_messages
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode


load_dotenv()

# ==========================================
# 1. TOOLS
# ==========================================

search_tool = TavilySearch(max_results=3)
tools = [search_tool]

# ==========================================
# 2. LLM CONFIGURATION
# ==========================================

writer_llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.7
)

writer_llm_with_tools = writer_llm.bind_tools(tools)

reviewer_llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.2
)

# ==========================================
# 3. STATE
# ==========================================

class State(TypedDict):
    topic: str
    messages: Annotated[list, add_messages]
    draft: str
    review_feedback: str
    is_approved: bool
    attempt: int


# ==========================================
# 4. WRITER PROMPT
# ==========================================

WRITER_SYSTEM_PROMPT = (
    "You are an expert LinkedIn content writer. "
    "Write engaging and professional LinkedIn posts. "
    "Use web search when current information is required. "
    "Address all previous reviewer feedback. "
    "Rules: strong hook, one clear takeaway, "
    "short paragraphs, 150-200 words, "
    "end with an engaging question or CTA. "
    "Do not use hashtags."
)


# ==========================================
# 5. WRITER NODE
# ==========================================

def writer_node(state: State) -> dict:

    previous_messages = state["messages"]

    # Check whether writer is continuing after tool execution
    is_tool_response = (
        len(previous_messages) > 0
        and isinstance(previous_messages[-1], ToolMessage)
    )

    if is_tool_response:

        # Continue the same attempt after receiving search results
        attempt = state.get("attempt", 0)

        messages = [
            SystemMessage(content=WRITER_SYSTEM_PROMPT)
        ] + previous_messages

        new_messages = []

    else:

        # Start a new writing attempt
        attempt = state.get("attempt", 0) + 1

        topic = state["topic"]
        feedback = state.get("review_feedback", "")

        if attempt == 1:

            user_message = (
                f"Write a LinkedIn post about: {topic}. "
                "Search the web if current information is required."
            )

        else:

            user_message = (
                f"Your previous draft about '{topic}' was rejected.\n\n"
                f"Reviewer's feedback:\n{feedback}\n\n"
                "Write a new improved LinkedIn post. "
                "Fix every issue mentioned in the feedback."
            )

        messages = [
            SystemMessage(content=WRITER_SYSTEM_PROMPT)
        ] + previous_messages + [
            HumanMessage(content=user_message)
        ]

        new_messages = [HumanMessage(content=user_message)]

    # Generate response
    response = writer_llm_with_tools.invoke(messages)

    new_messages.append(response)

    return {
        "messages": new_messages,
        "attempt": attempt
    }


# ==========================================
# 6. TOOL NODE
# ==========================================

tool_node = ToolNode(tools)


# ==========================================
# 7. EXTRACT DRAFT NODE
# ==========================================

def extract_draft_node(state: State) -> dict:

    last_message = state["messages"][-1]

    draft = last_message.content

    print("\n\nGENERATED LINKEDIN POST\n")
    print(draft)

    return {
        "draft": draft
    }


# ==========================================
# 8. REVIEWER PROMPT
# ==========================================

REVIEWER_SYSTEM_PROMPT = (
    "You are a strict LinkedIn content reviewer. "
    "Evaluate the post using these criteria:\n"
    "1. Strong opening hook\n"
    "2. One clear takeaway\n"
    "3. Short and readable paragraphs\n"
    "4. Around 150-200 words\n"
    "5. Engaging ending or CTA\n"
    "6. Professional human tone\n"
    "7. No hashtags\n\n"
    "Respond in exactly this format:\n"
    "VERDICT: APPROVED or REJECTED\n"
    "FEEDBACK: One short paragraph explaining your decision.\n"
    "Approve only if all criteria are satisfied."
)


# ==========================================
# 9. REVIEWER NODE
# ==========================================

def reviewer_node(state: State) -> dict:

    draft = state["draft"]

    prompt = (
        f"Review this LinkedIn post:\n\n{draft}"
    )

    response = reviewer_llm.invoke([
        SystemMessage(content=REVIEWER_SYSTEM_PROMPT),
        HumanMessage(content=prompt)
    ])

    review_text = response.content.strip()

    print("\nREVIEW RESULT\n")
    print(review_text)

    # Extract verdict
    verdict_line = next(
        (
            line for line in review_text.splitlines()
            if line.strip().upper().startswith("VERDICT:")
        ),
        ""
    )

    is_approved = (
        verdict_line.split(":", 1)[-1].strip().upper()
        == "APPROVED"
    )

    # Extract feedback
    if "FEEDBACK:" in review_text:
        feedback = review_text.split(
            "FEEDBACK:", 1
        )[1].strip()
    else:
        feedback = review_text

    verdict = "APPROVED" if is_approved else "REJECTED"

    print(f"\nVerdict: {verdict}")
    print(f"Feedback: {feedback}")

    return {
        "review_feedback": feedback,
        "is_approved": is_approved
    }


# ==========================================
# 10. ROUTER FUNCTIONS
# ==========================================

def should_use_tool(state: State):

    last_message = state["messages"][-1]

    if getattr(last_message, "tool_calls", None):
        return "tools"

    return "extract_draft"


def should_stop_looping(state: State):

    if state["is_approved"]:

        print("\nPost has been approved!")
        return END

    if state["attempt"] >= 3:

        print("\nReached maximum attempts.")
        return END

    return "writer"


# ==========================================
# 11. BUILD GRAPH
# ==========================================

graph = StateGraph(State)

graph.add_node("writer", writer_node)
graph.add_node("tools", tool_node)
graph.add_node("extract_draft", extract_draft_node)
graph.add_node("reviewer", reviewer_node)

graph.add_edge(START, "writer")

graph.add_conditional_edges(
    "writer",
    should_use_tool,
    {
        "tools": "tools",
        "extract_draft": "extract_draft"
    }
)

# Important: Return to writer after tool execution
graph.add_edge("tools", "writer")

graph.add_edge("extract_draft", "reviewer")

graph.add_conditional_edges(
    "reviewer",
    should_stop_looping,
    {
        END: END,
        "writer": "writer"
    }
)

app = graph.compile()


# ==========================================
# 12. RUN APPLICATION
# ==========================================

print("=" * 55)
print("WELCOME TO LINKEDIN POST GENERATOR")
print("=" * 55)

print(
    "\nThis tool generates, reviews and improves "
    "your LinkedIn post."
)

print("=" * 55)

topic = input(
    "\nWhat topic do you want a LinkedIn post about?\n> "
).strip()


if not topic:

    print("\nNo topic given. Exiting.")

else:

    print("\nStarting generation...\n")

    initial_state = {
        "topic": topic,
        "messages": [],
        "draft": "",
        "review_feedback": "",
        "is_approved": False,
        "attempt": 0
    }

    final_state = app.invoke(initial_state)

    print("\n" + "=" * 55)
    print("FINAL LINKEDIN POST")
    print("=" * 55)

    print(final_state["draft"])

    print("=" * 55)

    print(f"Total attempts: {final_state['attempt']}")
    print(f"Approved: {final_state['is_approved']}")
