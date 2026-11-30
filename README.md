# VISIONCARE — Eye Clinic Management ERP

**VISIONCARE** is a full-stack Ophthalmology, Optometry & Optical Shop Management ERP built with **Django 5.x**, **Django REST Framework**, **Tailwind CSS + Bootstrap 5.3**, **Vanilla ES6 Modules**, **Chart.js**, **FullCalendar 6**, **JsBarcode**, and **PostgreSQL / SQLite**.

---

## Core Modules

- **Main**: Live KPI Dashboard, Patients Directory & Medical Histories (duplicate prevention), Appointments Calendar (conflict detection & drag-to-reschedule), Live OPD Queue & Token Board (auto-refresh & 80mm token slip).
- **Clinical**: 3-Panel Doctor Consultation Workspace (15s autosave & diagnosis catalog), Side-by-Side Eye Examination (OD/OS refraction, IOP, clinical findings & exam comparison), Optical & Medicine Prescriptions (PDF & Send to Optical), Follow-ups Tracking.
- **Optical & Inventory**: Optical Order Wizard & Status Board (`New -> Processing -> Quality Check -> Ready -> Delivered`), Frames & Spectacle Lenses Catalog, Transactional Append-Only Stock Movements, Barcode Lookup & Label Printing, Suppliers & Purchase Orders (partial receiving & payables ledger).
- **Finance**: Invoices & Multi-Method Payments (separate immutable payment history, refunds, receipts), Expenses & Financial Summary, Cash Register & Day Closing (locked closed days + authorized adjustments).
- **Management & System**: Doctors & Staff Schedules, Reports & Analytics (CSV, Excel, PDF), Notifications Center, Global Search (`Ctrl+K` / `/`), Role-Based Access Control (5 roles, editable permission matrix), Audit Logs, OpenAPI docs at `/api/docs/` & `/api/redoc/`.

---

## Local Development Setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/Mac: source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

### Demo Credentials (`APP_MODE=demo`)
Password for all demo accounts: `VisionCare@2026`
- **Admin**: `admin`
- **Doctor**: `doctor`
- **Receptionist**: `reception`
- **Optician**: `optician`
- **Accountant**: `accountant`

### Rebuilding Tailwind CSS
```bash
npm install
npm run build:css
```
`static/css/tailwind.css` is pre-compiled and committed so Vercel does not require a Node build step.

### Running Tests
```bash
pytest
```

---

## Vercel Deployment Guide

1. **Create a PostgreSQL Database** (Neon, Supabase Postgres, or Vercel Postgres) and copy the **pooled** connection string (`DATABASE_URL`).
2. **Push to GitHub** and import the repository into **Vercel**.
3. **Configure Environment Variables** in Vercel Project Settings (see `.env.example`):
   - `SECRET_KEY`, `DEBUG=False`, `APP_MODE=production`
   - `ALLOWED_HOSTS=.vercel.app,your-domain.com`
   - `CSRF_TRUSTED_ORIGINS=https://*.vercel.app,https://your-domain.com`
   - `DATABASE_URL` (pooled PostgreSQL URL with SSL)
   - `USE_S3_MEDIA=True` + `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_STORAGE_BUCKET_NAME`, `AWS_S3_ENDPOINT_URL`
   - `EMAIL_*`, `JWT_SIGNING_KEY`, `CRON_SECRET`
4. **Run Production Migrations & Initial Setup** from your machine or CI:
   ```bash
   DATABASE_URL="postgresql://..." DJANGO_SETTINGS_MODULE=config.settings.prod python manage.py migrate
   DATABASE_URL="postgresql://..." DJANGO_SETTINGS_MODULE=config.settings.prod python manage.py createsuperuser
   ```
5. **Deploy**: `vercel --prod` (or push to your production branch).
6. **Verify**:
   - `GET /api/v1/health/` returns `{"success": true, "data": {"status": "ok", "database": "connected"}}`
   - Open `/api/docs/` for Swagger UI
   - Log in and run an end-to-end patient journey.
