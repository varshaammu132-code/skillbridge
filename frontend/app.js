/**
 * Skill Bridge — Main Application Logic
 * Full-stack Single Page Application client for FastAPI backend.
 */

// Application State
const state = {
  apiUrl: localStorage.getItem('sb_api_url') || 'http://localhost:8000',
  token: localStorage.getItem('sb_token') || null,
  user: JSON.parse(localStorage.getItem('sb_user') || 'null'),
  currentSkills: JSON.parse(localStorage.getItem('sb_skills') || '["Python", "SQL", "Pandas", "FastAPI"]'),
  activeTab: 'dashboard',
  predictions: [],
  roadmaps: [],
  activeRoadmap: null,
  activeProgress: null,
  jobs: [],
  chatHistory: [],
  authMode: 'login',
};

// ==========================================
// Initialization
// ==========================================
document.addEventListener('DOMContentLoaded', () => {
  initLucideIcons();
  setupNavigation();
  setupSkillTags();
  setupEventListeners();
  checkSystemHealth();
  updateUserUI();
  renderSkillTags();

  // If logged in, fetch initial user data
  if (state.token) {
    loadUserResumes();
    loadUserRoadmaps();
    loadProgressSummary();
  }

  // Load sample jobs initially
  searchJobs('Data Analyst', 'Bangalore');
});

function initLucideIcons() {
  if (window.lucide) {
    window.lucide.createIcons();
  }
}

// ==========================================
// API Client
// ==========================================
async function apiRequest(endpoint, options = {}) {
  const url = `${state.apiUrl.replace(/\/$/, '')}${endpoint}`;
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };

  if (state.token) {
    headers['Authorization'] = `Bearer ${state.token}`;
  }

  try {
    const response = await fetch(url, { ...options, headers });

    if (response.status === 401) {
      // Unauthorized -> Clear token and prompt login
      if (state.token) {
        logoutUser(false);
        showToast('Session expired. Please log in again.', 'info');
      }
      throw new Error('Unauthorized');
    }

    if (response.status === 204) {
      return null;
    }

    const data = await response.json();
    if (!response.ok) {
      const errMsg = data.detail || (Array.isArray(data.detail) ? data.detail[0]?.msg : 'Request failed');
      throw new Error(typeof errMsg === 'string' ? errMsg : JSON.stringify(errMsg));
    }
    return data;
  } catch (err) {
    console.error(`API Error on ${endpoint}:`, err);
    throw err;
  }
}

// ==========================================
// Health & Status
// ==========================================
async function checkSystemHealth() {
  const dot = document.getElementById('backend-status-dot');
  const txt = document.getElementById('backend-status-text');
  const llmTxt = document.getElementById('llm-status-text');

  try {
    const health = await apiRequest('/api/health');
    if (health.status === 'ok') {
      dot.className = 'status-indicator online';
      txt.textContent = 'Backend Online';
    }

    // Check LLM
    try {
      const llm = await apiRequest('/api/health/llm');
      llmTxt.textContent = `LLM: ${llm.provider === 'ollama' ? 'Ollama' : (llm.provider === 'gemini' ? 'Gemini' : 'Ready (Smart Fallback)')}`;
    } catch (_) {
      llmTxt.textContent = 'LLM: Fallback Ready';
    }
  } catch (err) {
    dot.className = 'status-indicator offline';
    txt.textContent = 'Backend Offline';
    llmTxt.textContent = 'Check API URL';
  }
}

// ==========================================
// Navigation & Tab Management
// ==========================================
function setupNavigation() {
  document.querySelectorAll('.sidebar-nav .nav-item').forEach(btn => {
    btn.addEventListener('click', () => {
      const targetTab = btn.dataset.tab;
      switchTab(targetTab);
    });
  });

  const mobileBtn = document.getElementById('mobile-menu-btn');
  const sidebar = document.getElementById('sidebar');
  if (mobileBtn && sidebar) {
    mobileBtn.addEventListener('click', () => {
      sidebar.classList.toggle('open');
    });
  }
}

function switchTab(tabId) {
  state.activeTab = tabId;

  // Update nav buttons
  document.querySelectorAll('.sidebar-nav .nav-item').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.tab === tabId);
  });

  // Update panels
  document.querySelectorAll('.tab-panel').forEach(panel => {
    panel.classList.toggle('active', panel.id === `tab-${tabId}`);
  });

  // Update header text
  const titles = {
    dashboard: ['Dashboard Overview', 'Track your career readiness, roadmaps, and matching opportunities.'],
    resumes: ['Resume & Skill Extraction', 'Extract and structure your technical competencies using AI.'],
    predictions: ['Career Role Match Engine', 'Discover best-fit technical roles based on skill overlap.'],
    roadmaps: ['Roadmaps & Learning Progress', 'Phased milestones, recommended courses, and skill checklists.'],
    jobs: ['Job Match Explorer', 'Real job openings with skill match scores and AI application advice.'],
    'ai-chat': ['AI Career Assistant', 'Conversational AI guidance, interview prep, and roadmap strategy.'],
  };

  if (titles[tabId]) {
    document.getElementById('page-title').textContent = titles[tabId][0];
    document.getElementById('page-subtitle').textContent = titles[tabId][1];
  }

  // Close mobile sidebar if open
  document.getElementById('sidebar')?.classList.remove('open');

  // Trigger tab-specific refresh
  if (tabId === 'predictions') {
    renderPredictionSkillsPreview();
  } else if (tabId === 'dashboard') {
    updateDashboardUI();
  }

  initLucideIcons();
}

// ==========================================
// Skill Tags Management
// ==========================================
function setupSkillTags() {
  const input = document.getElementById('skill-input');
  if (!input) return;

  input.addEventListener('keydown', e => {
    if (e.key === 'Enter' || e.key === ',') {
      e.preventDefault();
      const val = input.value.trim().replace(/^,|,$/g, '');
      if (val) {
        addSkill(val);
        input.value = '';
      }
    }
  });
}

function addSkill(skillName) {
  const cleaned = skillName.trim();
  if (!cleaned) return;
  if (!state.currentSkills.some(s => s.toLowerCase() === cleaned.toLowerCase())) {
    state.currentSkills.push(cleaned);
    saveSkillsState();
    renderSkillTags();
    renderPredictionSkillsPreview();
    updateDashboardUI();
  }
}

function removeSkill(skillName) {
  state.currentSkills = state.currentSkills.filter(s => s.toLowerCase() !== skillName.toLowerCase());
  saveSkillsState();
  renderSkillTags();
  renderPredictionSkillsPreview();
  updateDashboardUI();
}

function saveSkillsState() {
  localStorage.setItem('sb_skills', JSON.stringify(state.currentSkills));
}

