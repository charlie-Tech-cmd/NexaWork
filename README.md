# NexaWork

Repository agent guidance is in [AGENTS.md](AGENTS.md). See
[agent skills setup and validation](docs/AGENT_SKILLS.md) for the pinned engineering
and interface skill packages, installer, and provenance.

**Connect. Collaborate. Work Smarter.**

NexaWork is a scalable **Workplace Communication & Collaboration Platform** designed to give organizations a centralized digital workplace for communication, collaboration, meetings, file sharing, workplace information, and AI-assisted productivity.

NexaWork is being built as a **secure modular monolith** for the initial MVP, with clear boundaries that allow individual modules to scale or evolve independently as the platform grows.

---

## Vision

NexaWork is more than a chat application.

The platform is designed to connect employees, managers, employers, and administrators across multiple:

* Organizations
* Regions
* Branches
* Departments
* Teams

Users will be able to communicate, collaborate, attend meetings, share files, receive announcements, search authorized workplace information, and interact with the **NexaWork Assistant**.

---

## Core Features

Planned capabilities include:

* Employee and administrator authentication
* Multi-tenant organizations
* Regions, branches, departments, and teams
* Role-Based Access Control (RBAC)
* Personalized employee dashboards
* Employee profiles and profile pictures
* Direct and group messaging
* Workplace channels
* Real-time communication with WebSockets
* Online/offline presence
* Audio/video meetings with WebRTC
* Meeting participant management
* Meeting chat
* Workplace announcements
* Notifications
* Secure file sharing
* Authorization-aware global search
* NexaWork AI Assistant
* Administrative dashboard
* Audit logging

---

## Technology Stack

### Backend

* **Python**
* **FastAPI**
* **Pydantic / Pydantic Settings**

### Database

* **PostgreSQL**
* **SQLAlchemy 2.x**
* **Alembic**

### Real-Time

* **FastAPI WebSockets**
* **Redis**

### Audio/Video

* **WebRTC**
* SFU infrastructure such as LiveKit, mediasoup, or Janus

### Frontend

* **React**
* **Next.js**

### Infrastructure

* Docker
* Docker Compose
* Object storage (S3-compatible)
* Redis
* PostgreSQL

---

## Container deployment

Build the API image with `docker build -t nexawork-api .`. The container listens
on `PORT` (default `8000`), and its health check uses `/ready`, which requires
reachable PostgreSQL and Redis services; `/health` is a liveness check. Supply
production settings through the deployment platform's secret/configuration
mechanism. The image excludes local environment files while retaining
`.env.example` for reference;
never use that example file as production configuration.

Run `python -m alembic upgrade head` as a release job against the target database
before switching traffic to a release. Do not run migrations independently in
every application replica.

## Render staging

The root `render.yaml` defines a native Python API, static frontend, private
PostgreSQL database, and private Redis-compatible Key Value service in Frankfurt.
It does not use Docker. Connect this repository to Render and deploy the Blueprint
to create the `NexaWork` staging project. It uses free plans: the API can sleep
after 15 minutes without traffic, the free database expires after 30 days, and
Redis-compatible storage is ephemeral. Database migrations run before the single
API process starts. The staging environment uses simulated email and has file
uploads disabled; do not use it for production data.

For image-based providers, the container can also serve the built React
application and the `/api/v1/*` API routes from one web service. `DATABASE_URL`
is supported for managed PostgreSQL providers; otherwise set `DB_HOST`, `DB_PORT`,
`DB_NAME`, `DB_USER`, and `DB_PASSWORD`. Set `REDIS_URL` to the provider Redis
endpoint. Configure the complete production settings in `.env.example` using the
deployment platform's secret/configuration mechanism.

---

## Architecture

NexaWork follows a modular architecture with clear separation of concerns:

