# PWP JobHunt — AI-Powered Personal Job Search Assistant

**Discover opportunities. Evaluate intelligently. Apply deliberately.**

PWP JobHunt is a personal AI-powered job discovery and career intelligence assistant built with Python and Large Language Models (LLMs).

It collects job postings from public Applicant Tracking System (ATS) APIs, filters irrelevant opportunities, evaluates suitable positions against a candidate profile, and generates tailored application drafts.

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

- **Multi-company job discovery:** Collects public job postings from Greenhouse, Lever, and Ashby ATS boards.
- **17 configured company boards:** Includes opportunities from technology companies and startups.
- **Deterministic prefiltering:** Filters postings by job title, location, remote availability, and posting freshness before AI screening.
- **AI-powered job screening:** Evaluates job descriptions against the candidate profile using supported LLM providers.
- **Eligibility assessment:** Identifies experience requirements, qualifications, and potential eligibility gaps.
- **Application draft generation:** Produces fit summaries, tailored resume bullets, gaps, cover notes, and questions to ask employers.
- **Multiple profile modes:** Supports `cv`, `latest`, and `compare` modes.
- **Duplicate prevention:** Maintains a record of previously processed opportunities.
- **HTML opportunity digest:** Generates a readable summary of screened opportunities.
- **CSV job tracker:** Exports opportunity information for further tracking.
- **Optional email delivery:** Sends the generated digest only when explicitly enabled.
- **GitHub Actions automation:** Supports scheduled and manual workflow execution.
- **Mock testing:** Provides an offline development mode using bundled sample postings.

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
              CSV Tracking / Email
                       |
                       v
                 Human Review
                       |
                       v
              Manual Application
```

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
| Testing | pytest |
| Version control | Git and GitHub |
| Automation | GitHub Actions |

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
├── tests/
│
├── profiles/
│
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

**Important:** Personal profile files, API credentials, and generated tracking data are excluded from version control.

## 5. Installation and Setup

### Prerequisites

- Python 3.11 or later
- Git
- A supported LLM provider API key for AI-powered screening
- SMTP credentials if email delivery is required

### Step 1: Clone the repository

```powershell
git clone https://github.com/arnab-bol/PWP_jobhunt.git
cd PWP_jobhunt
```

### Step 2: Create a virtual environment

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

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
```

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

**Note:** The keyword scorer is a development/testing tool. Use an LLM provider for actual job evaluation.

## 7. Configuration

### 7.1 Environment Variables and API Credentials

Create your local environment file:

```powershell
Copy-Item .env.example .env
```

Open `.env` and configure your provider credentials.

Example Gemini configuration:

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=YOUR_GEMINI_API_KEY

SCREEN_MODEL=gemini-3.8-flash
DRAFT_MODEL=gemini-3.8-flash
```

The model identifiers are the configuration used by this project. Model availability may change, so use identifiers supported by your API account.

For email delivery, configure the SMTP variables in `.env` as well:

```env
SMTP_HOST=smtp-relay.brevo.com
SMTP_PORT=587
SMTP_USER=YOUR_SMTP_LOGIN
SMTP_PASS=YOUR_SMTP_KEY
MAIL_FROM=your_email@example.com
MAIL_TO=your_email@example.com
```

Never commit `.env` or expose API credentials.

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

Each company entry contains its ATS provider, company name, and board slug.

Example:

```yaml
- ats: greenhouse
  slug: stripe
  company: Stripe

- ats: ashby
  slug: ramp
  company: Ramp
```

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

Review the generated profile and correct any inaccurate or missing information before using it.

Personal profile files are excluded from Git.

### Profile Modes

The project supports three profile modes:

| Mode | Description |
|---|---|
| `cv` | Uses the current CV profile. |
| `latest` | Uses the alternate academic profile. |
| `compare` | Compares job-screening results using both profiles. |

Examples:

Use the CV profile:

```bash
python -m jobhunt run --profile-mode cv
```

Use the alternate profile:

```bash
python -m jobhunt run --profile-mode latest
```

Compare both profiles:

```bash
python -m jobhunt run --profile-mode compare
```

Compare mode requires an LLM provider. It is designed to compare profile-based screening results and does not send emails or generate application drafts.

## 9. Running the Job Search Pipeline

### Standard AI-powered run

```bash
python -m jobhunt run
```

### Limit the number of jobs sent for AI screening

```bash
python -m jobhunt run --limit 10
```

The limit acts as a cost-control mechanism.

### Skip application draft generation

```bash
python -m jobhunt run --no-draft
```

### Run with mock postings

```bash
python -m jobhunt run --mock --scorer keyword
```

### Available CLI Options

```text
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

