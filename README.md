<a id="top"></a>

<h1 align="center">✦ WorkMind: AI-Powered HR Workspace</h1>

<h3 align="center">
Manage employee records, find answers with AI, approve monthly salaries,<br />
and send salary notifications — all from one connected website.
</h3>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.13%2B-3776AB?style=flat&amp;logo=python&amp;logoColor=white" alt="Python 3.13+" />
  <img src="https://img.shields.io/badge/React-19-149ECA?style=flat&amp;logo=react&amp;logoColor=white" alt="React 19" />
  <img src="https://img.shields.io/badge/FastAPI-Backend-009688?style=flat&amp;logo=fastapi&amp;logoColor=white" alt="FastAPI backend" />
  <img src="https://img.shields.io/badge/MySQL-Database-4479A1?style=flat&amp;logo=mysql&amp;logoColor=white" alt="MySQL database" />
  <img src="https://img.shields.io/badge/Google_Gemini-AI-8E75B2?style=flat&amp;logo=googlegemini&amp;logoColor=white" alt="Google Gemini AI" />
  <img src="https://img.shields.io/badge/Gmail-SMTP-EA4335?style=flat&amp;logo=gmail&amp;logoColor=white" alt="Gmail SMTP" />
  <img src="https://img.shields.io/badge/Vercel-Deployment-000000?style=flat&amp;logo=vercel&amp;logoColor=white" alt="Vercel deployment" />
</p>

<p align="center">
  <a href="https://ai-company-hr.vercel.app">🌐 Open Website</a> ·
  <a href="PORTAL_GUIDE.md">📖 User Guide</a> ·
  <a href="DEPLOY_VERCEL.md">🚀 Deployment Guide</a>
</p>

---

## 📑 Table of Contents

