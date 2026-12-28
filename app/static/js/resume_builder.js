/**
 * Resume Builder client-side controller: 5-step form, live A4 preview, AI suggestions (Accept/Reject), and auto-save.
 */
document.addEventListener("DOMContentLoaded", () => {
  const state = structuredClone(window.INITIAL_RESUME || {});
  state.educations = state.educations || [];
  state.skills = state.skills || [];
  state.projects = state.projects || [];
  state.certifications = state.certifications || [];

  let currentStep = 0;
  let pendingAiApply = null;
  let saveTimer = null;

  const els = {
    title: document.getElementById("resume-title-input"),
    saveBadge: document.getElementById("save-status-badge"),
    saveBtn: document.getElementById("save-resume-btn"),
    preview: document.getElementById("a4-preview"),
    previewLabel: document.getElementById("preview-template-label"),
    fullName: document.getElementById("f-full-name"),
    email: document.getElementById("f-email"),
    phone: document.getElementById("f-phone"),
    location: document.getElementById("f-location"),
    linkedin: document.getElementById("f-linkedin"),
    github: document.getElementById("f-github"),
    objective: document.getElementById("f-objective"),
    internships: document.getElementById("f-internships"),
    achievements: document.getElementById("f-achievements"),
    eduList: document.getElementById("edu-list"),
    skillsList: document.getElementById("resume-skills-list"),
    projList: document.getElementById("proj-list"),
    certList: document.getElementById("cert-list"),
    aiBox: document.getElementById("ai-suggestion-box"),
    aiTitle: document.getElementById("ai-suggestion-title"),
    aiText: document.getElementById("ai-suggestion-text"),
    aiAccept: document.getElementById("ai-accept-btn"),
    aiReject: document.getElementById("ai-reject-btn"),
  };

  function markUnsaved() {
    els.saveBadge.className =
      "inline-flex items-center gap-xs px-sm py-xs rounded-full bg-warning-container text-on-warning-container font-caption text-caption-sm whitespace-nowrap";
    els.saveBadge.innerHTML = '<i class="bi bi-dot" aria-hidden="true"></i><span>Unsaved changes</span>';
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => saveResume(false), 1800);
  }

  async function saveResume(showNotification = true) {
    clearTimeout(saveTimer);
    els.saveBadge.className =
      "inline-flex items-center gap-xs px-sm py-xs rounded-full bg-primary-container text-on-primary-container font-caption text-caption-sm whitespace-nowrap";
    els.saveBadge.innerHTML = '<i class="bi bi-arrow-repeat" aria-hidden="true"></i><span>Saving...</span>';

    try {
      const { status, data } = await apiPost(`/resumes/${state.id}/save`, state);
      if (status === 200 && data.ok) {
        els.saveBadge.className =
          "inline-flex items-center gap-xs px-sm py-xs rounded-full bg-success-container text-on-success-container font-caption text-caption-sm whitespace-nowrap";
        els.saveBadge.innerHTML = '<i class="bi bi-cloud-check-fill" aria-hidden="true"></i><span>Saved</span>';
        if (showNotification) showToast("Resume saved successfully.", "success");
      } else {
        els.saveBadge.className =
          "inline-flex items-center gap-xs px-sm py-xs rounded-full bg-danger-container text-on-danger-container font-caption text-caption-sm whitespace-nowrap";
        els.saveBadge.innerHTML = '<i class="bi bi-exclamation-circle" aria-hidden="true"></i><span>Save failed</span>';
        if (showNotification) showToast(data.error || "Could not save resume.", "danger");
      }
    } catch (_e) {
      els.saveBadge.className =
        "inline-flex items-center gap-xs px-sm py-xs rounded-full bg-danger-container text-on-danger-container font-caption text-caption-sm whitespace-nowrap";
      els.saveBadge.innerHTML = '<i class="bi bi-exclamation-circle" aria-hidden="true"></i><span>Offline</span>';
      if (showNotification) showToast("Network error while saving.", "danger");
    }
  }

  // Sync scalar fields into inputs
  els.fullName.value = state.full_name || "";
  els.email.value = state.email || "";
  els.phone.value = state.phone || "";
  els.location.value = state.location || "";
  els.linkedin.value = state.linkedin_url || "";
  els.github.value = state.github_url || "";
  els.objective.value = state.career_objective || "";
  els.internships.value = state.internships || "";
  els.achievements.value = state.achievements || "";

  const bindInput = (el, key) => {
    el.addEventListener("input", () => {
      state[key] = el.value;
      renderPreview();
      markUnsaved();
    });
  };
  bindInput(els.title, "title");
  bindInput(els.fullName, "full_name");
  bindInput(els.email, "email");
  bindInput(els.phone, "phone");
  bindInput(els.location, "location");
  bindInput(els.linkedin, "linkedin_url");
  bindInput(els.github, "github_url");
  bindInput(els.objective, "career_objective");
  bindInput(els.internships, "internships");
  bindInput(els.achievements, "achievements");

  // Stepper Navigation
  const stepTabs = document.querySelectorAll(".step-tab");
  const stepPanels = document.querySelectorAll("[data-step-panel]");
  const prevBtn = document.getElementById("prev-step-btn");
  const nextBtn = document.getElementById("next-step-btn");

  function setStep(idx) {
    currentStep = Math.max(0, Math.min(4, idx));
    stepTabs.forEach((btn, i) => {
      const active = i === currentStep;
      btn.setAttribute("aria-current", active ? "step" : "false");
      btn.className = active
        ? "step-tab py-sm px-xs rounded bg-light-surface-card dark:bg-dark-surface-card text-primary shadow-sm font-caption text-caption-sm tabular-nums"
        : "step-tab py-sm px-xs rounded text-light-on-surface-muted dark:text-dark-on-surface-muted font-caption text-caption-sm tabular-nums";
    });
    stepPanels.forEach((panel, i) => {
      panel.hidden = i !== currentStep;
    });
    prevBtn.disabled = currentStep === 0;
    prevBtn.classList.toggle("opacity-50", currentStep === 0);
    nextBtn.textContent = currentStep === 4 ? "Save Resume" : "Next Section";
  }

  stepTabs.forEach((btn) => btn.addEventListener("click", () => setStep(Number(btn.dataset.step))));
  prevBtn.addEventListener("click", () => setStep(currentStep - 1));
  nextBtn.addEventListener("click", () => {
    if (currentStep < 4) setStep(currentStep + 1);
    else saveResume(true);
  });

  // Template Picker
  document.querySelectorAll(".template-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.template_name = btn.dataset.template;
      document.querySelectorAll(".template-btn").forEach((b) => {
        const active = b === btn;
        b.setAttribute("aria-pressed", String(active));
        b.className = active
          ? "template-btn px-md py-xs rounded bg-light-surface-card dark:bg-dark-surface-card text-primary shadow-sm font-label text-label-md capitalize"
          : "template-btn px-md py-xs rounded font-label text-label-md capitalize text-light-on-surface-muted dark:text-dark-on-surface-muted";
      });
      els.preview.className = `a4-preview-paper template-${state.template_name}`;
      els.previewLabel.textContent = `${state.template_name} Template`;
      renderPreview();
      markUnsaved();
    });
  });

  // Education Section
  function renderEducationList() {
    els.eduList.innerHTML = "";
    if (state.educations.length === 0) {
      els.eduList.innerHTML = '<p class="font-caption text-caption-sm text-light-on-surface-muted dark:text-dark-on-surface-muted">No education entries yet. Click "Add Education" above.</p>';
      return;
    }
    state.educations.forEach((edu, idx) => {
      const card = document.createElement("div");
      card.className = "p-md rounded border border-light-outline dark:border-dark-outline bg-light-surface dark:bg-dark-surface flex flex-col gap-sm";
      card.innerHTML = `
        <div class="flex justify-between items-center">
          <span class="font-label text-label-md">Education #${idx + 1}</span>
          <button type="button" class="text-danger text-caption-sm hover:underline" data-rm-edu="${idx}">Remove</button>
        </div>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-sm">
          <input type="text" placeholder="Institution / University" value="${escapeHtml(edu.institution || "")}" data-edu-field="institution" data-idx="${idx}" class="rounded px-sm py-xs bg-light-surface-card dark:bg-dark-surface-card border border-light-outline-strong dark:border-dark-outline-strong text-sm">
          <input type="text" placeholder="Degree (e.g., B.E. CSE)" value="${escapeHtml(edu.degree || "")}" data-edu-field="degree" data-idx="${idx}" class="rounded px-sm py-xs bg-light-surface-card dark:bg-dark-surface-card border border-light-outline-strong dark:border-dark-outline-strong text-sm">
          <input type="text" placeholder="Start Year" value="${escapeHtml(edu.start_year || "")}" data-edu-field="start_year" data-idx="${idx}" class="rounded px-sm py-xs bg-light-surface-card dark:bg-dark-surface-card border border-light-outline-strong dark:border-dark-outline-strong text-sm">
          <input type="text" placeholder="End Year (or Expected)" value="${escapeHtml(edu.end_year || "")}" data-edu-field="end_year" data-idx="${idx}" class="rounded px-sm py-xs bg-light-surface-card dark:bg-dark-surface-card border border-light-outline-strong dark:border-dark-outline-strong text-sm">
          <input type="text" placeholder="CGPA / Percentage" value="${escapeHtml(edu.gpa_or_percentage || "")}" data-edu-field="gpa_or_percentage" data-idx="${idx}" class="sm:col-span-2 rounded px-sm py-xs bg-light-surface-card dark:bg-dark-surface-card border border-light-outline-strong dark:border-dark-outline-strong text-sm">
        </div>
      `;
      els.eduList.appendChild(card);
    });

    els.eduList.querySelectorAll("[data-edu-field]").forEach((inp) => {
      inp.addEventListener("input", () => {
        state.educations[Number(inp.dataset.idx)][inp.dataset.eduField] = inp.value;
        renderPreview();
        markUnsaved();
      });
    });
    els.eduList.querySelectorAll("[data-rm-edu]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.educations.splice(Number(btn.dataset.rmEdu), 1);
        renderEducationList();
        renderPreview();
        markUnsaved();
      });
    });
  }

  document.getElementById("add-edu-btn").addEventListener("click", () => {
    state.educations.push({ institution: "", degree: "", field_of_study: "", start_year: "", end_year: "", gpa_or_percentage: "", description: "" });
    renderEducationList();
    markUnsaved();
  });

  // Skills Section
  function renderSkillsList() {
    els.skillsList.innerHTML = "";
    if (state.skills.length === 0) {
      els.skillsList.innerHTML = '<p class="font-caption text-caption-sm text-light-on-surface-muted dark:text-dark-on-surface-muted">No skills added yet.</p>';
      return;
    }
    state.skills.forEach((sk, idx) => {
      const chip = document.createElement("span");
      const isTech = sk.category === "technical";
      chip.className = `inline-flex items-center gap-xs px-md py-xs rounded-full font-label text-label-md ${isTech ? "bg-primary-container text-on-primary-container" : "bg-accent-container text-on-accent-container"}`;
      chip.innerHTML = `
        <span>${escapeHtml(sk.name)} · ${escapeHtml(sk.proficiency)}</span>
        <button type="button" aria-label="Remove ${escapeHtml(sk.name)}" class="hover:opacity-70"><i class="bi bi-x"></i></button>
      `;
      chip.querySelector("button").addEventListener("click", () => {
        state.skills.splice(idx, 1);
        renderSkillsList();
        renderPreview();
        markUnsaved();
      });
      els.skillsList.appendChild(chip);
    });
  }

  document.getElementById("add-resume-skill-btn").addEventListener("click", () => {
    const nameInp = document.getElementById("new-skill-name");
    const catSel = document.getElementById("new-skill-cat");
    const profSel = document.getElementById("new-skill-prof");
    const val = nameInp.value.trim();
    if (!val) return;
    state.skills.push({ name: val, category: catSel.value, proficiency: profSel.value });
    nameInp.value = "";
    renderSkillsList();
    renderPreview();
    markUnsaved();
  });

  // Projects Section
  function renderProjectsList() {
    els.projList.innerHTML = "";
    if (state.projects.length === 0) {
      els.projList.innerHTML = '<p class="font-caption text-caption-sm text-light-on-surface-muted dark:text-dark-on-surface-muted">No projects added yet. Click "Add Project" above.</p>';
      return;
    }
    state.projects.forEach((proj, idx) => {
      const card = document.createElement("div");
      card.className = "p-md rounded border border-light-outline dark:border-dark-outline bg-light-surface dark:bg-dark-surface flex flex-col gap-sm";
      card.innerHTML = `
        <div class="flex justify-between items-center">
          <span class="font-label text-label-md">Project #${idx + 1}</span>
          <div class="flex items-center gap-sm">
            <button type="button" class="inline-flex items-center gap-xs px-sm py-xs rounded border border-light-outline-strong dark:border-dark-outline-strong font-caption text-caption-sm hover:bg-light-surface-muted" data-ai-proj="${idx}">
              <i class="bi bi-magic"></i> Improve with AI
            </button>
            <button type="button" class="text-danger text-caption-sm hover:underline" data-rm-proj="${idx}">Remove</button>
          </div>
        </div>
        <input type="text" placeholder="Project Title" value="${escapeHtml(proj.title || "")}" data-proj-field="title" data-idx="${idx}" class="rounded px-sm py-xs bg-light-surface-card dark:bg-dark-surface-card border border-light-outline-strong dark:border-dark-outline-strong text-sm">
        <input type="text" placeholder="Tech Stack (e.g., Python, Flask, SQLite)" value="${escapeHtml(proj.tech_stack || "")}" data-proj-field="tech_stack" data-idx="${idx}" class="rounded px-sm py-xs bg-light-surface-card dark:bg-dark-surface-card border border-light-outline-strong dark:border-dark-outline-strong text-sm">
        <textarea rows="3" placeholder="Describe what you built and achieved..." data-proj-field="description" data-idx="${idx}" class="rounded px-sm py-xs bg-light-surface-card dark:bg-dark-surface-card border border-light-outline-strong dark:border-dark-outline-strong text-sm">${escapeHtml(proj.description || "")}</textarea>
      `;
      els.projList.appendChild(card);
    });

    els.projList.querySelectorAll("[data-proj-field]").forEach((inp) => {
      inp.addEventListener("input", () => {
        state.projects[Number(inp.dataset.idx)][inp.dataset.projField] = inp.value;
        renderPreview();
        markUnsaved();
      });
    });
    els.projList.querySelectorAll("[data-rm-proj]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.projects.splice(Number(btn.dataset.rmProj), 1);
        renderProjectsList();
        renderPreview();
        markUnsaved();
      });
    });
    els.projList.querySelectorAll("[data-ai-proj]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.aiProj);
        const text = state.projects[idx].description || "";
        requestAiEnhance("Project Description", text, (improved) => {
          state.projects[idx].description = improved;
          renderProjectsList();
          renderPreview();
          markUnsaved();
        }, btn);
      });
    });
  }

  document.getElementById("add-proj-btn").addEventListener("click", () => {
    state.projects.push({ title: "", tech_stack: "", project_url: "", description: "", highlights: "" });
    renderProjectsList();
    markUnsaved();
  });

  // Certifications Section
  function renderCertsList() {
    els.certList.innerHTML = "";
    if (state.certifications.length === 0) {
      els.certList.innerHTML = '<p class="font-caption text-caption-sm text-light-on-surface-muted dark:text-dark-on-surface-muted">No certifications added yet.</p>';
      return;
    }
    state.certifications.forEach((c, idx) => {
      const card = document.createElement("div");
      card.className = "p-md rounded border border-light-outline dark:border-dark-outline bg-light-surface dark:bg-dark-surface grid grid-cols-1 sm:grid-cols-12 gap-sm items-center";
      card.innerHTML = `
        <input type="text" placeholder="Certificate Name" value="${escapeHtml(c.name || "")}" data-cert-field="name" data-idx="${idx}" class="sm:col-span-5 rounded px-sm py-xs bg-light-surface-card dark:bg-dark-surface-card border border-light-outline-strong dark:border-dark-outline-strong text-sm">
        <input type="text" placeholder="Issuer" value="${escapeHtml(c.issuer || "")}" data-cert-field="issuer" data-idx="${idx}" class="sm:col-span-4 rounded px-sm py-xs bg-light-surface-card dark:bg-dark-surface-card border border-light-outline-strong dark:border-dark-outline-strong text-sm">
        <input type="text" placeholder="Year" value="${escapeHtml(c.issue_date || "")}" data-cert-field="issue_date" data-idx="${idx}" class="sm:col-span-2 rounded px-sm py-xs bg-light-surface-card dark:bg-dark-surface-card border border-light-outline-strong dark:border-dark-outline-strong text-sm">
        <button type="button" class="sm:col-span-1 text-danger text-sm" data-rm-cert="${idx}" aria-label="Remove certification"><i class="bi bi-trash"></i></button>
      `;
      els.certList.appendChild(card);
    });
    els.certList.querySelectorAll("[data-cert-field]").forEach((inp) => {
      inp.addEventListener("input", () => {
        state.certifications[Number(inp.dataset.idx)][inp.dataset.certField] = inp.value;
        renderPreview();
        markUnsaved();
      });
    });
    els.certList.querySelectorAll("[data-rm-cert]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.certifications.splice(Number(btn.dataset.rmCert), 1);
        renderCertsList();
        renderPreview();
        markUnsaved();
      });
    });
  }

  document.getElementById("add-cert-btn").addEventListener("click", () => {
    state.certifications.push({ name: "", issuer: "", issue_date: "", credential_url: "" });
    renderCertsList();
    markUnsaved();
  });

  // AI Assistance with Accept / Reject
  function showAiSuggestion(title, text, onAccept) {
    els.aiTitle.textContent = title;
    els.aiText.textContent = text;
    pendingAiApply = () => onAccept(text);
    els.aiBox.hidden = false;
    els.aiBox.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  els.aiAccept.addEventListener("click", () => {
    if (pendingAiApply) pendingAiApply();
    els.aiBox.hidden = true;
    pendingAiApply = null;
    showToast("AI suggestion applied.", "success");
  });

  els.aiReject.addEventListener("click", () => {
    els.aiBox.hidden = true;
    pendingAiApply = null;
  });

  document.getElementById("ai-objective-btn").addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    const orig = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '<i class="bi bi-hourglass-split"></i> <span>AI is thinking...</span>';
    try {
      const { data } = await apiPost("/resumes/ai/objective", {
        target_role: window.USER_TARGET_ROLE || state.title,
        degree: state.educations[0] ? `${state.educations[0].degree} ${state.educations[0].institution}` : "",
        skills: state.skills.map((s) => s.name),
        projects: state.projects.map((p) => p.title),
      });
      if (data.ok && data.data?.objective) {
        showAiSuggestion("AI Career Objective", data.data.objective, (txt) => {
          state.career_objective = txt;
          els.objective.value = txt;
          renderPreview();
          markUnsaved();
        });
      } else {
        showToast(data.error || "Could not generate objective.", "warning");
      }
    } finally {
      btn.disabled = false;
      btn.innerHTML = orig;
    }
  });

  async function requestAiEnhance(section, text, applyFn, btn) {
    if (!text.trim()) {
      showToast("Please write some content first before enhancing with AI.", "warning");
      return;
    }
    const orig = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '<i class="bi bi-hourglass-split"></i> <span>Enhancing...</span>';
    try {
      const { data } = await apiPost("/resumes/ai/enhance", {
        section,
        text,
        target_role: window.USER_TARGET_ROLE || state.title,
      });
      if (data.ok && data.data?.enhanced_text) {
        showAiSuggestion(`Enhanced ${section}`, data.data.enhanced_text, applyFn);
      } else {
        showToast(data.error || "AI enhancement unavailable.", "warning");
      }
    } finally {
      btn.disabled = false;
      btn.innerHTML = orig;
    }
  }

  document.getElementById("ai-enhance-objective-btn").addEventListener("click", (e) => {
    requestAiEnhance("Career Objective", els.objective.value, (txt) => {
      state.career_objective = txt;
      els.objective.value = txt;
      renderPreview();
      markUnsaved();
    }, e.currentTarget);
  });

  document.getElementById("ai-enhance-internships-btn").addEventListener("click", (e) => {
    requestAiEnhance("Internships & Experience", els.internships.value, (txt) => {
      state.internships = txt;
      els.internships.value = txt;
      renderPreview();
      markUnsaved();
    }, e.currentTarget);
  });

  document.getElementById("ai-enhance-achievements-btn").addEventListener("click", (e) => {
    requestAiEnhance("Achievements", els.achievements.value, (txt) => {
      state.achievements = txt;
      els.achievements.value = txt;
      renderPreview();
      markUnsaved();
    }, e.currentTarget);
  });

  els.saveBtn.addEventListener("click", () => saveResume(true));

  // Live A4 Preview Renderer
  function renderPreview() {
    const contact = [state.email, state.phone, state.location, state.linkedin_url, state.github_url]
      .filter((v) => v && v.trim())
      .map(escapeHtml)
      .join(" &nbsp;|&nbsp; ");

    let html = `
      <div class="resume-header">
        <div class="resume-name text-[20px] font-bold">${escapeHtml(state.full_name || "Your Full Name")}</div>
        <div class="text-[11px] text-slate-600 mt-1">${contact || "email@example.com | +91 98765 43210 | City"}</div>
      </div>
    `;

    if ((state.career_objective || "").trim()) {
      html += `
        <div class="mb-3">
          <div class="resume-section-title text-[12px] font-bold pb-0.5 mb-1">Career Objective</div>
          <p class="text-[12px] text-slate-800 whitespace-pre-line">${escapeHtml(state.career_objective)}</p>
        </div>
      `;
    }

    if (state.educations.length > 0) {
      html += `<div class="mb-3"><div class="resume-section-title text-[12px] font-bold pb-0.5 mb-1">Education</div>`;
      state.educations.forEach((e) => {
        const years = [e.start_year, e.end_year].filter(Boolean).join(" - ");
        const meta = [years, e.gpa_or_percentage].filter(Boolean).join(" | ");
        html += `
          <div class="mb-1.5">
            <div class="flex justify-between font-semibold text-[12px]">
              <span>${escapeHtml(e.degree || "Degree")}</span>
              <span class="text-slate-600 font-normal">${escapeHtml(meta)}</span>
            </div>
            <div class="text-[11.5px] text-slate-700">${escapeHtml(e.institution || "")}</div>
          </div>
        `;
      });
      html += `</div>`;
    }

    if (state.skills.length > 0) {
      const tech = state.skills.filter((s) => s.category === "technical").map((s) => `${escapeHtml(s.name)} (${escapeHtml(s.proficiency)})`);
      const soft = state.skills.filter((s) => s.category === "soft").map((s) => escapeHtml(s.name));
      html += `<div class="mb-3"><div class="resume-section-title text-[12px] font-bold pb-0.5 mb-1">Skills</div>`;
      if (tech.length) html += `<p class="text-[12px]"><strong>Technical:</strong> ${tech.join(", ")}</p>`;
      if (soft.length) html += `<p class="text-[12px]"><strong>Soft Skills:</strong> ${soft.join(", ")}</p>`;
      html += `</div>`;
    }

    if (state.projects.length > 0) {
      html += `<div class="mb-3"><div class="resume-section-title text-[12px] font-bold pb-0.5 mb-1">Projects</div>`;
      state.projects.forEach((p) => {
        html += `
          <div class="mb-2">
            <div class="font-semibold text-[12px]">${escapeHtml(p.title || "Project Title")}${p.tech_stack ? ` <span class="font-normal text-slate-600">— ${escapeHtml(p.tech_stack)}</span>` : ""}</div>
            ${p.description ? `<p class="text-[12px] text-slate-800 whitespace-pre-line">${escapeHtml(p.description)}</p>` : ""}
          </div>
        `;
      });
      html += `</div>`;
    }

    if ((state.internships || "").trim()) {
      html += `
        <div class="mb-3">
          <div class="resume-section-title text-[12px] font-bold pb-0.5 mb-1">Internships &amp; Experience</div>
          <p class="text-[12px] text-slate-800 whitespace-pre-line">${escapeHtml(state.internships)}</p>
        </div>
      `;
    }

    if (state.certifications.length > 0) {
      html += `<div class="mb-3"><div class="resume-section-title text-[12px] font-bold pb-0.5 mb-1">Certifications</div><ul class="list-disc pl-4 text-[12px]">`;
      state.certifications.forEach((c) => {
        html += `<li>${escapeHtml(c.name || "")}${c.issuer ? ` — ${escapeHtml(c.issuer)}` : ""}${c.issue_date ? ` (${escapeHtml(c.issue_date)})` : ""}</li>`;
      });
      html += `</ul></div>`;
    }

    if ((state.achievements || "").trim()) {
      html += `
        <div class="mb-2">
          <div class="resume-section-title text-[12px] font-bold pb-0.5 mb-1">Achievements</div>
          <p class="text-[12px] text-slate-800 whitespace-pre-line">${escapeHtml(state.achievements)}</p>
        </div>
      `;
    }

    els.preview.innerHTML = html;
  }

  renderEducationList();
  renderSkillsList();
  renderProjectsList();
  renderCertsList();
  renderPreview();
  setStep(0);
});
