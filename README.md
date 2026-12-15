# PWP JobHunt â€” AI-Powered Personal Job Search Assistant

PWP JobHunt is a personal AI-powered job-search and career intelligence assistant. It discovers opportunities from public Applicant Tracking System (ATS) APIs, filters irrelevant postings, evaluates relevant jobs against your candidate profile, and generates tailored application drafts.

It supports internships, research opportunities, graduate roles, entry-level software engineering positions, and other relevant technical opportunities.

**It never submits job applications automatically.** You review the opportunities, edit the generated application material, and submit applications yourself.

## Key Features

- **Multi-company job discovery:** Fetches public job postings from Greenhouse, Lever, and Ashby ATS boards.
- **Deterministic filtering:** Filters by job title, location, remote availability, and posting freshness before using an LLM.
- **AI-powered screening:** Evaluates job descriptions against your candidate profile.
- **Application drafting:** Generates fit summaries, tailored resume bullets, gaps, cover notes, and questions to ask employers.
- **Multiple profile modes:** Supports `cv`, `latest`, and `compare` modes.
- **Duplicate prevention:** Tracks previously processed opportunities.
- **HTML digest:** Generates a readable daily opportunity digest.
- **CSV tracking:** Exports job information for spreadsheet-based tracking.
- **Email delivery:** Sends the digest only when explicitly requested with `--send`.
- **Mock mode:** Allows local pipeline testing without contacting live job boards.

## Project Workflow

```text
Public ATS Job Boards
        |
        v
    Job Fetching
        |
        v
  Deterministic Filtering
        |
        v
  Duplicate Detection
        |
        v
   AI Job Screening
        |
        v
   Eligibility & Ranking
        |
        v
 Application Draft Generation
        |
        v
    HTML Job Digest
        |
        v
 CSV Tracker / Optional Email
        |
        v
   Human Review & Submission
```

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Job sources | Greenhouse, Lever, Ashby |
| AI screening and drafting | Gemini and other supported LLM providers |
| Data validation | Pydantic |
| Configuration | YAML and environment variables |
| Job tracking | JSON and CSV |
| Digest generation | HTML |
| Email delivery | SMTP |
| Testing | pytest |
| Automation | GitHub Actions |

## Repository Structure

```text
PWP_jobhunt/
â”‚
â”œâ”€â”€ jobhunt/
â”‚   â”œâ”€â”€ fetch.py
â”‚   â”œâ”€â”€ prefilter.py
â”‚   â”œâ”€â”€ providers.py
â”‚   â”œâ”€â”€ llm.py
â”‚   â”œâ”€â”€ digest.py
â”‚   â”œâ”€â”€ mailer.py
â”‚   â”œâ”€â”€ store.py
â”‚   â”œâ”€â”€ mock.py
â”‚   â””â”€â”€ cli.py
â”‚
â”œâ”€â”€ tests/
â”‚
â”œâ”€â”€ profiles/
â”‚
â”œâ”€â”€ out/
â”‚
â”œâ”€â”€ config.yaml
â”œâ”€â”€ companies.yaml
â”œâ”€â”€ profile.example.json
â”œâ”€â”€ requirements.txt
â”œâ”€â”€ .env.example
â”œâ”€â”€ .gitignore
â”œâ”€â”€ SETUP.md
â””â”€â”€ README.md
```

Personal profile files, API credentials, and generated tracking data should remain outside version control.

## Installation

### 1. Clone the repository

```powershell
git clone https://github.com/arnab-bol/PWP_jobhunt.git
cd PWP_jobhunt
```

### 2. Create a virtual environment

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

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

## Quick Start â€” Offline Testing

You can test the pipeline without an API key:

```bash
python -m jobhunt run --mock --scorer keyword
```

- `--mock` uses bundled sample job postings.
- `--scorer keyword` uses a basic keyword-overlap development scorer instead of an LLM.
- No live job-board requests or email delivery are required.

The generated digest is saved at:

```text
out/digest.html
```

**Important:** The keyword scorer is a development/testing tool, not a substitute for AI-powered job evaluation.

## Configuration

### 1. Configure API credentials

Create your local environment file:

```powershell
Copy-Item .env.example .env
```

Open `.env` and configure the provider and its API key.

Example Gemini configuration:

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=YOUR_GEMINI_API_KEY

SCREEN_MODEL=gemini-3.5-flash-lite
DRAFT_MODEL=gemini-3.6-flash
```

Use model identifiers available to your API account. The model names above reflect the current example configuration and may need adjustment as provider availability changes.

Never commit `.env` or expose API keys.

### 2. Configure job sources

Edit:

```text
companies.yaml
```

The repository currently contains 15 configured company ATS boards across Greenhouse, Lever, and Ashby.

Each board requires its ATS type, company name, and board slug.

Example:

```yaml
- ats: greenhouse
  slug: stripe
  company: Stripe

- ats: ashby
  slug: ramp
  company: Ramp
