<div align="center">
  <img src="assets/solvia-logo.svg" width="100" alt="Solvia Logo" />
  <h1>Solvia</h1>
  <h3>GenAI Conversational AI Assistant</h3>
  <p>Ask. Explore. Resolve.</p>
  <p>
    <img src="https://img.shields.io/badge/Python-3776AB?style=flat&amp;logo=python&amp;logoColor=white" alt="Python" />
    <img src="https://img.shields.io/badge/LangChain-16A34A?style=flat&amp;logo=langchain&amp;logoColor=white" alt="LangChain" />
    <img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=flat&amp;logo=streamlit&amp;logoColor=white" alt="Streamlit" />
    <img src="https://img.shields.io/badge/Groq_LLM-F97316?style=flat" alt="Groq LLM" />
    <img src="https://img.shields.io/badge/SQLite-003B57?style=flat&amp;logo=sqlite&amp;logoColor=white" alt="SQLite" />
  </p>
  <p>
    <a href="https://genai-powered-ai-appdesk-chatbot-yt42cq4nhgdzeqwhd2sg6k.streamlit.app/">
      <img src="https://img.shields.io/badge/Launch_Solvia-7061EC?style=for-the-badge&amp;logo=streamlit&amp;logoColor=white" alt="Launch Solvia" />
    </a>
  </p>
</div>

---

## Overview

Solvia demonstrates how an LLM application can go beyond generating text by selecting and invoking Python functions. The model receives conversation context, system instructions and tool definitions through LangChain. When a tool is needed, the application executes it and returns its result to the model to generate a natural-language answer.

## Features

- **Conversational AI:** Natural-language responses powered by Groq-hosted GPT-OSS-20B.
- **Modern chat interface:** Sidebar-free Streamlit layout, custom CSS, clickable starter prompts and a New chat button.
- **FAQ search:** Keyword-based retrieval from a sample knowledge base covering login, passwords, payments, refunds and account settings.
- **Calculator:** Restricted arithmetic expression parsing using Python AST rather than unrestricted `eval()`.
- **Support tickets:** Creates demo tickets with an ID, timestamp, email, issue description and status in SQLite.
- **Conversation history:** Stores messages in Streamlit session state and passes up to the latest 12 prior messages to the model.
- **Credential handling:** Reads the Groq API key from environment variables or Streamlit Secrets rather than hardcoding it.
- **Error handling:** Handles tool failures and displays a friendly message when the assistant cannot be reached.

## Technology stack

| Layer | Technologies |
|---|---|
| Language | Python 3.11 (recommended) |
| User interface | Streamlit, HTML, CSS |
| LLM integration | LangChain Core, LangChain Groq (`ChatGroq`) |
| Model | `openai/gpt-oss-20b` via Groq API |
| AI techniques | Prompt engineering, tool calling, contextual conversation |
| Tools | FAQ search, AST calculator, ticket creation |
| Storage | SQLite, Streamlit session state |
| Configuration | python-dotenv, Streamlit Secrets |
| Deployment and version control | Streamlit Community Cloud, Git, GitHub |

## Architecture

```mermaid
flowchart TD
    A[User] --> B[Solvia Streamlit UI]
    B --> C[Conversation history and system prompt]
    C --> D[LangChain ChatGroq]
    D --> E[Groq GPT-OSS-20B]
    E --> F{Tool call requested?}
    F -->|No| G[Natural-language response]
    F -->|Yes| H[Python tool dispatcher]
    H --> I[FAQ keyword search]
    H --> J[AST calculator]
    H --> K[Support ticket creation]
    K --> L[(SQLite)]
    I --> M[ToolMessage]
    J --> M
    L --> M
    M --> D
    G --> B
```

The application uses a single Streamlit process with a Python tool-calling loop; there is no separate backend server.

## How it works

1. The user types a message or selects a suggested prompt.
2. The application assembles the system prompt and recent conversation history.
3. LangChain sends the messages and bound tool definitions to the Groq model.
4. The model either answers directly or requests one or more tools.
5. The Python dispatcher invokes the requested tools and returns results as `ToolMessage` objects with matching tool-call IDs.
6. The model receives the results and generates an answer. The loop is limited to four model invocations per request.
7. Streamlit renders the response and stores the conversation in session state.

## Implemented tools

| Tool | Purpose | Example input |
|---|---|---|
| `search_help_articles(query)` | Scores matching FAQ entries and returns up to three | How do I reset my password? |
| `calculate(expression)` | Evaluates supported arithmetic operators using AST | `250 * 15` |
| `create_support_ticket(user_email, issue)` | Validates basic input and inserts a demo ticket into SQLite | Create a ticket for a login issue |

