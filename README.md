
# PWP JobHunt — AI-Powered Personal Job Search Assistant

**Discover opportunities. Evaluate intelligently. Apply deliberately.**

PWP JobHunt is a personal AI-powered job discovery and career intelligence assistant built with Python, Large Language Models (LLMs), FastAPI, and React.

It collects job postings from public Applicant Tracking System (ATS) APIs, filters irrelevant opportunities, evaluates suitable positions against a candidate profile, generates tailored application drafts, and provides a web dashboard for managing opportunities.

The system is designed to help discover:

- Internships and industrial training opportunities
- AI/ML and software engineering roles
- Research and project assistant opportunities
- Graduate and entry-level positions
- Data science and data engineering roles
- Remote and location-specific technical opportunities

**Human-in-the-loop by design:** PWP JobHunt does not automatically submit job applications. Every opportunity and AI-generated application draft is intended for human review.

---

## 1. Key Features

### Job Discovery and AI Screening

- Multi-company job discovery using Greenhouse, Lever, and Ashby ATS APIs.
- 17 configured company boards.
- Deterministic prefiltering by job title, location, remote availability, and posting freshness.
- AI-powered job screening against a structured candidate profile.
- Eligibility assessment and opportunity scoring.
- Application draft generation with fit summaries, tailored resume bullets, gaps, cover notes, and questions for employers.
- Duplicate prevention using persistent tracking data.

### Personal Career Management

- Multiple profile modes: `cv`, `latest`, and `compare`.
- JSON-based opportunity tracking.
- CSV export for application tracking.
- HTML opportunity digest.
- Human-reviewed application status management.

### Web Dashboard

- React-based dashboard connected to the Python application through FastAPI.
- Overview of tracked opportunities, eligible jobs, high-match jobs, and applications.
- Search and filter opportunities.
- View job details, AI scores, eligibility, and screening explanations.
- Update application statuses.
- Review and edit saved AI-generated application drafts.
- Save draft changes to persistent tracking storage.
- Preview the HTML email digest.
- Check SMTP connection and authentication without sending an email.
- Explicit confirmation before actual email delivery.

### Automation and Testing

- GitHub Actions scheduled and manual workflow execution.
- Dry-run email safeguards.
- Offline mock execution.
- Automated Python test suite.

---

## 2. Project Workflow

```text
              Public ATS Job Boards
                       |
                       v
                 Job Fetching
                       |
                       v
              Deterministic Filtering
           (Title, Location, Freshness)
                       |
                       v
                Duplicate Detection
                       |
                       v
                 AI Job Screening
                       |
                       v
               Eligibility Assessment
                       |
                       v
              Score and Rank Opportunities
                       |
                       v
              Application Draft Generation
                       |
                       v
                  HTML Digest
                       |
                       v
              Persistent Job Tracking
                       |
             +---------+---------+
             |                   |
             v                   v
         FastAPI API         Email Digest
             |
             v
        React Dashboard
             |
             v
       Human Review and Editing
             |
             v
       Manual Job Application
```

---

## 3. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Job discovery | Greenhouse, Lever, Ashby APIs |
| AI screening and drafting | Google Gemini and supported LLM providers |
| Data validation | Pydantic |
| Configuration | YAML and environment variables |
| Job tracking | JSON and CSV |
| Digest generation | HTML |
| Email delivery | SMTP |
| Backend API | FastAPI |
| API server | Uvicorn |
| Frontend | React |
| Frontend tooling | Vite and JavaScript |
| Styling | CSS |
| Testing | pytest |
| Version control | Git and GitHub |
| Automation | GitHub Actions |

---

## 4. Repository Structure

