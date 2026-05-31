const CATEGORY_COLORS = {
  "Billing & Payments": "#60a5fa",
  "Technical Issue": "#38bdf8",
  "Account Management": "#a855f7",
  "Feature Request": "#22c55e",
  "Bug Report": "#ef4444",
  "General Inquiry": "#94a3b8",
  "Cancellation & Refunds": "#fb923c",
};

const PRIORITY_COLORS = {
  Urgent: "#ef4444",
  High: "#fb923c",
  Medium: "#f59e0b",
  Low: "#22c55e",
};

const sampleTickets = [
  "I was charged twice for this month's subscription and nobody has replied. This is unacceptable and I need a refund immediately.",
  "The dashboard keeps crashing when I try to export reports. It worked yesterday but now it fails every time.",
  "Could you add Slack alerts when a new high priority ticket arrives? Our team would use that every day.",
  "Hi, how do I invite a new teammate and change their permissions?",
];

let categoryChart;
let priorityChart;
let latestResponse = "";

const $ = (selector) => document.querySelector(selector);

function categoryClass(category) {
  return {
    "Billing & Payments": "badge-billing",
    "Technical Issue": "badge-technical",
    "Account Management": "badge-account",
    "Feature Request": "badge-feature",
    "Bug Report": "badge-bug",
    "General Inquiry": "badge-general",
    "Cancellation & Refunds": "badge-cancellation",
  }[category] || "badge-general";
}

function themeTextColor() {
  return getComputedStyle(document.documentElement).getPropertyValue("--muted-strong").trim();
}

function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  localStorage.setItem("ticketsense-theme", theme);
  if (categoryChart && priorityChart) {
    updateChartsTheme();
  }
}

function updateChartsTheme() {
  const color = themeTextColor();
  [categoryChart, priorityChart].forEach((chart) => {
    chart.options.plugins.legend.labels.color = color;
    chart.update();
  });
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || "Something went wrong.");
  }
  return data;
}

function renderResult(ticket) {
  $("#emptyResult").classList.add("hidden");
  $("#resultContent").classList.remove("hidden");

  const badge = $("#categoryBadge");
  badge.textContent = ticket.category;
  badge.className = `badge ${categoryClass(ticket.category)}`;

  $("#confidenceScore").textContent = `${ticket.confidence}%`;
  $("#priorityValue").textContent = ticket.priority;
  $("#priorityValue").className = `priority-${ticket.priority.toLowerCase()}`;
  $("#sentimentValue").textContent = ticket.sentiment;
  $("#sentimentValue").className = `sentiment-${ticket.sentiment.toLowerCase()}`;
  $("#responseText").textContent = ticket.suggested_response;
  latestResponse = ticket.suggested_response;

  $("#keywordList").innerHTML = ticket.keywords.map((word) => `<span>${word}</span>`).join("");
}

function formatTime(isoDate) {
  return new Intl.DateTimeFormat(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(isoDate));
}

function truncate(text, length = 120) {
  return text.length > length ? `${text.slice(0, length).trim()}...` : text;
}

function renderHistory(history) {
  const table = $("#historyTable");
  if (!history.length) {
    table.innerHTML = '<tr><td colspan="5" class="table-empty">No analyzed tickets yet.</td></tr>';
    return;
  }

  table.innerHTML = history.map((ticket) => `
    <tr>
      <td class="message-cell">${truncate(ticket.message)}</td>
      <td><span class="badge ${categoryClass(ticket.category)}">${ticket.category}</span></td>
      <td><strong class="priority-${ticket.priority.toLowerCase()}">${ticket.priority}</strong></td>
      <td><strong class="sentiment-${ticket.sentiment.toLowerCase()}">${ticket.sentiment}</strong></td>
      <td>${formatTime(ticket.timestamp)}</td>
    </tr>
  `).join("");
}

function createCharts() {
  const legend = {
    labels: {
      color: themeTextColor(),
      boxWidth: 12,
      boxHeight: 12,
      usePointStyle: true,
    },
  };

  categoryChart = new Chart($("#categoryChart"), {
    type: "doughnut",
    data: {
      labels: Object.keys(CATEGORY_COLORS),
      datasets: [{ data: Object.keys(CATEGORY_COLORS).map(() => 0), backgroundColor: Object.values(CATEGORY_COLORS), borderWidth: 0 }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "68%",
      plugins: { legend },
      animation: { duration: 600, easing: "easeOutQuart" },
    },
  });

  priorityChart = new Chart($("#priorityChart"), {
    type: "bar",
    data: {
      labels: Object.keys(PRIORITY_COLORS),
      datasets: [{ data: Object.keys(PRIORITY_COLORS).map(() => 0), backgroundColor: Object.values(PRIORITY_COLORS), borderRadius: 8 }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false, labels: legend.labels } },
      scales: {
        x: { grid: { display: false }, ticks: { color: themeTextColor() } },
        y: { beginAtZero: true, ticks: { precision: 0, color: themeTextColor() }, grid: { color: "rgba(148, 163, 184, 0.16)" } },
      },
      animation: { duration: 600, easing: "easeOutQuart" },
    },
  });
}

function updateCharts(summary) {
  categoryChart.data.datasets[0].data = Object.keys(CATEGORY_COLORS).map((category) => summary.categories[category] || 0);
  priorityChart.data.datasets[0].data = Object.keys(PRIORITY_COLORS).map((priority) => summary.priorities[priority] || 0);
  categoryChart.update();
  priorityChart.update();
}

function updateStats(history, summary) {
  $("#totalTickets").textContent = summary.total;
  $("#urgentTickets").textContent = summary.priorities.Urgent || 0;
  const average = history.length
    ? Math.round(history.reduce((sum, ticket) => sum + ticket.confidence, 0) / history.length)
    : 0;
  $("#avgConfidence").textContent = `${average}%`;
}

async function refreshDashboard() {
  const [history, summary] = await Promise.all([api("/api/history"), api("/api/summary")]);
  renderHistory(history);
  updateCharts(summary);
  updateStats(history, summary);
}

async function classifyTicket(message) {
  const button = $(".primary-button");
  button.disabled = true;
  button.textContent = "Analyzing...";
  try {
    const ticket = await api("/api/classify", {
      method: "POST",
      body: JSON.stringify({ message }),
    });
    renderResult(ticket);
    await refreshDashboard();
  } finally {
    button.disabled = false;
    button.textContent = "Classify Ticket";
  }
}

function bindEvents() {
  $("#ticketForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = $("#ticketMessage").value.trim();
    if (!message) {
      $("#ticketMessage").focus();
      return;
    }
    await classifyTicket(message);
  });

  $("#sampleButton").addEventListener("click", () => {
    const ticket = sampleTickets[Math.floor(Math.random() * sampleTickets.length)];
    $("#ticketMessage").value = ticket;
    $("#ticketMessage").focus();
  });

  $("#copyResponse").addEventListener("click", async () => {
    if (!latestResponse) return;
    await navigator.clipboard.writeText(latestResponse);
    $("#copyResponse").textContent = "Copied";
    setTimeout(() => {
      $("#copyResponse").textContent = "Copy";
    }, 1400);
  });

  $("#clearHistory").addEventListener("click", async () => {
    await api("/api/history", { method: "DELETE" });
    await refreshDashboard();
  });

  $("#themeToggle").addEventListener("click", () => {
    const nextTheme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    applyTheme(nextTheme);
  });
}

document.addEventListener("DOMContentLoaded", async () => {
  createCharts();
  bindEvents();
  await refreshDashboard();
});
