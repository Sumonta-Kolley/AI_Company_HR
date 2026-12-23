# Deploy WorkMind on Vercel

## Update an existing deployment with salary and email

Keep your existing database, HR login, and Gemini configuration.

1. In Vercel → your project → Settings → Environment Variables, add `GMAIL_USER` (sender email) and `GMAIL_APP_PASSWORD` (Google app password) for Production. Use an app password with 2-Step Verification, not the normal account password. See [Google's instructions](https://support.google.com/accounts/answer/185833).
2. Deploy the edited source from the PROJECT ROOT, not frontend. If the folder is already linked to your project, run:

   ```powershell
   cd "C:\ALL_VENV\AI_Company_HR-main\AI_Company_HR-main"
   vercel --prod
   ```

   For Git-based deployment, commit/push the updated source to the connected production branch. Redeploying an old upload alone does not upload edited files from your PC.
3. Open the website, sign in, and select **Salary & email**.
4. Click **Enable salary records** if shown. Only the new salary table is created; existing employee and account records are preserved. If table creation is denied, an administrator can run `run_portal.py --env-file .env.cloud --setup-only` once using a database account with the required permission.
5. Check the sender in **Settings**, choose a salary month, review an employee, and approve their salary.
6. Choose **View email**, review it, and click **Send salary email** when you intend to notify that person.

Tests simulate email sending. A real delivery must be verified with your configured sender.
[Vercel supports outgoing SMTP on port 465](https://vercel.com/kb/guide/sending-emails-from-an-application-on-vercel).
The remaining sections cover initial deployment. Routine HR work uses the website.


The React website and FastAPI backend can run together in one Vercel project.
MySQL must be hosted separately with a public endpoint and verified TLS. MySQL on
your PC's `localhost` is not reachable by Vercel.

Vercel configuration is prepared in `vercel.json`, `pyproject.toml`, and `.vercelignore`.
The website is built from `frontend` automatically. The project ROOT is the folder
containing `portal_api.py`, not the `frontend` subfolder.

## 1. Get an online MySQL database

If you already have one, use its external connection information and CA certificate.
Otherwise choose a hosted MySQL service, for example [Aiven for MySQL](https://aiven.io/mysql).
Review costs before creating it; Aiven's MySQL free tier has been retired, so do not
assume it is free: [current MySQL plans](https://aiven.io/pricing/mysql).

Record these values privately: host, port, database name, username, password, and the
provider's CA certificate. Use the public endpoint from your provider.
Vercel cannot use another provider's private network by default.

## 2. Create the cloud tables and HR account from your PC

Inside the existing project folder create a separate `.env.cloud` file. Your original
`.env` continues to point to the local database. Fill in `.env.cloud`:

```dotenv
DB_HOST=your-public-mysql-host
DB_PORT=your-provider-port
DB_NAME=your-cloud-database-name
DB_USER=your-cloud-username
DB_PASSWORD='your-cloud-password'
DB_SSL_CA=C:/path/to/your/provider-ca.pem
```

Download the CA certificate from your database provider and use its actual path.
The configured database must already exist. From PowerShell run:

```powershell
cd "C:\ALL_VENV\AI_Company_HR-main\AI_Company_HR-main"
.\.venv\Scripts\python.exe run_portal.py --env-file .env.cloud --setup-only
```

This connects to the CLOUD database, creates missing portal tables, and prompts for
a new online HR login. It does not start a server. Use a password of at least 12 characters.
Keep `.env.cloud` private; the ignore files exclude it from deployments and Git.

Existing local employee records are not automatically copied. For an initial migration,
use MySQL Workbench to export the structure/data of `employees` and `employee_profiles`
from the local database and import those into the empty employee tables of the cloud
database. Select the cloud database's actual name as the target and omit source-schema
creation instructions. Do not overwrite records already added online. Preserve the
new cloud `portal_users`, `portal_sessions`, and `portal_rate_limits` tables.
See [Workbench export/import](https://dev.mysql.com/doc/workbench/en/wb-admin-export-import-management.html).

## 3. Link a Vercel project

Create/sign in to your account at [Vercel](https://vercel.com).
Hobby is for personal noncommercial projects; review [Vercel plans](https://vercel.com/pricing)
for actual company use.

From PowerShell, in the project root:

```powershell
npm install -g vercel
vercel login
vercel link
```

Create/link a project such as `workmind`. This step links the folder; it does not
need to publish the app yet. Keep the root directory as the current project root.

## 4. Add Vercel environment variables

Open your Vercel project -> Settings -> Environment Variables. Add values for the
Production environment before deploying:

| Name | Value |
| --- | --- |
| DB_HOST | Public MySQL hostname |
| DB_PORT | Provider's public MySQL port |
| DB_NAME | Cloud database name |
| DB_USER | Cloud database username |
| DB_PASSWORD | Cloud database password |
| DB_SSL_CA_PEM | Complete contents of the provider CA certificate, including BEGIN/END lines |
| GEMINI_API_KEY | Your actual Google Gemini API key |
| GEMINI_MODEL | gemini-helium, or your configured supported model |
| GMAIL_USER | Gmail / Google Workspace sender address |
| GMAIL_APP_PASSWORD | Google app password for the sender |
| PORTAL_COOKIE_SECURE | true |

Paste certificate contents into `DB_SSL_CA_PEM`; a Windows certificate FILE PATH does
not work on Vercel. If the database uses a certificate trusted by system CA roots,
`DB_SSL_VERIFY=true` can be used instead. Certificate/hostname verification is enabled.
The app refuses Vercel database configuration without verified TLS.

Generated Vercel deployment and production URLs are recognized through Vercel's system
environment variables. Keep those system variables enabled. For a custom domain, also
set `PORTAL_PUBLIC_ORIGIN=https://your-domain.example` and redeploy.

Do not put secrets into React files, VITE_ variables, or a Git repository.
Use a separate test database for Preview deployments rather than granting preview code
access to production employee data.

## 5. Deploy

From the project root:

```powershell
vercel deploy --prod
```

The prepared settings specify FastAPI, Python 3.13, and the frontend build command.
Do not select a frontend-only Vite deployment. Leave Output Directory unset; Vercel's
FastAPI runtime packages the app and the built static files. START_PORTAL.bat is only
the Windows local launcher, not a Vercel start command.

After a successful build, open the URL shown by Vercel. Sign in with the CLOUD HR account
created in step 2. The cloud database should contain your migrated or newly added records.

## 6. Verify

Check login, employee listing, a deliberate add/edit, CSV export, and a Gemini question.
Sign out and confirm employee data is protected. Check the provider's backup settings.
The application should now work without running your PC's local portal.

The Gemini request has a bounded timeout, and the Vercel function is configured for
60 seconds. Large CSV exports are rejected with a request to narrow the filters.
Database sessions and rate limits live in MySQL so they are shared between serverless
instances. Connections close after use rather than leaving idle pools on frozen instances.

## Common issues

| Issue | Check |
| --- | --- |
| Invalid host / sign-in rejected | Vercel system URL variables or PORTAL_PUBLIC_ORIGIN matches your HTTPS URL |
| Database connection fails | Public host/port, credentials, provider networking, and CA certificate |
| Table not found | Run the cloud setup command in step 2; tables are not created on each Vercel cold start |
| Login fails | Use the cloud portal account, not the local account or database password |
| Frontend build missing | Project root must contain portal_api.py; retain the supplied vercel.json build command |
| Gemini fails | API key, configured model, quota, and project access |
| Change not visible | Deploy again after source or environment-variable changes |

## Verification status

The local build and automated tests can be run using the commands in README.md.
A live Vercel deployment, cloud database connection, and Gemini response still require
your hosting account and credentials. Preparing this project does not publish a site.

Official references: [FastAPI on Vercel](https://vercel.com/docs/frameworks/backend/fastapi),
[Python runtime](https://vercel.com/docs/functions/runtimes/python),
[function limits](https://vercel.com/docs/functions/limitations).