```text
PWP_jobhunt/
│
├── jobhunt/
│   ├── fetch.py
│   ├── prefilter.py
│   ├── providers.py
│   ├── llm.py
│   ├── digest.py
│   ├── mailer.py
│   ├── store.py
│   ├── mock.py
│   └── cli.py
│
├── dashboard_api/
│   ├── __init__.py
│   └── server.py
│
├── dashboard/
│   ├── public/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.js
│
├── tests/
├── profiles/
├── out/
│
├── .github/
│   └── workflows/
│       └── daily.yml
│
├── config.yaml
├── companies.yaml
├── profile.example.json
├── requirements.txt
├── .env.example
├── .gitignore
├── SETUP.md
└── README.md
```

**Important:** Personal profile files, API credentials, generated tracking data, installed dependencies, and production build output are excluded from version control.

---

## 5. Installation and Setup

### Prerequisites

- Python 3.11 or later
- Git
- Node.js and npm
- A supported LLM provider API key for AI-powered screening
- SMTP credentials if email delivery is required

### Step 1: Clone the repository

```powershell
git clone https://github.com/arnab-bol/PWP_jobhunt.git
cd PWP_jobhunt
```

### Step 2: Create a Python virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

### Step 3: Install Python dependencies

```bash
pip install -r requirements.txt
```

Install the dashboard API dependencies if they are not already included:

```bash
pip install fastapi uvicorn
```

### Step 4: Configure environment variables

Create your local environment file:

```powershell
Copy-Item .env.example .env
```

Configure your LLM provider credentials and optional SMTP settings in `.env`.

Never commit `.env` or expose API credentials.

---

## 6. Quick Start: Offline Testing

The project supports mock execution without contacting live job boards or requiring an LLM API key.

```bash
python -m jobhunt run --mock --scorer keyword
```

Options:

- `--mock` uses bundled sample job postings.
- `--scorer keyword` uses a basic keyword-overlap development scorer.
- Mock mode is intended for testing the pipeline and is not a substitute for real AI screening.

The generated digest is saved to:

```text
out/digest.html
```

The keyword scorer is a development/testing tool. Use an LLM provider for actual job evaluation.

---

## 7. Configuration

### 7.1 Environment Variables and API Credentials

Example Gemini configuration:

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=YOUR_GEMINI_API_KEY

