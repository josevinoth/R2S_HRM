# R2S HRMS Cloud — Phase 1 Foundation

Enterprise multi-tenant SaaS Human Resource Management System built with **Django 5**, **Django REST Framework**, **PostgreSQL (with Row-Level Security)**, **Celery + Redis**, and **React + TypeScript + Vite + Bootstrap 5**.

## Quick Start

### 1. Backend Setup
```powershell
cd backend
copy .env.example .env
# Edit .env with your PostgreSQL credentials
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_r2s_platform
.\.venv\Scripts\python.exe manage.py runserver
```

### 2. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```

### 3. API Documentation (Swagger / OpenAPI)
- Swagger UI: `http://127.0.0.1:8000/api/docs/`
- OpenAPI Schema: `http://127.0.0.1:8000/api/schema/`

### 4. Automated Security & API Tests
```powershell
cd backend
.\.venv\Scripts\pytest.exe
```