```

Verify board slugs before relying on their results. Companies may migrate between ATS providers.

### 3. Configure filtering

Edit:

```text
config.yaml
```

The configuration controls:

- Included job titles
- Excluded job titles and seniority levels
- Target locations
- Remote opportunities
- Maximum posting age
- Screening threshold
- Maximum digest size
- File paths and screening limits

The deterministic prefilter runs before AI screening to reduce irrelevant jobs and unnecessary model usage.

## Candidate Profile

Generate a candidate profile from a resume:

```powershell
python -m jobhunt profile --resume resume.pdf
```

Supported resume formats:

- PDF
- TXT
- Markdown

The command generates:

```text
profile.json
```

Review the generated profile carefully and correct any inaccurate information before using it.

Personal profile files are excluded from Git.

### Profile Modes

The pipeline supports three profile modes:

| Mode | Purpose |
|---|---|
| `cv` | Uses the current CV profile |
| `latest` | Uses the alternate academic profile |
| `compare` | Compares screening results using both profiles |

Examples:

```bash
python -m jobhunt run --profile-mode cv
```

```bash
python -m jobhunt run --profile-mode latest
```

```bash
python -m jobhunt run --profile-mode compare
```

Compare mode requires an LLM provider. It is intended for comparing profile-based screening results, rather than sending applications.

## Running the Job Search Pipeline

### Standard AI-powered run

```bash
python -m jobhunt run
```

### Limit AI screening to a fixed number of jobs

```bash
python -m jobhunt run --limit 10
```

### Skip application drafting

```bash
python -m jobhunt run --no-draft
```

### Run using mock postings

```bash
python -m jobhunt run --mock --scorer keyword
```

### Email delivery

```bash
python -m jobhunt run --send
```

**Warning:** `--send` enables actual email delivery. Without this flag, the digest is generated locally and email is skipped.

## Supported LLM Providers

The application supports interchangeable providers.

| Provider | Configuration value | Environment variable |
|---|---|---|
| Google Gemini | `gemini` | `GEMINI_API_KEY` |
| Anthropic Claude | `anthropic` | `ANTHROPIC_API_KEY` |
| Groq | `groq` | `GROQ_API_KEY` |
| OpenAI-compatible APIs | `openai-compatible` | `LLM_BASE_URL` and compatible credentials |
| Ollama | `ollama` | Local Ollama service |

Screening and drafting can use separate providers and models.

Example:

```env
LLM_PROVIDER=gemini
SCREEN_PROVIDER=gemini
DRAFT_PROVIDER=gemini

SCREEN_MODEL=gemini-3.5-flash-lite
DRAFT_MODEL=gemini-3.6-flash
```

Stage-specific provider settings override the global provider setting.

## Job Tracking

The application maintains a record of previously processed opportunities to avoid repeatedly presenting the same jobs.

Useful commands:

```bash
python -m jobhunt stats
```

Mark an opportunity as applied:

```bash
python -m jobhunt applied "greenhouse:stripe:JOB_ID"
```

The application exports tracking information to:

```text
out/tracker.csv
```

The tracking data is personal and should not be committed to Git.

## HTML Digest

The generated digest is available at:

```text
out/digest.html
```

It provides a readable summary of screened opportunities and application drafts.

You can open it in a browser, review the opportunities, and use the generated material as a starting point for your applications.

AI-generated content must always be reviewed for accuracy before use.

## Automated Scheduling

The repository includes a GitHub Actions workflow:

```text
.github/workflows/daily.yml
```

It is configured to run on weekdays at 06:00 IST.

The workflow can also be triggered manually.

It uses GitHub Actions secrets and variables for configuration, and caches the deduplication data between runs.

**Important:** Scheduled runs execute with `--send`, so they can send real emails. Configure the required profile, provider, API, and SMTP secrets before enabling or relying on scheduled execution.

For a manual dry run, select the `dry_run` input when triggering the workflow. This skips email delivery and builds the digest artifact.

## Testing

Run the complete test suite:

```bash
python -m pytest -q
```

Current project test status:

```text
77 passed
```

The tests cover:

- ATS parsing
- Job filtering
- Duplicate detection
- Screening and drafting logic
- Provider abstraction
- JSON parsing and validation
- Digest generation
- Tracking behavior

The test suite runs locally without requiring live job-board requests or paid API calls.

## Safety and Limitations

- The agent never submits applications automatically.
- AI-generated screening results are recommendations, not guarantees.
- Generated cover notes and resume bullets require human review.
- The keyword scorer is only for development.
- Public ATS APIs do not represent every available job opportunity.
- A job may have additional eligibility requirements not captured by its posting.
- API availability, model limits, and job-board endpoints can change.
- LinkedIn and Naukri scraping are not part of this implementation.

## Future Enhancements

Planned development includes:

- React-based job-search dashboard
- Interactive opportunity management
- Improved job-source coverage
- Advanced application tracking
- Enhanced screening and recommendation workflows

These are planned enhancements, not claims about currently implemented functionality.

## Author

**Arnab Bol**
B.Tech Computer Science and Engineering
Jorhat Engineering College

GitHub: https://github.com/arnab-bol

---

*PWP JobHunt â€” Discover opportunities. Evaluate intelligently. Apply deliberately.*
