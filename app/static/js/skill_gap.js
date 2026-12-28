/**
 * Skill Gap Analyzer client-side controller: skill chips, AJAX analysis, Chart.js chart, and history loading.
 */
document.addEventListener("DOMContentLoaded", () => {
  const skills = Array.isArray(window.DEFAULT_SKILLS) ? [...window.DEFAULT_SKILLS] : [];
  let chartInstance = null;

  const chipsEl = document.getElementById("skill-chips");
  const countLabel = document.getElementById("skills-count-label");
  const skillInput = document.getElementById("new-skill-input");
  const levelSelect = document.getElementById("new-skill-level");
  const addBtn = document.getElementById("add-skill-btn");
  const analyzeBtn = document.getElementById("analyze-btn");
  const roleSelect = document.getElementById("target-role-select");

  function renderChips() {
    chipsEl.innerHTML = "";
    countLabel.textContent = `Your current skills (${skills.length})`;
    skills.forEach((sk, idx) => {
      const chip = document.createElement("span");
      chip.className = "inline-flex items-center gap-xs px-md py-xs rounded-full bg-primary-container text-on-primary-container font-label text-label-md";
      chip.innerHTML = `
        <span>${escapeHtml(sk.name)} · ${escapeHtml(sk.level || "Intermediate")}</span>
        <button type="button" aria-label="Remove ${escapeHtml(sk.name)}" class="hover:opacity-70"><i class="bi bi-x"></i></button>
      `;
      chip.querySelector("button").addEventListener("click", () => {
        skills.splice(idx, 1);
        renderChips();
      });
      chipsEl.appendChild(chip);
    });
  }

  function addSkill() {
    const name = skillInput.value.trim();
    if (!name) return;
    const exists = skills.some((s) => s.name.toLowerCase() === name.toLowerCase());
    if (!exists) {
      skills.push({ name, level: levelSelect.value });
      renderChips();
    }
    skillInput.value = "";
    skillInput.focus();
  }

  addBtn.addEventListener("click", addSkill);
  skillInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      addSkill();
    }
  });

  function renderChart(matchedCount, improvementCount, missingCount) {
    const ctx = document.getElementById("skillGapChart");
    if (!ctx) return;
    if (chartInstance) chartInstance.destroy();

    chartInstance = new Chart(ctx, {
      type: "bar",
      data: {
        labels: ["Matched", "Needs Improvement", "Missing"],
        datasets: [{
          label: "Skills Count",
          data: [matchedCount, improvementCount, missingCount],
          backgroundColor: ["#16A34A", "#D97706", "#DC2626"],
          borderRadius: 8,
          maxBarThickness: 56,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          y: { beginAtZero: true, ticks: { stepSize: 1 } },
        },
      },
    });
  }

  function renderAnalysis(a) {
    if (!a) return;
    document.getElementById("analysis-results").hidden = false;
    document.getElementById("analysis-empty").hidden = true;

    document.getElementById("res-role-title").textContent = a.role_title;
    document.getElementById("res-match-pct").textContent = `${Number(a.match_percentage).toFixed(1)}%`;
    document.getElementById("res-match-bar").style.width = `${Math.min(100, Number(a.match_percentage))}%`;

    const fillList = (id, items, emptyText, badgeCls) => {
      const ul = document.getElementById(id);
      ul.innerHTML = "";
      if (!items || items.length === 0) {
        ul.innerHTML = `<li class="font-caption text-caption-sm text-light-on-surface-muted dark:text-dark-on-surface-muted">${escapeHtml(emptyText)}</li>`;
        return;
      }
      items.forEach((item) => {
        const li = document.createElement("li");
        li.className = "flex items-center justify-between gap-sm p-sm rounded bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline";
        li.innerHTML = `
          <span>${escapeHtml(item.skill_name)}</span>
          <span class="px-sm py-xs rounded-full font-caption text-caption-sm ${badgeCls}">
            ${item.user_level ? `${escapeHtml(item.user_level)} / ${escapeHtml(item.recommended_level)}` : `Need ${escapeHtml(item.recommended_level)}`}
          </span>
        `;
        ul.appendChild(li);
      });
    };

    fillList("list-matched", a.matched, "No matched skills yet.", "bg-success-container text-on-success-container");
    fillList("list-improvement", a.improvement, "None needing level-up.", "bg-warning-container text-on-warning-container");
    fillList("list-missing", a.missing, "No missing skills!", "bg-danger-container text-on-danger-container");

    const fillBullets = (id, items) => {
      const ul = document.getElementById(id);
      ul.innerHTML = (items || []).map((t) => `<li>${escapeHtml(t)}</li>`).join("");
    };
    fillBullets("list-strengths", a.strengths);
    fillBullets("list-recommendations", a.recommendations);

    const roadmapGrid = document.getElementById("roadmap-grid");
    roadmapGrid.innerHTML = (a.roadmap || []).map((w) => `
      <div class="p-lg rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline flex flex-col gap-sm">
        <div class="flex items-center justify-between">
          <span class="px-sm py-xs rounded bg-primary-container text-on-primary-container font-caption text-caption-sm">${escapeHtml(w.week)}</span>
        </div>
        <h4 class="font-title text-title-sm">${escapeHtml(w.focus)}</h4>
        <ul class="list-disc pl-lg font-body text-body-md text-light-on-surface-muted dark:text-dark-on-surface-muted">
          ${(w.tasks || []).map((t) => `<li>${escapeHtml(t)}</li>`).join("")}
        </ul>
        <p class="font-caption text-caption-sm text-primary mt-auto pt-xs"><strong>Milestone:</strong> ${escapeHtml(w.milestone)}</p>
      </div>
    `).join("");

    renderChart((a.matched || []).length, (a.improvement || []).length, (a.missing || []).length);
  }

  analyzeBtn.addEventListener("click", async () => {
    if (skills.length === 0) {
      showToast("Please add at least one skill before analyzing.", "warning");
      return;
    }
    const orig = analyzeBtn.innerHTML;
    analyzeBtn.disabled = true;
    analyzeBtn.innerHTML = '<i class="bi bi-hourglass-split"></i> <span>Analyzing...</span>';
    try {
      const { data } = await apiPost("/skill-gap/analyze", {
        job_role_id: roleSelect.value,
        skills,
        use_ai: true,
      });
      if (data.ok) {
        renderAnalysis(data.analysis);
        if (data.ai_warning) {
          showToast(`Match calculated! AI note: ${data.ai_warning}`, "warning");
        } else {
          showToast("Skill gap analysis & roadmap ready!", "success");
        }
      } else {
        showToast(data.error || "Analysis failed.", "danger");
      }
    } finally {
      analyzeBtn.disabled = false;
      analyzeBtn.innerHTML = orig;
    }
  });

  document.querySelectorAll("[data-load-analysis]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = btn.dataset.loadAnalysis;
      const resp = await fetch(`/skill-gap/history/${id}`);
      const data = await resp.json();
      if (data.ok) {
        renderAnalysis(data.analysis);
        window.scrollTo({ top: 0, behavior: "smooth" });
      }
    });
  });

  renderChips();
  if (window.LATEST_ANALYSIS) {
    renderAnalysis(window.LATEST_ANALYSIS);
  }
});
