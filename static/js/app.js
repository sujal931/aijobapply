/* ========================================================
   AutoApply AI — Dashboard Logic
   ======================================================== */

const API = '';

// --- State ---
let currentProfile = null;
let allApplications = [];
let currentFilter = 'all';

// ============================================================
//  INITIALIZATION
// ============================================================

document.addEventListener('DOMContentLoaded', () => {
  initTabs();
  initUpload();
  loadProfile();
  refreshStats();
  loadApplications();
});

// ============================================================
//  TAB NAVIGATION
// ============================================================

function initTabs() {
  document.querySelectorAll('.nav-tab').forEach(tab => {
    tab.addEventListener('click', () => {
      const target = tab.dataset.tab;

      document.querySelectorAll('.nav-tab').forEach(t => t.classList.remove('active'));
      document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));

      tab.classList.add('active');
      document.getElementById(`panel-${target}`).classList.add('active');

      // Lazy load data
      if (target === 'applications') loadApplications();
      if (target === 'report') loadReport();
    });
  });
}

// ============================================================
//  RESUME UPLOAD
// ============================================================

function initUpload() {
  const area = document.getElementById('uploadArea');
  const input = document.getElementById('resumeFileInput');

  area.addEventListener('dragover', (e) => {
    e.preventDefault();
    area.classList.add('drag-over');
  });

  area.addEventListener('dragleave', () => {
    area.classList.remove('drag-over');
  });

  area.addEventListener('drop', (e) => {
    e.preventDefault();
    area.classList.remove('drag-over');
    if (e.dataTransfer.files.length) {
      input.files = e.dataTransfer.files;
      uploadResume(e.dataTransfer.files[0]);
    }
  });

  input.addEventListener('change', () => {
    if (input.files.length) {
      uploadResume(input.files[0]);
    }
  });
}

async function uploadResume(file) {
  const statusEl = document.getElementById('uploadStatus');
  statusEl.innerHTML = '<span class="loading-spinner"></span> Parsing resume...';

  const formData = new FormData();
  formData.append('resume', file);

  try {
    const res = await fetch(`${API}/api/resume/upload`, { method: 'POST', body: formData });
    const data = await res.json();

    if (data.success) {
      currentProfile = data.profile;
      renderProfile(data.profile);
      statusEl.innerHTML = '<span style="color:var(--color-success)">✅ Resume parsed successfully!</span>';
      showToast('Resume uploaded and parsed!', 'success');
    } else {
      statusEl.innerHTML = `<span style="color:var(--color-danger)">❌ ${data.error}</span>`;
      showToast(data.error, 'error');
    }
  } catch (err) {
    statusEl.innerHTML = `<span style="color:var(--color-danger)">❌ Upload failed: ${err.message}</span>`;
    showToast('Upload failed', 'error');
  }
}

async function loadProfile() {
  try {
    const res = await fetch(`${API}/api/resume/profile`);
    if (res.ok) {
      const data = await res.json();
      currentProfile = data.profile;
      renderProfile(data.profile);
    }
  } catch (e) { /* No profile yet */ }
}