**Email safety:** The application does not send email unless the `--send` option is explicitly supplied.

## 10. Supported LLM Providers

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

Actual model availability depends on the provider and API account.

## 11. Job Tracking

The application maintains a record of previously processed opportunities to prevent duplicate processing.

Useful commands:

View tracking statistics:

```bash
python -m jobhunt stats
```

Mark an opportunity as applied:

```bash
python -m jobhunt applied "greenhouse:stripe:JOB_ID"
```

The project maintains tracking data in:

```text
seen.json
out/tracker.csv
```

The CSV tracker can be opened in Excel or other spreadsheet applications.

Tracking data is personal and should not be committed to Git.

## 12. HTML Opportunity Digest

The generated HTML digest is saved at:

```text
out/digest.html
```

It provides a readable summary of screened opportunities and generated application drafts.

The digest is intended to help review:

- Relevant job opportunities
- Screening scores and eligibility assessments
- Candidate-job fit summaries
- Potential skill or experience gaps
- Tailored resume bullet suggestions
- Cover notes and questions to ask employers

AI-generated content is a starting point. Always verify its accuracy and edit it before using it in an actual application.

## 13. GitHub Actions Automation

The repository includes an automated workflow:

```text
.github/workflows/daily.yml
```

The workflow is configured to run on weekdays at 06:00 IST and can also be triggered manually.

It uses GitHub Actions secrets and variables for configuration and maintains deduplication data between runs.

### Email Safety

The workflow is configured with safeguards:

- Scheduled runs do not send emails.
- Manual runs default to `dry_run=true`.
- Manual dry runs skip email delivery and generate a digest artifact.
- Manual runs with `dry_run=false` enable actual email delivery.

The generated digest is available as a GitHub Actions artifact.

Before using the workflow, configure the required repository secrets and variables, including the candidate profile and LLM credentials. Configure SMTP credentials if email delivery is intended.

**Never disable the dry-run safeguard unless you explicitly intend to send the digest by email.**

## 14. Testing

Run the complete test suite:

```bash
python -m pytest -q
```

### Current Test Status

```text
77 passed
```

The test suite covers:

- ATS job parsing
- Job filtering and prefiltering
- Duplicate detection
- Screening and drafting logic
- LLM provider abstraction
- JSON parsing and validation
- HTML digest generation
- Tracking behavior

The automated test suite is designed to run locally without requiring live job-board requests or paid API calls.

## 15. Safety, Design Principles and Limitations

PWP JobHunt follows a human-in-the-loop approach.

- The system does not automatically submit job applications.
- Email delivery requires an explicit sending option or an explicitly enabled workflow run.
- AI screening results are recommendations, not guarantees of eligibility.
- Generated cover notes and resume bullets require human review.
- The keyword scorer is intended only for development and testing.
- Public ATS APIs do not represent every available job opportunity.
- Some eligibility requirements may not be captured by automated screening.
- API availability, model limits, and job-board endpoints may change.
- LinkedIn and Naukri scraping are not part of the current implementation.

## 16. Future Enhancements

Potential future development includes:

- React-based job-search dashboard
- Interactive opportunity management
- Improved job-source coverage
- Enhanced application tracking
- Advanced screening and recommendation workflows

These are planned enhancements and are not part of the currently implemented Python pipeline.

## 17. Author

**Arnab Bol**

B.Tech Computer Science and Engineering
Jorhat Engineering College

GitHub: [arnab-bol](https://github.com/arnab-bol)

---

*PWP JobHunt — Discover opportunities. Evaluate intelligently. Apply deliberately.*