- [🌿 Meet WorkMind](#meet-workmind)
- [✨ Features](#features)
- [🖼️ Product Tour](#product-tour)
- [🧭 How It Works](#architecture)
- [🧰 Tech Stack](#technology-stack)
- [🚀 Getting Started (Step by Step)](#getting-started)
- [⚙️ Configuration](#configuration)
- [🤖 AI Assistant](#ai-assistant)
- [💸 Salary & Email Workflow](#salary-and-email-workflow)
- [🗄️ Database Design](#database-design)
- [🔒 Security & Data Handling](#security-and-data-handling)
- [☁️ Deploy on Vercel](#deploy-on-vercel)
- [📁 Project Structure](#project-structure)
- [🔌 API Reference](#api-overview)
- [🧪 Development & Testing](#development-and-testing)
- [🧯 Troubleshooting](#troubleshooting)
- [📌 Current Scope & Limitations](#current-scope)

---

<a id="meet-workmind"></a>

## 🌿 Meet WorkMind

WorkMind gives HR administrators a single place to maintain employee information, ask questions about their workforce, review salaries, and notify employees. Records and approvals are saved in MySQL, so they persist across browser sessions and deployments.

The project combines a React interface with a Python backend. Gemini translates questions into structured search conditions; the backend validates those conditions and retrieves real database results. Salary approvals and email sending use explicit HR actions with a review step.

**One application, one everyday workflow:** sign in → manage employees → find information → approve salaries → review and send notices.

The `frontend/` folder contains the browser interface for this application. The Python modules provide its backend. Development and deployment use the same implementation, and routine HR tasks are available through the website.

---

<a id="features"></a>

## ✨ Features

| Area | What you can do |
| --- | --- |
| 📊 **Overview** | See employee counts, active employees, recorded salary totals, recorded leave counts, recent employees, and department distribution. |
| 👥 **Employee directory** | Create and edit profiles; search, sort, filter, and paginate records; export matching employees to CSV. |
| ✨ **AI assistant** | Ask natural-language questions, follow up on a previous search, and view the actual filters and matching database records. |
| ₹ **Salary approvals** | Choose a month, review employee details, record an HR approval, and revisit saved monthly records. |
| ✉️ **Email notifications** | Preview the recipient, subject, and message before sending through Gmail; inspect sending status and handle failed or uncertain attempts. |
| 🔐 **Workspace settings** | Check Gemini/Gmail configuration and change your portal password. |
| 📱 **Responsive interface** | Use the directory, navigation, and salary review screens on desktop or mobile. |

Salary amounts are displayed in **INR**. An approved salary is an HR record; the application does not transfer funds.

---

<a id="product-tour"></a>

## 🖼️ Product Tour

![WorkMind dashboard with employee totals, department summaries, and an AI assistant shortcut](docs/screenshots/overview.png)

> Screenshots use fictional employee records from the browser test suite. The deployed workspace requires an HR account; test credentials are not production credentials.

<details>
<summary><strong>👥 Employee directory — profiles, filters, and CSV export</strong></summary>

![WorkMind employee directory showing synthetic employee records](docs/screenshots/employees.png)

Keep names, email addresses, salary amounts, work/leave figures, department, job title, joining date, and employment status together.

</details>

<details>
<summary><strong>✨ Gemini assistant — questions backed by database results</strong></summary>

![WorkMind AI assistant showing a department search and matching employees](docs/screenshots/assistant.png)

Answers show the interpreted search conditions so HR can check what was requested. These screenshots use a simulated Gemini planner for repeatable testing.

</details>

<details>
<summary><strong>₹ Salary workspace — monthly approvals and notification status</strong></summary>

![WorkMind monthly salary approvals and email status](docs/screenshots/salary-records.png)

One saved approval per employee per month preserves the reviewed salary and recipient.

</details>

<details>
<summary><strong>✉️ Email preview — review before contacting an employee</strong></summary>

![WorkMind salary email review dialog](docs/screenshots/salary-email-preview.png)

Email sending is simulated in this screenshot. Opening a preview or approving a salary does not send a message.

</details>

<details>
<summary><strong>📱 Mobile workspace</strong></summary>

<img src="docs/screenshots/mobile-overview.png" alt="WorkMind dashboard on a mobile viewport" width="360" />

</details>

---

<a id="architecture"></a>

## 🧭 How It Works

```mermaid
flowchart LR
    HR[HR administrator] --> UI[React web interface]
    UI <-->|HTTPS / same-origin API| API[FastAPI backend]
    API <-->|Parameterized queries| DB[(MySQL)]
    API -->|Question and search schema| AI[Google Gemini]
    AI -->|Structured plan for validation| API
    API -->|Explicitly reviewed notification| MAIL[Gmail SMTP]
    MAIL --> EMP[Employee inbox]
```

- **React** renders the pages and calls `/api` endpoints.
- **FastAPI** authenticates users, validates requests, processes approvals, and serves the built frontend.
- **MySQL** stores employees, profiles, HR accounts, sessions, rate limits, and salary records.
- **Gemini** interprets search requests. The backend validates its output before querying MySQL.
- **Gmail** sends a salary notice only after HR clicks the send button.

On Vercel, the frontend and API are deployed together from the project root. MySQL is hosted separately.

---

<a id="technology-stack"></a>

## 🧰 Tech Stack

| Layer | Implementation |
| --- | --- |
| Interface | React 19, JavaScript, CSS, Lucide icons |
| Frontend tooling | Vite 8, npm |
| Backend | Python 3.13, FastAPI, Uvicorn |
| Database access | SQLAlchemy 2, PyMySQL |
| Validation | Pydantic, email-validator |
| Authentication | Argon2 password hashing with pwdlib; server-side sessions |
| Generative AI | Google Gen AI Python SDK; structured search plans |
| Email | Python `smtplib` and `EmailMessage`; Gmail SMTP with TLS |
| Deployment | Vercel FastAPI runtime; externally hosted MySQL |
| Verification | Python unittest, FastAPI TestClient, Playwright with Microsoft Edge |

Exact dependency declarations are in [pyproject.toml](pyproject.toml), [requirements.txt](requirements.txt), and [frontend/package.json](frontend/package.json). The frontend lockfile records resolved package versions.

---

<a id="getting-started"></a>

## 🚀 Getting Started (Step by Step)

Already using the deployed workspace? Open the website and sign in. The following steps are for setting up a fresh development environment or another installation of the same application.

### 1. Prerequisites

Install Python **3.13**, Node.js **22.12 or newer**, npm, and a running MySQL server. The Node requirement is compatible with the project's installed Vite package; see [Vite's setup guide](https://vite.dev/guide/).

MySQL Workbench is a database management client. A MySQL server or reachable hosted database is still required.

Optional integrations:

- A Google Gemini API key enables the AI assistant.
- A Gmail/Google Workspace sender with an app password enables notifications.
- A Vercel account is needed when deploying to Vercel.

### 2. Open the project root and install dependencies

Download or clone this repository, then open PowerShell in the folder containing `portal_api.py` and `pyproject.toml`.

For a fresh installation:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm ci --prefix frontend
npm run build --prefix frontend
```

If the project already has a working `.venv`, use that environment rather than creating another one.

### 3. Prepare MySQL

In MySQL Workbench, connect to your server and create the database if needed:

```sql
CREATE DATABASE IF NOT EXISTS ai_company_hr
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;
```

Use a database account with access to this database. Initial setup needs permission to create the application tables. The database name itself must exist before the setup utility runs.

### 4. Configure the environment

Copy the template only if you do not already have a configuration:

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Enter your actual database connection values:

```dotenv
DB_HOST=localhost
DB_PORT=3306
DB_NAME=ai_company_hr
DB_USER=your_database_user
DB_PASSWORD='your_database_password'
```

Leave optional AI and email credentials blank until you are ready to configure them. Do not replace an existing working `.env` with this example.

### 5. Start the application and create the HR account

```powershell
.\.venv\Scripts\python.exe run_portal.py
```

The launcher creates missing tables. If no HR account exists, it asks for your display name, login email, and a new portal password of **12–256 characters**. Password input is hidden while you type.

Open **http://127.0.0.1:8000** and sign in. On later runs, you can double-click `START_PORTAL.bat`.

Keep the development server running while using this address. A deployed Vercel site runs independently of your PC.

> Your portal password, MySQL password, and Google app password serve different purposes. Creating the HR account does not send email.

---

<a id="configuration"></a>

## ⚙️ Configuration

Credentials belong in `.env` during development and in **Vercel → Project → Settings → Environment Variables** when deployed. Values already supplied in the process environment take precedence over the default `.env` loader.

| Variable | Purpose | Required when |
| --- | --- | --- |
| `DB_HOST` | MySQL hostname; defaults to `localhost` | Connecting to hosted MySQL |
| `DB_PORT` | MySQL port; defaults to `3306` | Provider uses a different port |
| `DB_NAME` | Existing database name | Always |
| `DB_USER` | Database account | Always |
| `DB_PASSWORD` | Database password | Required by your database account |
| `DB_SSL_CA_PEM` | CA certificate contents, including certificate markers | Verifying TLS with a supplied CA in deployment |
| `DB_SSL_CA` | Path to a trusted CA certificate file | Using a certificate file accessible to the Python process |
| `DB_SSL_VERIFY` | Set to `true` to verify with system-trusted CA roots | Using a publicly trusted database certificate |
| `GEMINI_API_KEY` | Server-side Google Gemini API key | Using the AI assistant |
| `GEMINI_MODEL` | Model identifier accepted by the configured Gemini integration | Overriding the source-code default |
| `GMAIL_USER` | Sending Gmail/Google Workspace address | Sending salary notices |
| `GMAIL_APP_PASSWORD` | Google app password for the sender | Sending salary notices |
| `PORTAL_PUBLIC_ORIGIN` | Exact HTTPS website origin, without a path | Using a custom hosted origin |
| `PORTAL_COOKIE_SECURE` | Set to `true` for secure cookies; Vercel enforces this automatically | Explicit HTTPS configuration |

Vercel requires verified database TLS. Use the certificate option appropriate to your provider; a Windows certificate path is not available inside a hosted function. The code checks PEM contents first, then a CA file, then system-trusted verification.

The model default in this repository is `gemini-helium`. Model access depends on your Google project; set `GEMINI_MODEL` to an available model compatible with the Interactions API and the structured response used in [portal_ai.py](portal_ai.py).

---

<a id="ai-assistant"></a>

## 🤖 AI Assistant

Try questions such as:

```text
Show all active employees.
Find the employee named Alex.
Who earns more than 40000?
How many employees are in Engineering?
What is the total salary for active employees?
Show employees who joined after 2025-01-01.
```

Follow up with a refinement such as `Only show active employees`. Start a new conversation to clear the previous context.

### How an answer is produced

1. The application sends the question, supported field definitions, previous search plan, and up to six earlier questions to Gemini.
2. Gemini returns a structured `SearchPlan` describing filters, sorting, or an aggregation.
3. Pydantic and backend checks validate the plan against the supported operations.
4. SQLAlchemy builds parameterized queries and reads MySQL.
5. The website displays database-backed totals, matching rows, and the interpreted filters.

Employee result rows are not included in the Gemini request. Names or other information typed into questions do go to Gemini. The integration uses `store=False`; Google's service terms still apply.

The assistant supports AND-combined filters and count/sum/average/minimum/maximum queries. It does not execute model-generated SQL, edit employees, approve salaries, or send messages. Unsupported or ambiguous requests can require clarification.

---

<a id="salary-and-email-workflow"></a>

## 💸 Salary & Email Workflow

### Review and approve

1. Open **Salary & email** and select the salary month.
2. If prompted, click **Enable salary records** to create the salary table in an existing database.
3. Find the employee and choose **Review salary**.
4. Verify the name, recipient, amount, recorded effective lines, leaves, and employment status.
5. Enter an HR reason when required and click **Approve salary**.

The original automatic checks are preserved:

| Exact employee name | Check |
| --- | --- |
| `Gayatri` | At least 175 effective lines |
| `Sumanto` | Fewer than 3 leaves |

Other names, failed checks, and non-active employees require an explicit HR reason of at least 10 characters. Passing a check still requires the approval click. These are legacy project rules, not a general payroll policy.

The monthly record preserves the reviewed amount, recipient, work/leave figures, approval reason, approving HR account, and timestamp. Only one approval is allowed per employee per month. Later employee edits do not overwrite that record.

**Review the month carefully:** work and leave figures are current stored counts, not automatically measured monthly attendance. Approved records cannot currently be edited or cancelled.

### Configure Gmail

Enable 2-Step Verification for the sending Google account and create an app password if the account permits it. Use [Google's app-password instructions](https://support.google.com/accounts/answer/185833); organizational restrictions can affect availability.

Set `GMAIL_USER` and `GMAIL_APP_PASSWORD` on the backend, then restart the development server or redeploy the hosted application. The Settings page shows whether credentials are configured; that status alone does not verify a successful connection or delivery.

### Preview and send

Open **View email** for an approved record. Check the recipient, subject, and complete message, then click **Send salary email** when ready to contact the employee.

| Status | Meaning |
| --- | --- |
| **Not sent** | Approval exists, but no notice has been sent. |
| **Sending** | A send request has claimed the record and is in progress. |
| **Sent** | Gmail accepted the message, or HR explicitly verified it in Gmail Sent. |
| **Failed — retry available** | A definite failure occurred; correct the issue before a reviewed retry. |
| **Check Gmail Sent** | The result is uncertain and automatic retry is blocked. |

After an interrupted send, refresh after two minutes. For an uncertain result, check the exact recipient, month, and subject in Gmail Sent. Enter a verification note and choose **I checked: already sent** or **I checked: not sent**. Verification is recorded, and only the latter permits a retry.

The application guards against concurrent and repeated sends and limits sending requests to 10 per minute per HR account. Gmail account limits still apply. Acceptance by Gmail is not proof of inbox delivery or that the employee read the message.

---

<a id="database-design"></a>

## 🗄️ Database Design

| Table | Stored information |
| --- | --- |
| `employees` | Name, unique email, salary, effective lines, and leaves |
| `employee_profiles` | Department, job title, joining date, and employment status, linked to an employee |
| `portal_users` | HR account name, login email, and password hash |
| `portal_sessions` | Hashed session token, CSRF token, account reference, and expiry |
| `portal_rate_limits` | Shared rate-limit counters for Vercel instances |
| `portal_payroll` | Monthly approval snapshots, approving account, email state, attempt count, and verification details |

Employee salary values use `Numeric(12, 2)`. A unique constraint on employee ID and salary month prevents duplicate approvals.

Missing tables are created by the setup utility. Vercel does not run full schema creation on every cold start. The authenticated salary setup action can add the salary table to an existing installation.

---

<a id="security-and-data-handling"></a>

## 🔒 Security & Data Handling

The implementation includes:

- Argon2 password hashes, 8-hour server-side sessions, HttpOnly/SameSite cookies, and secure cookies in hosted environments.
- Authentication on employee, salary, AI, and settings endpoints; CSRF checks on authenticated mutations.
- Exact allowed-host/origin configuration and browser security headers.
- Rate limits for login, password changes, AI requests, and sending notices.
- Parameterized database queries and allowlisted AI search operations.
- CSV formula escaping and export size limits.
- Password changes that revoke existing sessions and issue a replacement session for the current browser.
- Backend-only provider credentials and no-store responses for API data.

Every portal account currently has HR administrator access to all employee and salary records. Keep `.env` files, database dumps, tokens, and real employee exports out of source control. The test suite uses synthetic data.

---

<a id="deploy-on-vercel"></a>

## ☁️ Deploy on Vercel

The project includes [vercel.json](vercel.json), [.python-version](.python-version), [.vercelignore](.vercelignore), and a FastAPI entrypoint in [pyproject.toml](pyproject.toml). The entrypoint is `portal_api:app`. Vercel builds the React assets from `frontend/`.

1. Prepare a reachable hosted MySQL database with verified TLS. Vercel cannot connect to MySQL on your PC's `localhost`.
2. Provision the initial tables and HR account using the setup utility with your hosted database configuration:

   ```powershell
   .\.venv\Scripts\python.exe run_portal.py --env-file .env.cloud --setup-only
   ```

   Create `.env.cloud` first with the hosted `DB_...` values and appropriate TLS settings. Keep it private. This command does not copy employee records from another database.
3. Add database and optional Gemini/Gmail variables to the Vercel project's **Production** environment.
4. Link and deploy from the **project root**, not the `frontend/` folder:

   ```powershell
   npm install -g vercel
   vercel login
   vercel link
   vercel --prod
   ```

5. Open the production URL, sign in, and verify employee listing, AI configuration, and the salary page. Send a real email only after deliberately reviewing its recipient and content.

For an already-linked project, update the source and run `vercel --prod`, or push changes through your configured Git deployment workflow. Redeploy after environment-variable changes. Redeploying an old upload alone does not upload edited files from your PC.

See the [complete deployment guide](DEPLOY_VERCEL.md) and [Vercel's FastAPI documentation](https://vercel.com/docs/frameworks/backend/fastapi) for provisioning and deployment details.

---

<a id="project-structure"></a>

## 📁 Project Structure

```text
.
├── frontend/
│   ├── src/
│   │   ├── main.jsx             # App shell, employees, dashboard, AI, settings
│   │   ├── SalaryPage.jsx       # Salary approvals and email review
│   │   ├── PasswordForm.jsx     # Password change form
│   │   ├── api.js               # API client and session/CSRF handling
│   │   └── style.css            # Responsive visual design
│   ├── e2e/portal.spec.js       # Browser workflows
│   ├── package.json
│   └── vite.config.js
├── docs/screenshots/            # Documentation images with synthetic data
├── tests/portal_browser_server.py
├── portal_api.py                # FastAPI routes and frontend serving
├── portal_auth.py               # Authentication, sessions, rate limiting
├── portal_config.py             # Allowed hosts/origins and cookie settings
├── portal_data.py               # Employee queries and transactional writes
├── portal_models.py             # Profile, account, session, payroll tables
├── portal_schemas.py            # Validated requests and AI search plans
├── portal_ai.py                 # Gemini integration
├── portal_payroll.py            # Approval records and guarded send workflow
├── portal_mail.py               # Message construction and Gmail adapter
├── database.py                  # MySQL connection and employee table
├── employee.py                  # Shared employee validation
├── run_portal.py                # Setup, development server, account recovery
├── START_PORTAL.bat             # Windows launcher
├── test_portal.py
├── test_payroll.py
├── test_deployment.py
├── test_vercel.py
├── .env.example
├── requirements.txt
├── pyproject.toml
├── vercel.json
├── PORTAL_GUIDE.md
└── DEPLOY_VERCEL.md
```

`.venv/`, `frontend/node_modules/`, and `frontend/dist/` are environment dependencies and generated output. They are not separate product versions.

---

<a id="api-overview"></a>

## 🔌 API Reference

<details>
<summary><strong>Expand the route reference</strong></summary>

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Application liveness; does not validate database or provider connectivity |
| POST | `/api/auth/login` | Sign in and obtain session/CSRF information |
| GET | `/api/auth/me` | Read the authenticated HR account |
| POST | `/api/auth/logout` | Revoke the current session |
| POST | `/api/auth/password` | Change the account password |
| GET | `/api/dashboard` | Retrieve current employee statistics |
| GET | `/api/settings` | Read configuration status and departments |
| GET / POST | `/api/employees` | Search employees / create an employee |
| GET / PUT | `/api/employees/{employee_id}` | Read / update an employee |
| GET | `/api/employees/export` | Download filtered CSV |
| POST | `/api/chat` | Interpret a question and search employee records |
| GET | `/api/payroll?period=YYYY-MM` | Review employees and approvals for a month |
| POST | `/api/payroll/setup` | Create the salary table when missing |
| POST | `/api/payroll/approve` | Save a reviewed monthly approval |
| GET | `/api/payroll/{record_id}/email` | Preview the saved approval's notification |
| POST | `/api/payroll/{record_id}/send` | Explicitly send the reviewed notice |
| POST | `/api/payroll/{record_id}/resolve-email` | Record HR verification of an uncertain send |

Except for health and login, these routes require an authenticated session. Authenticated mutations also require the `X-CSRF-Token` header. The frontend handles these details through [api.js](frontend/src/api.js).

The application's Swagger/OpenAPI routes are disabled.

</details>

---

<a id="development-and-testing"></a>

## 🧪 Development & Testing

### Run checks

From the project root:

```powershell
.\.venv\Scripts\python.exe -m unittest -v test_portal test_payroll test_deployment test_vercel
npm run build --prefix frontend
npm run test:e2e --prefix frontend
```

The browser configuration uses installed **Microsoft Edge** and starts a temporary test server on port **8765**. Keep that port free.

Backend checks cover authentication, validation, employee operations, AI planning, salary snapshots, stale reviews, duplicate approvals, concurrent send protection, retry handling, and deployment configuration. Browser checks exercise employee management, AI search, mobile layout, and the salary-to-email workflow.

Tests use temporary SQLite databases, fictional employees, a mocked Gemini planner, and simulated email. They do not change production MySQL records or send real notices. Provider credentials and live MySQL behavior still need verification in the target environment.

### Edit the interface

Run the backend on port 8000, then use a second terminal:

```powershell
npm run dev --prefix frontend
```

Open the Vite development URL shown in the terminal. Its `/api` proxy targets the Python backend. Rebuild the frontend before checking the bundled website served by Python.

### Refresh documentation screenshots

After a successful frontend build and browser test run, copy the synthetic screenshots from `frontend/test-results/` into `docs/screenshots/`. Do not replace them with screenshots containing real employee data.

### Contribute changes

Keep business operations on the backend, validate request data, and use the shared API client for browser requests. Add focused tests when changing behavior. Explain the affected workflow and relevant checks in your change description.

---

<a id="troubleshooting"></a>

## 🧯 Troubleshooting

| Symptom | Check |
| --- | --- |
| Python dependency installation fails | Use the Python version declared in `.python-version` and the supplied requirements file. |
| Vite reports an unsupported Node version | Check Node against the requirement in the Getting started section. |
| Database connection fails | Check host, port, database name, credentials, network access, and TLS configuration. |
| Browser cannot reach the development website | Start `run_portal.py` and keep it running; use `http://127.0.0.1:8000`. |
| Login is rejected | Use the HR portal account, not a database login or Google password. |
| Forgotten HR password | Use `run_portal.py --reset-password`, adding `--env-file .env.cloud` when recovering the hosted account. |
| Gemini is unavailable | Check the key, configured model, account access, and provider quota. |
| Salary menu is missing after an update | Deploy the updated source and refresh the page. |
| Salary records need setup | Use Enable salary records; the database account must be allowed to create the table. |
| Approval says employee details changed | Refresh and review the latest values before approving. |
| Salary already approved | Open the existing record for that month; another approval is blocked. |
| Gmail rejects login | Check the sender and app password, Google account restrictions, and deployed variables. |
| Email result is uncertain | Check Gmail Sent and record your verification before considering a retry. |
| Example recipient is rejected | Verify a real employee address before approval; example.com/org/net addresses are blocked for real sending. |
| Vercel reports invalid host or origin | Check system URL variables and the exact `PORTAL_PUBLIC_ORIGIN` for a custom domain. |
| CSV export is too large | Narrow the filters; exports support up to 10,000 employees, with an additional deployed response-size cap. |

---

<a id="current-scope"></a>

## 📌 Current Scope & Limitations

WorkMind currently provides an HR administrator workspace. Employee self-service roles, per-department access restrictions, full change auditing, bank integrations, tax calculations, automatic attendance collection, and payslip PDFs are not implemented.

Salary records preserve approvals and email outcomes, but do not prove payment. The assistant searches employee information and does not search monthly approval history. There is no scheduler that automatically approves salaries or sends notifications.

For everyday steps, use the [portal guide](PORTAL_GUIDE.md). For hosting and updates, use the [deployment guide](DEPLOY_VERCEL.md).

---

<div align="center">

**WorkMind — less searching, more clarity.**

[Back to top](#top)

</div>
