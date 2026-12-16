
import { useEffect, useState } from "react";
import "./App.css";

const API = "/api";

const STATUSES = [
  "Not Applied",
  "Interested",
  "Applied",
  "Interview",
  "Rejected",
  "Offer",
];

async function request(url, options = {}) {
  const response = await fetch(`${API}${url}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.detail || "Request failed");
  }

  return data;
}

function DashboardApp({ onSignOut }) {
  const [page, setPage] = useState("overview");
  const [dashboard, setDashboard] = useState(null);
  const [jobs, setJobs] = useState([]);
  const [drafts, setDrafts] = useState([]);
  const [studentReport, setStudentReport] = useState(null);
  const [studentSearch, setStudentSearch] = useState("");
  const [selected, setSelected] = useState(null);
  const [draftText, setDraftText] = useState("");

  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [eligibility, setEligibility] = useState("");
  const [minScore, setMinScore] = useState("0");

  const [emailStatus, setEmailStatus] = useState(null);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function loadDashboard() {
    try {
      const data = await request("/dashboard");
      setDashboard(data);
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function loadJobs() {
    try {
      const params = new URLSearchParams();

      if (search) params.set("search", search);
      if (status) params.set("status", status);
      if (eligibility) params.set("eligibility", eligibility);

      params.set("min_score", minScore);

      const data = await request(`/jobs?${params}`);
      setJobs(data.jobs || []);

      if (selected) {
        const updated = data.jobs.find(
          job => job.job_id === selected.job_id
        );

        if (updated) setSelected(updated);
      }
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function loadStudentReport() {
    try {
      const params = new URLSearchParams();
      if (studentSearch) params.set("search", studentSearch);
      const data = await request(`/student-opportunities?${params}`);
      setStudentReport(data);
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function loadDrafts() {
    try {
      const data = await request("/drafts");
      setDrafts(data.drafts || []);
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function loadEmailStatus() {
    try {
      const data = await request("/email/status");
      setEmailStatus(data);
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function refreshAll() {
    await Promise.all([
      loadDashboard(),
      loadJobs(),
      loadDrafts(),
      loadStudentReport(),
      loadEmailStatus(),
    ]);
    setMessage("Dashboard refreshed.");
  }

  useEffect(() => {
    loadDashboard();
    loadJobs();
    loadDrafts();
    loadStudentReport();
    loadEmailStatus();
  }, []);

  useEffect(() => {
    const timer = setTimeout(loadJobs, 300);
    return () => clearTimeout(timer);
  }, [search, status, eligibility, minScore]);

  useEffect(() => {
    const timer = setTimeout(loadStudentReport, 250);
    return () => clearTimeout(timer);
  }, [studentSearch]);

  function openJob(job) {
    setSelected(job);
    setDraftText(
      JSON.stringify(job.draft || {}, null, 2)
    );
  }

  async function changeStatus(job, newStatus) {
    try {
      await request(
        `/jobs/${encodeURIComponent(job.job_id)}/status`,
        {
          method: "PATCH",
          body: JSON.stringify({ status: newStatus }),
        }
      );

      setMessage("Application status updated.");

      const updatedJob = {
        ...job,
        application_status: newStatus,
        applied: ["Applied", "Interview", "Rejected", "Offer"].includes(
          newStatus
        ),
      };

      if (selected?.job_id === job.job_id) {
        setSelected(updatedJob);
      }

      await loadDashboard();
      await loadJobs();
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function saveDraft() {
    if (!selected) return;

    let draft;

    try {
      draft = JSON.parse(draftText);

      if (
        !draft ||
        typeof draft !== "object" ||
        Array.isArray(draft)
      ) {
        throw new Error("Draft must be a JSON object.");
      }
    } catch (error) {
      setMessage(
        error instanceof SyntaxError
          ? "Invalid JSON. Please check your draft format."
          : error.message
      );
      return;
    }

    try {
      await request(
        `/jobs/${encodeURIComponent(selected.job_id)}/draft`,
        {
          method: "PATCH",
          body: JSON.stringify({ draft }),
        }
      );

      const updated = { ...selected, draft };

      setSelected(updated);
      setDrafts(current => {
        const exists = current.some(
          item => item.job_id === selected.job_id
        );

        const item = {
          job_id: selected.job_id,
          company: selected.company,
          title: selected.title,
          score: selected.score,
          draft,
        };

        return exists
          ? current.map(d =>
              d.job_id === selected.job_id ? item : d
            )
          : [item, ...current];
      });

      setMessage("Draft saved successfully.");
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function emailAction(kind) {
    const isTest = kind === "test";

    const confirmed = window.confirm(
      isTest
        ? "Test SMTP connection and authentication? No email will be sent."
        : "Send the current JobHunt digest to your configured recipient?"
    );

    if (!confirmed) return;

    setBusy(true);
    setMessage("");

    try {
      const result = await request(
        `/email/${isTest ? "test" : "send"}`,
        {
          method: "POST",
          body: JSON.stringify({ confirm: true }),
        }
      );

      setMessage(result.message || "Action completed.");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setBusy(false);
    }
  }

  const stats = dashboard?.stats || {};

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">J</div>
          <div>
            <strong>JobHunt</strong>
            <small>PERSONAL CAREER INTELLIGENCE</small>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>

        <NavButton
          active={page === "overview"}
          onClick={() => setPage("overview")}
        >
          ▦ Overview
        </NavButton>

        <NavButton
          active={page === "jobs"}
          onClick={() => setPage("jobs")}
        >
          ⌕ Opportunities
        </NavButton>

        <NavButton
          active={page === "student-sources"}
          onClick={() => { setPage("student-sources"); loadStudentReport(); }}
        >
          ◉ Student sources
        </NavButton>

        <NavButton
          active={page === "drafts"}
          onClick={() => {
            setPage("drafts");
            loadDrafts();
          }}
        >
          ▤ Draft review
        </NavButton>

        <NavButton
          active={page === "email"}
          onClick={() => setPage("email")}
        >
          ✉ Email centre
        </NavButton>

        <div className="sidebar-bottom">
          <span className="online-dot" />
          Local API connected
          <small>Personal workspace · Local only</small>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <div className="eyebrow">
              PERSONAL CAREER WORKSPACE
            </div>

            <h1>
              {page === "overview"
                ? "Overview"
                : page === "jobs"
                ? "Opportunities"
                : page === "drafts"
                ? "Draft review"
                : page === "student-sources"
                ? "Student sources"
                : "Email centre"}
            </h1>
          </div>

          <div className="top-actions">
            <button className="refresh" onClick={refreshAll}>↻ Refresh data</button>
            {onSignOut && <button className="secondary" onClick={onSignOut}>Sign out</button>}
          </div>
        </header>

        {message && (
          <div className="notice">
            <span>{message}</span>
            <button onClick={() => setMessage("")}>×</button>
          </div>
        )}

        {page === "overview" && (
          <>
            <section className="welcome">
              <div>
                <div className="eyebrow light">
                  YOUR JOB SEARCH, IN ONE PLACE
                </div>

                <h2>
                  Find the right opportunity.
                  <br />
                  Stay ahead of your career.
                </h2>

                <p>
                  Discoveries, AI screening and application
                  progress — together.
                </p>

                <button
                  className="primary"
                  onClick={() => setPage("jobs")}
                >
                  Explore opportunities →
                </button>
              </div>

              <div className="welcome-art">⌁</div>
            </section>

            <section className="stats-grid">
              <Stat
                title="Tracked opportunities"
                value={stats.tracked ?? "—"}
                icon="▤"
              />

              <Stat
                title="Eligible opportunities"
                value={stats.eligible ?? "—"}
                icon="✓"
              />

              <Stat
                title="High match scores"
                value={stats.high_match ?? "—"}
                icon="✦"
              />

              <Stat
                title="Applications sent"
                value={stats.applied ?? "—"}
                icon="↗"
              />
            </section>

            <section className="stats-grid">
              <Stat
                title="Email digests sent"
                value={stats.emailed ?? "—"}
                icon="✉"
              />

              <Stat
                title="Drafts available"
                value={drafts.length}
                icon="▤"
              />
            </section>

            <SectionHeading
              title="Recently tracked"
              description="Your latest discovered opportunities"
              action="View all →"
              onAction={() => setPage("jobs")}
            />

            <JobTable
              jobs={dashboard?.recent_jobs || []}
              onSelect={openJob}
              onStatus={changeStatus}
            />
          </>
        )}

        {page === "jobs" && (
          <>
            <SectionHeading
              title="Opportunity tracker"
              description="Search, filter and manage your discovered roles."
            />

            <div className="filters">
              <input
                placeholder="Search company, role or location..."
                value={search}
                onChange={e => setSearch(e.target.value)}
              />

              <select
                value={status}
                onChange={e => setStatus(e.target.value)}
              >
                <option value="">All application statuses</option>
                {STATUSES.map(s => (
                  <option key={s}>{s}</option>
                ))}
              </select>

              <select
                value={eligibility}
                onChange={e => setEligibility(e.target.value)}
              >
                <option value="">All eligibility</option>
                <option value="eligible">Eligible</option>
                <option value="unclear">Unclear</option>
                <option value="ineligible">Ineligible</option>
              </select>

              <select
                value={minScore}
                onChange={e => setMinScore(e.target.value)}
              >
                <option value="0">All scores</option>
                <option value="5">5+ score</option>
                <option value="7">7+ score</option>
                <option value="8">8+ score</option>
              </select>
            </div>

            <div className="section-heading">
              <span className="count-pill">
                {jobs.length} opportunities
              </span>
            </div>

            <JobTable
              jobs={jobs}
              onSelect={openJob}
              onStatus={changeStatus}
            />
          </>
        )}

        {page === "student-sources" && (
          <>
            <SectionHeading
              title="Official student opportunities"
              description="Internship, apprenticeship and student-programme links discovered from configured official organisation pages."
              action="Refresh report"
              onAction={loadStudentReport}
            />

            <div className="warning">
              These are discovered links, not confirmed open vacancies.
              Check the official notice for application dates, CSE eligibility,
              location, documents and current status before applying.
            </div>

            <div className="filters" style={{ marginTop: 16 }}>
              <input
                placeholder="Search organisation, opportunity or location..."
                value={studentSearch}
                onChange={e => setStudentSearch(e.target.value)}
              />
            </div>

            {studentReport?.available === false ? (
              <div className="empty">{studentReport.message}</div>
            ) : (
              <>
                <div className="stats-grid">
                  {Object.entries(studentReport?.summary || {}).map(([key, value]) => (
                    <Stat key={key} title={key.replaceAll("_", " ")} value={value} icon="•" />
                  ))}
                </div>
                <div className="section-heading">
                  <span className="count-pill">
                    {studentReport?.total ?? 0} deduplicated student links
                  </span>
                  <span className="muted">
                    Last check: {studentReport?.checked_at || "Not available"}
                  </span>
                </div>
                {!studentReport?.opportunities?.length ? (
                  <div className="empty">No student-related links in this report.</div>
                ) : (
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>ORGANISATION / LINK</th>
                          <th>TYPE</th>
                          <th>LOCATION</th>
                          <th>MONITOR STATUS</th>
                          <th>OFFICIAL SOURCE</th>
                        </tr>
                      </thead>
                      <tbody>
                        {studentReport.opportunities.map((item, index) => (
                          <tr key={item.organisation + item.lead_url + index}>
                            <td>
                              <strong>{item.organisation}</strong>
                              <small>{item.lead_title}</small>
                            </td>
                            <td>{item.opportunity_type}</td>
                            <td>{item.location || "—"}</td>
                            <td>{item.application_status}</td>
                            <td>
                              <a href={item.lead_url} target="_blank" rel="noreferrer">Open link ↗</a>
                              <small>{item.status}</small>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </>
            )}
          </>
        )}

        {page === "drafts" && (
          <>
            <SectionHeading
              title="AI draft review"
              description="Review and edit saved application drafts."
            />

            {drafts.length === 0 ? (
              <div className="empty">
                No saved drafts yet. Drafts are generated for
                shortlisted opportunities during the AI pipeline.
              </div>
            ) : (
              <div className="draft-list">
                {drafts.map(item => (
                  <article
                    className="draft-card"
                    key={item.job_id}
                  >
                    <div>
                      <h3>{item.title || "Untitled role"}</h3>
                      <p>{item.company || "Unknown company"}</p>
                      <span className="score">
                        Match: {item.score ?? "—"}
                      </span>
                    </div>

                    <button
                      className="secondary"
                      onClick={() => {
                        openJob(item);
                        setPage("jobs");
                      }}
                    >
                      Edit draft →
                    </button>
                  </article>
                ))}
              </div>
            )}
          </>
        )}

        {page === "email" && (
          <>
            <SectionHeading
              title="Email delivery"
              description="Preview your digest and manage email delivery."
            />

            <div className="email-card">
              <div className="email-icon">✉</div>

              <div>
                <h3>SMTP configuration</h3>

                <p>
                  {emailStatus?.configured
                    ? "SMTP credentials are present in your local environment."
                    : "SMTP is not fully configured. Check your local .env file."}
                </p>

                <span
                  className={
                    emailStatus?.configured
                      ? "status-good"
                      : "status-bad"
                  }
                >
                  {emailStatus?.configured
                    ? "● Configuration detected"
                    : "● Configuration incomplete"}
                </span>
              </div>
            </div>

            <div className="email-actions">
              <button
                className="secondary"
                onClick={() =>
                  window.open(
                    `${API}/email/preview`,
                    "_blank"
                  )
                }
              >
                Open digest preview ↗
              </button>

              <button
                className="secondary"
                disabled={!emailStatus?.configured || busy}
                onClick={() => emailAction("test")}
              >
                Test SMTP connection
              </button>

              <button
                className="primary"
                disabled={!emailStatus?.configured || busy}
                onClick={() => emailAction("send")}
              >
                Send current digest →
              </button>
            </div>

            <div className="warning">
              <strong>Important:</strong> SMTP test only verifies
              connection and authentication. Sending the digest
              sends a real email after confirmation. Job
              applications are never submitted automatically.
            </div>
          </>
        )}

        <footer>
          PWP JobHunt <span>•</span> Personal career intelligence
          <span>•</span> Local dashboard
        </footer>
      </main>

      {selected && (
        <div
          className="modal-backdrop"
          onClick={() => setSelected(null)}
        >
          <section
            className="detail-panel"
            onClick={e => e.stopPropagation()}
          >
            <button
              className="close"
              onClick={() => setSelected(null)}
            >
              ×
            </button>

            <div className="eyebrow">
              OPPORTUNITY DETAILS
            </div>

            <h2>{selected.title || "Untitled role"}</h2>

            <h3>{selected.company || "Company not listed"}</h3>

            <p className="muted">
              {selected.location || "Location not listed"}
            </p>

            <div className="detail-score">
              <strong>{selected.score ?? "—"}</strong>
              <span>AI match score / 10</span>
            </div>

            <p>
              <strong>Eligibility:</strong>{" "}
              {selected.eligibility || "Not assessed"}
            </p>

            <p>
              <strong>Reason:</strong>{" "}
              {selected.reason || "No screening explanation saved."}
            </p>

            <p>
              <strong>Opportunity type:</strong>{" "}
              {selected.opportunity_type || "Not specified"}
            </p>

            <label>Application status</label>

            <select
              value={
                selected.application_status ||
                (selected.applied ? "Applied" : "Not Applied")
              }
              onChange={e =>
                changeStatus(selected, e.target.value)
              }
            >
              {STATUSES.map(s => (
                <option key={s}>{s}</option>
              ))}
            </select>

            <section className="draft-editor">
              <h3>AI application draft</h3>

              <p className="muted">
                Edit the generated draft below. Save to preserve
                your changes in the local tracker.
              </p>

              <textarea
                rows={12}
                value={draftText}
                onChange={e => setDraftText(e.target.value)}
                placeholder={'{\n  "cover_letter": "Your draft...",\n  "email_subject": "Application for ..."\n}'}
              />

              <button
                className="primary"
                onClick={saveDraft}
              >
                Save draft
              </button>
            </section>

            {selected.url && (
              <a
                className="primary link-button"
                href={selected.url}
                target="_blank"
                rel="noreferrer"
              >
                Open original opportunity ↗
              </a>
            )}
          </section>
        </div>
      )}
    </div>
  );
}

function NavButton({ active, onClick, children }) {
  return (
    <button
      className={active ? "nav active" : "nav"}
      onClick={onClick}
    >
      {children}
    </button>
  );
}

function Stat({ title, value, icon }) {
  return (
    <article className="stat-card">
      <div className="stat-top">
        <span>{title}</span>
        <i>{icon}</i>
      </div>
      <strong>{value}</strong>
    </article>
  );
}

function SectionHeading({
  title,
  description,
  action,
  onAction,
}) {
  return (
    <section className="section-heading">
      <div>
        <h2>{title}</h2>
        {description && <p>{description}</p>}
      </div>

      {action && (
        <button className="text-button" onClick={onAction}>
          {action}
        </button>
      )}
    </section>
  );
}

function JobTable({ jobs, onSelect, onStatus }) {
  if (!jobs.length) {
    return (
      <div className="empty">
        No tracked opportunities found. Run your JobHunt
        pipeline to populate the tracker.
      </div>
    );
  }

  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>OPPORTUNITY</th>
            <th>LOCATION</th>
            <th>MATCH</th>
            <th>ELIGIBILITY</th>
            <th>STATUS</th>
          </tr>
        </thead>

        <tbody>
          {jobs.map(job => (
            <tr key={job.job_id}>
              <td>
                <button
                  className="job-name"
                  onClick={() => onSelect(job)}
                >
                  {job.title || "Untitled role"}
                </button>

                <small>{job.company || "Unknown company"}</small>
              </td>

              <td>{job.location || "—"}</td>

              <td>
                <span className="score">
                  {job.score ?? "—"}
                </span>
              </td>

              <td>
                <span
                  className={`eligibility ${job.eligibility || "unknown"}`}
                >
                  {job.eligibility || "Unknown"}
                </span>
              </td>

              <td>
                <select
                  className="status-select"
                  value={
                    job.application_status ||
                    (job.applied ? "Applied" : "Not Applied")
                  }
                  onChange={e =>
                    onStatus(job, e.target.value)
                  }
                >
                  {STATUSES.map(s => (
                    <option key={s}>{s}</option>
                  ))}
                </select>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}


function App() {
  const [auth, setAuth] = useState("checking");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    fetch("/api/auth/me")
      .then(async response => {
        if (!response.ok) return setAuth("signed-out");
        const data = await response.json();
        setAuth(data.auth_enabled === false ? "local-mode" : "signed-in");
      })
      .catch(() => setAuth("signed-out"));
  }, []);

  async function signIn(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const response = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Sign in failed.");
      setAuth("signed-in");
      setPassword("");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (auth === "checking") {
    return <div className="login-screen"><div className="login-card">Checking secure session…</div></div>;
  }
  if (auth === "signed-out") {
    return (
      <div className="login-screen">
        <form className="login-card" onSubmit={signIn}>
          <div className="brand-icon">J</div>
          <div className="eyebrow">PRIVATE WORKSPACE</div>
          <h1>Welcome back</h1>
          <p>Sign in to your personal JobHunt dashboard.</p>
          <label htmlFor="owner-email">Owner email</label>
          <input id="owner-email" type="email" autoComplete="username" required value={email} onChange={e => setEmail(e.target.value)} />
          <label htmlFor="owner-password">Password</label>
          <input id="owner-password" type="password" autoComplete="current-password" required value={password} onChange={e => setPassword(e.target.value)} />
          {error && <div className="login-error">{error}</div>}
          <button className="primary" disabled={busy}>{busy ? "Signing in…" : "Sign in securely"}</button>
        </form>
      </div>
    );
  }
  return <DashboardApp onSignOut={auth === "signed-in" ? async () => {
    await fetch("/api/auth/logout", { method: "POST" });
    setAuth("signed-out");
  } : undefined} />;
}

export default App;

