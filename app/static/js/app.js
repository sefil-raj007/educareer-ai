const TAB_META = {
  dashboard: {
    title: "Executive Dashboard",
    subtitle: "Unified institutional telemetry, ML model benchmarks, and student career readiness",
  },
  admissions: {
    title: "AI Admission Assistant",
    subtitle: "ML admission probability prediction, scholarship matching, and 24/7 AI counseling",
  },
  students: {
    title: "Smart Student Management",
    subtitle: "Searchable academic profiles, attendance tracking, and risk stratification",
  },
  performance: {
    title: "Student Performance Prediction",
    subtitle: "GradientBoosting GPA forecasting, risk classification, and early intervention plans",
  },
  resume: {
    title: "AI Resume Analyzer",
    subtitle: "PDF/DOCX parsing, TF-IDF job alignment, ATS audit, and skill-gap diagnostics",
  },
  career: {
    title: "Career Recommendation Engine",
    subtitle: "Multi-factor role matching based on skills, academic GPA, projects, and interests",
  },
  learning: {
    title: "Personalized Learning Path Generator",
    subtitle: "Adaptive week-by-week upskilling roadmaps with persisted milestone tracking",
  },
  interview: {
    title: "AI Interview Preparation Assistant",
    subtitle: "Role-specific technical & behavioral mock interviews with automated rubric scoring",
  },
};

let charts = {};

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function destroyChart(key) {
  if (charts[key]) {
    charts[key].destroy();
    delete charts[key];
  }
}

function riskBadgeClass(risk) {
  if (risk === "On Track") return "badge-risk-low";
  if (risk === "Moderate Risk") return "badge-risk-med";
  return "badge-risk-high";
}

async function apiJson(url, options = {}) {
  const res = await fetch(url, options);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Request failed");
  }
  return res.json();
}

function switchTab(tabName) {
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.tab === tabName);
  });
  document.querySelectorAll(".tab-panel").forEach((panel) => {
    panel.classList.toggle("hidden", panel.id !== `tab-${tabName}`);
  });
  const meta = TAB_META[tabName] || TAB_META.dashboard;
  document.getElementById("page-title").textContent = meta.title;
  document.getElementById("page-subtitle").textContent = meta.subtitle;

  if (tabName === "dashboard") loadDashboard();
  if (tabName === "admissions") loadAdmissionInquiries();
  if (tabName === "students") loadStudents();
  if (tabName === "performance") {
    loadFeatureImportanceChart();
  }
  if (tabName === "resume") loadResumeHistory();
  if (tabName === "learning") loadLearningPaths();
  if (tabName === "interview") {
    loadInterviewHistory();
    if (!document.getElementById("int-question-text").textContent.trim()) {
      fetchInterviewQuestion();
    }
  }
}

