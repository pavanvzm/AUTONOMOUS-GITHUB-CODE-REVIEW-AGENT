# Reviewer

**Autonomous GitHub Code Review Agent powered by LangGraph, MCP, and Multi-LLM Routing.**

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Status](https://img.shields.io/badge/status-production--ready-green)]()

## 🚀 Features

- **🤖 Autonomous Review Workflow**: Uses LangGraph to orchestrate complex review logic, from diff parsing to comment posting.
- **🔌 Custom MCP Server**: Implements the Model Context Protocol to securely expose tools like `get_pr_diff` and `post_pr_review` to the AI agent.
- **🧠 Multi-LLM Support & Fallback**: Routes requests between Claude 3.5/4 Sonnet, GPT-4o, and Gemini 1.5 Pro with automatic fallback on failure.
- **🔒 GitHub App Authentication**: Production-grade security using JWTs and installation tokens instead of long-lived Personal Access Tokens.
- **📦 Large PR Handling**: Intelligently chunks massive diffs and processes them iteratively to respect context windows.
- **🛡️ Comprehensive Analysis**: Reviews for Security, Bugs, Code Quality, Performance, and Style.
- **🐳 Docker Ready**: Fully containerized with `docker-compose` for easy local or cloud deployment.
- **🔐 Secure Webhooks**: Validates GitHub webhook signatures using HMAC SHA256.

## 🏗 Architecture

```mermaid
sequenceDiagram
    participant GH as GitHub
    participant FA as FastAPI (Webhook)
    participant LG as LangGraph Agent
    participant MCP as MCP Server
    participant LLM as Multi-LLM Router
    participant GAPI as GitHub API

    GH->>FA: POST /webhook (pull_request)
    FA->>FA: Validate HMAC Signature
    FA->>LG: Trigger Review State Machine
    
    loop For Each Chunk/Step
        LG->>MCP: Call Tool: get_pr_diff()
        MCP->>GAPI: GET /repos/{owner}/{repo}/pulls/{id}
        GAPI-->>MCP: Return Diff Content
        MCP-->>LG: Return Structured Diff
        
        LG->>LLM: Analyze Code (Prompt + Context)
        LLM-->>LG: Return Review Findings
    end
    
    LG->>MCP: Call Tool: post_pr_review()
    MCP->>GAPI: POST /repos/{owner}/{repo}/issues/{id}/comments
    GAPI-->>MCP: Confirm Comment Posted
    MCP-->>LG: Success
    
    LG-->>FA: Review Complete
```

## 🛠 Tech Stack

| Component | Technology |
| :--- | :--- |
| **Language** | Python 3.11+ |
| **Web Framework** | FastAPI |
| **Agent Orchestration** | LangGraph |
| **LLM Abstraction** | LangChain |
| **Tool Protocol** | Custom MCP Server |
| **Supported LLMs** | Anthropic Claude, OpenAI GPT-4o, Google Gemini |
| **Deployment** | Docker & Docker Compose |

## 📋 Prerequisites

- **Python 3.11 or higher**
- **Docker & Docker Compose** (for containerized run)
- **GitHub Account** with permissions to create a GitHub App
- **API Keys** for at least one LLM provider (Anthropic, OpenAI, or Google)

## ⚙️ Installation & Setup

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/reviewer.git
cd reviewer
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Copy the example environment file and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env` with your specific values (see Configuration section below).

## 🔑 Configuration

Create a `.env` file in the root directory based on the following template:

```ini
# --- GitHub App Authentication ---
# ID of your GitHub App (found in App settings)
GITHUB_APP_ID=123456
# Path to the private key file (.pem) downloaded from GitHub App settings
GITHUB_PRIVATE_KEY_PATH=./github_app_private_key.pem
# The numeric Installation ID of the app on your target repo
GITHUB_INSTALLATION_ID=987654

# --- Webhook Security ---
# Secret string set in GitHub Webhook configuration
GITHUB_WEBHOOK_SECRET=super_secret_webhook_string

# --- LLM API Keys (Configure at least one) ---
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-proj-...
GOOGLE_API_KEY=...

# --- Application Settings ---
# Default LLM to use: "anthropic", "openai", or "google"
DEFAULT_LLM_PROVIDER=anthropic
# Log level: DEBUG, INFO, WARNING, ERROR
LOG_LEVEL=INFO
# Host and Port for FastAPI
HOST=0.0.0.0
PORT=8000
# Host and Port for MCP Server
MCP_HOST=0.0.0.0
MCP_PORT=8001
```

### Generating GitHub App Credentials

1.  Go to **GitHub Settings > Developer Settings > GitHub Apps > New GitHub App**.
2.  Set **Homepage URL** to your ngrok or production URL.
3.  Uncheck "Webhook" initially (we will update it later).
4.  Under **Permissions**:
    *   **Repository Permissions**: 
        *   `Contents`: Read (to fetch code)
        *   `Pull Requests`: Read & Write (to read diffs and post comments)
        *   `Metadata`: Read (default)
5.  Generate a **Private Key** and save it as `github_app_private_key.pem` in the project root.
6.  Install the App on your target repository to get the **Installation ID**.

## 🏃 Running the Project

### Option A: Local Development (without Docker)

1.  **Run the MCP Server**:
    ```bash
    python -m app.mcp.server
    ```

2.  **Run the FastAPI Webhook Server** (in a new terminal):
    ```bash
    uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
    ```

### Option B: Docker Compose (Recommended)

Build and start all services:

```bash
docker-compose up --build
```

This will start:
- `reviewer-api`: FastAPI server on port 8000
- `reviewer-mcp`: MCP server on port 8001

## 🎣 GitHub Webhook Setup

1.  Navigate to your GitHub Repository **Settings > Webhooks > Add webhook**.
2.  **Payload URL**: `https://<your-domain>/webhook` (or your ngrok URL e.g., `https://abc123.ngrok.io/webhook`).
3.  **Content type**: Select `application/json`.
4.  **Secret**: Enter the same value you put in `GITHUB_WEBHOOK_SECRET` in your `.env`.
5.  **Events**: Select **Let me select individual events** and check only **Pull requests**.
6.  Click **Add webhook**.

Test by opening a new Pull Request or pushing new commits to an existing one!

## 🛠 Troubleshooting

### HMAC Validation Failed
- Ensure the `GITHUB_WEBHOOK_SECRET` in your `.env` matches exactly what is set in the GitHub Webhook settings.
- Check for extra whitespace or newlines in the secret.

### Context Window Limits
- If reviews fail on large PRs, ensure the `chunking` logic is active.
- Check logs for "Context limit exceeded" warnings; the agent should automatically switch to iterative chunk processing.

### GitHub App Authentication Errors
- Verify the **Installation ID** is correct for the specific repository you are testing.
- Ensure the **Private Key** file path is correct and the file has valid permissions (`chmod 600`).
- Check that the GitHub App has been explicitly **installed** on the target repository.

### MCP Connection Issues
- Ensure the MCP server is running before triggering a webhook.
- Verify `MCP_HOST` and `MCP_PORT` in `.env` match the exposed ports in Docker or local run commands.

## 📄 License

MIT License - feel free to use this in your own projects!
