# Twiggy Genie 🍽️

**An AI-powered food ordering platform integrating Google Gemini, FastAPI, PostgreSQL, and the Model Context Protocol (MCP).**

Twiggy Genie is an intelligent food ordering application designed to simplify restaurant discovery, menu exploration, cart management, and order processing through an AI-powered conversational interface.

The platform combines a modern web frontend with a Python backend, a PostgreSQL database, and an MCP server to enable structured interactions between the AI agent and food-ordering services.

## ✨ Key Features

- **AI-Powered Interaction:** Uses Google Gemini to power the conversational AI experience.
- **Restaurant Discovery:** Search and explore available restaurants.
- **Menu Browsing:** Retrieve restaurant menus and explore available dishes.
- **Cart Management:** Add items, view cart contents, and manage orders.
- **Order Processing:** Preview, place, and cancel orders.
- **Order Tracking:** Retrieve order status and tracking information.
- **Authentication:** Supports authenticated interactions with backend services.
- **Dietary Guardrails:** Includes dietary-related validation and guardrail functionality.
- **MCP Integration:** Exposes food-ordering capabilities through an MCP server.
- **Evaluation Framework:** Includes evaluation scripts, test cases, and evaluation reports.

## 🏗️ System Architecture

```text
                 User
                  |
                  v
          Next.js Frontend
                  |
                  v
           FastAPI Backend
                  |
          +-------+-------+
          |               |
          v               v
      PostgreSQL      Google Gemini
          |               |
          |               v
          |          AI Agent
          |               |
          +-------+-------+
                  |
                  v
              MCP Server
                  |
                  v
        Food Ordering Tools
                  |
                  v
       Backend API Operations
```

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Frontend | Next.js, React, TypeScript |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| AI Model | Google Gemini 3.5 Flash Lite |
| AI Integration | Python AI Agent |
| Tool Integration | Model Context Protocol (MCP) |
| API Testing | Swagger / OpenAPI |
| Evaluation | Python-based evaluation framework |

## 📁 Project Structure

```text
Twiggy_Genie/
│
├── backend/
│   ├── app/
│   │   ├── guardrails/
│   │   ├── routes/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── database.py
│   │   ├── main.py
│   │   └── models.py
│   ├── agent.py
│   ├── create_tables.py
│   ├── import_dataset.py
│   └── requirements.txt
│
├── frontend/
│   ├── app/
│   │   ├── globals.css
│   │   ├── layout.tsx
│   │   └── page.tsx
│   ├── lib/
│   │   └── api.ts
│   └── package.json
│
├── mcp_server/
│   ├── auth.py
│   ├── backend_client.py
│   ├── config.py
│   └── server.py
│
├── data/
│   ├── dishes.csv
│   ├── dishes.json
│   ├── intents.json
│   ├── restaurants.csv
│   └── restaurants.json
│
├── evals/
│   ├── run_evaluation.py
│   ├── build_consolidated_report.py
│   └── ...
│
├── .gitignore
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/Itsabhinav1907/Twiggy_Genie.git
cd Twiggy_Genie
```

### 2. Backend Setup

```bash
cd backend

python -m venv .venv
```

Activate the environment:

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure the environment variables in `backend/.env` according to your local setup.

### 3. Database Setup

Install and configure PostgreSQL.

Create a database named:

```sql
CREATE DATABASE twiggy_genie;
```

Configure the database connection in your environment variables.

Run the database initialization scripts:

```bash
python create_tables.py
```

If you want to populate the database with the supplied dataset:

```bash
python import_dataset.py
```

### 4. Start the Backend

From the backend directory:

```bash
uvicorn app.main:app --reload
```

The API documentation should be available at:

```text
http://127.0.0.1:8000/docs
```

### 5. Frontend Setup

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open:

```text
http://localhost:3000
```

### 6. MCP Server Setup

Configure the MCP server using the backend connection and authentication settings.

Start it using the execution method configured in your MCP environment.

## 🔐 Security

- Store API keys, database credentials, and tokens in environment variables.
- Never commit `.env` files or authentication tokens.
- Use authenticated requests for protected operations.
- Keep disposable testing credentials separate from production credentials.

## 🧪 Evaluation Framework

The `evals/` directory contains scripts and supporting resources for evaluating application behavior.

It includes:

- Evaluation test cases
- Evaluation execution scripts
- Backend validation tests
- Batch evaluation results
- Consolidated evaluation reports

## 🚀 Future Enhancements

- Personalized restaurant and dish recommendations.
- Improved conversational ordering workflows.
- Enhanced dietary preference handling.
- Advanced order analytics.
- Expanded automated evaluation and testing.

## 👨‍💻 Author

**Abhinav Singh**

B.Tech Computer Science and Engineering (AI & ML)

GitHub: [@Itsabhinav1907](https://github.com/Itsabhinav1907)

---

*Twiggy Genie — Making food ordering smarter through AI and MCP.*