// ---------------- DASHBOARD ----------------
async function loadDashboard() {
  const data = await apiJson("/api/dashboard");
  const k = data.kpis;
  document.getElementById("llm-mode-badge").textContent =
    data.llm_mode === "offline" ? "Local ML + NLP" : data.llm_mode.toUpperCase();

  const kpiCards = [
    { label: "Total Managed Students", value: k.total_students, sub: `Avg Attendance ${k.avg_attendance}%`, accent: "from-blue-600 to-indigo-600" },
    { label: "Institutional Avg GPA", value: `${k.avg_gpa} / 10`, sub: `${k.high_risk_students} High-Risk Flagged`, accent: "from-teal-500 to-emerald-600" },
    { label: "Admissions Evaluated", value: k.admissions_evaluated, sub: `${k.resumes_analyzed} Resumes Audited`, accent: "from-sky-500 to-cyan-600" },
    { label: "Career & Prep Activity", value: k.learning_paths + k.interview_sessions, sub: `${k.learning_paths} Roadmaps • ${k.interview_sessions} Interviews`, accent: "from-violet-500 to-purple-600" },
  ];

  document.getElementById("kpi-grid").innerHTML = kpiCards
    .map(
      (c) => `
      <div class="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
        <div class="flex items-center justify-between mb-2">
          <span class="text-xs font-semibold text-slate-500">${c.label}</span>
          <span class="w-2.5 h-2.5 rounded-full bg-gradient-to-r ${c.accent}"></span>
        </div>
        <div class="text-2xl font-extrabold text-slate-900">${c.value}</div>
        <div class="text-xs text-slate-500 mt-1">${c.sub}</div>
      </div>`
    )
    .join("");

  // Department Chart
  destroyChart("dept");
  const deptCtx = document.getElementById("deptChart");
  charts.dept = new Chart(deptCtx, {
    type: "bar",
    data: {
      labels: data.department_breakdown.map((d) => d.department),
      datasets: [
        {
          label: "Student Count",
          data: data.department_breakdown.map((d) => d.count),
          backgroundColor: "rgba(37, 99, 235, 0.85)",
          borderRadius: 8,
          yAxisID: "y",
        },
        {
          label: "Avg GPA",
          data: data.department_breakdown.map((d) => d.avg_gpa),
          type: "line",
          borderColor: "#0d9488",
          backgroundColor: "#0d9488",
          tension: 0.35,
          yAxisID: "y1",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: { beginAtZero: true, title: { display: true, text: "Students" } },
        y1: { position: "right", min: 5, max: 10, grid: { drawOnChartArea: false }, title: { display: true, text: "Avg GPA" } },
      },
    },
  });

  // Risk Doughnut
  destroyChart("risk");
  const riskCtx = document.getElementById("riskChart");
  const riskMap = Object.fromEntries(data.risk_distribution.map((r) => [r.risk_level, r.count]));
  charts.risk = new Chart(riskCtx, {
    type: "doughnut",
    data: {
      labels: ["On Track", "Moderate Risk", "High Risk"],
      datasets: [
        {
          data: [riskMap["On Track"] || 0, riskMap["Moderate Risk"] || 0, riskMap["High Risk"] || 0],
          backgroundColor: ["#10b981", "#f59e0b", "#ef4444"],
          borderWidth: 0,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "66%",
      plugins: { legend: { position: "bottom" } },
    },
  });

  // Model Metrics Cards
  const m = data.model_metrics.models;
  const ds = data.model_metrics.datasets;
  document.getElementById("trained-at-badge").textContent = `Trained: ${data.model_metrics.trained_at}`;
  document.getElementById("model-metrics-grid").innerHTML = `
    <div class="p-4 rounded-xl bg-slate-50 border border-slate-200">
      <div class="text-xs font-bold text-blue-700 uppercase">GPA Regressor</div>
      <div class="text-sm font-semibold text-slate-900 mt-0.5">${m.gpa_regressor.algorithm}</div>
      <div class="mt-3 flex gap-4 text-xs">
        <div><span class="text-slate-500">R² Score:</span> <strong>${m.gpa_regressor.r2_score}</strong></div>
        <div><span class="text-slate-500">RMSE:</span> <strong>${m.gpa_regressor.rmse}</strong></div>
        <div><span class="text-slate-500">MAE:</span> <strong>${m.gpa_regressor.mae}</strong></div>
      </div>
      <div class="text-[11px] text-slate-500 mt-2">Dataset: ${ds.student_performance.rows} student rows (80/20 split)</div>
    </div>
    <div class="p-4 rounded-xl bg-slate-50 border border-slate-200">
      <div class="text-xs font-bold text-emerald-700 uppercase">Risk Classifier</div>
      <div class="text-sm font-semibold text-slate-900 mt-0.5">${m.risk_classifier.algorithm}</div>
      <div class="mt-3 flex gap-4 text-xs">
        <div><span class="text-slate-500">Accuracy:</span> <strong>${m.risk_classifier.accuracy_pct}%</strong></div>
        <div><span class="text-slate-500">Weighted F1:</span> <strong>${m.risk_classifier.f1_weighted}</strong></div>
      </div>
      <div class="text-[11px] text-slate-500 mt-2">Classes: On Track, Moderate Risk, High Risk</div>
    </div>
    <div class="p-4 rounded-xl bg-slate-50 border border-slate-200">
      <div class="text-xs font-bold text-violet-700 uppercase">Admission Classifier</div>
      <div class="text-sm font-semibold text-slate-900 mt-0.5">${m.admission_classifier.algorithm}</div>
      <div class="mt-3 flex gap-4 text-xs">
        <div><span class="text-slate-500">Accuracy:</span> <strong>${m.admission_classifier.accuracy_pct}%</strong></div>
        <div><span class="text-slate-500">ROC-AUC:</span> <strong>${m.admission_classifier.roc_auc}</strong></div>
      </div>
      <div class="text-[11px] text-slate-500 mt-2">Dataset: ${ds.admission.rows} applicant profiles (80/20 split)</div>
    </div>
  `;
}

// ---------------- 1. ADMISSIONS ----------------
async function loadAdmissionInquiries() {
  const data = await apiJson("/api/admissions/inquiries");
  document.getElementById("adm-table-body").innerHTML = data.inquiries
    .map(
      (r) => `
      <tr class="hover:bg-slate-50">
        <td class="py-2.5 px-3 font-medium text-slate-900">${escapeHtml(r.applicant_name)}</td>
        <td class="py-2.5 px-3 text-slate-600">${escapeHtml(r.program_applied)}</td>
        <td class="py-2.5 px-3">${r.high_school_pct}%</td>
        <td class="py-2.5 px-3">${r.entrance_score}</td>
        <td class="py-2.5 px-3 font-bold text-blue-700">${r.predicted_probability}%</td>
        <td class="py-2.5 px-3"><span class="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-50 text-blue-700">${escapeHtml(r.status)}</span></td>
      </tr>`
    )
    .join("");
}

document.getElementById("admission-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {
    applicant_name: document.getElementById("adm-name").value,
    program_applied: document.getElementById("adm-program").value,
    high_school_pct: parseFloat(document.getElementById("adm-hs").value),
    entrance_score: parseFloat(document.getElementById("adm-entrance").value),
    extracurricular_score: parseFloat(document.getElementById("adm-extra").value),
    sop_score: parseFloat(document.getElementById("adm-sop").value),
    projects_count: parseInt(document.getElementById("adm-projects").value, 10),
  };
  const res = await apiJson("/api/admissions/predict", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  document.getElementById("adm-status-badge").textContent = res.status;
  document.getElementById("adm-status-badge").className =
    "px-3 py-1 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800";
  document.getElementById("adm-result-body").innerHTML = `
    <div class="grid grid-cols-2 gap-4 mb-4">
      <div class="p-4 rounded-xl bg-gradient-to-br from-blue-50 to-teal-50 border border-blue-200">
        <div class="text-xs font-semibold text-slate-600">Predicted Admission Probability</div>
        <div class="text-3xl font-extrabold text-blue-700 mt-1">${res.predicted_probability}%</div>
      </div>
      <div class="p-4 rounded-xl bg-slate-50 border border-slate-200">
        <div class="text-xs font-semibold text-slate-600">Scholarship Assessment</div>
        <div class="text-sm font-bold text-slate-900 mt-1">${escapeHtml(res.scholarship_tier)}</div>
      </div>
    </div>
    <div class="text-xs font-bold uppercase text-slate-500 mb-2">Counselor Recommendations</div>
    <ul class="space-y-1.5 text-sm text-slate-700 list-disc pl-5">
      ${res.recommendations.map((rec) => `<li>${escapeHtml(rec)}</li>`).join("")}
    </ul>
  `;
  loadAdmissionInquiries();
});

document.getElementById("adm-chat-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const question = document.getElementById("adm-question").value;
  const program = document.getElementById("adm-program").value;
  const ansBox = document.getElementById("adm-chat-answer");
  ansBox.textContent = "Thinking...";
  const res = await apiJson("/api/admissions/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, program_applied: program }),
  });
  ansBox.innerHTML = `<div class="text-slate-800 leading-relaxed">${escapeHtml(res.answer)}</div>
    <div class="text-[11px] text-slate-400 mt-2">Powered by: ${escapeHtml(res.provider)}</div>`;
});

