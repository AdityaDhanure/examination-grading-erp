
# Examinations and Grading ERP

A modular Higher Education ERP application for managing
examination planning, student eligibility, academic
assessments, grading and result processing.

## Academic Information

- Institution: Veermata Jijabai Technological Institute (VJTI)
- Programme: M.Tech - Computer Engineering
- Course: Advanced Software Engineering in the Age of AI and Autonomous Systems
- Project: Examinations and Grading Module
- Assignment: AI-Assisted Coding, Refactoring and Code Review

## Project Objectives

- Automate examination administration.
- Manage student examination eligibility.
- Simplify assessment and marks management.
- Automate grading and result processing.
- Provide secure role-based access.
- Demonstrate AI-assisted software development.
- Improve software quality through code review and refactoring.

## Core Services

| ID | Service | Status |
|---|---|---|
| SVC-01 | Examination Planning and Scheduling | Planned |
| SVC-02 | Examination Eligibility and Hall Tickets | Planned |
| SVC-03 | Assessment and Marks Management | Planned |
| SVC-04 | Grading and Result Processing | Planned |
| SVC-05 | Authentication and Authorization | Planned |

## User Roles

- System Administrator
- Examination Coordinator
- Faculty / Examiner
- HOD / Result Approver
- Student

## Technology Stack

### Frontend

- React
- TypeScript
- Vite
- Tailwind CSS
- Axios
- React Router
- Lucide React

### Backend

- Python 3.12
- FastAPI
- SQLAlchemy
- Pydantic
- Alembic
- Uvicorn

### Database

- PostgreSQL 16

### Security (Planned)

- JWT Authentication
- Argon2id Password Hashing
- Role-Based Access Control

### Testing

- Pytest
- HTTPX
- ESLint
- Postman

## Architecture

The project follows a modular monolithic architecture
with separate presentation, application, business
logic and data access layers.

## Project Structure

    Examination-Grading-ERP/
    |-- backend/
    |   |-- app/
    |   |-- tests/
    |   |-- requirements.txt
    |-- frontend/
    |   |-- src/
    |   |-- package.json
    |-- docs/
    |-- .gitignore
    |-- README.md

## Running the Backend

From the project root:

    cd backend
    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload

Backend URL: http://127.0.0.1:8000

Swagger UI: http://127.0.0.1:8000/docs

Health Check: http://127.0.0.1:8000/api/v1/health

## Running the Frontend

From the project root in a separate terminal:

    cd frontend
    npm.cmd ci
    npm.cmd run dev

Frontend URL: http://localhost:5173

## Development Methodology

This project demonstrates:

1. Conventional coding
2. AI-assisted coding
3. AI-assisted code review
4. AI-assisted refactoring
5. Unit and integration testing
6. Regression testing
7. Version control and documentation

## Current Development Status

Version: 0.1.0

Completed:

- Requirements engineering
- Project initialization
- FastAPI backend setup
- React TypeScript frontend setup
- Tailwind CSS configuration
- REST API health check
- Frontend-backend connectivity
- Production build verification
- ESLint verification

Pending:

- Database integration
- Authentication and authorization
- Four core functional services
- Role-based dashboards
- Automated testing
- Code review and refactoring

## Academic Disclaimer

This project is developed for academic purposes.
Sample academic records and demonstration policies
will be used until actual institutional policies
and ERP integrations are available.
