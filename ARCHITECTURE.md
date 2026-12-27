# Twiggy Genie — System Architecture

## 1. Overview

Twiggy Genie is an AI-powered food ordering platform combining conversational AI with structured restaurant and order-management APIs.

The application uses Next.js, FastAPI, PostgreSQL, Google Gemini and the Model Context Protocol (MCP).

## 2. High-Level Architecture

Customer
  |
  v
Next.js Frontend (React + TypeScript)
  |
  | HTTPS / REST API
  v
FastAPI Backend
  |
  +---- Authentication
  |
  +---- Restaurant and Menu APIs
  |
  +---- Cart and Order APIs
  |
  +---- Order Tracking APIs
  |
  +---- AI Agent
           |
           +---- Google Gemini
           |
           +---- Authenticated MCP Connection
                        |
                        v
                    MCP Server
                        |
                        v
                  Eight MCP Tools
                        |
                        v
                  FastAPI Backend

FastAPI Backend <----> PostgreSQL (Neon)

## 3. Technology Stack

| Component | Technology |
|---|---|
| Frontend | Next.js, React, TypeScript |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| Database ORM | SQLAlchemy |
| AI Model | Google Gemini 3.5 Flash Lite |
| AI Integration | Google Gen AI SDK |
| Tool Integration | Model Context Protocol |
| API Documentation | Swagger / OpenAPI |
| Frontend Hosting | Vercel |
| Backend Hosting | Render |
| MCP Hosting | Render |
| Database Hosting | Neon |

## 4. Frontend Architecture

The frontend is implemented using Next.js and React with TypeScript.

Main responsibilities:

- Customer profile and preference setup.
- Restaurant discovery.
- Menu browsing.
- Cart management.
- Order preview and confirmation.
- Order tracking.
- Conversational AI interaction.

API communication is organized in `frontend/lib/api.ts`.

The production backend URL is configured using `NEXT_PUBLIC_API_BASE_URL`.

## 5. Backend Architecture

The FastAPI application is initialized in `backend/app/main.py`.

The backend registers the following route modules:

| Module | Responsibility |
|---|---|
| auth.py | Authentication |
| restaurants.py | Restaurant discovery |
| menus.py | Menu retrieval |
| cart.py | Cart operations |
| orders.py | Order processing |
| order_tracking.py | Tracking and cancellation |
| agent.py | AI agent interaction |

The backend also implements CORS configuration, rate limiting and request handling.

## 6. Database Architecture

PostgreSQL is hosted on Neon.

SQLAlchemy provides ORM-based database access.

Database configuration is implemented in `backend/app/database.py`.

The database layer uses:

- SQLAlchemy engine.
- SessionLocal for database sessions.
- Declarative base for ORM models.
- `get_db()` for request-scoped sessions.
- Connection health checks through `pool_pre_ping`.

Application data is stored in PostgreSQL and accessed through backend services and models.

## 7. AI Agent Architecture

The AI agent is implemented in `backend/agent.py`.

It integrates Google Gemini using the Google Gen AI SDK.

Configured model: `gemini-3.5-flash-lite`.

Responsibilities include:

- Processing customer messages.
- Maintaining conversation context.
- Selecting appropriate MCP tools.
- Coordinating food-ordering operations.
- Handling order confirmation information.
- Recording execution traces for evaluation.

The MCP endpoint is configured using the `MCP_URL` environment variable.

## 8. MCP Server Architecture

The MCP server is implemented in `mcp_server/server.py`.

It exposes eight food-ordering tools:

| Tool | Responsibility |
|---|---|
| search_restaurants | Search restaurants |
| get_menu | Retrieve restaurant menus |
| add_to_cart | Add dishes to cart |
| view_cart | Retrieve cart contents |
| preview_order | Preview an order |
| place_order | Confirm and place an order |
| track_order | Retrieve tracking information |
| cancel_order | Request order cancellation |

The MCP server communicates with the FastAPI backend through the backend client.