// ---------------- 2. STUDENTS ----------------
async function loadStudents() {
  const search = document.getElementById("stu-search").value;
  const dept = document.getElementById("stu-dept-filter").value;
  const risk = document.getElementById("stu-risk-filter").value;
  const params = new URLSearchParams();
  if (search) params.set("search", search);
  if (dept !== "All") params.set("department", dept);
  if (risk !== "All") params.set("risk_level", risk);

  const data = await apiJson(`/api/students?${params.toString()}`);
  document.getElementById("stu-count-badge").textContent = `${data.students.length} students`;
  document.getElementById("stu-table-body").innerHTML = data.students
    .slice(0, 25)
    .map(
      (s) => `
      <tr class="hover:bg-slate-50">
        <td class="py-2.5 px-3 font-mono text-xs text-slate-500">${escapeHtml(s.student_code)}</td>
        <td class="py-2.5 px-3">
          <div class="font-semibold text-slate-900">${escapeHtml(s.full_name)}</div>
          <div class="text-xs text-slate-400">${escapeHtml(s.skills.split(",").slice(0, 3).join(", "))}</div>
        </td>
        <td class="py-2.5 px-3 text-slate-600">${escapeHtml(s.department)}</td>
        <td class="py-2.5 px-3">${s.semester}</td>
        <td class="py-2.5 px-3 font-bold">${s.gpa}</td>
        <td class="py-2.5 px-3">${s.attendance_pct}%</td>
        <td class="py-2.5 px-3 text-slate-600">${escapeHtml(s.target_role)}</td>
        <td class="py-2.5 px-3"><span class="px-2.5 py-0.5 rounded-full text-xs font-semibold ${riskBadgeClass(s.risk_level)}">${escapeHtml(s.risk_level)}</span></td>
        <td class="py-2.5 px-3 text-right">
          <button onclick="deleteStudent(${s.id})" class="text-xs text-rose-600 hover:underline font-medium">Remove</button>
        </td>
      </tr>`
    )
    .join("");
}