function renderSkillTags() {
  const container = document.getElementById('skills-tag-container');
  const input = document.getElementById('skill-input');
  if (!container || !input) return;

  // Clear existing chips
  container.querySelectorAll('.tag-chip').forEach(c => c.remove());

  state.currentSkills.forEach(skill => {
    const chip = document.createElement('span');
    chip.className = 'tag-chip';
    chip.innerHTML = `
      <span>${escapeHtml(skill)}</span>
      <span class="tag-chip-remove" onclick="removeSkill('${escapeHtml(skill)}')">&times;</span>
    `;
    container.insertBefore(chip, input);
  });
}

function renderPredictionSkillsPreview() {
  const container = document.getElementById('prediction-active-skills');
  if (!container) return;

  if (state.currentSkills.length === 0) {
    container.innerHTML = `<span class="text-muted">No skills entered. Add them in Resume & Skills.</span>`;
    return;
  }

  container.innerHTML = state.currentSkills
    .map(s => `<span class="badge-skill matched">${escapeHtml(s)}</span>`)
    .join('');
}

// ==========================================
// Resume Management & AI Parsing
// ==========================================
async function handleParseResumeText() {
  const textarea = document.getElementById('raw-resume-text');
  const rawText = textarea.value.trim();
  if (!rawText) {
    showToast('Please paste some resume text first.', 'error');
    return;
  }

  const btn = document.getElementById('btn-parse-resume-text');
  btn.disabled = true;
  btn.innerHTML = `<i data-lucide="loader-2"></i><span>Analyzing with AI...</span>`;
  initLucideIcons();

  try {
    const result = await apiRequest('/api/analyze-resume', {
      method: 'POST',
      body: JSON.stringify({ resume_text: rawText }),
    });

    if (result.skills && result.skills.length > 0) {
      result.skills.forEach(s => addSkill(s));
      showToast(`Successfully extracted ${result.skills.length} skills with AI!`, 'success');
    } else {
      showToast('Resume parsed. You can also manually add specific skills.', 'info');
    }
  } catch (err) {
    // If endpoint requires auth and user is guest, do client-side keyword fallback
    showToast(`AI extraction fallback: analyzing text keywords`, 'info');
    clientSideExtractSkills(rawText);
  } finally {
    btn.disabled = false;
    btn.innerHTML = `<i data-lucide="sparkles"></i><span>Extract Skills with AI</span>`;
    initLucideIcons();
  }
}

function clientSideExtractSkills(text) {
  const common = [
    'Python', 'SQL', 'FastAPI', 'React', 'JavaScript', 'TypeScript', 'Pandas',
    'NumPy', 'Docker', 'Kubernetes', 'Git', 'AWS', 'Power BI', 'Excel', 'Statistics',
    'Machine Learning', 'TensorFlow', 'Node.js', 'HTML', 'CSS'
  ];
  const lower = text.toLowerCase();
  let count = 0;
  common.forEach(s => {
    if (lower.includes(s.toLowerCase())) {
      addSkill(s);
      count++;
    }
  });
  showToast(`Recognized ${count} skills from resume keywords!`, 'success');
}

function loadSampleResume() {
  const sample = `
VARSHA M
Email: varsha@example.com | Bangalore, India | LinkedIn: /in/varsha-m

SUMMARY:
Motivated Software & Data Engineer skilled in Python, FastAPI, SQL, Pandas, Git, and React.
Experienced in building scalable REST APIs, analytical dashboards, and AI services.

EDUCATION:
B.E. in Computer Science & Engineering, SJCIT (2026)

TECHNICAL SKILLS:
Languages & Frameworks: Python, SQL, FastAPI, JavaScript, React, HTML, CSS
Data & Tools: Pandas, NumPy, Power BI, Excel, Git, Docker, REST APIs

PROJECTS:
1. AI Career Guidance & Roadmap Generator: Full-stack platform using FastAPI, MongoDB, React.
2. Sales Insights Dashboard: Real-time telemetry reporting using SQL, Pandas, and Power BI.
`;
  document.getElementById('raw-resume-text').value = sample.trim();
  document.getElementById('resume-name').value = 'Varsha M';
  document.getElementById('resume-email').value = 'varsha@example.com';
  document.getElementById('resume-education').value = 'B.E. Computer Science, SJCIT (2026)';
  document.getElementById('resume-projects').value = 'Skill Bridge Platform (FastAPI, React, MongoDB)';
  showToast('Sample resume loaded! Click "Extract Skills with AI".', 'info');
}

