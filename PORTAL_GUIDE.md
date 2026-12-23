# WorkMind website guide

Open your deployed website and sign in with your HR email and portal password.
All everyday work uses the same sidebar. Salary commands on your PC are no longer needed.

## Employees and AI

1. Open **Employees** to add or edit employee details.
2. Check each employee's name, email, salary, effective lines, leaves, and status.
3. Search/filter the directory or download matching records with **Export CSV**.
4. Open **AI assistant** and ask, for example, `Who earns more than 40000?`
5. Review the search conditions shown in the answer.

Questions and prior search conditions go to Gemini; employee result rows do not.
Python validates Gemini's search plan and reads MySQL. The assistant performs searches;
approval and sending use the explicit controls below.

## Process a salary

1. Open **Salary & email**.
2. Click **Enable salary records** if prompted. This creates the new portal_payroll table without replacing employee/account tables. The database user needs table-creation permission.
3. Choose the **Salary month**, such as `2026-12`.
4. Find an employee and click **Review salary**.
5. Verify the employee, recipient, salary, and work/leave figures. These are current recorded figures; confirm they apply to that month.
6. Enter an HR approval reason when requested, then click **Approve salary**.

The original project had these name-specific checks:

| Exact employee name | Original rule |
| --- | --- |
| Gayatri | At least 175 effective lines |
| Sumanto | Fewer than 3 leaves |

Other employees, failed checks, and non-active employees require a written HR reason of at least 10 characters.
Even when a check passes, HR must click **Approve salary**. No new automatic payroll policy is invented.

Each employee can have one approval per month. It preserves the reviewed amount, name, recipient,
work/leave figures, HR account, reason, and timestamp. Later employee edits do not change an approval.
Review carefully: this release does not edit or cancel approved records.
Choose an earlier month to view its history. Overview totals still show current stored salaries, not payments.

Approval is an HR record, not a bank transfer. Tax calculation, attendance tracking, and payslip PDFs are not included.

## Configure and send salary email

Configure the sender once:

1. Enable **2-Step Verification** for the sending Google account.
2. Create an app password using [Google's instructions](https://support.google.com/accounts/answer/185833). Account restrictions may require help from your Google Workspace administrator.
3. In **Vercel → your project → Settings → Environment Variables**, add `GMAIL_USER` (sender address) and `GMAIL_APP_PASSWORD` (app password) for Production.
4. Deploy the updated source as described in [DEPLOY_VERCEL.md](DEPLOY_VERCEL.md#update-an-existing-deployment-with-salary-and-email).
5. Open **Settings** on the website. Salary email should show **Credentials configured**. This indicates presence, not a successful delivery test.

For an approved salary:

1. Click **View email**.
2. Read the recipient, subject, and complete message. It uses the saved approval, including the original recipient.
3. Click **Send salary email** when ready to contact that employee.
4. Check the result. Gmail acceptance does not prove inbox delivery or that the employee read it.

| Status | Meaning / next action |
| --- | --- |
| Not sent | Approval saved; no email sent |
| Sending | Request in progress; refresh after it finishes |
| Sent | Accepted by Gmail, or explicitly verified by HR in Gmail Sent |
| Failed — retry available | Definite failure; correct the issue, review, then retry |
| Check Gmail Sent | Uncertain result; automatic resend is blocked |

After an interrupted send, refresh after two minutes. Open **View email**, check the recipient/month/subject
in Gmail Sent, enter a verification note, and choose **I checked: already sent** or **I checked: not sent**.
Only the latter permits a reviewed retry. Your verification is saved with the HR account and timestamp.
Checking before retrying reduces duplicate emails.

Messages use encrypted Gmail SMTP on port 465. [Vercel supports SMTP](https://vercel.com/kb/guide/sending-emails-from-an-application-on-vercel);
[Google's setup guidance](https://knowledge.workspace.google.com/admin/gmail/send-email-from-a-printer-scanner-or-app)
describes sender requirements. Gmail account sending limits apply. The portal permits 10 send requests per minute per HR account.

## Account and settings

**Settings** shows Gemini configuration and the sender address. Keys/passwords remain on the server.
Use **Change your password** with your current password and a new password of at least 12 characters.
Other sessions are signed out. All accounts currently have HR administrator access to all records.
Forgotten-password recovery is an administrator task using run_portal.py against the correct database.

## Troubleshooting

| Problem | Next step |
| --- | --- |
| Salary menu missing | Deploy the edited source from the project root, then refresh |
| Missing salary table | Click Enable salary records; an administrator may need to grant table-creation permission |
| Gmail setup needed | Add both Gmail variables to Production and redeploy |
| Gmail login rejected | Check sender, app password, and Google account restrictions |
| Example address rejected | Real notices cannot use example.com/org/net; verify recipient before approval |
| Employee details changed | Refresh and review current values before approval |
| Already approved | Open the saved record for the correct month; duplicate approval is blocked |
| Database unavailable | Check hosted MySQL availability, credentials, and TLS settings |
| Gemini unavailable | Check model, key, access, and quota |

Developer setup and checks are in [README.md](README.md). Development uses the same application as deployment.