async function deleteStudent(id) {
  await apiJson(`/api/students/${id}`, { method: "DELETE" });
  loadStudents();
}

document.getElementById("stu-search").addEventListener("input", loadStudents);
document.getElementById("stu-dept-filter").addEventListener("change", loadStudents);
document.getElementById("stu-risk-filter").addEventListener("change", loadStudents);
document.getElementById("open-add-student-btn").addEventListener("click", () => {
  document.getElementById("add-student-drawer").classList.remove("hidden");
});
document.getElementById("close-add-student-btn").addEventListener("click", () => {
  document.getElementById("add-student-drawer").classList.add("hidden");
});
document.getElementById("add-student-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  await apiJson("/api/students", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      full_name: document.getElementById("new-stu-name").value,
      email: document.getElementById("new-stu-email").value,
      department: document.getElementById("new-stu-dept").value,
      semester: parseInt(document.getElementById("new-stu-sem").value, 10),
      gpa: parseFloat(document.getElementById("new-stu-gpa").value),
      attendance_pct: parseFloat(document.getElementById("new-stu-att").value),
      skills: document.getElementById("new-stu-skills").value,
      target_role: document.getElementById("new-stu-role").value,
    }),
  });
  document.getElementById("add-student-form").reset();
  document.getElementById("add-student-drawer").classList.add("hidden");
  loadStudents();
});

