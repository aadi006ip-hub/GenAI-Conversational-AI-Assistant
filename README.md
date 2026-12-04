# HelpDesk AI — GenAI Support Chatbot

A simple conversational support assistant built with Streamlit, LangChain, and Groq. It can search a small demo FAQ, perform basic arithmetic, and create support tickets in SQLite using LLM tool calling.

## Features
- Conversational chat UI with session-based chat history
- FAQ lookup tool for common application issues
- Basic arithmetic calculator tool
- Support-ticket creation tool backed by SQLite
- Groq-hosted LLM with LangChain tool calling

## Tech stack
Python, Streamlit, LangChain, ChatGroq, Groq API, SQLite.

## 1. Prerequisites
- Python 3.10+
- Git and a GitHub account
- Groq API key: https://console.groq.com/keys

## 2. Get the code
Download or clone this repository, then open a terminal in the project directory.

## 3. Create and activate a virtual environment

Windows:
```bash
python -m venv .venv
.venv\Scripts\activate
```

macOS/Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

## 4. Install dependencies
```bash
pip install -r requirements.txt
```

## 5. Add your Groq API key

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_real_groq_api_key
```

Do not commit `.env` to GitHub. The `.gitignore` already excludes it.

## 6. Run locally
```bash
streamlit run app.py
```
Open the local URL printed by Streamlit, normally http://localhost:8501.

## 7. Try the tools
- "I cannot log in to my account."
- "How do I request a refund?"
- "Calculate (125 * 4) / 5."
- "I need to create a support ticket." Then provide an email and issue description when requested.

The sample FAQ is demo data. Edit `FAQS` in `app.py` to reflect your own application or business.

## 8. Push to GitHub

```bash
git init
git add .
git commit -m "Build GenAI HelpDesk chatbot"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/ai-helpdesk-chatbot.git
git push -u origin main
```

If the repository already exists, use its actual remote URL and follow your existing Git workflow.

## 9. Deploy on Streamlit Community Cloud
1. Visit https://share.streamlit.io and sign in with GitHub.
2. Select **Create app**.
3. Choose your repository, `main` branch, and `app.py` as the main file.
4. Open **Advanced settings / Secrets**.
5. Add this secret (with your actual key):

```toml
GROQ_API_KEY = "your_real_groq_api_key"
```

6. Deploy. Streamlit will provide a public `*.streamlit.app` URL.
7. Open the public URL and test the FAQ, calculator, and ticket tools.

Official deployment guide: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy

## Always-on availability: important
Streamlit Community Cloud is free, but apps without traffic for 12 hours hibernate. A visitor can wake the app, but it is not guaranteed to stay continuously online. For guaranteed always-on availability, use an always-on paid hosting plan and check the provider's current uptime/service terms.

## Limitations of this interview demo
- The FAQ is a small local demo knowledge base, not a live company database.
- Ticket creation is stored in a local SQLite file. On hosted ephemeral storage, data may be lost after a restart or redeploy. Use a managed database for durable tickets.
- Chat history is kept in Streamlit session state and is not permanent.
- This demo has no login/authentication, per-user authorization, or production abuse controls.
- The model may make mistakes. Do not use it to process real payment credentials or sensitive personal information.

## Resume-ready project description
**GenAI-Powered AI HelpDesk Chatbot | Python, Streamlit, LangChain, Groq LLM, Tool Calling, SQLite**
- Developed an interactive GenAI support chatbot using Streamlit and LangChain, enabling users to ask application-related questions and receive contextual conversational responses.
- Integrated LLM-based tool calling for FAQ retrieval, arithmetic calculations, and support-ticket creation with SQLite persistence.
- Implemented conversational history and deployed the application on Streamlit Community Cloud with secure API-key configuration.

## Interview explanation
"I built a GenAI-based support assistant using Streamlit, LangChain, and Groq. The user interacts through a chat interface. LangChain connects the LLM with custom tools: one searches help-centre FAQs, another performs calculations, and another creates support tickets in SQLite. The LLM decides when a tool is relevant, receives its result, and then generates a natural-language response. I deployed the application using Streamlit Community Cloud and stored the Groq API key in Streamlit Secrets."