SCREEN_MODEL=gemini-3.8-flash
DRAFT_MODEL=gemini-3.8-flash
```

For email delivery, configure SMTP variables:

```env
SMTP_HOST=smtp-relay.brevo.com
SMTP_PORT=587
SMTP_USER=YOUR_SMTP_LOGIN
SMTP_PASS=YOUR_SMTP_KEY
MAIL_FROM=your_email@example.com
MAIL_TO=your_email@example.com
```

The model identifiers are configuration examples. Use model identifiers supported by your API account.

### 7.2 Job Sources

Configured company boards are maintained in:

```text
companies.yaml
```

The repository currently contains 17 company ATS boards.

| ATS provider | Configured companies |
|---|---|
| Greenhouse | Stripe, Databricks, Cloudflare, Figma, Dropbox, Coinbase, Reddit, Razorpay, Groww, Enterpret |
| Ashby | Voleon, OpenAI, Ramp, Linear, Vanta |
| Lever | CRED, Drivetrain |

Company job boards and ATS providers can change. Verify board availability before relying on a source.

### 7.3 Filtering Configuration

Job filtering is configured in:

```text
config.yaml
```

The configuration controls:

- Included job titles and keywords
- Excluded titles and seniority levels
- Target locations
- Remote opportunities
- Maximum posting age
- AI screening threshold
- Maximum digest size
- Screening batch size
- File paths and processing limits

The deterministic prefilter runs before AI screening to reduce irrelevant postings and unnecessary model usage.

---

## 8. Candidate Profile Management

PWP JobHunt evaluates opportunities against a structured candidate profile.

Generate a profile from a resume:

```powershell
python -m jobhunt profile --resume resume.pdf
```

Supported resume formats:

- PDF
- TXT
- Markdown

The generated profile is saved as:

```text
profile.json
```

Review the generated profile and correct inaccurate or missing information before using it.

Personal profile files are excluded from Git.

### Profile Modes

| Mode | Description |
|---|---|
| `cv` | Uses the current CV profile. |
| `latest` | Uses the alternate academic profile. |
| `compare` | Compares job-screening results using both profiles. |

Examples:

```bash
python -m jobhunt run --profile-mode cv
python -m jobhunt run --profile-mode latest
python -m jobhunt run --profile-mode compare
```

Compare mode requires an LLM provider. It compares profile-based screening results and does not send emails or generate application drafts.

---

## 9. Running the Job Search Pipeline

Standard AI-powered run:

```bash
python -m jobhunt run
```

Limit the number of jobs sent for AI screening:

```bash
python -m jobhunt run --limit 10
```

Skip application draft generation:

```bash
python -m jobhunt run --no-draft
```

Run with mock postings:

```bash
python -m jobhunt run --mock --scorer keyword
```

View available CLI options:

```bash
python -m jobhunt run --help
```

| Option | Purpose |
|---|---|
| `--profile-mode` | Selects `cv`, `latest`, or `compare`. |
| `--mock` | Uses bundled sample job postings. |
| `--scorer` | Selects the screening provider mode. |
| `--no-draft` | Skips application draft generation. |
| `--send` | Enables actual email delivery. |
| `--limit` | Limits the number of jobs sent to the LLM. |

**Email safety:** The CLI does not send email unless the `--send` option is explicitly supplied.

---

## 10. React Dashboard and FastAPI Backend

The project includes a React dashboard connected to the existing Python job-tracking pipeline through a FastAPI backend.

### Dashboard Features

**Overview**

- Total tracked opportunities
- Eligible opportunities
- High-match opportunities
- Application statistics

**Opportunities**

- Browse tracked job opportunities.
- Search by job title, company, or other available fields.
- Filter opportunities.
- View AI scores, eligibility, and screening explanations.
- Update application status.

**Draft Review**

- Browse saved application drafts.
- Open an opportunity and review its draft.
- Edit draft content.
- Save draft changes to persistent storage.

**Email Centre**

- View email configuration status.
- Preview the generated HTML digest.
- Test SMTP connectivity and authentication.
- Send the digest only after explicit confirmation.

### Local dashboard access and optional owner login

For local-only use, leave `JOBHUNT_ADMIN_EMAIL`,
`JOBHUNT_ADMIN_PASSWORD_HASH`, and `SESSION_SECRET` unset in your
environment. The dashboard opens directly without a login. Keep the API bound
to `127.0.0.1` as shown below; this local mode is not intended for network or
public exposure.

To enable the single-owner login for a future protected deployment, configure
all three variables in the runtime environment:

- `JOBHUNT_ADMIN_EMAIL`: the owner's email address.
- `JOBHUNT_ADMIN_PASSWORD_HASH`: generate locally with
  `python -m dashboard_api.create_password_hash` and paste the printed hash
  into the environment variable (never into a committed file).
- `SESSION_SECRET`: a random secret of at least 32 characters.
- `COOKIE_SECURE=true` when served over HTTPS.
- `DASHBOARD_ORIGIN`: the exact browser origin.

Do not set only some of the authentication variables. The backend rejects
partial configuration rather than silently falling back to an unprotected
mode. Authentication protects the dashboard API only when enabled; deployment
and HTTPS configuration are intentionally outside this local setup guide.

### Starting the Backend

Open a terminal at the project root and activate the virtual environment.

Run:

```powershell
python -m uvicorn dashboard_api.server:app --host 127.0.0.1 --port 8000 --reload
```

The backend API runs at:

```text
http://127.0.0.1:8000
```

Health check:

```text
http://127.0.0.1:8000/api/health
```

### Starting the React Dashboard

Open a second terminal:

```powershell
cd dashboard
npm install
npm run dev
```

Open:

```text
http://127.0.0.1:5173
```

The Vite development server proxies API requests to the local FastAPI backend.

### Building the Dashboard for Production

From the `dashboard` directory:

```bash
npm run build
```

The production build is generated in:

```text
dashboard/dist/
```

Generated build files and installed Node.js dependencies are excluded from Git.

### Main API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Backend health check |
| GET | `/api/dashboard` | Dashboard statistics |
| GET | `/api/jobs` | Retrieve and filter opportunities |
| PATCH | `/api/jobs/{job_id}/status` | Update application status |
| GET | `/api/drafts` | Retrieve saved drafts |
| PATCH | `/api/jobs/{job_id}/draft` | Update a saved draft |
| GET | `/api/email/status` | Check email configuration |
| GET | `/api/email/preview` | Preview HTML digest |
| POST | `/api/email/test` | Test SMTP authentication |
| POST | `/api/email/send` | Send digest after confirmation |

The dashboard uses the existing job tracker rather than creating an independent job database.

---

## 11. Supported LLM Providers

The application uses a provider abstraction to support interchangeable LLM backends.

| Provider | Configuration value | Required configuration |
|---|---|---|
| Google Gemini | `gemini` | `GEMINI_API_KEY` |
| Anthropic Claude | `anthropic` | `ANTHROPIC_API_KEY` |
| Groq | `groq` | `GROQ_API_KEY` |
| OpenAI-compatible APIs | `openai-compatible` | `LLM_BASE_URL` and compatible credentials |
| Ollama | `ollama` | Local Ollama service |

Screening and drafting can be configured with separate providers and models where supported.

Example:

```env
LLM_PROVIDER=gemini