// ---------------- 3. PERFORMANCE PREDICTION ----------------
async function loadFeatureImportanceChart(importances = null) {
  let fi = importances;
  if (!fi) {
    const metrics = await apiJson("/api/models/metrics");
    fi = metrics.models.gpa_regressor.feature_importances;
  }
  destroyChart("fi");
  charts.fi = new Chart(document.getElementById("featureImportanceChart"), {
    type: "bar",
    data: {
      labels: Object.keys(fi).map((k) => k.replace(/_/g, " ")),
      datasets: [
        {
          label: "Importance Weight",
          data: Object.values(fi).map((v) => +(v * 100).toFixed(1)),
          backgroundColor: "rgba(13, 148, 136, 0.85)",
          borderRadius: 6,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { x: { title: { display: true, text: "Relative Contribution (%)" } } },
    },
  });
}

document.getElementById("performance-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {
    attendance_pct: parseFloat(document.getElementById("perf-att").value),
    study_hours_per_week: parseFloat(document.getElementById("perf-study").value),
    assignments_completed_pct: parseFloat(document.getElementById("perf-assign").value),
    coding_hours_per_week: parseFloat(document.getElementById("perf-coding").value),
    previous_gpa: parseFloat(document.getElementById("perf-prev-gpa").value),
    projects_count: parseInt(document.getElementById("perf-projects").value, 10),
    backlogs: parseInt(document.getElementById("perf-backlogs").value, 10),
    extracurricular_hours: parseFloat(document.getElementById("perf-extra").value),
  };
  const res = await apiJson("/api/performance/predict", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const deltaStr = res.gpa_delta >= 0 ? `+${res.gpa_delta}` : `${res.gpa_delta}`;
  document.getElementById("perf-result-body").innerHTML = `
    <div class="grid grid-cols-3 gap-3 mb-4">
      <div class="p-4 rounded-xl bg-blue-50 border border-blue-200">
        <div class="text-xs text-slate-600 font-semibold">Predicted Final GPA</div>
        <div class="text-3xl font-extrabold text-blue-700 mt-1">${res.predicted_gpa}</div>
        <div class="text-xs text-slate-500 mt-0.5">${res.grade_band} (${deltaStr} vs prev)</div>
      </div>
      <div class="p-4 rounded-xl bg-slate-50 border border-slate-200">
        <div class="text-xs text-slate-600 font-semibold">Academic Risk Level</div>
        <div class="mt-2"><span class="px-3 py-1 rounded-full text-xs font-bold ${riskBadgeClass(res.risk_level)}">${escapeHtml(res.risk_level)}</span></div>
      </div>
      <div class="p-4 rounded-xl bg-slate-50 border border-slate-200 text-xs space-y-1">
        <div class="font-semibold text-slate-700 mb-1">Class Probabilities</div>
        ${Object.entries(res.risk_probabilities).map(([k, v]) => `<div class="flex justify-between"><span>${k}</span><strong>${v}%</strong></div>`).join("")}
      </div>
    </div>
    <div class="text-xs font-bold uppercase text-slate-500 mb-2">Recommended Interventions</div>
    <ul class="space-y-1.5 text-sm text-slate-700 list-disc pl-5">
      ${res.interventions.map((i) => `<li>${escapeHtml(i)}</li>`).join("")}
    </ul>
  `;
  loadFeatureImportanceChart(res.feature_importances);
});

// ---------------- 4. RESUME ANALYZER ----------------
const SAMPLE_RESUME = `ANANYA PATEL
ananya.patel@educareer.edu | github.com/ananyapatel | linkedin.com/in/ananyapatel

EDUCATION
B.Tech in AI & Data Science (GPA: 8.7/10), Expected May 2027

TECHNICAL SKILLS
Languages & ML: Python, SQL, Scikit-Learn, Pandas, NumPy, NLP, Machine Learning, FastAPI, Git
Tools: Jupyter, Matplotlib, REST APIs, Linux

EXPERIENCE & PROJECTS
AI Academic Retention Predictor | Python, Scikit-Learn, FastAPI
- Engineered a GradientBoosting model on 1,500+ student records achieving 0.91 R2 score and 93% risk classification accuracy.
- Built FastAPI inference endpoints reducing response latency by 40% via preloaded joblib artifacts.

Student Career Matcher | Python, TF-IDF, SQLite
- Implemented semantic resume-to-role matching with 86% precision across 6 career pathways.`;

document.getElementById("load-sample-resume-btn").addEventListener("click", () => {
  document.getElementById("res-text").value = SAMPLE_RESUME;
});

async function loadResumeHistory() {
  const data = await apiJson("/api/resume/history");
  document.getElementById("res-history-body").innerHTML = data.history
    .map(
      (h) => `
      <tr>
        <td class="py-2 px-3 font-semibold text-slate-900">${escapeHtml(h.candidate_name)}</td>
        <td class="py-2 px-3 text-slate-600">${escapeHtml(h.target_role)}</td>
        <td class="py-2 px-3 font-bold text-emerald-700">${h.ats_score}%</td>
        <td class="py-2 px-3 font-bold text-blue-700">${h.role_match_score}%</td>
        <td class="py-2 px-3 text-rose-600">${escapeHtml(h.missing_skills || "None")}</td>
      </tr>`
    )
    .join("");
}

document.getElementById("resume-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData();
  fd.append("candidate_name", document.getElementById("res-name").value);
  fd.append("target_role", document.getElementById("res-role").value);
  fd.append("resume_text", document.getElementById("res-text").value);
  const fileInput = document.getElementById("res-file");
  if (fileInput.files.length > 0) {
    fd.append("file", fileInput.files[0]);
  }
  const res = await apiJson("/api/resume/analyze", { method: "POST", body: fd });
  document.getElementById("res-result-body").innerHTML = `
    <div class="grid grid-cols-3 gap-3 mb-4">
      <div class="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200">
        <div class="text-xs text-slate-600 font-semibold">ATS Readiness</div>
        <div class="text-2xl font-extrabold text-emerald-700 mt-1">${res.ats_score}%</div>
      </div>
      <div class="p-3.5 rounded-xl bg-blue-50 border border-blue-200">
        <div class="text-xs text-slate-600 font-semibold">Role Match</div>
        <div class="text-2xl font-extrabold text-blue-700 mt-1">${res.role_match_score}%</div>
      </div>
      <div class="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
        <div class="text-xs text-slate-600 font-semibold">Impact Metrics</div>
        <div class="text-2xl font-extrabold text-slate-900 mt-1">${res.quantified_metrics_found}</div>
      </div>
    </div>
    <div class="mb-3">
      <div class="text-xs font-bold uppercase text-slate-500 mb-1.5">Extracted Skills (${res.extracted_skills.length})</div>
      <div class="flex flex-wrap gap-1.5">
        ${res.extracted_skills.map((s) => `<span class="px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-100 text-emerald-800">${escapeHtml(s)}</span>`).join("")}
      </div>
    </div>
    <div class="mb-3">
      <div class="text-xs font-bold uppercase text-slate-500 mb-1.5">Missing Core Skills</div>
      <div class="flex flex-wrap gap-1.5">
        ${res.missing_skills.length ? res.missing_skills.map((s) => `<span class="px-2.5 py-0.5 rounded-full text-xs font-medium bg-rose-100 text-rose-800">${escapeHtml(s)}</span>`).join("") : '<span class="text-xs text-emerald-700 font-semibold">All core role skills present!</span>'}
      </div>
    </div>
    <div class="p-3.5 rounded-xl bg-slate-50 border border-slate-200 text-xs text-slate-700 leading-relaxed mb-3">
      <strong>AI Coach Feedback:</strong> ${escapeHtml(res.ai_critique)}
    </div>
    <ul class="space-y-1 text-xs text-slate-600 list-disc pl-5">
      ${res.suggestions.map((sg) => `<li>${escapeHtml(sg)}</li>`).join("")}
    </ul>
  `;
  loadResumeHistory();
});

