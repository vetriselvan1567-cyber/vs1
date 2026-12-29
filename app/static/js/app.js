/**
 * Global UI interactions: theme toggle, mobile drawer, user dropdown, CSRF fetch helper, and Ollama status.
 */

function getCsrfToken() {
  const meta = document.querySelector('meta[name="csrf-token"]');
  return meta ? meta.getAttribute("content") : "";
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str == null ? "" : String(str);
  return div.innerHTML;
}

function showToast(message, type = "info") {
  const container = document.getElementById("toast-container");
  if (!container) return;

  const palette = {
    success: "bg-success-container text-on-success-container border-success/30",
    danger: "bg-danger-container text-on-danger-container border-danger/30",
    warning: "bg-warning-container text-on-warning-container border-warning/30",
    info: "bg-primary-container text-on-primary-container border-primary/30",
  };
  const icons = {
    success: "bi-check-circle-fill",
    danger: "bi-exclamation-triangle-fill",
    warning: "bi-exclamation-circle-fill",
    info: "bi-info-circle-fill",
  };

  const el = document.createElement("div");
  el.setAttribute("role", "alert");
  el.className = `flex items-start gap-sm px-lg py-md rounded-md border shadow-md font-label text-label-md transition-opacity duration-150 ${palette[type] || palette.info}`;
  el.innerHTML = `
    <i class="bi ${icons[type] || icons.info} mt-0.5 shrink-0" aria-hidden="true"></i>
    <span class="flex-1">${escapeHtml(message)}</span>
    <button type="button" class="ml-sm opacity-70 hover:opacity-100" aria-label="Dismiss notification">
      <i class="bi bi-x-lg text-caption-sm"></i>
    </button>
  `;
  el.querySelector("button").addEventListener("click", () => el.remove());
  container.appendChild(el);
  setTimeout(() => {
    el.style.opacity = "0";
    setTimeout(() => el.remove(), 200);
  }, 5500);
}

async function apiPost(url, payload) {
  const resp = await fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": getCsrfToken(),
      "X-Requested-With": "XMLHttpRequest",
    },
    body: JSON.stringify(payload || {}),
  });
  const data = await resp.json().catch(() => ({ ok: false, error: "Unexpected server response." }));
  return { status: resp.status, data };
}

document.addEventListener("DOMContentLoaded", () => {
  // Theme Toggle
  const themeBtn = document.getElementById("theme-toggle");
  const root = document.documentElement;
  if (document.body.dataset.authenticated !== "true") {
    const savedTheme = localStorage.getItem("acc_theme");
    if (savedTheme === "dark") root.classList.add("dark");
    else if (savedTheme === "light") root.classList.remove("dark");
  }
  const updateThemeIcon = () => {
    if (!themeBtn) return;
    const isDark = root.classList.contains("dark");
    themeBtn.innerHTML = isDark
      ? '<i class="bi bi-sun text-body-md" aria-hidden="true"></i>'
      : '<i class="bi bi-moon-stars text-body-md" aria-hidden="true"></i>';
  };
  updateThemeIcon();

  if (themeBtn) {
    themeBtn.addEventListener("click", async () => {
      const isDark = root.classList.toggle("dark");
      const newTheme = isDark ? "dark" : "light";
      localStorage.setItem("acc_theme", newTheme);
      updateThemeIcon();
      if (document.body.dataset.authenticated === "true") {
        try {
          await apiPost("/profile/theme", { theme: newTheme });
        } catch (_e) {
          // Ignore network error on theme preference persistence
        }
      }
    });
  }

  // Mobile Drawer
  const drawer = document.getElementById("mobile-drawer");
  const backdrop = document.getElementById("mobile-drawer-backdrop");
  const openBtn = document.getElementById("drawer-open-btn");
  const closeBtn = document.getElementById("drawer-close-btn");

  const setDrawer = (open) => {
    if (!drawer || !backdrop) return;
    drawer.hidden = !open;
    backdrop.hidden = !open;
    if (openBtn) openBtn.setAttribute("aria-expanded", String(open));
  };
  if (openBtn) openBtn.addEventListener("click", () => setDrawer(true));
  if (closeBtn) closeBtn.addEventListener("click", () => setDrawer(false));
  if (backdrop) backdrop.addEventListener("click", () => setDrawer(false));

  // Collapsible Desktop Sidebar
  const desktopSidebar = document.getElementById("desktop-sidebar");
  const sidebarToggleBtn = document.getElementById("sidebar-toggle-btn");
  const applySidebarState = (collapsed) => {
    if (!desktopSidebar) return;
    desktopSidebar.classList.toggle("is-collapsed", collapsed);
    if (sidebarToggleBtn) {
      sidebarToggleBtn.setAttribute("aria-expanded", String(!collapsed));
      sidebarToggleBtn.setAttribute("title", collapsed ? "Expand sidebar" : "Collapse sidebar");
    }
  };
  if (desktopSidebar) {
    const savedCollapsed = localStorage.getItem("acc_sidebar_collapsed") === "true";
    applySidebarState(savedCollapsed);
    if (sidebarToggleBtn) {
      sidebarToggleBtn.addEventListener("click", () => {
        const nextCollapsed = !desktopSidebar.classList.contains("is-collapsed");
        applySidebarState(nextCollapsed);
        localStorage.setItem("acc_sidebar_collapsed", String(nextCollapsed));
      });
    }
  }

  // User Dropdown Menu
  const userMenuBtn = document.getElementById("user-menu-btn");
  const userMenuDropdown = document.getElementById("user-menu-dropdown");
  if (userMenuBtn && userMenuDropdown) {
    userMenuBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      const willOpen = userMenuDropdown.hidden;
      userMenuDropdown.hidden = !willOpen;
      userMenuBtn.setAttribute("aria-expanded", String(willOpen));
    });
    document.addEventListener("click", (e) => {
      if (!userMenuDropdown.hidden && !userMenuDropdown.contains(e.target) && e.target !== userMenuBtn) {
        userMenuDropdown.hidden = true;
        userMenuBtn.setAttribute("aria-expanded", "false");
      }
    });
  }

  // Live Ollama Status Check (for authenticated workspace sidebar)
  const statusBadge = document.getElementById("ollama-status-badge");
  const statusModel = document.getElementById("ollama-status-model");
  if (statusBadge && document.body.dataset.authenticated === "true") {
    fetch("/api/ollama-status")
      .then((r) => r.json())
      .then((st) => {
        if (st.available) {
          statusBadge.className =
            "inline-flex items-center gap-xs px-sm py-xs rounded-full bg-success-container text-on-success-container font-caption text-caption-sm whitespace-nowrap";
          statusBadge.innerHTML = '<i class="bi bi-check-circle-fill" aria-hidden="true"></i><span>Ollama Ready</span>';
        } else {
          statusBadge.className =
            "inline-flex items-center gap-xs px-sm py-xs rounded-full bg-warning-container text-on-warning-container font-caption text-caption-sm whitespace-nowrap";
          statusBadge.innerHTML = '<i class="bi bi-exclamation-triangle-fill" aria-hidden="true"></i><span>Ollama Offline</span>';
        }
        if (statusModel && st.model) {
          statusModel.textContent = `Model: ${st.model} · Localhost`;
        }
      })
      .catch(() => {});
  }
});
