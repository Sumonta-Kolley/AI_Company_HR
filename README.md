# WorkMind employee portal

One website for employee management, Gemini search, monthly salary approvals, and Gmail notifications.
React displays the pages, Python/FastAPI handles operations, and MySQL stores the records.
The same application runs on Vercel and in development. There is no separate salary command-line app.

## Use the website

- **Overview:** employee and salary totals.
- **Employees:** add, edit, search, and export records.
- **Salary & email:** review monthly salaries, save approvals, preview notices, and send email.
- **AI assistant:** find employee information with Gemini.
- **Settings:** change your password and check Gemini/Gmail configuration.

Salary approval records an amount; it does not transfer money or calculate taxes.
Opening a page or approving a salary never sends email automatically.

- [Website usage and salary workflow](PORTAL_GUIDE.md)
- [Update your existing Vercel deployment](DEPLOY_VERCEL.md#update-an-existing-deployment-with-salary-and-email)

## Project layout

| Files | Purpose |
| --- | --- |
| frontend/src/ | Website pages, styles, and API client |
| portal_api.py | Website and authenticated API routes |
| portal_auth.py, portal_config.py | Login, sessions, rate limits, browser security |
| portal_data.py, portal_models.py, portal_schemas.py | Queries, tables, and validation |
| portal_payroll.py, portal_mail.py | Monthly salary approvals and Gmail notifications |
| portal_ai.py | Gemini employee search |
| database.py, employee.py | Database connection and shared validation |
| run_portal.py, START_PORTAL.bat | Developer server, initial account setup, account recovery |
| vercel.json, pyproject.toml, .python-version, .vercelignore | Deployment configuration |
| test_*.py, tests/, frontend/e2e/ | Automated checks |

`frontend` is the browser source for this application, not a second application.
Keep .env files private; deployed credentials belong in Vercel environment variables.
.venv, frontend/node_modules, and frontend/dist contain dependencies and build output.

## Developer checks

From the project root, run:

```powershell
.\.venv\Scripts\python.exe -m unittest -v test_portal test_payroll test_deployment test_vercel
cd frontend
npm run build
npm run test:e2e
```

Tests use temporary SQLite data, simulated Gemini, and simulated email. They do not send real messages or change MySQL records.
To develop this same website on your PC, build the frontend and run START_PORTAL.bat.
Initial account provisioning and forgotten-password recovery remain administrator setup tasks in run_portal.py.
All routine HR work uses the website.