// ---------------- 5. CAREER RECOMMENDATIONS ----------------
async function runCareerRecommendation() {
  const payload = {
    skills: document.getElementById("car-skills").value,
    interests: document.getElementById("car-interests").value,
    gpa: parseFloat(document.getElementById("car-gpa").value),
  };
  const data = await apiJson("/api/career/recommend", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const recs = data.recommendations;
  document.getElementById("career-cards").innerHTML = recs
    .slice(0, 4)
    .map(
      (c, i) => `
      <div class="bg-white rounded-2xl border ${i === 0 ? "border-blue-300 ring-1 ring-blue-100" : "border-slate-200"} p-5 shadow-sm">
        <div class="flex items-start justify-between gap-3">
          <div>
            <span class="text-[11px] font-bold uppercase tracking-wider text-blue-600">${escapeHtml(c.domain)}</span>
            <h4 class="text-base font-bold text-slate-900">${escapeHtml(c.role)}</h4>
            <p class="text-xs text-slate-500 mt-0.5">${escapeHtml(c.summary)}</p>
          </div>
          <div class="text-right shrink-0">
            <div class="text-2xl font-extrabold text-blue-700">${c.match_score}%</div>
            <div class="text-[11px] text-slate-500">Match</div>
          </div>
        </div>
        <div class="mt-3 flex flex-wrap gap-3 text-xs text-slate-600">
          <span><strong>Salary:</strong> ${escapeHtml(c.salary_range)}</span>
          <span><strong>Outlook:</strong> ${escapeHtml(c.growth_outlook)}</span>
        </div>
        <div class="mt-3 flex flex-wrap gap-1.5">
          ${c.matched_skills.map((s) => `<span class="px-2 py-0.5 rounded-full text-[11px] bg-emerald-100 text-emerald-800 font-medium">${escapeHtml(s)}</span>`).join("")}
          ${c.missing_skills.slice(0, 3).map((s) => `<span class="px-2 py-0.5 rounded-full text-[11px] bg-amber-100 text-amber-800 font-medium">+ Learn ${escapeHtml(s)}</span>`).join("")}
        </div>
      </div>`
    )
    .join("");

  destroyChart("career");
  charts.career = new Chart(document.getElementById("careerChart"), {
    type: "bar",
    data: {
      labels: recs.map((r) => r.role),
      datasets: [
        {
          label: "Match %",
          data: recs.map((r) => r.match_score),
          backgroundColor: ["#2563eb", "#0d9488", "#6366f1", "#0ea5e9", "#8b5cf6", "#64748b"],
          borderRadius: 6,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { x: { min: 0, max: 100 } },
    },
  });
}

document.getElementById("career-form").addEventListener("submit", (e) => {
  e.preventDefault();
  runCareerRecommendation();
});

// ---------------- 6. LEARNING PATHS ----------------
async function loadLearningPaths() {
  const data = await apiJson("/api/learning/paths");
  document.getElementById("learning-paths-container").innerHTML = data.paths
    .map(
      (p) => `
      <div class="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
        <div class="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div>
            <h4 class="font-bold text-slate-900">${escapeHtml(p.student_name)} — ${escapeHtml(p.target_role)}</h4>
            <p class="text-xs text-slate-500">${escapeHtml(p.current_level)} • ${p.duration_weeks} Weeks • ${p.weekly_hours} hrs/week</p>
          </div>
          <div class="flex items-center gap-3">
            <div class="w-36 h-2.5 rounded-full bg-slate-200 overflow-hidden">
              <div class="h-full bg-gradient-to-r from-teal-500 to-blue-600" style="width:${p.progress_pct}%"></div>
            </div>
            <span class="text-xs font-bold text-blue-700">${p.progress_pct}% Done</span>
          </div>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
          ${p.plan
            .map(
              (wk) => `
              <label class="flex items-start gap-3 p-3.5 rounded-xl border ${wk.completed ? "bg-emerald-50/70 border-emerald-200" : "bg-slate-50 border-slate-200"} cursor-pointer">
                <input type="checkbox" ${wk.completed ? "checked" : ""} onchange="toggleMilestone(${p.id}, ${wk.week}, this.checked)" class="mt-1 h-4 w-4 accent-teal-600" />
                <div class="text-xs">
                  <div class="font-bold text-slate-900">Week ${wk.week}: ${escapeHtml(wk.title)}</div>
                  <div class="text-slate-600 mt-1">${wk.topics.map((t) => escapeHtml(t)).join(" • ")}</div>
                  <div class="text-blue-700 font-semibold mt-1">Capstone: ${escapeHtml(wk.project)}</div>
                </div>
              </label>`
            )
            .join("")}
        </div>
      </div>`
    )
    .join("");
}

async function toggleMilestone(pathId, week, completed) {
  await apiJson(`/api/learning/paths/${pathId}/milestone`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ week, completed }),
  });
  loadLearningPaths();
}