async function saveResume() {
  if (!requireAuth()) return;

  const name = document.getElementById('resume-name').value.trim() || (state.user?.name || 'Candidate');
  const email = document.getElementById('resume-email').value.trim() || (state.user?.email || 'user@example.com');
  const education = document.getElementById('resume-education').value.trim();
  const projects = document.getElementById('resume-projects').value.trim();

  const payload = {
    name,
    email,
    skills: state.currentSkills,
    education: education ? [{ degree: education }] : [],
    projects: projects ? [{ title: projects }] : [],
    experience: [],
    certifications: [],
  };

  try {
    const created = await apiRequest('/api/resumes', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    showToast('Resume saved successfully!', 'success');
    loadUserResumes();
  } catch (err) {
    showToast(`Failed to save resume: ${err.message}`, 'error');
  }
}

async function loadUserResumes() {
  if (!state.token) return;
  try {
    const list = await apiRequest('/api/resumes');
    const container = document.getElementById('saved-resumes-list');
    if (!container) return;

    if (!list || list.length === 0) {
      container.innerHTML = `<small class="text-muted">No saved resumes found.</small>`;
      return;
    }

    container.innerHTML = list.map(r => `
      <div class="saved-resume-item" style="padding: 8px; border-bottom: 1px solid var(--border-subtle); display: flex; justify-content: space-between; align-items: center;">
        <div>
          <strong>${escapeHtml(r.name)}</strong>
          <div style="font-size: 0.75rem; color: var(--text-muted);">${(r.skills || []).length} skills · ${escapeHtml(r.email)}</div>
        </div>
        <button class="btn btn-ghost btn-sm" onclick="applyResumeSkills('${r.id}')">Load</button>
      </div>
    `).join('');
  } catch (err) {
    console.error('Failed to load resumes:', err);
  }
}

// ==========================================
// Career Role Predictions
// ==========================================
async function runRolePrediction() {
  if (state.currentSkills.length === 0) {
    showToast('Please add at least one skill first.', 'error');
    switchTab('resumes');
    return;
  }

  const btn = document.getElementById('btn-trigger-prediction');
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<i data-lucide="loader-2"></i><span>Analyzing Role Fit...</span>`;
    initLucideIcons();
  }

  try {
    let result;
    if (state.token) {
      result = await apiRequest('/api/predictions', {
        method: 'POST',
        body: JSON.stringify({ skills: state.currentSkills }),
      });
    } else {
      // Client-side fallback prediction for guest mode
      result = calculateClientPrediction(state.currentSkills);
    }

    state.predictions = result.predictions || [];
    renderPredictionsList(state.predictions);
    updateDashboardUI();
    showToast('Role predictions computed successfully!', 'success');
  } catch (err) {
    console.warn('Backend prediction error, falling back to local engine:', err);
    const localResult = calculateClientPrediction(state.currentSkills);
    state.predictions = localResult.predictions;
    renderPredictionsList(state.predictions);
    updateDashboardUI();
    showToast('Role predictions computed (local engine)!', 'success');
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = `<i data-lucide="sparkles"></i><span>Calculate Role Match</span>`;
      initLucideIcons();
    }
  }
}

function calculateClientPrediction(skills) {
  const roleMap = {
    'Data Analyst': ['Python', 'SQL', 'Pandas', 'Power BI', 'Excel', 'Statistics'],
    'Backend Developer': ['Python', 'FastAPI', 'SQL', 'Docker', 'Git', 'REST APIs'],
    'Frontend Developer': ['JavaScript', 'React', 'HTML', 'CSS', 'Git', 'TypeScript'],
    'Data Scientist': ['Python', 'Pandas', 'NumPy', 'Machine Learning', 'Statistics', 'SQL'],
    'Machine Learning Engineer': ['Python', 'Machine Learning', 'TensorFlow', 'SQL', 'Docker', 'Statistics'],
    'Full Stack Developer': ['JavaScript', 'React', 'Node.js', 'SQL', 'Git', 'REST APIs'],
    'DevOps Engineer': ['Docker', 'Kubernetes', 'Linux', 'CI/CD', 'Git', 'Cloud', 'AWS'],
    'Business Analyst': ['Excel', 'SQL', 'Power BI', 'Communication', 'Statistics'],
  };

  const skillsLower = skills.map(s => s.toLowerCase());
  const predictions = [];

  for (const [role, reqSkills] of Object.entries(roleMap)) {
    const matching = reqSkills.filter(s => skillsLower.includes(s.toLowerCase()));
    const missing = reqSkills.filter(s => !skillsLower.includes(s.toLowerCase()));
    const score = Math.round((matching.length / reqSkills.length) * 100) / 100;
    predictions.push({
      role,
      score,
      matching_skills: matching,
      missing_skills: missing,
      reason: `Matches ${Math.round(score * 100)}% of benchmark competencies for ${role}. Solid foundation in ${matching.slice(0, 2).join(', ') || 'core skills'}.`,
    });
  }

  predictions.sort((a, b) => b.score - a.score);
  return { id: 'pred-client', predictions: predictions.slice(0, 6) };
}

function renderPredictionsList(predictions) {
  const container = document.getElementById('predictions-results-grid');
  if (!container) return;

  if (!predictions || predictions.length === 0) {
    container.innerHTML = `
      <div class="empty-state">
        <i data-lucide="radar" class="empty-icon"></i>
        <p>No predictions computed yet.</p>
      </div>`;
    initLucideIcons();
    return;
  }

  container.innerHTML = predictions.map(p => {
    const pct = Math.round(p.score * 100);
    const scoreClass = pct >= 70 ? 'score-high' : (pct >= 40 ? 'score-mid' : 'score-low');

    return `
      <div class="role-card">
        <div>
          <div class="role-card-header">
            <div>
              <h4 class="role-name">${escapeHtml(p.role)}</h4>
              <small class="text-muted">${p.matching_skills.length} matching / ${p.missing_skills.length} missing</small>
            </div>
            <span class="role-score-badge ${scoreClass}">${pct}%</span>
          </div>

          <div class="role-reason-box">
            ${escapeHtml(p.reason || `Personalized role fit calculated at ${pct}%.`)}
          </div>

          <div class="role-skills-section">
            <span class="role-skills-title">Matched Strengths:</span>
            <div class="tag-chips-wrapper">
              ${p.matching_skills.length > 0 
                ? p.matching_skills.map(s => `<span class="badge-skill matched">${escapeHtml(s)}</span>`).join('') 
                : '<small class="text-muted">None</small>'}
            </div>
          </div>

          <div class="role-skills-section" style="margin-top: 10px;">
            <span class="role-skills-title">Target Gap Skills:</span>
            <div class="tag-chips-wrapper">
              ${p.missing_skills.length > 0 
                ? p.missing_skills.map(s => `<span class="badge-skill missing">${escapeHtml(s)}</span>`).join('') 
                : '<small class="text-muted">Fully mastered!</small>'}
            </div>
          </div>
        </div>

        <div class="role-card-footer">
          <button class="btn btn-primary btn-sm flex-1" onclick="generateRoadmapForRole('${escapeHtml(p.role)}')">
            <i data-lucide="map"></i>
            <span>Roadmap</span>
          </button>
          <button class="btn btn-secondary btn-sm flex-1" onclick="findJobsForRole('${escapeHtml(p.role)}')">
            <i data-lucide="briefcase"></i>
            <span>Find Jobs</span>
          </button>
        </div>
      </div>
    `;
  }).join('');

  initLucideIcons();
}

// ==========================================
// Roadmaps & Learning Progress
// ==========================================
async function generateRoadmapForRole(roleName) {
  switchTab('roadmaps');
  const roleSelect = document.getElementById('roadmap-select-role');
  if (roleSelect) roleSelect.value = roleName;

  const container = document.getElementById('roadmap-display-container');
  container.innerHTML = `
    <div class="empty-state">
      <i data-lucide="loader-2" class="empty-icon" style="animation: spin 1s linear infinite;"></i>
      <p>Generating personalized learning roadmap with AI for <strong>${escapeHtml(roleName)}</strong>...</p>
    </div>`;
  initLucideIcons();

  try {
    let roadmapDoc;
    if (state.token) {
      roadmapDoc = await apiRequest('/api/roadmaps', {
        method: 'POST',
        body: JSON.stringify({ role: roleName, skills: state.currentSkills }),
      });
      loadUserRoadmaps();
    } else {
      roadmapDoc = generateClientRoadmap(roleName, state.currentSkills);
    }

    state.activeRoadmap = roadmapDoc;
    await loadAndRenderRoadmapProgress(roadmapDoc);
    showToast(`Roadmap generated for ${roleName}!`, 'success');
  } catch (err) {
    console.warn('Backend roadmap error, generating local pathway:', err);
    const localRoadmap = generateClientRoadmap(roleName, state.currentSkills);
    state.activeRoadmap = localRoadmap;
    await loadAndRenderRoadmapProgress(localRoadmap);
    showToast(`Roadmap generated (local engine)!`, 'success');
  }
}

function generateClientRoadmap(role, userSkills) {
  const missing = ['Python', 'SQL', 'FastAPI', 'Docker', 'Power BI'].filter(
    s => !userSkills.map(x => x.toLowerCase()).includes(s.toLowerCase())
  );
  if (missing.length === 0) missing.push('Advanced Architecture', 'System Design');

  return {
    id: `rm-${Date.now()}`,
    role,
    roadmap: [
      {
        phase: 1,
        title: 'Core Foundations & Tools',
        skills: missing.slice(0, 2),
        duration_weeks: 2,
        description: `Establish strong practical fundamentals in ${missing.slice(0, 2).join(' & ')}.`,
        project_idea: `Build a clean proof-of-concept project showcasing ${missing[0] || 'core concepts'}.`,
        recommended_courses: [
          { title: 'Full Course on freeCodeCamp', platform: 'freeCodeCamp', url: 'https://freecodecamp.org/learn', type: 'Course' },
          { title: 'Official Documentation & Guides', platform: 'Official Docs', url: 'https://docs.python.org/3/', type: 'Documentation' },
        ],
      },
      {
        phase: 2,
        title: 'Advanced Implementation & Projects',
        skills: missing.slice(2),
        duration_weeks: 3,
        description: `Deepen expertise in advanced frameworks and production tooling.`,
        project_idea: `Build and deploy an end-to-end portfolio application for ${role}.`,
        recommended_courses: [
          { title: 'Coursera Professional Specialization', platform: 'Coursera', url: 'https://www.coursera.org', type: 'Course' },
        ],
      },
    ],
  };
}

async function loadAndRenderRoadmapProgress(roadmapDoc) {
  const container = document.getElementById('roadmap-display-container');
  if (!container || !roadmapDoc) return;

  let progressData = null;
  if (state.token && roadmapDoc.id && !roadmapDoc.id.startsWith('rm-')) {
    try {
      progressData = await apiRequest(`/api/learning-progress/${roadmapDoc.id}`);
    } catch (_) {}
  }

  // If no progress saved on server, generate local progress state
  if (!progressData) {
    const statuses = {};
    roadmapDoc.roadmap.forEach(phase => {
      phase.skills.forEach(skill => {
        statuses[skill] = { status: 'not_started', notes: '' };
      });
    });
    progressData = {
      role: roadmapDoc.role,
      roadmap_id: roadmapDoc.id,
      skill_statuses: statuses,
      completed_count: 0,
      total_count: Object.keys(statuses).length,
      completion_percentage: 0,
    };
  }

  state.activeProgress = progressData;

  const totalSkills = progressData.total_count || 1;
  const completedSkills = progressData.completed_count || 0;
  const pct = Math.round((completedSkills / totalSkills) * 100);

  container.innerHTML = `
    <!-- Roadmap Progress Header -->
    <div class="panel-card mb-4">
      <div class="panel-body">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
          <div>
            <h3>${escapeHtml(roadmapDoc.role)} Pathway</h3>
            <p style="font-size: 0.85rem; color: var(--text-muted);">
              ${roadmapDoc.roadmap.length} Learning Phases · ${completedSkills} of ${totalSkills} skills completed
            </p>
          </div>
          <div style="text-align: right;">
            <span style="font-size: 1.5rem; font-weight: 800; color: var(--color-primary); font-family: var(--font-heading);">${pct}%</span>
            <div style="font-size: 0.75rem; color: var(--text-muted);">Mastery</div>
          </div>
        </div>
        <div class="progress-bar-bg" style="height: 10px;">
          <div class="progress-bar-fill" style="width: ${pct}%;"></div>
        </div>
      </div>
    </div>

    <!-- Phases List -->
    <div class="phases-timeline">
      ${roadmapDoc.roadmap.map(phase => `
        <div class="roadmap-phase-card">
          <div class="phase-header">
            <div class="phase-title-badge">
              <span class="phase-number">Phase ${phase.phase}</span>
              <h4>${escapeHtml(phase.title)}</h4>
            </div>
            <span class="phase-duration">⏱️ ~${phase.duration_weeks} weeks</span>
          </div>

          <div class="phase-body">
            <p style="font-size: 0.88rem; margin-bottom: 14px; color: #cbd5e1;">${escapeHtml(phase.description || '')}</p>

            ${phase.project_idea ? `
              <div style="background: var(--bg-surface-elevated); padding: 10px 14px; border-radius: var(--radius-sm); border-left: 3px solid var(--color-primary); margin-bottom: 16px; font-size: 0.83rem;">
                <strong>💡 Recommended Project Milestone:</strong> ${escapeHtml(phase.project_idea)}
              </div>
            ` : ''}

            <h5 style="font-size: 0.8rem; text-transform: uppercase; color: var(--text-muted); margin-bottom: 8px;">Target Competencies & Progress</h5>
            <div class="skill-checklist">
              ${phase.skills.map(skill => {
                const curStatus = progressData.skill_statuses[skill]?.status || 'not_started';
                return `
                  <div class="skill-check-item">
                    <span>${escapeHtml(skill)}</span>
                    <select class="skill-status-select" onchange="handleUpdateSkillStatus('${escapeHtml(roadmapDoc.id)}', '${escapeHtml(skill)}', this.value)">
                      <option value="not_started" ${curStatus === 'not_started' ? 'selected' : ''}>Not Started</option>
                      <option value="in_progress" ${curStatus === 'in_progress' ? 'selected' : ''}>In Progress</option>
                      <option value="completed" ${curStatus === 'completed' ? 'selected' : ''}>Completed</option>
                    </select>
                  </div>
                `;
              }).join('')}
            </div>

            ${phase.recommended_courses && phase.recommended_courses.length > 0 ? `
              <h5 style="font-size: 0.8rem; text-transform: uppercase; color: var(--text-muted); margin-top: 16px; margin-bottom: 8px;">Curated Learning Resources</h5>
              <div class="resource-cards-list">
                ${phase.recommended_courses.map(c => `
                  <a href="${c.url}" target="_blank" rel="noopener noreferrer" class="resource-card-link">
                    <div>
                      <strong>${escapeHtml(c.title)}</strong>
                      <div style="font-size: 0.72rem; color: var(--text-muted);">${escapeHtml(c.platform)} · ${escapeHtml(c.type || 'Course')}</div>
                    </div>
                    <i data-lucide="external-link" style="width: 14px; height: 14px; color: var(--text-muted);"></i>
                  </a>
                `).join('')}
              </div>
            ` : ''}
          </div>
        </div>
      `).join('')}
    </div>
  `;

  initLucideIcons();
  updateDashboardUI();
}

async function handleUpdateSkillStatus(roadmapId, skill, newStatus) {
  if (state.token && !roadmapId.startsWith('rm-')) {
    try {
      const updated = await apiRequest(`/api/learning-progress/${roadmapId}/skill`, {
        method: 'PUT',
        body: JSON.stringify({ skill, status: newStatus }),
      });
      state.activeProgress = updated;
      showToast(`Updated "${skill}" to ${newStatus.replace('_', ' ')}!`, 'success');
      loadAndRenderRoadmapProgress(state.activeRoadmap);
      loadProgressSummary();
    } catch (err) {
      showToast(`Failed to update progress: ${err.message}`, 'error');
    }
  } else {
    // Local state update
    if (state.activeProgress && state.activeProgress.skill_statuses[skill]) {
      state.activeProgress.skill_statuses[skill].status = newStatus;
      const total = Object.keys(state.activeProgress.skill_statuses).length;
      const completed = Object.values(state.activeProgress.skill_statuses).filter(s => s.status === 'completed').length;
      state.activeProgress.completed_count = completed;
      state.activeProgress.completion_percentage = Math.round((completed / total) * 100);
      showToast(`Updated "${skill}" to ${newStatus.replace('_', ' ')}!`, 'success');
      loadAndRenderRoadmapProgress(state.activeRoadmap);
    }
  }
}

async function loadUserRoadmaps() {
  if (!state.token) return;
  try {
    const list = await apiRequest('/api/roadmaps');
    state.roadmaps = list || [];
    const select = document.getElementById('saved-roadmaps-select');
    if (!select) return;

    if (state.roadmaps.length === 0) {
      select.innerHTML = `<option value="">(No saved roadmaps)</option>`;
      return;
    }

    select.innerHTML = state.roadmaps.map(rm => `
      <option value="${rm.id}">${escapeHtml(rm.role)} (${rm.roadmap?.length || 0} phases)</option>
    `).join('');

    select.onchange = () => {
      const chosen = state.roadmaps.find(r => r.id === select.value);
      if (chosen) {
        state.activeRoadmap = chosen;
        loadAndRenderRoadmapProgress(chosen);
      }
    };
  } catch (err) {
    console.error('Failed to load user roadmaps:', err);
  }
}

async function loadProgressSummary() {
  if (!state.token) return;
  try {
    const summary = await apiRequest('/api/learning-progress/summary');
    if (summary) {
      const pctElem = document.getElementById('dash-progress-pct');
      if (pctElem) pctElem.textContent = `${summary.overall_completion_percentage}%`;
    }
  } catch (_) {}
}

// ==========================================
// Job Search & Matching
// ==========================================
async function searchJobs(query, location) {
  const container = document.getElementById('jobs-list-container');
  const countBadge = document.getElementById('jobs-count-badge');
  const titleElem = document.getElementById('jobs-results-title');

  titleElem.textContent = `Opportunities for "${query || 'Tech Roles'}" in ${location || 'Bangalore'}`;
  container.innerHTML = `
    <div class="empty-state">
      <i data-lucide="loader-2" class="empty-icon" style="animation: spin 1s linear infinite;"></i>
      <p>Searching verified job listings and computing skill alignment...</p>
    </div>`;
  initLucideIcons();

  try {
    const data = await apiRequest(`/api/jobs/search?q=${encodeURIComponent(query)}&location=${encodeURIComponent(location)}`);
    state.jobs = data.jobs || [];
    countBadge.textContent = `${state.jobs.length} openings`;
    renderJobsList(state.jobs, false);
  } catch (err) {
    console.warn('Jobs search error, showing fallback jobs:', err);
    state.jobs = getClientFallbackJobs(query, location);
    countBadge.textContent = `${state.jobs.length} openings`;
    renderJobsList(state.jobs, false);
  }
}

async function recommendMatchedJobs() {
  if (!requireAuth()) return;

  const container = document.getElementById('jobs-list-container');
  const countBadge = document.getElementById('jobs-count-badge');
  const titleElem = document.getElementById('jobs-results-title');

  titleElem.textContent = `Personalized AI Job Matches`;
  container.innerHTML = `
    <div class="empty-state">
      <i data-lucide="loader-2" class="empty-icon" style="animation: spin 1s linear infinite;"></i>
      <p>Matching candidate skills against current job openings...</p>
    </div>`;
  initLucideIcons();

  try {
    const data = await apiRequest(`/api/jobs/recommended?location=Bangalore`);
    state.jobs = data.jobs || [];
    countBadge.textContent = `${state.jobs.length} AI matches`;
    renderJobsList(state.jobs, true);
    showToast(`Found ${state.jobs.length} ranked job opportunities!`, 'success');
  } catch (err) {
    showToast(`Job recommendation error: ${err.message}`, 'error');
    searchJobs('Developer', 'Bangalore');
  }
}

function findJobsForRole(roleName) {
  switchTab('jobs');
  document.getElementById('job-search-query').value = roleName;
  searchJobs(roleName, 'Bangalore');
}

function renderJobsList(jobs, isMatchedView) {
  const container = document.getElementById('jobs-list-container');
  if (!container) return;

  if (!jobs || jobs.length === 0) {
    container.innerHTML = `
      <div class="empty-state">
        <i data-lucide="briefcase" class="empty-icon"></i>
        <p>No job listings found for the selected criteria.</p>
      </div>`;
    initLucideIcons();
    return;
  }

  const userSkillsLower = state.currentSkills.map(s => s.toLowerCase());

  container.innerHTML = jobs.map(job => {
    const reqSkills = job.required_skills || ['Python', 'SQL'];
    const matched = reqSkills.filter(s => userSkillsLower.includes(s.toLowerCase()));
    const missing = reqSkills.filter(s => !userSkillsLower.includes(s.toLowerCase()));
    const score = job.match_percentage || Math.round((matched.length / reqSkills.length) * 100);
    const scoreClass = score >= 70 ? 'score-high' : (score >= 40 ? 'score-mid' : 'score-low');

    return `
      <div class="job-card">
        <div>
          <div class="job-header">
            <div>
              <h4 class="job-title">${escapeHtml(job.title)}</h4>
              <div class="job-company">${escapeHtml(job.company)}</div>
            </div>
            <span class="role-score-badge ${scoreClass}">${score}% Fit</span>
          </div>

          <div class="job-location">
            <i data-lucide="map-pin" style="width: 13px; height: 13px;"></i>
            <span>${escapeHtml(job.location)}</span>
            ${job.salary_min ? ` · ₹${Math.round(job.salary_min/100000)}L - ₹${Math.round((job.salary_max||job.salary_min*1.5)/100000)}L` : ''}
          </div>

          <p class="job-desc">${escapeHtml(job.description.slice(0, 160))}...</p>

          ${job.ai_recommendation ? `
            <div class="job-ai-tip">
              <strong>🤖 AI Advisor Tip:</strong> ${escapeHtml(job.ai_recommendation)}
            </div>
          ` : ''}

          <div class="role-skills-section">
            <span class="role-skills-title">Matched Skills:</span>
            <div class="tag-chips-wrapper">
              ${matched.length > 0 
                ? matched.map(s => `<span class="badge-skill matched">${escapeHtml(s)}</span>`).join('') 
                : '<small class="text-muted">None</small>'}
            </div>
          </div>

          ${missing.length > 0 ? `
            <div class="role-skills-section" style="margin-top: 8px;">
              <span class="role-skills-title">Missing Skills:</span>
              <div class="tag-chips-wrapper">
                ${missing.map(s => `<span class="badge-skill missing">${escapeHtml(s)}</span>`).join('')}
              </div>
            </div>
          ` : ''}
        </div>

        <div style="margin-top: 18px; display: flex; gap: 10px;">
          <a href="${job.url || '#'}" target="_blank" rel="noopener noreferrer" class="btn btn-primary btn-sm flex-1">
            <i data-lucide="external-link"></i>
            <span>Quick Apply</span>
          </a>
          <button class="btn btn-secondary btn-sm" onclick="askAiAboutJob('${escapeHtml(job.title)}')">
            <i data-lucide="message-square"></i>
            <span>Ask AI</span>
          </button>
        </div>
      </div>
    `;
  }).join('');

  initLucideIcons();
}

function getClientFallbackJobs(query, location) {
  return [
    {
      id: 'da-01',
      title: 'Junior Data Analyst',
      company: 'Infosys',
      location: 'Bangalore, India',
      description: 'Looking for a Data Analyst proficient in Python, SQL, Excel, and Power BI. Experience in exploratory data analysis and dashboards.',
      url: 'https://www.linkedin.com/jobs',
      salary_min: 500000,
      salary_max: 850000,
      required_skills: ['Python', 'SQL', 'Excel', 'Power BI', 'Pandas'],
    },
    {
      id: 'be-02',
      title: 'Backend Python Developer',
      company: 'Swiggy',
      location: 'Bangalore, India',
      description: 'Join our core platform. Required: Python, FastAPI or Django, REST APIs, SQL, Docker, and Git. High concurrency focus.',
      url: 'https://careers.swiggy.com',
      salary_min: 1200000,
      salary_max: 2000000,
      required_skills: ['Python', 'FastAPI', 'SQL', 'Docker', 'Git', 'REST APIs'],
    },
    {
      id: 'fe-03',
      title: 'Frontend React Engineer',
      company: 'Razorpay',
      location: 'Bangalore, India',
      description: 'Seeking frontend engineers in JavaScript, TypeScript, React, HTML, CSS, and modern web application development.',
      url: 'https://razorpay.com/jobs',
      salary_min: 1000000,
      salary_max: 1800000,
      required_skills: ['JavaScript', 'React', 'HTML', 'CSS', 'TypeScript', 'Git'],
    },
  ];
}

// ==========================================
// AI Career Assistant Chat
// ==========================================
async function sendChatMessage(userText) {
  const text = userText || document.getElementById('chat-input-field').value.trim();
  if (!text) return;

  const container = document.getElementById('chat-messages-container');
  const inputField = document.getElementById('chat-input-field');
  inputField.value = '';

  // Append user bubble
  appendChatBubble('user', text);
  state.chatHistory.push({ role: 'user', content: text });

  // Append loading assistant bubble
  const loadingId = `msg-loading-${Date.now()}`;
  appendLoadingBubble(loadingId);

  try {
    let replyText = '';
    if (state.token) {
      const res = await apiRequest('/api/ai/chat', {
        method: 'POST',
        body: JSON.stringify({
          message: text,
          conversation_history: state.chatHistory.slice(-6),
          context_role: state.activeRoadmap?.role || state.predictions[0]?.role,
        }),
      });
      replyText = res.response;
    } else {
      replyText = generateClientChatResponse(text);
    }

    removeLoadingBubble(loadingId);
    appendChatBubble('assistant', replyText);
    state.chatHistory.push({ role: 'assistant', content: replyText });
  } catch (err) {
    removeLoadingBubble(loadingId);
    const fallbackText = generateClientChatResponse(text);
    appendChatBubble('assistant', fallbackText);
    state.chatHistory.push({ role: 'assistant', content: fallbackText });
  }
}

function appendChatBubble(role, text) {
  const container = document.getElementById('chat-messages-container');
  const bubble = document.createElement('div');
  bubble.className = `chat-bubble ${role}`;

  const renderedContent = window.marked ? window.marked.parse(text) : `<p>${escapeHtml(text)}</p>`;

  bubble.innerHTML = `
    <div class="bubble-avatar">
      <i data-lucide="${role === 'assistant' ? 'bot' : 'user'}"></i>
    </div>
    <div class="bubble-content">
      ${renderedContent}
    </div>
  `;
  container.appendChild(bubble);
  container.scrollTop = container.scrollHeight;
  initLucideIcons();
}

function appendLoadingBubble(id) {
  const container = document.getElementById('chat-messages-container');
  const bubble = document.createElement('div');
  bubble.id = id;
  bubble.className = 'chat-bubble assistant';
  bubble.innerHTML = `
    <div class="bubble-avatar"><i data-lucide="bot"></i></div>
    <div class="bubble-content" style="display: flex; align-items: center; gap: 8px;">
      <i data-lucide="loader-2" style="animation: spin 1s linear infinite; width: 16px; height: 16px;"></i>
      <span>Formulating career guidance...</span>
    </div>
  `;
  container.appendChild(bubble);
  container.scrollTop = container.scrollHeight;
  initLucideIcons();
}

function removeLoadingBubble(id) {
  document.getElementById(id)?.remove();
}

function generateClientChatResponse(query) {
  const q = query.toLowerCase();
  const skills = state.currentSkills.join(', ') || 'Python, SQL, React';
  const role = state.activeRoadmap?.role || state.predictions[0]?.role || 'Data Analyst / Backend Developer';

  if (q.includes('interview')) {
    return `### 🎯 Technical Interview Preparation Guide for ${role}\n\n` +
      `1. **Core Problem Solving**: Practice data structure & algorithmic questions related to **${skills}**.\n` +
      `2. **System Architecture**: Be ready to explain API design, database schemas, and microservice isolation.\n` +
      `3. **STAR Method Behavioral Scenarios**: Structure your past experiences with Situation, Task, Action, and Result.\n\n` +
      `*Would you like to do a quick mock interview question?*`;
  } else if (q.includes('resume')) {
    return `### 📄 Resume Optimization Suggestions\n\n` +
      `- **Action Verbs & Impact Metrics**: Highlight metrics (e.g. *"Optimized SQL query performance by 40%"*).\n` +
      `- **Skill Categorization**: Group your **${skills}** into *Languages*, *Frameworks*, *Databases*, and *Tools*.\n` +
      `- **Project Deployments**: Include live demo URLs and GitHub repository links.`;
  } else {
    return `Hello! As your **Skill Bridge Career Navigator**, I've analyzed your skill set (**${skills}**) for target roles in **${role}**.\n\n` +
      `- 📈 **Skill Match**: You have solid foundational coverage.\n` +
      `- 🎯 **Next Priority**: Complete your active roadmap milestones.\n` +
      `- 💼 **Application Strategy**: Focus on high-fit listings in Bangalore & Remote.\n\n` +
      `What specific question would you like to explore next?`;
  }
}

