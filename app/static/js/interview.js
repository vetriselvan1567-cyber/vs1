/**
 * Interview Prep client-side controller: setup, one-question-at-a-time flow, AI evaluation, and Chart.js trend.
 */
document.addEventListener("DOMContentLoaded", () => {
  let selectedDifficulty = "Medium";
  let activeSession = null;
  let currentQIndex = 0;

  const stageTabs = document.querySelectorAll(".stage-tab");
  const stagePanels = document.querySelectorAll("[data-stage-panel]");

  function setStage(stage) {
    stageTabs.forEach((btn) => {
      const active = btn.dataset.stage === stage;
      btn.setAttribute("aria-current", active ? "page" : "false");
      btn.className = active
        ? "stage-tab inline-flex items-center gap-xs px-lg py-sm rounded bg-primary-container text-on-primary-container font-label text-label-md"
        : "stage-tab inline-flex items-center gap-xs px-lg py-sm rounded font-label text-label-md text-light-on-surface-muted dark:text-dark-on-surface-muted";
    });
    stagePanels.forEach((p) => {
      p.hidden = p.dataset.stagePanel !== stage;
    });
  }

  stageTabs.forEach((btn) => btn.addEventListener("click", () => setStage(btn.dataset.stage)));

  // Difficulty buttons
  document.querySelectorAll(".diff-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      selectedDifficulty = btn.dataset.diff;
      document.querySelectorAll(".diff-btn").forEach((b) => {
        const active = b === btn;
        b.setAttribute("aria-pressed", String(active));
        b.className = active
          ? "diff-btn py-sm px-md rounded border-2 border-primary bg-primary-container text-on-primary-container font-label text-label-md"
          : "diff-btn py-sm px-md rounded border border-light-outline-strong dark:border-dark-outline-strong bg-light-surface-card dark:bg-dark-surface-card font-label text-label-md";
      });
    });
  });

  function renderActiveQuestion() {
    if (!activeSession || !activeSession.questions || activeSession.questions.length === 0) {
      document.getElementById("session-empty").hidden = false;
      document.getElementById("session-active").hidden = true;
      return;
    }
    document.getElementById("session-empty").hidden = true;
    document.getElementById("session-active").hidden = false;

    const q = activeSession.questions[currentQIndex];
    document.getElementById("iv-session-meta").textContent =
      `${activeSession.job_role} · ${activeSession.category} · ${activeSession.difficulty}`;
    document.getElementById("iv-q-progress").textContent =
      `Question ${currentQIndex + 1} of ${activeSession.questions.length}`;
    document.getElementById("iv-topic-hint").textContent = q.topic_hint || activeSession.category;
    document.getElementById("iv-question-text").textContent = q.question_text;
    document.getElementById("iv-answer-input").value = q.answer ? q.answer.answer_text : "";

    document.getElementById("iv-prev-q").disabled = currentQIndex === 0;
    document.getElementById("iv-next-q").disabled = currentQIndex >= activeSession.questions.length - 1;

    if (q.answer) {
      renderFeedback(q.question_text, q.answer);
    }
  }

  function renderFeedback(questionText, ev) {
    document.getElementById("feedback-empty").hidden = true;
    document.getElementById("feedback-content").hidden = false;
    document.getElementById("fb-question-title").textContent = questionText;
    document.getElementById("fb-score").textContent = `${Number(ev.score).toFixed(1)} / 10`;
    document.getElementById("fb-summary").textContent = ev.feedback || "";
    document.getElementById("fb-strengths").innerHTML = (ev.strengths || []).map((s) => `<li>${escapeHtml(s)}</li>`).join("");
    document.getElementById("fb-improvements").innerHTML = (ev.improvements || []).map((i) => `<li>${escapeHtml(i)}</li>`).join("");
    document.getElementById("fb-sample-answer").textContent = ev.sample_answer || "Sample answer unavailable.";
  }

  // Start Interview
  document.getElementById("start-interview-btn").addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    const orig = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '<i class="bi bi-hourglass-split"></i> <span>AI is generating questions...</span>';

    try {
      const { data } = await apiPost("/interview/start", {
        job_role: document.getElementById("iv-role").value,
        category: document.getElementById("iv-category").value,
        difficulty: selectedDifficulty,
        count: Number(document.getElementById("iv-count").value),
      });
      if (data.ok && data.session) {
        activeSession = data.session;
        currentQIndex = 0;
        renderActiveQuestion();
        setStage("session");
        showToast("Interview session started!", "success");
      } else {
        showToast(data.error || "Could not start interview session.", "warning");
      }
    } finally {
      btn.disabled = false;
      btn.innerHTML = orig;
    }
  });

  document.getElementById("iv-prev-q").addEventListener("click", () => {
    if (currentQIndex > 0) {
      currentQIndex--;
      renderActiveQuestion();
    }
  });

  document.getElementById("iv-next-q").addEventListener("click", () => {
    if (activeSession && currentQIndex < activeSession.questions.length - 1) {
      currentQIndex++;
      renderActiveQuestion();
    }
  });

  // Submit Answer
  document.getElementById("iv-submit-answer-btn").addEventListener("click", async (e) => {
    if (!activeSession) return;
    const q = activeSession.questions[currentQIndex];
    const answerText = document.getElementById("iv-answer-input").value.trim();
    if (!answerText) {
      showToast("Please write an answer before submitting.", "warning");
      return;
    }

    const btn = e.currentTarget;
    const orig = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '<i class="bi bi-hourglass-split"></i> <span>AI is evaluating...</span>';

    try {
      const { data } = await apiPost(`/interview/session/${activeSession.id}/answer`, {
        question_id: q.id,
        answer_text: answerText,
      });
      if (data.ok) {
        activeSession = data.session;
        renderFeedback(q.question_text, data.evaluation);
        setStage("feedback");
        if (data.ai_warning) {
          showToast(`Answer saved. ${data.ai_warning}`, "warning");
        } else {
          showToast("Answer evaluated by AI!", "success");
        }
      } else {
        showToast(data.error || "Evaluation failed.", "danger");
      }
    } finally {
      btn.disabled = false;
      btn.innerHTML = orig;
    }
  });

  document.getElementById("fb-continue-btn").addEventListener("click", () => {
    if (activeSession && currentQIndex < activeSession.questions.length - 1) {
      currentQIndex++;
      renderActiveQuestion();
      setStage("session");
    } else {
      setStage("history");
      window.location.reload();
    }
  });

  // Open Past Session
  document.querySelectorAll("[data-open-session]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const resp = await fetch(`/interview/session/${btn.dataset.openSession}`);
      const data = await resp.json();
      if (data.ok && data.session) {
        activeSession = data.session;
        const firstUnanswered = activeSession.questions.findIndex((q) => !q.answer);
        currentQIndex = firstUnanswered >= 0 ? firstUnanswered : 0;
        renderActiveQuestion();
        setStage("session");
      }
    });
  });

  // Trend Chart
  const trendCtx = document.getElementById("interviewTrendChart");
  if (trendCtx && Array.isArray(window.INTERVIEW_TREND_SCORES) && window.INTERVIEW_TREND_SCORES.length > 0) {
    new Chart(trendCtx, {
      type: "line",
      data: {
        labels: window.INTERVIEW_TREND_LABELS,
        datasets: [{
          label: "Average Score (/10)",
          data: window.INTERVIEW_TREND_SCORES,
          borderColor: "#4F46E5",
          backgroundColor: "rgba(79, 70, 229, 0.12)",
          tension: 0.3,
          fill: true,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: { y: { min: 0, max: 10 } },
      },
    });
  }
});
