/* ============================================================
   CricketGPT — IPL Match Prediction
   Main JavaScript  |  v2.0.0
   ============================================================ */

"use strict";

// ─── Global State ────────────────────────────────────────────
const state = {
  theme:       localStorage.getItem("theme") || "dark",
  isLoading:   false,
  chatLoading: false,
};

// ─── Initialisation ──────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  applyTheme(state.theme);
  checkStatus();
  initSidebarScroll();
  loadFormBadges();
  initAutoResize();
  setInterval(checkStatus, 30_000);   // poll every 30 s
});

// ─── Theme Toggle ─────────────────────────────────────────────
function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  const icon = document.getElementById("themeIcon");
  if (icon) {
    icon.className = theme === "dark"
      ? "bi bi-sun-fill"
      : "bi bi-moon-stars-fill";
  }
  localStorage.setItem("theme", theme);
  state.theme = theme;
}

document.getElementById("themeToggle")?.addEventListener("click", () => {
  applyTheme(state.theme === "dark" ? "light" : "dark");
});

// ─── Status Check ─────────────────────────────────────────────
async function checkStatus() {
  const dot  = document.getElementById("statusDot");
  const text = document.getElementById("statusText");
  try {
    const res  = await fetch("/api/status");
    const data = await res.json();
    if (data.watsonx_connected) {
      dot.className  = "status-dot connected";
      text.textContent = "Watsonx Connected";
      const modelEl = document.getElementById("stat-model");
      if (modelEl) modelEl.textContent = "Granite";
    } else {
      dot.className  = "status-dot demo-mode";
      text.textContent = "Demo Mode";
    }
  } catch {
    dot.className  = "status-dot error";
    text.textContent = "Offline";
  }
}

// ─── Sidebar Scroll Highlight ─────────────────────────────────
function initSidebarScroll() {
  const sections = document.querySelectorAll("section[id]");
  const links    = document.querySelectorAll(".sidebar-link[data-section]");

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          const id = entry.target.id;
          links.forEach((l) => {
            l.classList.toggle("active", l.dataset.section === id);
          });
        }
      });
    },
    { rootMargin: "-40% 0px -40% 0px", threshold: 0 }
  );

  sections.forEach((s) => observer.observe(s));
}

function scrollToSection(id) {
  const el = document.getElementById(id);
  if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
}

// ─── Lazy Form Badges ─────────────────────────────────────────
function loadFormBadges() {
  // IPL 2026 — Season 19 final group-stage form (last 5 matches)
  const formData = {
    RCB:  ["W","W","W","L","W"],
    CSK:  ["W","W","L","W","W"],
    KKR:  ["W","L","W","W","L"],
    PBKS: ["W","W","L","W","L"],
    DC:   ["L","W","W","L","W"],
    RR:   ["W","L","W","L","W"],
    LSG:  ["L","W","L","W","L"],
    MI:   ["L","L","W","L","W"],
    SRH:  ["L","W","L","L","L"],
    GT:   ["L","L","L","W","L"],
  };

  Object.entries(formData).forEach(([team, form]) => {
    const el = document.getElementById(`form-${team}`);
    if (!el) return;
    el.innerHTML = form
      .map((r) => `<span class="form-${r.toLowerCase()}">${r}</span>`)
      .join("");
  });
}

// ─── Auto-resize Textarea ─────────────────────────────────────
function initAutoResize() {
  const ta = document.getElementById("chatInput");
  if (!ta) return;
  ta.addEventListener("input", () => {
    ta.style.height = "auto";
    ta.style.height = Math.min(ta.scrollHeight, 100) + "px";
  });
}

// ═══════════════════════════════════════════════════════════════
//  MATCH PREDICTOR
// ═══════════════════════════════════════════════════════════════

async function runPrediction() {
  const team1  = document.getElementById("team1Select").value;
  const team2  = document.getElementById("team2Select").value;
  const venue  = document.getElementById("venueSelect").value;
  const query  = document.getElementById("contextInput").value;

  if (!team1 || !team2) {
    showToast("Please select both Team 1 and Team 2.", "warning");
    return;
  }
  if (team1 === team2) {
    showToast("Team 1 and Team 2 cannot be the same.", "warning");
    return;
  }

  const btn = document.getElementById("predictBtn");
  const resultArea = document.getElementById("predictionResult");

  // Show loading state
  btn.disabled = true;
  btn.innerHTML = `<span class="spinner-border spinner-border-sm me-2"></span>Analysing…`;
  resultArea.innerHTML = `
    <div class="predict-loading">
      <div class="spinner-border text-primary" role="status"></div>
      <p>IBM Watsonx.ai is analysing the match…</p>
      <small class="text-muted">Evaluating team form, head-to-head, venue & player stats</small>
    </div>`;

  try {
    const res  = await fetch("/api/predict", {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ team1, team2, venue, query }),
    });
    const data = await res.json();

    if (data.error) {
      showToast(data.error, "danger");
      resultArea.innerHTML = `<div class="empty-state">
        <div class="empty-icon">⚠️</div>
        <h5>Prediction Failed</h5>
        <p class="text-muted">${data.error}</p>
      </div>`;
      return;
    }

    renderPrediction(data, resultArea);
  } catch (err) {
    showToast("Network error. Please try again.", "danger");
    resultArea.innerHTML = `<div class="empty-state">
      <div class="empty-icon">🔌</div>
      <h5>Connection Error</h5>
      <p class="text-muted">Could not reach the server. Please refresh and try again.</p>
    </div>`;
  } finally {
    btn.disabled = false;
    btn.innerHTML = `<i class="bi bi-stars me-2"></i>Generate AI Prediction`;
  }
}