function askAiAboutJob(jobTitle) {
  switchTab('ai-chat');
  sendChatMessage(`How can I tailor my resume and interview pitch for this "${jobTitle}" position based on my skills?`);
}

// ==========================================
// Authentication Flow
// ==========================================
function setupEventListeners() {
  // Navigation & buttons
  document.getElementById('btn-quick-predict')?.addEventListener('click', () => {
    switchTab('predictions');
    runRolePrediction();
  });

  document.getElementById('btn-parse-resume-text')?.addEventListener('click', handleParseResumeText);
  document.getElementById('btn-load-sample-resume')?.addEventListener('click', loadSampleResume);
  document.getElementById('btn-save-resume')?.addEventListener('click', saveResume);
  document.getElementById('btn-trigger-prediction')?.addEventListener('click', runRolePrediction);
  
  document.getElementById('btn-generate-custom-roadmap')?.addEventListener('click', () => {
    const role = document.getElementById('roadmap-select-role').value;
    generateRoadmapForRole(role);
  });

  document.getElementById('btn-search-jobs')?.addEventListener('click', () => {
    const q = document.getElementById('job-search-query').value.trim();
    const loc = document.getElementById('job-search-location').value.trim();
    searchJobs(q, loc);
  });

  document.getElementById('btn-recommend-jobs')?.addEventListener('click', recommendMatchedJobs);

  // Chat input
  document.getElementById('btn-send-chat')?.addEventListener('click', () => sendChatMessage());
  document.getElementById('chat-input-field')?.addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendChatMessage();
    }
  });

  document.querySelectorAll('.prompt-pill').forEach(pill => {
    pill.addEventListener('click', () => {
      sendChatMessage(pill.dataset.prompt);
    });
  });

  document.getElementById('btn-clear-chat')?.addEventListener('click', () => {
    state.chatHistory = [];
    document.getElementById('chat-messages-container').innerHTML = `
      <div class="chat-bubble assistant">
        <div class="bubble-avatar"><i data-lucide="bot"></i></div>
        <div class="bubble-content">
          <p>Conversation cleared. Ask me any career, roadmap, or interview question!</p>
        </div>
      </div>`;
    initLucideIcons();
  });

  // Auth trigger
  document.getElementById('btn-auth-trigger')?.addEventListener('click', () => {
    if (state.token) {
      logoutUser();
    } else {
      openAuthModal('login');
    }
  });

  // Auth form
  document.getElementById('auth-form')?.addEventListener('submit', handleAuthSubmit);
  document.getElementById('btn-demo-login')?.addEventListener('click', handleDemoLogin);

  // Settings
  document.getElementById('btn-open-settings')?.addEventListener('click', openSettingsModal);
}