function renderProfile(profile) {
  const display = document.getElementById('profileDisplay');
  const badge = document.getElementById('profileBadge');
  const details = document.getElementById('profileDetails');

  badge.style.display = 'inline-flex';
  details.style.display = 'block';

  // Contact info grid
  const fields = [
    { label: 'Full Name', value: profile.full_name },
    { label: 'Email', value: profile.email, isEmail: true },
    { label: 'Phone', value: profile.phone },
    { label: 'LinkedIn', value: profile.linkedin, isLink: true },
    { label: 'GitHub', value: profile.github, isLink: true },
    { label: 'Portfolio', value: profile.portfolio, isLink: true },
  ];

  display.innerHTML = '<div class="profile-grid">' + fields.map(f => `
    <div class="profile-field">
      <div class="profile-field-label">${f.label}</div>
      <div class="profile-field-value">${
        f.isLink && f.value ? `<a href="${f.value}" target="_blank">${f.value}</a>` :
        f.isEmail && f.value ? `<a href="mailto:${f.value}">${f.value}</a>` :
        f.value || '<span style="color:var(--text-muted)">—</span>'
      }</div>
    </div>
  `).join('') + '</div>';

  // Skills
  const skillTags = document.getElementById('skillTags');
  skillTags.innerHTML = (profile.skills || []).map((s, i) =>
    `<span class="skill-tag" style="animation-delay:${i * 0.04}s">${s}</span>`
  ).join('') || '<span style="color:var(--text-muted)">No skills found</span>';

  // Technologies
  const techTags = document.getElementById('techTags');
  techTags.innerHTML = (profile.technologies || []).map((t, i) =>
    `<span class="skill-tag" style="animation-delay:${i * 0.04}s">${t}</span>`
  ).join('') || '<span style="color:var(--text-muted)">No technologies found</span>';

  // Experience
  const expList = document.getElementById('expList');
  expList.innerHTML = (profile.experience || []).map(e => `<li>${escapeHtml(e)}</li>`).join('')
    || '<li style="color:var(--text-muted)">No experience listed</li>';

  // Projects
  const projList = document.getElementById('projList');
  projList.innerHTML = (profile.projects || []).map(p => `<li>${escapeHtml(p)}</li>`).join('')
    || '<li style="color:var(--text-muted)">No projects listed</li>';

  // Education
  const eduList = document.getElementById('eduList');
  eduList.innerHTML = (profile.education || []).map(e => `<li>${escapeHtml(e)}</li>`).join('')
    || '<li style="color:var(--text-muted)">No education listed</li>';
}

// ============================================================
//  JOB ANALYSIS
// ============================================================

