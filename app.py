import ast
import operator
import os
import sqlite3
from datetime import datetime
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_groq import ChatGroq

load_dotenv()

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "support_tickets.db"

# -------------------- Demo knowledge base --------------------
# Replace these sample FAQs with information about your own application/company.
FAQS = [
    {
        "topic": "login",
        "question": "I cannot log in",
        "answer": "Check that your email and password are correct. If you forgot your password, use the 'Forgot password' option. If the problem continues, create a support ticket.",
    },
    {
        "topic": "password",
        "question": "How do I reset my password?",
        "answer": "Open the login page, select 'Forgot password', enter your registered email, and follow the reset link sent to your inbox.",
    },
    {
        "topic": "payment",
        "question": "My payment failed",
        "answer": "First check whether your bank or payment provider deducted the amount. Avoid repeating the payment if the status is unclear. If money was deducted but the order is not confirmed, create a support ticket with the transaction reference. Never share your full card number or CVV.",
    },
    {
        "topic": "refund",
        "question": "Where is my refund?",
        "answer": "Refund processing time depends on the payment provider and bank. Check the original payment method and your transaction history. If the expected period has passed, create a support ticket with the order reference.",
    },
    {
        "topic": "account",
        "question": "How do I update my profile?",
        "answer": "Sign in, open Account Settings, update the profile fields, and save your changes. Some sensitive changes may require email verification.",
    },
]

# -------------------- Tools available to the LLM --------------------
@tool
def search_help_articles(query: str) -> str:
    """Search the demo help-centre FAQ for login, password, payment, refund, and account questions."""
    query_words = set(query.lower().replace("?", " ").replace(",", " ").split())
    scored = []
    for item in FAQS:
        haystack = f"{item['topic']} {item['question']} {item['answer']}".lower()
        score = sum(1 for word in query_words if len(word) > 2 and word in haystack)
        if score:
            scored.append((score, item))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    if not scored:
        return "No matching help article was found. Offer general safe guidance or ask whether the user wants to create a support ticket."
    return "\n\n".join(
        f"Topic: {item['topic']}\nQuestion: {item['question']}\nAnswer: {item['answer']}"
        for _, item in scored[:3]
    )


_ALLOWED_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
}
_ALLOWED_UNARYOPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}

def _safe_math(node):
    if isinstance(node, ast.Expression):
        return _safe_math(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BINOPS:
        left, right = _safe_math(node.left), _safe_math(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 8:
            raise ValueError("Exponent is too large for this demo calculator.")
        return _ALLOWED_BINOPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNARYOPS:
        return _ALLOWED_UNARYOPS[type(node.op)](_safe_math(node.operand))
    raise ValueError("Only basic arithmetic is supported.")

@tool
def calculate(expression: str) -> str:
    """Calculate a basic arithmetic expression, for example (125 * 4) / 5. Use only for arithmetic."""
    try:
        if len(expression) > 100:
            return "Expression is too long."
        result = _safe_math(ast.parse(expression, mode="eval"))
        return str(result)
    except Exception as exc:
        return f"Could not calculate that expression: {exc}"

def _init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                user_email TEXT NOT NULL,
                issue TEXT NOT NULL,
                status TEXT NOT NULL
            )
        """)
        conn.commit()

@tool
def create_support_ticket(user_email: str, issue: str) -> str:
    """Create a support ticket when the user explicitly asks for human support or the issue remains unresolved. Requires the user's email and a short issue description. Never invent an email address."""
    if "@" not in user_email or "." not in user_email.split("@")[-1]:
        return "Please ask the user for a valid email address before creating the ticket."
    if len(issue.strip()) < 8:
        return "Please ask the user for a little more detail about the issue."
    _init_db()
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            "INSERT INTO tickets (created_at, user_email, issue, status) VALUES (?, ?, ?, ?)",
            (datetime.utcnow().isoformat(timespec="seconds"), user_email, issue.strip(), "Open"),
        )
        ticket_id = cursor.lastrowid
        conn.commit()
    return f"Support ticket #{ticket_id} was created successfully for {user_email}. Status: Open."