The system prompt instructs the assistant to obtain user agreement and confirm details before creating tickets. This is prompt-level guidance, not a separate enforced confirmation mechanism.

## Project structure

```text
GenAI-Powered-AI-HelpDesk-Chatbot/
├── assets/
│   └── solvia-logo.svg     # Project logo
├── app.py                 # Chat UI, LLM integration, tools and database logic
├── requirements.txt       # Python dependencies
├── .env.example           # Environment variable template
├── .gitignore             # Excludes local credentials and generated files
├── README.md              # Project documentation
├── .env                   # Local API key (create manually; never commit)
└── support_tickets.db     # Created when a ticket is saved; never commit
```

## Local installation

### 1. Clone the repository

```bash
git clone https://github.com/aadi006ip-hub/GenAI-Powered-AI-HelpDesk-Chatbot.git
cd GenAI-Powered-AI-HelpDesk-Chatbot
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure the Groq API key

Create a key at [Groq Console](https://console.groq.com/keys). Create a `.env` file in the project root:

```dotenv
GROQ_API_KEY=your_actual_groq_api_key
```

Keep `.env.example` limited to a placeholder. Never commit a real key.

### 5. Start Solvia

```bash
python -m streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501).

## Example queries

| Prompt | Expected behavior |
|---|---|
| What is machine learning? | General LLM response |
| I forgot my password. | FAQ-based troubleshooting |
| My payment failed. What should I do? | Relevant demo help article |
| Calculate `250 * 15`. | Calculator returns 3750 |
| I need to create a support ticket. | Assistant asks for details and confirmation |
| My favorite color is blue. What is my favorite color? | Uses recent conversation context |

Use fictional email addresses and issue descriptions for ticket demonstrations.

## Database schema

The `tickets` table is created automatically when the first valid ticket is saved.

| Column | Type | Description |
|---|---|---|
| `id` | INTEGER | Auto-increment primary key |
| `created_at` | TEXT | UTC creation timestamp |
| `user_email` | TEXT | Submitted email address |
| `issue` | TEXT | Issue description |
| `status` | TEXT | Initial value: Open |

## Deploy on Streamlit Community Cloud

1. Push the project files to GitHub without local credentials or the database.
2. Visit [Streamlit Community Cloud](https://share.streamlit.io/) and sign in with GitHub.
3. Create an app using repository `aadi006ip-hub/GenAI-Powered-AI-HelpDesk-Chatbot`, branch `main`, and main file `app.py`.
4. In Advanced settings, choose Python 3.11 and add the following TOML secret:

   ```toml
   GROQ_API_KEY = "your_actual_groq_api_key"
   ```

5. Save, deploy and test the public URL.

To publish subsequent changes:

```bash
git add app.py README.md
git commit -m "Update Solvia interface and documentation"
git push origin main
```

<!-- Optional screenshots: add a section here once image files are available. -->

## Security and limitations

- Solvia is a portfolio demonstration, not a live customer-support service. It cannot access real accounts, payments or orders, and tickets do not notify a human support team.
- FAQ retrieval uses keyword matching, not vector embeddings or a full RAG pipeline. General answers are model-generated, not live web search results.
- Conversation history is session-based, not permanent memory. SQLite files on hosted ephemeral storage may be lost after a restart or redeployment.
- No authentication, per-user access controls, or application-level rate limiting are implemented. Public requests consume the configured Groq API quota.
- The calculator restricts supported syntax but is not a hardened production sandbox.
- Avoid entering personal or sensitive information. User messages and ticket details may be sent to the LLM provider.
- The model can produce incorrect information or choose tools incorrectly. Free hosting and API limits do not guarantee continuous availability.

## Future enhancements

- FastAPI backend for independent API access.
- RAG with embeddings and FAISS for larger knowledge bases.
- Managed database for durable ticket storage.
- Authentication, rate limiting and explicit ticket confirmation controls.
- Streaming responses and automated evaluation of tool calls.

## Learning outcomes

- Integrating an LLM into a Python application using LangChain.
- Implementing model-driven tool selection and execution.
- Managing conversation context, system prompts and structured tool results.
- Building a conversational UI and deploying it with environment-based credentials.

## Author

**Aaditya Kumar** — M.Tech, Data Science, NIT Patna

[GitHub](https://github.com/aadi006ip-hub)

---
