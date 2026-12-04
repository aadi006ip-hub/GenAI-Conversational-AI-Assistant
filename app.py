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

st.set_page_config(page_title="Solvia", page_icon="✦", layout="centered", initial_sidebar_state="collapsed")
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
You are Solvia, a friendly first-line support assistant for a demo application.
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
        api_key = st.secrets.get("GROQ_API_KEY", "")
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
st.markdown("""
<style>
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"] { display: none !important; }
.block-container { max-width: 860px; padding-top: 3.2rem; padding-bottom: 2rem; }
.solvia-brand { display:flex; align-items:center; gap:12px; font-size:25px;
  font-weight:750; letter-spacing:-1px; }
.solvia-logo { background:linear-gradient(135deg,#635bff,#8b5cf6); color:white;
  width:40px;height:40px;border-radius:13px;display:grid;place-items:center;
  font-size:23px;box-shadow:0 6px 18px #635bff33; }
.solvia-tag { font-size:12px;letter-spacing:0;font-weight:400;opacity:.65; }
.solvia-hero { text-align:center; padding: 3.2rem 0 1.6rem; }
.solvia-hero .spark { font-size:38px; color:#8075ff; }
.solvia-hero h1 { font-size:clamp(28px,5vw,43px); letter-spacing:-1.6px;
  line-height:1.2; margin:.5rem 0; padding:0; }
.solvia-hero p { opacity:.72; font-size:16px; max-width:540px; margin:12px auto; }
.solvia-label { font-size:11px; font-weight:700; letter-spacing:1.5px;
  opacity:.65; margin:12px 0; }
[data-testid="stButton"] button { border-radius:14px; min-height:44px;
  transition: border-color .15s, box-shadow .15s; }
[data-testid="stButton"] button:hover { border-color:#8075ff;
  box-shadow:0 3px 14px #635bff15; }
[data-testid="stChatMessage"] { border-radius:18px; padding:14px 16px; }
[data-testid="stChatInput"] { border-radius:18px; }
.solvia-note { text-align:center; opacity:.60; font-size:12px; margin-top:1.4rem; }
</style>
""", unsafe_allow_html=True)

if "messages" not in st.session_state:
    st.session_state.messages = []

brand, action = st.columns([3, 1], vertical_alignment="center")
with brand:
    st.markdown('''<div class="solvia-brand"><span class="solvia-logo">✦</span>
    <div>Solvia<div class="solvia-tag">Your everyday AI assistant</div></div></div>''', unsafe_allow_html=True)
with action:
    if st.button("＋ New chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
st.divider()

suggestion = None
if not st.session_state.messages:
    st.markdown('''<div class="solvia-hero"><div class="spark">✦</div>
    <h1>How can I help you today?</h1>
    <p>Find answers, resolve everyday issues, or simply ask a question.</p></div>
    <div class="solvia-label">TRY ASKING SOLVIA</div>''', unsafe_allow_html=True)
    examples = [
        ("🔑  Reset my password", "How can I reset my password?"),
        ("💳  Resolve a payment issue", "My payment failed. What should I do?"),
        ("🧮  Calculate something", "Calculate 250 * 15."),
        ("🎫  Get support", "I need to create a support ticket."),
    ]
    for i in range(0, len(examples), 2):
        for col, (label, query) in zip(st.columns(2), examples[i:i+2]):
            with col:
                if st.button(label, key=f"example_{i}_{label}", use_container_width=True):
                    suggestion = query
    st.markdown('<div class="solvia-note">AI-powered · Demo support knowledge base · Avoid sharing sensitive details</div>', unsafe_allow_html=True)

for message in st.session_state.messages:
    with st.chat_message(message["role"], avatar="✨" if message["role"] == "assistant" else "👤"):
        st.markdown(message["content"])

prompt = st.chat_input("Message Solvia…", max_chars=4000) or suggestion
if prompt:
    prior_history = list(st.session_state.messages)
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="👤"):
        st.markdown(prompt)
    with st.chat_message("assistant", avatar="✨"):
        with st.spinner("Solvia is thinking…"):
            try:
                answer = run_assistant(prompt, prior_history)
                st.session_state.messages.append({"role": "assistant", "content": answer})
            except Exception:
                st.session_state.messages.pop()
                st.error("Unable to reach the assistant. Check your API configuration or try again.")
            else:
                st.rerun()