TOOLS = [search_help_articles, calculate, create_support_ticket]
TOOL_MAP = {tool_.name: tool_ for tool_ in TOOLS}

SYSTEM_PROMPT = """
You are HelpDesk AI, a friendly first-line support assistant for a demo application.
Be concise, polite, and practical.
Use search_help_articles for questions about login, passwords, payments, refunds, and account settings.
Use calculate for arithmetic questions.
Only call create_support_ticket when the user explicitly requests a ticket/human support or the issue remains unresolved and the user agrees.
Before creating a ticket, collect and confirm a valid email address and a clear issue description. Never invent either.
Never claim that you checked a real account, payment, order, or external system. The FAQ is demo content.
Do not ask for passwords, one-time passcodes, full card numbers, or CVV.
If the knowledge base has no answer, say so instead of making up company policy.
"""

@st.cache_resource
def get_llm():
    try:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            try:
                api_key = st.secrets.get("GROQ_API_KEY")
            except FileNotFoundError:
                api_key = None
    except Exception:
        api_key = ""
    api_key = api_key or os.getenv("GROQ_API_KEY", "")
    if not api_key:
        return None
    return ChatGroq(
        model="openai/gpt-oss-20b",
        temperature=0.2,
        api_key=api_key,
        max_tokens=900,
    ).bind_tools(TOOLS)

def run_assistant(user_text, visible_history):
    llm = get_llm()
    if llm is None:
        raise RuntimeError("GROQ_API_KEY is missing. Add it to Streamlit Secrets or your local .env file.")

    messages = [SystemMessage(content=SYSTEM_PROMPT)]
    # Only send recent turns to keep the prompt manageable.
    for item in visible_history[-12:]:
        if item["role"] == "user":
            messages.append(HumanMessage(content=item["content"]))
        elif item["role"] == "assistant":
            messages.append(AIMessage(content=item["content"]))
    messages.append(HumanMessage(content=user_text))

    # Small, explicit tool-calling loop: model -> tool -> model.
    for _ in range(4):
        response = llm.invoke(messages)
        messages.append(response)

        if not response.tool_calls:
            return response.content or "I couldn't generate a response. Please try again."

        for call in response.tool_calls:
            selected_tool = TOOL_MAP.get(call["name"])
            if selected_tool is None:
                result = "That tool is not available."
            else:
                try:
                    result = selected_tool.invoke(call["args"])
                except Exception as exc:
                    result = f"Tool error: {exc}"
            messages.append(
                ToolMessage(
                    content=str(result),
                    tool_call_id=call["id"],
                )
            )

    return "I couldn't complete that request. Please try asking in a different way."

# -------------------- Streamlit user interface --------------------
st.set_page_config(page_title="HelpDesk AI", page_icon="🤝", layout="centered")

st.title("🤝 HelpDesk AI")
st.caption("Your AI assistant for application information and troubleshooting.")

with st.sidebar:
    st.header("About this demo")
    st.write("Ask about login, passwords, payments, refunds, or account settings.")
    st.write("You can also try calculations or request a support ticket.")
    st.divider()
    st.caption("Powered by LangChain + Groq + Streamlit")
    if st.button("Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

if "messages" not in st.session_state:
    st.session_state.messages = []

if not st.session_state.messages:
    st.info("Hi! I'm HelpDesk AI. How can I help you today?")
    st.markdown("**Try asking:**")
    st.markdown(
        "- I cannot log in to my account.\n"
        "- How do I request a refund?\n"
        "- Calculate (125 * 4) / 5.\n"
        "- I need to create a support ticket."
    )

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Describe your issue or ask a question...")

if prompt:
    prior_history = list(st.session_state.messages)
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                answer = run_assistant(prompt, prior_history)
                st.markdown(answer)
                st.session_state.messages.append({"role": "assistant", "content": answer})
            except Exception as exc:
                st.error(str(exc))