```text
Frontend
   │
   ▼
FastAPI API
   │
   ├── Authentication
   ├── Organizations
   ├── Employees
   ├── Messaging
   ├── Channels
   ├── Meetings
   ├── Notifications
   ├── Files
   ├── AI
   ├── Search
   └── Administration
   │
   ▼
Services
   │
   ▼
Data Access
   │
   ▼
PostgreSQL
```

Real-time functionality will use WebSockets and Redis where distributed coordination is required.

Audio/video media will use WebRTC and dedicated media infrastructure rather than routing media traffic through ordinary REST APIs.

External providers such as AI, storage, email, and media services will be accessed through abstractions where appropriate.

---

## Security

Security is a first-class requirement.

NexaWork is designed around:

* Secure password hashing
* Authentication and authorization
* Role-Based Access Control
* Multi-tenant isolation
* Backend-enforced permissions
* Secure file access
* WebSocket authentication
* Rate limiting and brute-force protection
* Environment-based secrets
* Input validation
* Audit logging
* Secure API design

Users must never gain access to resources simply by manipulating IDs or frontend requests.

---

## Development Roadmap

NexaWork is being developed incrementally.

### Phase 1 — Foundation

**Current phase**

* FastAPI foundation
* PostgreSQL
* SQLAlchemy
* Alembic
* Authentication
* Users
* Organizations
* Regions
* Branches
* Departments
* Employees
* RBAC
* Multi-tenancy

### Phase 2 — Communication

* Direct messaging
* Group messaging
* Public/private collaboration channels and channel messaging (initial slice implemented)
* Organization-wide announcements (initial slice implemented)
* WebSockets
* Presence
* Channel notifications and search

### Phase 3 — Meetings

* Meeting creation
* Scheduling
* WebRTC
* Audio/video
* Participant management
* Participant removal/blocking
* Meeting chat

### Phase 4 — AI

* NexaWork Assistant
* AI conversations
* Knowledge sources
* Permission-aware retrieval
* AI provider abstraction

### Phase 5 — Files & Search

* File uploads
* Profile-picture uploads
* Secure storage
* File permissions
* Global search

### Phase 6 — Administration

* Admin dashboard
* Employee management
* Branch management
* Department management
* Permissions
* Announcements
* Audit logs
* Analytics

### Phase 7 — Hardening

* Security improvements
* Comprehensive testing
* Performance optimization
* Monitoring
* Deployment
* Production readiness

---

## Current Progress

**Status:** Active Development

**Current Phase:** Phase 1 — Foundation

Completed foundation work includes:

* FastAPI application setup
* Configuration management
* PostgreSQL integration
* SQLAlchemy ORM
* Alembic migrations
* User model
* Argon2 password hashing
* User registration
* User login
* JWT authentication
* Protected routes
* Database-backed authentication
* Authenticated user profile endpoint

The next major foundation work is focused on **organizations, multi-tenancy, employees, administrators, roles, and permissions**.

An initial collaboration slice is also implemented: public/private channels reuse the existing message and configured attachment flows, and organization-wide announcements use an organization role permission. Channel search/notifications, real-time delivery, meetings, and the AI workplace assistant remain planned.

---

## Development Principles

NexaWork is being built with the following principles:

* Keep modules clearly separated
* Keep route handlers thin
* Keep business logic in services
* Keep database access appropriately separated
* Validate external input
* Never trust the frontend
* Enforce authorization on the backend
* Protect tenant boundaries
* Avoid unnecessary microservices
* Abstract external providers
* Write meaningful tests
* Keep the application extensible
* Commit meaningful milestones to Git

---

## Project Status

NexaWork is an **active development project**.

The MVP is being built incrementally, with each major milestone implemented, tested, verified, and committed to version control before moving to the next stage.

---

**NexaWork**

*Connect. Collaborate. Work Smarter.*

## Workspace frontend

A React and TypeScript workspace client is available in [`frontend/`](frontend/README.md).
It connects to the existing FastAPI API for sign-in, organization setup, people,
organization hierarchy, roles and workspace settings. See the frontend README for
local setup, supported workflows, backend limitations and verification commands.