document.getElementById("learning-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  await apiJson("/api/learning/generate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      student_name: document.getElementById("lrn-name").value,
      target_role: document.getElementById("lrn-role").value,
      current_level: document.getElementById("lrn-level").value,
      weekly_hours: parseInt(document.getElementById("lrn-hours").value, 10),
      duration_weeks: parseInt(document.getElementById("lrn-weeks").value, 10),
    }),
  });
  loadLearningPaths();
});

// ---------------- 7. INTERVIEW ASSISTANT ----------------
async function fetchInterviewQuestion() {
  const role = document.getElementById("int-role").value;
  const diff = document.getElementById("int-diff").value;
  const q = await apiJson(`/api/interview/question?target_role=${encodeURIComponent(role)}&difficulty=${encodeURIComponent(diff)}`);
  document.getElementById("int-question-text").textContent = q.question;
}

async function loadInterviewHistory() {
  const data = await apiJson("/api/interview/history");
  document.getElementById("int-history-list").innerHTML = data.sessions
    .slice(0, 5)
    .map(
      (s) => `
      <div class="p-3 rounded-xl bg-slate-50 border border-slate-200 flex items-center justify-between gap-3">
        <div>
          <div class="font-semibold text-slate-900">${escapeHtml(s.candidate_name)} • ${escapeHtml(s.target_role)}</div>
          <div class="text-slate-500 truncate max-w-md">${escapeHtml(s.question)}</div>
        </div>
        <span class="px-2.5 py-1 rounded-lg bg-blue-100 text-blue-800 font-bold shrink-0">${s.score}/100</span>
      </div>`
    )
    .join("");
}