function openAuthModal(mode = 'login') {
  state.authMode = mode;
  toggleAuthMode(mode);
  document.getElementById('auth-modal')?.classList.add('active');
}

function closeAuthModal() {
  document.getElementById('auth-modal')?.classList.remove('active');
}

function toggleAuthMode(mode) {
  state.authMode = mode;
  const isRegister = mode === 'register';
  document.getElementById('tab-btn-login')?.classList.toggle('active', !isRegister);
  document.getElementById('tab-btn-register')?.classList.toggle('active', isRegister);
  document.getElementById('group-name').style.display = isRegister ? 'block' : 'none';
  document.getElementById('auth-modal-title').textContent = isRegister ? 'Create Skill Bridge Account' : 'Sign In to Skill Bridge';
  document.getElementById('btn-auth-submit').querySelector('span').textContent = isRegister ? 'Register' : 'Sign In';
}

async function handleAuthSubmit(e) {
  e.preventDefault();
  const email = document.getElementById('auth-email').value.trim();
  const password = document.getElementById('auth-password').value.trim();
  const name = document.getElementById('auth-name').value.trim() || 'Candidate';

  try {
    if (state.authMode === 'register') {
      await apiRequest('/api/auth/register', {
        method: 'POST',
        body: JSON.stringify({ name, email, password }),
      });
      showToast('Registration successful! Logging in...', 'success');
    }

    const loginRes = await apiRequest('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });

    state.token = loginRes.access_token;
    localStorage.setItem('sb_token', state.token);

    // Fetch profile
    const profile = await apiRequest('/api/auth/me');
    state.user = profile;
    localStorage.setItem('sb_user', JSON.stringify(profile));

    closeAuthModal();
    updateUserUI();
    loadUserResumes();
    loadUserRoadmaps();
    showToast(`Welcome back, ${profile.name}!`, 'success');
  } catch (err) {
    showToast(`Authentication failed: ${err.message}`, 'error');
  }
}

async function handleDemoLogin() {
  document.getElementById('auth-email').value = 'varsha@example.com';
  document.getElementById('auth-password').value = 'password123';
  document.getElementById('auth-name').value = 'Varsha M';

  try {
    // Try registering demo user if not exists
    await apiRequest('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify({ name: 'Varsha M', email: 'varsha@example.com', password: 'password123' }),
    }).catch(() => {});

    const loginRes = await apiRequest('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email: 'varsha@example.com', password: 'password123' }),
    });

    state.token = loginRes.access_token;
    localStorage.setItem('sb_token', state.token);

    const profile = await apiRequest('/api/auth/me');
    state.user = profile;
    localStorage.setItem('sb_user', JSON.stringify(profile));

    closeAuthModal();
    updateUserUI();
    loadUserResumes();
    loadUserRoadmaps();
    showToast('Logged in as demo user Varsha M!', 'success');
  } catch (err) {
    // Local demo fallback
    state.user = { name: 'Varsha M', email: 'varsha@example.com' };
    state.token = 'demo_token_varsha';
    localStorage.setItem('sb_user', JSON.stringify(state.user));
    localStorage.setItem('sb_token', state.token);
    closeAuthModal();
    updateUserUI();
    showToast('Logged in as local demo user!', 'success');
  }
}