SCREEN_PROVIDER=gemini
DRAFT_PROVIDER=gemini

SCREEN_MODEL=gemini-3.8-flash
DRAFT_MODEL=gemini-3.8-flash
```

Stage-specific provider settings override the global provider setting.

---

## 12. Job Tracking

The application maintains a record of previously processed opportunities to prevent duplicate processing.

View tracking statistics:

```bash
python -m jobhunt stats
```

Mark an opportunity as applied:

```bash
python -m jobhunt applied "greenhouse:stripe:JOB_ID"
```

Tracking data is maintained in:

```text
seen.json
out/tracker.csv
```

The CSV tracker can be opened in Excel or other spreadsheet applications.

The dashboard can also update application statuses and saved drafts through the backend API.

Tracking data is personal and should not be committed to Git.

---

## 13. HTML Opportunity Digest and Email

The generated HTML digest is saved at:

```text
out/digest.html
```

It provides a readable summary of screened opportunities and generated application drafts.

It can include:

- Relevant job opportunities
- Screening scores and eligibility assessments
- Candidate-job fit summaries
- Potential skill or experience gaps
- Tailored resume bullet suggestions
- Cover notes and questions to ask employers

The digest can be previewed through the dashboard's Email Centre.

### SMTP Test

The dashboard provides an SMTP connection test to verify connectivity and authentication.

This test does not send an email.

### Actual Email Delivery

Email delivery requires explicit confirmation through the dashboard or the CLI `--send` option.

AI-generated content is a starting point. Always verify its accuracy and edit it before using it in an actual application.

---

## 14. GitHub Actions Automation

The repository includes an automated workflow:

```text
.github/workflows/daily.yml
```

The workflow is configured to run on weekdays at 06:00 IST and can also be triggered manually.

It uses GitHub Actions secrets and variables for configuration and maintains deduplication data between runs.

### Email Safety

The workflow runs Monday-Friday at 06:00 IST.

- Scheduled runs send the digest email, including a no-new-matches status email.
- Manual runs default to `dry_run=true` and do not send email.
- Manual runs with `dry_run=false` send the digest email.
- Every run uploads the generated digest and tracker CSV when available.

Configure these GitHub repository **Actions secrets** before enabling scheduled delivery:

- `PROFILE_JSON`: the complete JSON candidate profile (private; do not commit it).
- `SMTP_USER`: SMTP login username.
- `SMTP_PASS`: SMTP password/API key.
- `MAIL_TO`: recipient email address.
- `SMTP_HOST`: SMTP server hostname, for example `smtp-relay.brevo.com`.
- `SMTP_PORT`: usually `587` for STARTTLS.
- `MAIL_FROM`: optional sender address; defaults to `SMTP_USER`.

Also configure the relevant Actions **variables** if needed: `LLM_PROVIDER`, `SCREEN_PROVIDER`, `DRAFT_PROVIDER`, `SCREEN_MODEL`, and `DRAFT_MODEL`. Add the API key secret required by the selected LLM provider.

Do not put credentials or your personal profile in repository files. Test delivery with a manual run using `dry_run=false` only when you intend to send an email.

---

## Official Internship and Student Opportunity Monitor

The project also monitors configured official organisation pages independently
of the ATS job-board pipeline.

Run locally (student-focused report by default):

```powershell
python -m jobhunt.targets --targets targets.yaml --out out/target_leads.csv
```

By default, broad careers and recruitment links are excluded so the report
prioritises student internships, apprenticeships, student programmes and
research opportunities. To include general careers/recruitment links as well:

```powershell
python -m jobhunt.targets --targets targets.yaml --out out/target_leads.csv --include-general
```

The monitor deduplicates discovered links across overlapping official pages.
Student-related links are always marked `REVIEW_REQUIRED`; a discovered link
does not establish that applications are currently open or that a CSE student
is eligible. Research links also require manual review to confirm that they
are intended for undergraduate students. Failed checks and missing URLs are
reported separately and are never treated as proof that no opportunity exists.

The React dashboard includes a **Student sources** view backed by
`GET /api/student-opportunities`. It reads `out/target_leads.csv` generated by
the monitor. Run the monitor before opening this dashboard view.

The official-source workflow runs on weekdays and uploads a CSV artifact.
A 403, timeout, redirect problem or SSL failure is reported as a failed check,
not as proof that there are no opportunities. PDF notices are linked for
manual review rather than parsed.

## 15. Testing

Run the complete Python test suite:

```bash
python -m pytest -q
```

Check Python syntax:

```bash
python -m py_compile jobhunt/store.py jobhunt/mailer.py dashboard_api/server.py
```

Build the React dashboard:

```powershell
cd dashboard
npm run build
```

### Verified Development Checks

The Python test suite has passed:

```text
77 passed
```

The Python syntax compilation and React production build have also passed during development.

The test suite covers:

- ATS job parsing
- Job filtering and prefiltering
- Duplicate detection
- Screening and drafting logic
- LLM provider abstraction
- JSON parsing and validation
- HTML digest generation
- Tracking behavior

---

## 16. Safety, Design Principles and Limitations

PWP JobHunt follows a human-in-the-loop approach.

- The system does not automatically submit job applications.
- Email delivery requires explicit confirmation.
- AI screening results are recommendations, not guarantees of eligibility.
- Generated cover notes and resume bullets require human review.
- The keyword scorer is intended only for development and testing.
- Public ATS APIs do not represent every available job opportunity.
- Some eligibility requirements may not be captured by automated screening.
- API availability, model limits, and job-board endpoints may change.
- LinkedIn and Naukri scraping are not part of the current implementation.
- SMTP testing verifies authentication but does not send a test email.
- The dashboard is currently intended for local personal use, not public multi-user deployment.

---

## 17. Future Enhancements

Potential future development includes:

- More job-source integrations.
- Improved screening and recommendation workflows.
- Enhanced analytics and reporting.
- Additional dashboard capabilities.
- Improved deployment and hosting options.

---

## 18. Author

**Arnab Bol**

B.Tech Computer Science and Engineering
Jorhat Engineering College

GitHub: [arnab-bol](https://github.com/arnab-bol)

---

*PWP JobHunt — Discover opportunities. Evaluate intelligently. Apply deliberately.*
