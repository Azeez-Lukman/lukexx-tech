# Lukexx Technology Digital Business Platform

**Legal Entity:** Lukexx Business and Technology Limited  
**Tagline:** Your Trusted Partner in Business Growth & Technology.  
**CAC Tagline:** Your Trusted Partner in Swift CAC Registrations.  
**UVP:** One partner. From business idea to business growth.  

Integrated modular Django + PostgreSQL + Tailwind CSS platform combining:
1. **Public Corporate Website** (`/`)
2. **Self-Service Client Portal** (`/portal/`)
3. **Administrative Dashboard & Staff Workspace** (`/dashboard/`)

## Current Status
**Phase 0 — Project Foundation & System Architecture** (awaiting owner approval before Phase 1).

## Documentation
- [System Architecture](docs/01-system-architecture.md)
- [Application Boundaries & Routing](docs/02-application-boundaries-and-routing.md)
- [Database Architecture Plan](docs/03-database-architecture.md)
- [Roles & Permissions Matrix](docs/04-roles-permissions-matrix.md)
- [Core Workflows](docs/05-workflows.md)
- [Design System](docs/06-design-system.md)
- [Security & NDPA Baseline](docs/07-security-and-ndpa.md)
- [Development Standards](docs/08-development-standards.md)
- [Phase 0 Completion Report](docs/PHASE-0-COMPLETION-REPORT.md)

## Quick Start (Planned for Phase 1+)
```powershell
# Python virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Environment variables
Copy-Item .env.example .env

# Tailwind CSS (when frontend build starts in Phase 1)
npm install
```