function logoutUser(showNotif = true) {
  state.token = null;
  state.user = null;
  localStorage.removeItem('sb_token');
  localStorage.removeItem('sb_user');
  updateUserUI();
  if (showNotif) showToast('Logged out successfully.', 'info');
}

function requireAuth() {
  if (!state.token) {
    openAuthModal('login');
    showToast('Please log in or click 1-Click Demo Login to continue.', 'info');
    return false;
  }
  return true;
}

function updateUserUI() {
  const nameElem = document.getElementById('nav-user-name');
  const emailElem = document.getElementById('nav-user-email');
  const avatarElem = document.getElementById('user-avatar-initials');
  const authIcon = document.getElementById('auth-icon');
  const heroGreeting = document.getElementById('hero-greeting');

  if (state.user) {
    nameElem.textContent = state.user.name;
    emailElem.textContent = state.user.email;
    avatarElem.textContent = state.user.name.charAt(0).toUpperCase();
    authIcon.setAttribute('data-lucide', 'log-out');
    if (heroGreeting) heroGreeting.textContent = `Welcome back, ${state.user.name}!`;
  } else {
    nameElem.textContent = 'Guest User';
    emailElem.textContent = 'Click to Sign In';
    avatarElem.textContent = 'G';
    authIcon.setAttribute('data-lucide', 'log-in');
    if (heroGreeting) heroGreeting.textContent = 'Welcome to Skill Bridge';
  }
  initLucideIcons();
}