function renderPrediction(data, container) {
  const p1 = data.team1_prob;
  const p2 = data.team2_prob;
  const isDemo = data.demo_mode;

  const analysisHtml = marked.parse(data.analysis || "");

  container.innerHTML = `
    ${isDemo ? '<div class="demo-badge"><i class="bi bi-info-circle me-1"></i>Demo Mode — Connect IBM Watsonx.ai for real AI predictions</div>' : ""}

    <!-- Win Probability -->
    <div class="prob-header">
      <h5>🏆 Match Prediction: ${data.team1_name} vs ${data.team2_name}</h5>
      ${data.venue ? `<small class="text-muted"><i class="bi bi-geo-alt me-1"></i>${data.venue}</small>` : ""}
    </div>

    <div class="prob-section">
      <!-- Winner Banner -->
      <div class="winner-banner">
        <div class="winner-trophy">🏆</div>
        <div>
          <div class="winner-label">Predicted Winner</div>
          <div class="winner-name">${data.winner_name}</div>
        </div>
      </div>

      <!-- Probability Bar -->
      <div class="d-flex justify-content-between align-items-center mb-1">
        <div>
          <div class="prob-value text-primary">${p1}%</div>
          <div class="prob-labels">${data.team1_name}</div>
        </div>
        <div class="text-center text-muted fw-bold">WIN PROBABILITY</div>
        <div class="text-end">
          <div class="prob-value text-warning">${p2}%</div>
          <div class="prob-labels">${data.team2_name}</div>
        </div>
      </div>
      <div class="prob-bar-wrapper">
        <div class="prob-fill-t1" style="width: 0%" data-target="${p1}%"></div>
        <div class="prob-fill-t2" style="width: 0%" data-target="${p2}%"></div>
      </div>
    </div>

    <!-- Analysis -->
    <div class="analysis-section">${analysisHtml}</div>
  `;

  // Animate probability bars
  requestAnimationFrame(() => {
    container.querySelector(".prob-fill-t1").style.width = `${p1}%`;
    container.querySelector(".prob-fill-t2").style.width = `${p2}%`;
  });
}

// ═══════════════════════════════════════════════════════════════
//  CHAT
// ═══════════════════════════════════════════════════════════════

function handleChatKey(event) {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    sendChat();
  }
}

async function sendChat() {
  if (state.chatLoading) return;
  const input   = document.getElementById("chatInput");
  const message = input.value.trim();
  if (!message) return;

  state.chatLoading = true;
  const sendBtn = document.getElementById("sendBtn");
  sendBtn.disabled = true;
  input.value = "";
  input.style.height = "auto";

  // Append user message
  appendChatMessage("user", message);

  // Show typing indicator
  const typingId = appendTyping();

  try {
    const res  = await fetch("/api/chat", {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ message }),
    });
    const data = await res.json();

    removeTyping(typingId);

    if (data.error) {
      appendChatMessage("bot", `⚠️ Error: ${data.error}`);
    } else {
      appendChatMessage("bot", data.response, data.demo_mode);
    }
  } catch {
    removeTyping(typingId);
    appendChatMessage("bot", "⚠️ Network error — please check your connection and try again.");
  } finally {
    state.chatLoading = false;
    sendBtn.disabled  = false;
    input.focus();
  }
}

function sendQuickMsg(msg) {
  const input = document.getElementById("chatInput");
  input.value = msg;
  sendChat();
}

function appendChatMessage(role, text, demoMode = false) {
  const messages = document.getElementById("chatMessages");
  const isBot    = role === "bot";

  const time = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

  const div  = document.createElement("div");
  div.className = `chat-msg ${role}`;

  const htmlContent = isBot ? marked.parse(text) : escapeHtml(text);

  div.innerHTML = `
    <div class="msg-avatar">
      <i class="bi bi-${isBot ? "robot" : "person-fill"}"></i>
    </div>
    <div class="msg-bubble">
      <div class="msg-content">${htmlContent}</div>
      <div class="msg-time">${time}${demoMode ? " · Demo" : ""}</div>
    </div>
  `;

  messages.appendChild(div);
  messages.scrollTop = messages.scrollHeight;
  return div;
}