Authentication is handled through the token-based integration implemented in the MCP server.

The MCP server exposes its Streamable HTTP endpoint at `/mcp`.

## 9. Application Workflows

### 9.1 Restaurant Discovery

1. Customer submits a restaurant search.
2. Frontend sends the request to FastAPI.
3. Backend processes the search.
4. Restaurant results are returned to the frontend.

### 9.2 Menu and Cart

1. Customer selects a restaurant.
2. Frontend requests its menu.
3. Customer adds dishes to the cart.
4. Backend processes cart operations and applicable validations.
5. Updated cart information is returned.

### 9.3 Order Placement

1. Customer requests an order preview.
2. Backend prepares the order summary.
3. Customer confirms the order.
4. Backend creates the order record.
5. Order identifier and initial status are returned.

### 9.4 AI-Assisted Ordering

1. Customer submits a conversational request.
2. Gemini processes the request through the AI agent.
3. The agent selects an appropriate MCP tool.
4. The MCP server invokes the corresponding backend operation.
5. The backend processes the operation and accesses PostgreSQL when required.
6. The result is returned to the AI agent.
7. The agent generates a customer-facing response.

### 9.5 Order Tracking

1. Frontend requests the current order status.
2. Backend verifies the authenticated user and order.
3. Tracking service retrieves the stored order information.
4. Backend returns tracking details.
5. Frontend displays the current status.

Production tracking retrieves the actual stored status. Status progression requires an authorized backend or restaurant-side update; refreshing the page does not simulate progression.

## 10. Security and Reliability

The application includes:

- Environment-based configuration for sensitive settings.
- Bearer-token authentication for protected operations.
- CORS restrictions through environment variables.
- Rate limiting for selected API operations.
- User-specific order access checks.
- Server-side business-rule validation.
- Database session cleanup.
- Production configuration that keeps development-only simulation endpoints disabled.

API keys, database credentials and authentication tokens must not be committed to the repository.

## 11. Deployment Architecture

The production application uses the following hosting services:

| Component | Platform |
|---|---|
| Next.js frontend | Vercel |
| FastAPI backend | Render |
| MCP server | Render |
| PostgreSQL database | Neon |

Production communication:

Customer Browser
  |
  v
Vercel - Next.js Frontend
  |
  v
Render - FastAPI Backend
  |
  +---- Neon PostgreSQL
  |
  +---- Google Gemini
           |
           v
       Render - MCP Server
           |
           v
       FastAPI Backend

Production environment variables are configured through the respective hosting dashboards.

## 12. Evaluation and Testing

The repository contains an evaluation framework under `evals/`.

Backend tests are maintained under `backend/tests/`.

Production end-to-end testing has covered:

- Profile creation.
- Restaurant discovery.
- Menu retrieval.
- Cart operations.
- Order preview.
- Order placement.
- Order tracking.

## 13. Project Structure

Twiggy_Genie/
|
|-- backend/
|   |-- app/
|   |   |-- guardrails/
|   |   |-- routes/
|   |   |-- schemas/
|   |   |-- services/
|   |   |-- database.py
|   |   |-- main.py
|   |   |-- models.py
|   |
|   |-- agent.py
|   |-- create_tables.py
|   |-- import_dataset.py
|
|-- frontend/
|   |-- app/
|   |-- lib/
|   |-- package.json
|
|-- mcp_server/
|   |-- auth.py
|   |-- backend_client.py
|   |-- config.py
|   |-- server.py
|
|-- data/
|-- evals/
|-- README.md
|-- ARCHITECTURE.md

## 14. Future Enhancements

Potential future improvements include:

- Restaurant-side order management dashboard.
- Automated restaurant order acceptance and status updates.
- Persistent conversation sessions.
- Delivery partner integration.
- Enhanced monitoring and operational analytics.

These are future enhancements, not currently implemented production features.

---

**Twiggy Genie**  
AI-Powered Food Ordering Platform  
Built with Next.js, FastAPI, PostgreSQL, Google Gemini and MCP.