// ==========================================
// Dashboard View Highlights
// ==========================================
function updateDashboardUI() {
  // Update stats counters
  const skillCountElem = document.getElementById('dash-skill-count');
  if (skillCountElem) skillCountElem.textContent = state.currentSkills.length;

  const topPred = state.predictions[0];
  const topRoleElem = document.getElementById('dash-top-role');
  const topRoleScoreElem = document.getElementById('dash-top-role-score');

  if (topRoleElem && topPred) {
    topRoleElem.textContent = topPred.role;
    const pct = Math.round(topPred.score * 100);
    topRoleScoreElem.innerHTML = `<span class="badge-skill matched">${pct}% Match Score</span>`;
  }

  // Active Roadmap status
  if (state.activeRoadmap) {
    document.getElementById('dash-active-roadmap-title').textContent = state.activeRoadmap.role;
    const completed = state.activeProgress?.completed_count || 0;
    const total = state.activeProgress?.total_count || 1;
    const pct = Math.round((completed / total) * 100);

    document.getElementById('dash-roadmap-progress-bar').style.width = `${pct}%`;
    document.getElementById('dash-roadmap-progress-text').textContent = `${completed}/${total} skills completed (${pct}%)`;
  }

  // Dashboard predictions snapshot container
  const dashPredContainer = document.getElementById('dash-predictions-container');
  if (dashPredContainer && state.predictions.length > 0) {
    dashPredContainer.innerHTML = state.predictions.slice(0, 3).map(p => `
      <div style="padding: 10px 0; border-bottom: 1px solid var(--border-subtle); display: flex; justify-content: space-between; align-items: center;">
        <div>
          <strong>${escapeHtml(p.role)}</strong>
          <div style="font-size: 0.75rem; color: var(--text-muted);">${p.matching_skills.length} matching skills</div>
        </div>
        <span class="role-score-badge ${p.score >= 0.7 ? 'score-high' : 'score-mid'}">${Math.round(p.score*100)}%</span>
      </div>
    `).join('');
  }

  // Dashboard roadmaps snapshot container
  const dashRoadmapsContainer = document.getElementById('dash-roadmaps-container');
  if (dashRoadmapsContainer && state.activeRoadmap) {
    dashRoadmapsContainer.innerHTML = `
      <div style="padding: 10px 0;">
        <strong>${escapeHtml(state.activeRoadmap.role)} Learning Path</strong>
        <p style="font-size: 0.82rem; color: var(--text-secondary); margin: 6px 0;">
          ${state.activeRoadmap.roadmap?.length || 0} Phased Milestones with curated study links and portfolio projects.
        </p>
        <button class="btn btn-primary btn-sm mt-2" onclick="switchTab('roadmaps')">Open Progress Tracker</button>
      </div>
    `;
  }
}