function appendTyping() {
  const messages = document.getElementById("chatMessages");
  const id = "typing-" + Date.now();

  const div = document.createElement("div");
  div.className = "chat-msg bot";
  div.id = id;
  div.innerHTML = `
    <div class="msg-avatar">
      <i class="bi bi-robot"></i>
    </div>
    <div class="msg-bubble">
      <div class="msg-content">
        <div class="typing-dots">
          <span></span><span></span><span></span>
        </div>
      </div>
    </div>
  `;

  messages.appendChild(div);
  messages.scrollTop = messages.scrollHeight;
  return id;
}

function removeTyping(id) {
  const el = document.getElementById(id);
  if (el) el.remove();
}

async function clearChat() {
  try {
    await fetch("/api/clear-chat", { method: "POST" });
  } catch { /* silent */ }

  const messages = document.getElementById("chatMessages");
  messages.innerHTML = `
    <div class="chat-msg bot">
      <div class="msg-avatar">
        <i class="bi bi-robot"></i>
      </div>
      <div class="msg-bubble">
        <div class="msg-content">
          Chat cleared! Ask me anything about IPL — predictions, standings, player stats or venue analysis.
        </div>
        <div class="msg-time">Just now</div>
      </div>
    </div>
  `;
}

// ═══════════════════════════════════════════════════════════════
//  TEAM MODAL
// ═══════════════════════════════════════════════════════════════

async function viewTeam(code) {
  const modal = new bootstrap.Modal(document.getElementById("teamModal"));
  const title = document.getElementById("teamModalTitle");
  const body  = document.getElementById("teamModalBody");

  title.textContent = code;
  body.innerHTML    = `<div class="text-center py-4">
    <div class="spinner-border text-primary" role="status"></div>
    <p class="mt-2 text-muted">Loading team stats…</p>
  </div>`;

  modal.show();

  try {
    const res  = await fetch(`/api/team/${code}`);
    const data = await res.json();

    if (data.error) {
      body.innerHTML = `<p class="text-danger">${data.error}</p>`;
      return;
    }

    const form = (data.form || []).map((r) =>
      `<span class="form-${r.toLowerCase()}">${r}</span>`
    ).join(" ");

    body.innerHTML = `
      <div class="row g-3">
        <div class="col-12">
          <h4 style="color:${data.color}">${data.name}</h4>
          ${data.titles > 0 ? `<p>🏆 <strong>${data.titles} IPL Title${data.titles > 1 ? "s" : ""}</strong></p>` : ""}
        </div>

        <div class="col-6 col-md-3">
          <div class="stat-card">
            <div class="stat-value text-success">${data.wins}</div>
            <div class="stat-label">Wins</div>
          </div>
        </div>
        <div class="col-6 col-md-3">
          <div class="stat-card">
            <div class="stat-value text-danger">${data.losses}</div>
            <div class="stat-label">Losses</div>
          </div>
        </div>
        <div class="col-6 col-md-3">
          <div class="stat-card">
            <div class="stat-value">${data.win_pct}%</div>
            <div class="stat-label">Win Rate</div>
          </div>
        </div>
        <div class="col-6 col-md-3">
          <div class="stat-card">
            <div class="stat-value">${data.avg_score}</div>
            <div class="stat-label">Avg Score</div>
          </div>
        </div>

        <div class="col-12">
          <label class="form-label">Recent Form</label>
          <div class="form-badges">${form}</div>
        </div>

        <div class="col-12 mt-2">
          <button class="btn btn-primary w-100" onclick="askAboutTeam('${code}', '${data.name}')">
            <i class="bi bi-stars me-2"></i>Ask AI about ${data.name}
          </button>
        </div>
      </div>
    `;
  } catch {
    body.innerHTML = `<p class="text-danger">Failed to load team stats.</p>`;
  }
}

function askAboutTeam(code, name) {
  // Close modal, scroll to chat, pre-fill query
  bootstrap.Modal.getInstance(document.getElementById("teamModal"))?.hide();
  scrollToSection("chat");
  setTimeout(() => {
    const input = document.getElementById("chatInput");
    input.value = `Tell me about ${name} (${code}) — their current form, key players, strengths and weaknesses.`;
    input.focus();
  }, 400);
}

// ═══════════════════════════════════════════════════════════════
//  UTILITIES
// ═══════════════════════════════════════════════════════════════

function showToast(msg, type = "info") {
  const toastEl = document.getElementById("appToast");
  const toastMsg = document.getElementById("toastMsg");
  if (!toastEl || !toastMsg) return;

  const iconMap = { info: "info-circle-fill", warning: "exclamation-triangle-fill", danger: "x-circle-fill", success: "check-circle-fill" };
  const colorMap = { info: "text-primary", warning: "text-warning", danger: "text-danger", success: "text-success" };

  toastEl.querySelector(".toast-header i").className =
    `bi bi-${iconMap[type] || "info-circle-fill"} ${colorMap[type] || "text-primary"} me-2`;
  toastMsg.textContent = msg;

  const toast = new bootstrap.Toast(toastEl, { delay: 4000 });
  toast.show();
}

function escapeHtml(str) {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

// ─── Configure marked.js ──────────────────────────────────────
if (typeof marked !== "undefined") {
  marked.setOptions({
    breaks:   true,
    gfm:      true,
    sanitize: false,
  });
}