document.getElementById("fetch-question-btn").addEventListener("click", fetchInterviewQuestion);
document.getElementById("int-role").addEventListener("change", fetchInterviewQuestion);
document.getElementById("int-diff").addEventListener("change", fetchInterviewQuestion);
document.getElementById("fill-sample-answer-btn").addEventListener("click", () => {
  document.getElementById("int-answer").value =
    "To handle class imbalance in a dropout prediction dataset, I first use stratified train-test splits to preserve class ratios, apply class_weight='balanced' or SMOTE oversampling only on the training fold, and evaluate performance using F1-score, Precision, Recall, and PR-AUC rather than accuracy. Finally, I tune the classification threshold based on intervention cost.";
});

document.getElementById("interview-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {
    candidate_name: document.getElementById("int-name").value,
    target_role: document.getElementById("int-role").value,
    difficulty: document.getElementById("int-diff").value,
    question: document.getElementById("int-question-text").textContent,
    answer: document.getElementById("int-answer").value,
  };
  const res = await apiJson("/api/interview/evaluate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  document.getElementById("int-result-body").innerHTML = `
    <div class="grid grid-cols-4 gap-2.5 mb-4 text-center">
      <div class="p-3 rounded-xl bg-blue-50 border border-blue-200">
        <div class="text-[11px] text-slate-600 font-semibold">Overall</div>
        <div class="text-xl font-extrabold text-blue-700">${res.score}</div>
      </div>
      <div class="p-3 rounded-xl bg-slate-50 border border-slate-200">
        <div class="text-[11px] text-slate-600 font-semibold">Technical</div>
        <div class="text-xl font-bold text-slate-900">${res.technical_depth}</div>
      </div>
      <div class="p-3 rounded-xl bg-slate-50 border border-slate-200">
        <div class="text-[11px] text-slate-600 font-semibold">Clarity</div>
        <div class="text-xl font-bold text-slate-900">${res.clarity}</div>
      </div>
      <div class="p-3 rounded-xl bg-slate-50 border border-slate-200">
        <div class="text-[11px] text-slate-600 font-semibold">Relevance</div>
        <div class="text-xl font-bold text-slate-900">${res.relevance}</div>
      </div>
    </div>
    <div class="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-slate-800 mb-3">
      <strong>Coaching Feedback:</strong> ${escapeHtml(res.ai_feedback)}
    </div>
    <div class="text-xs text-slate-600">
      <strong>Ideal Answer Outline:</strong> ${escapeHtml(res.ideal_outline)}
    </div>
  `;
  loadInterviewHistory();
});

// Navigation initialization
document.querySelectorAll(".nav-item").forEach((btn) => {
  btn.addEventListener("click", () => switchTab(btn.dataset.tab));
});

// Initial load
window.addEventListener("DOMContentLoaded", () => {
  loadDashboard();
  runCareerRecommendation();
});