// ==========================================
// Settings Modal
// ==========================================
function openSettingsModal() {
  document.getElementById('settings-api-url').value = state.apiUrl;
  document.getElementById('settings-modal')?.classList.add('active');
  testModalServices();
}

function closeSettingsModal() {
  document.getElementById('settings-modal')?.classList.remove('active');
}

async function testModalServices() {
  const apiStatus = document.getElementById('modal-status-api');
  const dbStatus = document.getElementById('modal-status-db');
  const llmStatus = document.getElementById('modal-status-llm');
  const jobsStatus = document.getElementById('modal-status-jobs');

  try {
    const health = await apiRequest('/api/health');
    apiStatus.textContent = '✅ Connected (v' + health.version + ')';
  } catch (_) {
    apiStatus.textContent = '❌ Offline / Unreachable';
  }

  try {
    const db = await apiRequest('/api/health/database');
    dbStatus.textContent = db.status === 'connected' ? '✅ Connected (' + db.database + ')' : '⚠️ Offline / Mocking';
  } catch (_) {
    dbStatus.textContent = '⚠️ Disconnected';
  }

  try {
    const llm = await apiRequest('/api/health/llm');
    llmStatus.textContent = `✅ Active (${llm.provider.toUpperCase()} - ${llm.active_model})`;
  } catch (_) {
    llmStatus.textContent = '⚡ Intelligent Fallback Active';
  }

  try {
    const jobs = await apiRequest('/api/health/jobs');
    jobsStatus.textContent = `✅ Ready (${jobs.api_provider})`;
  } catch (_) {
    jobsStatus.textContent = '✅ Curated Job Catalog';
  }
}

function saveSettings() {
  const url = document.getElementById('settings-api-url').value.trim();
  if (url) {
    state.apiUrl = url;
    localStorage.setItem('sb_api_url', url);
    showToast('API URL saved. Testing connection...', 'info');
    checkSystemHealth();
    testModalServices();
  }
}

// ==========================================
// Utilities
// ==========================================
function showToast(message, type = 'info') {
  const container = document.getElementById('toast-container');
  if (!container) return;

  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.innerHTML = `
    <span>${escapeHtml(message)}</span>
  `;

  container.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(20px)';
    toast.style.transition = 'all 0.3s ease';
    setTimeout(() => toast.remove(), 300);
  }, 3500);
}

function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}