async function analyzeJob() {
  if (!currentProfile) {
    showToast('Upload a resume first!', 'warning');
    return;
  }

  const url = document.getElementById('jobUrlInput').value.trim();
  const text = document.getElementById('jobTextInput').value.trim();
  const source = url || text;

  if (!source) {
    showToast('Enter a job URL or paste a description', 'warning');
    return;
  }

  setLoading('analyzeBtn', 'analyzeBtnText', 'analyzeSpinner', true);
  setStatus('Analyzing...');

  try {
    const res = await fetch(`${API}/api/jobs/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ source }),
    });
    const data = await res.json();

    if (data.success) {
      renderAnalysisResult(data.result);
      showToast('Job analyzed successfully!', 'success');
      refreshStats();
    } else {
      showToast(data.error || 'Analysis failed', 'error');
    }
  } catch (err) {
    showToast(`Analysis failed: ${err.message}`, 'error');
  } finally {
    setLoading('analyzeBtn', 'analyzeBtnText', 'analyzeSpinner', false);
    setStatus('Ready');
  }
}

function renderAnalysisResult(result) {
  const container = document.getElementById('analysisResult');
  container.style.display = 'block';

  const job = result.job || {};
  const match = result.match || {};
  const score = match.match_score || 0;
  const label = match.label || 'Skip';

  // Score badge
  const scoreBadge = document.getElementById('resultScoreBadge');
  scoreBadge.textContent = `${score}/100 — ${label}`;
  scoreBadge.className = `score-badge ${getScoreClass(score)}`;

  // Job summary
  const grid = document.getElementById('jobSummaryGrid');
  const jobFields = [
    { label: 'Title', value: job.title },
    { label: 'Company', value: job.company },
    { label: 'Location', value: job.location },
    { label: 'Employment Type', value: job.employment_type },
    { label: 'Experience Level', value: job.experience_level },
    { label: 'Salary', value: job.salary },
    { label: 'Application Method', value: job.application_method },
    { label: 'Status', value: result.status },
  ];
  grid.innerHTML = jobFields.map(f => `
    <div class="profile-field">
      <div class="profile-field-label">${f.label}</div>
      <div class="profile-field-value">${f.value || '—'}</div>
    </div>
  `).join('');

  // Match breakdown
  const breakdown = document.getElementById('matchBreakdown');
  const dims = match.dimensions || {};
  const dimNames = { skill: 'Skills', experience: 'Experience', education: 'Education', project: 'Projects', technology: 'Technology' };
  const weights = { skill: 40, experience: 25, education: 15, project: 10, technology: 10 };

  breakdown.innerHTML = Object.entries(dims).map(([key, dim]) => {
    const s = dim.score || 0;
    const cls = s >= 75 ? 'high' : s >= 50 ? 'medium' : 'low';
    return `
      <div class="dimension-bar">
        <div class="dimension-bar-header">
          <span class="dimension-bar-label">${dimNames[key] || key} (${weights[key] || 0}%)</span>
          <span class="dimension-bar-score">${s}/100</span>
        </div>
        <div class="dimension-bar-track">
          <div class="dimension-bar-fill ${cls}" style="width:${s}%"></div>
        </div>
      </div>
    `;
  }).join('');

  breakdown.innerHTML += `
    <div style="margin-top:16px; padding:12px; background:var(--bg-glass); border-radius:var(--radius-md);">
      <div style="font-size:0.78rem; color:var(--text-muted); margin-bottom:4px;">Recommendation</div>
      <div style="font-size:1rem; font-weight:700; color:${match.recommendation === 'Apply' ? 'var(--color-success)' : 'var(--color-danger)'}">
        ${match.recommendation === 'Apply' ? '✅ Apply' : '⛔ Skip'}
      </div>
    </div>
  `;

  // Strengths & Gaps
  const sg = document.getElementById('strengthsGaps');
  const strengths = match.strengths || [];
  const gaps = match.gaps || [];

  sg.innerHTML = '';
  if (strengths.length) {
    sg.innerHTML += `<div style="margin-bottom:16px;">
      <div style="font-size:0.8rem; font-weight:600; color:var(--color-success); margin-bottom:8px;">💪 Strengths</div>
      <ul class="section-list">${strengths.map(s => `<li>${escapeHtml(s)}</li>`).join('')}</ul>
    </div>`;
  }
  if (gaps.length) {
    sg.innerHTML += `<div>
      <div style="font-size:0.8rem; font-weight:600; color:var(--color-warning); margin-bottom:8px;">⚠️ Gaps</div>
      <ul class="section-list">${gaps.map(g => `<li>${escapeHtml(g)}</li>`).join('')}</ul>
    </div>`;
  }

  // Email draft
  const emailPreview = document.getElementById('emailPreview');
  if (result.email_draft && result.email_draft.body) {
    emailPreview.textContent = `To: ${result.email_draft.recipient}\nSubject: ${result.email_draft.subject}\n\n${result.email_draft.body}`;
  } else {
    emailPreview.textContent = 'No recruiter email found. Email draft not generated.';
  }

  // Cover letter
  const coverPreview = document.getElementById('coverPreview');
  coverPreview.textContent = result.cover_letter || 'No cover letter generated (match score below threshold).';

  // Scroll into view
  container.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// ============================================================
//  JOB SCANNER
// ============================================================

async function scanJobs() {
  if (!currentProfile) {
    showToast('Upload a resume first!', 'warning');
    return;
  }

  const text = document.getElementById('scanUrlsInput').value.trim();
  if (!text) {
    showToast('Enter at least one URL', 'warning');
    return;
  }

  const urls = text.split('\n').map(u => u.trim()).filter(u => u);

  setLoading('scanBtn', 'scanBtnText', 'scanSpinner', true);
  setStatus('Scanning...');

  try {
    const res = await fetch(`${API}/api/jobs/scan`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ urls }),
    });
    const data = await res.json();

    if (data.success) {
      renderScanResults(data.result);
      showToast(`Scan complete! Found ${data.result.jobs_found} jobs, ${data.result.jobs_matched} matched.`, 'success');
      refreshStats();
      loadApplications();
    } else {
      showToast(data.error || 'Scan failed', 'error');
    }
  } catch (err) {
    showToast(`Scan failed: ${err.message}`, 'error');
  } finally {
    setLoading('scanBtn', 'scanBtnText', 'scanSpinner', false);
    setStatus('Ready');
  }
}

function renderScanResults(result) {
  const container = document.getElementById('scanResults');
  container.style.display = 'block';

  document.getElementById('scanCount').textContent =
    `${result.jobs_found} found · ${result.jobs_matched} matched`;

  const tbody = document.getElementById('scanTableBody');
  const rows = result.results || [];

  if (rows.length === 0) {
    tbody.innerHTML = `<tr><td colspan="5" style="text-align:center; color:var(--text-muted); padding:32px;">No matching jobs found</td></tr>`;
    return;
  }

  tbody.innerHTML = rows.map(r => `
    <tr>
      <td class="company-cell">${escapeHtml(r.company || '—')}</td>
      <td class="role-cell">${escapeHtml(r.role || '—')}</td>
      <td><span class="score-badge ${getScoreClass(r.score)}">${r.score}</span></td>
      <td>${escapeHtml(r.label || '—')}</td>
      <td>${r.url ? `<a href="${r.url}" target="_blank" style="color:var(--text-accent);font-size:0.78rem;">Open ↗</a>` : '—'}</td>
    </tr>
  `).join('');
}

// ============================================================
//  APPLICATIONS TRACKER
// ============================================================

async function loadApplications() {
  try {
    const res = await fetch(`${API}/api/applications`);
    const data = await res.json();
    allApplications = data.applications || [];
    renderApplications();
    updateAppBadge();
  } catch (e) { /* silent */ }
}

function renderApplications() {
  const filtered = currentFilter === 'all'
    ? allApplications
    : allApplications.filter(a => a.status === currentFilter);

  const tbody = document.getElementById('appsTableBody');
  const emptyState = document.getElementById('appsEmpty');
  const table = document.getElementById('appsTable');

  if (filtered.length === 0) {
    table.style.display = 'none';
    emptyState.style.display = 'block';
    return;
  }

  table.style.display = 'table';
  emptyState.style.display = 'none';

  tbody.innerHTML = filtered.map(app => `
    <tr>
      <td class="company-cell">${escapeHtml(app.company)}</td>
      <td class="role-cell">${escapeHtml(app.role)}</td>
      <td><span class="score-badge ${getScoreClass(app.match_score)}">${app.match_score}</span></td>
      <td>${escapeHtml(app.location || '—')}</td>
      <td><span class="status-badge ${getStatusClass(app.status)}">${app.status}</span></td>
      <td style="font-size:0.78rem; color:var(--text-secondary)">${formatDate(app.application_date)}</td>
      <td>
        <div class="action-row">
          <button class="btn btn-ghost btn-sm" onclick="viewAppDetails(${app.id})" title="View Details">👁</button>
          <button class="btn btn-ghost btn-sm" onclick="viewDrafts(${app.id})" title="View Drafts">📝</button>
          ${app.status !== 'Applied' ? `<button class="btn btn-success btn-sm" onclick="markApplied(${app.id})" title="Mark Applied">✅</button>` : ''}
          <button class="btn btn-ghost btn-sm" onclick="deleteApp(${app.id})" title="Delete">🗑</button>
        </div>
      </td>
    </tr>
  `).join('');
}

function filterApps(filter, chip) {
  currentFilter = filter;
  document.querySelectorAll('.filter-chip').forEach(c => c.classList.remove('active'));
  chip.classList.add('active');
  renderApplications();
}

function updateAppBadge() {
  const badge = document.getElementById('appsBadge');
  const pending = allApplications.filter(a => a.status === 'Draft Ready' || a.status === 'Pending Review').length;
  if (pending > 0) {
    badge.textContent = pending;
    badge.style.display = 'flex';
  } else {
    badge.style.display = 'none';
  }
}

async function viewAppDetails(id) {
  try {
    const res = await fetch(`${API}/api/applications/${id}`);
    const data = await res.json();
    const app = data.application;

    let jobData = app.job_data || {};
    if (typeof jobData === 'string') {
      try { jobData = JSON.parse(jobData); } catch(e) { jobData = {}; }
    }

    const fields = [
      { label: 'Company', value: app.company },
      { label: 'Role', value: app.role },
      { label: 'Score', value: `${app.match_score}/100 (${app.match_label || ''})` },
      { label: 'Location', value: app.location },
      { label: 'Status', value: app.status },
      { label: 'Application Method', value: app.application_method },
      { label: 'Date', value: formatDate(app.application_date) },
    ];

    if (jobData.required_skills) {
      fields.push({ label: 'Required Skills', value: jobData.required_skills.join(', ') });
    }
    if (jobData.preferred_skills) {
      fields.push({ label: 'Preferred Skills', value: jobData.preferred_skills.join(', ') });
    }

    showModal(
      `${app.company} — ${app.role}`,
      `<div class="profile-grid">${fields.map(f => `
        <div class="profile-field">
          <div class="profile-field-label">${f.label}</div>
          <div class="profile-field-value">${escapeHtml(f.value || '—')}</div>
        </div>
      `).join('')}</div>`,
      `<button class="btn btn-secondary btn-sm" onclick="hideModal()">Close</button>`
    );
  } catch (e) {
    showToast('Failed to load details', 'error');
  }
}

async function viewDrafts(id) {
  try {
    const res = await fetch(`${API}/api/applications/${id}/draft`);
    const data = await res.json();

    let emailHtml = '<p style="color:var(--text-muted)">No email draft available.</p>';
    if (data.email_draft) {
      const draft = typeof data.email_draft === 'string' ? JSON.parse(data.email_draft) : data.email_draft;
      if (draft && draft.body) {
        emailHtml = `
          <div style="margin-bottom:8px; font-size:0.8rem; color:var(--text-muted);">To: ${escapeHtml(draft.recipient || '')}</div>
          <div style="margin-bottom:8px; font-size:0.8rem; color:var(--text-muted);">Subject: ${escapeHtml(draft.subject || '')}</div>
          <div class="content-preview" id="modalEmail">${escapeHtml(draft.body)}</div>
          <button class="btn btn-ghost btn-sm" style="margin-top:8px" onclick="copyContent('modalEmail')">📋 Copy Email</button>
        `;
      }
    }

    let coverHtml = '<p style="color:var(--text-muted)">No cover letter available.</p>';
    if (data.cover_letter) {
      coverHtml = `
        <div class="content-preview" id="modalCover">${escapeHtml(data.cover_letter)}</div>
        <button class="btn btn-ghost btn-sm" style="margin-top:8px" onclick="copyContent('modalCover')">📋 Copy Cover Letter</button>
      `;
    }

    showModal(
      'Application Drafts',
      `<h3 style="font-size:0.9rem; margin-bottom:12px; color:var(--text-accent);">✉️ Email Draft</h3>
       ${emailHtml}
       <hr style="border:none; border-top:1px solid var(--border-subtle); margin:20px 0;">
       <h3 style="font-size:0.9rem; margin-bottom:12px; color:var(--text-accent);">📝 Cover Letter</h3>
       ${coverHtml}`,
      `<button class="btn btn-secondary btn-sm" onclick="hideModal()">Close</button>`
    );
  } catch (e) {
    showToast('Failed to load drafts', 'error');
  }
}

async function markApplied(id) {
  try {
    await fetch(`${API}/api/applications/${id}/status`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status: 'Applied' }),
    });
    showToast('Marked as applied!', 'success');
    loadApplications();
    refreshStats();
  } catch (e) {
    showToast('Failed to update status', 'error');
  }
}

async function deleteApp(id) {
  if (!confirm('Delete this application?')) return;
  try {
    await fetch(`${API}/api/applications/${id}`, { method: 'DELETE' });
    showToast('Application deleted', 'info');
    loadApplications();
    refreshStats();
  } catch (e) {
    showToast('Failed to delete', 'error');
  }
}

// ============================================================
//  DAILY REPORT
// ============================================================

async function loadReport() {
  try {
    const res = await fetch(`${API}/api/report/daily`);
    const data = await res.json();
    renderReport(data.report);
  } catch (e) {
    showToast('Failed to load report', 'error');
  }
}

function renderReport(report) {
  const content = document.getElementById('reportContent');
  const s = report.summary || {};

  content.innerHTML = `
    <div class="stats-grid">
      <div class="stat-card accent">
        <div class="stat-label">Total Jobs</div>
        <div class="stat-value">${s.total_jobs_found || 0}</div>
      </div>
      <div class="stat-card success">
        <div class="stat-label">Strong Matches</div>
        <div class="stat-value">${s.strong_matches || 0}</div>
      </div>
      <div class="stat-card purple">
        <div class="stat-label">Draft Emails</div>
        <div class="stat-value">${s.draft_emails_created || 0}</div>
      </div>
      <div class="stat-card warning">
        <div class="stat-label">Pending Approval</div>
        <div class="stat-value">${s.applications_pending_approval || 0}</div>
      </div>
      <div class="stat-card info">
        <div class="stat-label">Avg Score</div>
        <div class="stat-value">${s.average_match_score || 0}</div>
      </div>
      <div class="stat-card danger">
        <div class="stat-label">Forms Prepared</div>
        <div class="stat-value">${s.forms_prepared || 0}</div>
      </div>
    </div>

    <div class="grid-2" style="margin-top:16px;">
      <div style="padding:16px; background:var(--bg-glass); border:1px solid var(--border-subtle); border-radius:var(--radius-md);">
        <div style="font-size:0.78rem; font-weight:600; color:var(--text-muted); margin-bottom:12px; text-transform:uppercase; letter-spacing:0.08em;">Score Distribution</div>
        ${renderDistributionBars(report.score_distribution || {})}
      </div>
      <div style="padding:16px; background:var(--bg-glass); border:1px solid var(--border-subtle); border-radius:var(--radius-md);">
        <div style="font-size:0.78rem; font-weight:600; color:var(--text-muted); margin-bottom:12px; text-transform:uppercase; letter-spacing:0.08em;">Status Breakdown</div>
        ${renderStatusBreakdown(report.status_breakdown || {})}
      </div>
    </div>
  `;

  // Top opportunities
  const opps = report.top_opportunities || [];
  const oppsCard = document.getElementById('topOppsCard');
  if (opps.length) {
    oppsCard.style.display = 'block';
    document.getElementById('topOppsBody').innerHTML = opps.map((o, i) => `
      <tr>
        <td style="font-weight:600; color:var(--text-muted);">${i + 1}</td>
        <td class="company-cell">${escapeHtml(o.company)}</td>
        <td class="role-cell">${escapeHtml(o.role)}</td>
        <td><span class="score-badge ${getScoreClass(o.match_score)}">${o.match_score}</span></td>
        <td>${escapeHtml(o.match_label || '—')}</td>
        <td><span class="status-badge ${getStatusClass(o.status)}">${o.status}</span></td>
      </tr>
    `).join('');
  } else {
    oppsCard.style.display = 'none';
  }
}

function renderDistributionBars(dist) {
  const total = Object.values(dist).reduce((a, b) => a + b, 0) || 1;
  const items = [
    { label: 'Excellent (90-100)', value: dist.excellent_90_100 || 0, color: 'var(--score-excellent)' },
    { label: 'Strong (80-89)', value: dist.strong_80_89 || 0, color: 'var(--score-strong)' },
    { label: 'Good (70-79)', value: dist.good_70_79 || 0, color: 'var(--score-good)' },
    { label: 'Below 70', value: dist.below_70 || 0, color: 'var(--score-skip)' },
  ];

  return items.map(i => `
    <div style="margin-bottom:10px;">
      <div style="display:flex; justify-content:space-between; font-size:0.78rem; margin-bottom:4px;">
        <span style="color:var(--text-secondary)">${i.label}</span>
        <span style="color:var(--text-primary); font-weight:600;">${i.value}</span>
      </div>
      <div class="progress-bar">
        <div class="progress-bar-fill" style="width:${(i.value / total) * 100}%; background:${i.color};"></div>
      </div>
    </div>
  `).join('');
}

function renderStatusBreakdown(statuses) {
  const entries = Object.entries(statuses);
  if (entries.length === 0) return '<p style="color:var(--text-muted);font-size:0.85rem;">No data yet</p>';
  return entries.map(([status, count]) => `
    <div style="display:flex; justify-content:space-between; align-items:center; padding:8px 0; border-bottom:1px solid var(--border-subtle);">
      <span class="status-badge ${getStatusClass(status)}">${status}</span>
      <span style="font-weight:700; color:var(--text-primary);">${count}</span>
    </div>
  `).join('');
}

// ============================================================
//  STATS
// ============================================================

async function refreshStats() {
  try {
    const res = await fetch(`${API}/api/report/stats`);
    const data = await res.json();
    const s = data.stats || {};

    document.getElementById('statTotal').textContent = s.total_applications || 0;
    document.getElementById('statStrong').textContent = s.strong_matches || 0;
    document.getElementById('statAvg').textContent = s.average_score || 0;
    document.getElementById('statApplied').textContent = (s.by_status || {}).Applied || 0;
    document.getElementById('statDrafts').textContent = (s.by_status || {})['Draft Ready'] || 0;
    document.getElementById('statPending').textContent = (s.by_status || {})['Pending Review'] || 0;
  } catch (e) { /* silent */ }
}

// ============================================================
//  MODAL
// ============================================================

function showModal(title, body, footer) {
  document.getElementById('modalTitle').textContent = title;
  document.getElementById('modalBody').innerHTML = body;
  document.getElementById('modalFooter').innerHTML = footer || '';
  document.getElementById('modal').style.display = 'flex';
  document.body.style.overflow = 'hidden';
}

function hideModal() {
  document.getElementById('modal').style.display = 'none';
  document.body.style.overflow = '';
}

function closeModal(e) {
  if (e.target === document.getElementById('modal')) hideModal();
}

// ============================================================
//  TOAST NOTIFICATIONS
// ============================================================

function showToast(message, type = 'info') {
  const container = document.getElementById('toastContainer');
  const icons = { success: '✅', error: '❌', warning: '⚠️', info: 'ℹ️' };

  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.innerHTML = `<span>${icons[type] || 'ℹ️'}</span><span>${escapeHtml(message)}</span>`;

  container.appendChild(toast);
  setTimeout(() => toast.remove(), 4000);
}

// ============================================================
//  UTILITIES
// ============================================================

function setLoading(btnId, textId, spinnerId, loading) {
  const btn = document.getElementById(btnId);
  const text = document.getElementById(textId);
  const spinner = document.getElementById(spinnerId);

  btn.disabled = loading;
  text.style.display = loading ? 'none' : 'inline';
  spinner.style.display = loading ? 'inline-block' : 'none';
}

function setStatus(text) {
  document.getElementById('statusText').textContent = text;
}

function getScoreClass(score) {
  if (score >= 90) return 'excellent';
  if (score >= 80) return 'strong';
  if (score >= 70) return 'good';
  if (score >= 60) return 'possible';
  return 'skip';
}

function getStatusClass(status) {
  const map = {
    'Analyzed': 'analyzed',
    'Draft Ready': 'draft-ready',
    'Form Filled': 'form-filled',
    'Pending Review': 'pending-review',
    'Applied': 'applied',
    'Rejected': 'rejected',
    'Skipped': 'skipped',
  };
  return map[status] || 'analyzed';
}

function formatDate(isoStr) {
  if (!isoStr) return '—';
  const d = new Date(isoStr);
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

function escapeHtml(text) {
  if (!text) return '';
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

function copyContent(elementId) {
  const el = document.getElementById(elementId);
  if (!el) return;

  const text = el.textContent || el.innerText;
  navigator.clipboard.writeText(text).then(() => {
    showToast('Copied to clipboard!', 'success');
  }).catch(() => {
    // Fallback
    const textarea = document.createElement('textarea');
    textarea.value = text;
    document.body.appendChild(textarea);
    textarea.select();
    document.execCommand('copy');
    document.body.removeChild(textarea);
    showToast('Copied to clipboard!', 'success');
  });
}
