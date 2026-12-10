document.addEventListener("DOMContentLoaded", async () => {
    const $ = id => document.getElementById(id);
    const number = value => Number(value || 0).toLocaleString();
    const tableBody = $("signals-table-body");
    const searchInput = $("signal-search");
    const noResults = $("no-results");
    let signals = [];

    const dateElement = $("current-date");
    if (dateElement) dateElement.textContent = new Date().toLocaleDateString("en-US", { weekday: "long", year: "numeric", month: "long", day: "numeric" });

    function renderSignals(rows) {
        if (!tableBody) return;
        tableBody.innerHTML = rows.map(signal => {
            const risk = String(signal.risk || "Unclassified").toLowerCase().replace(/[^a-z-]/g, "");
            return `<tr><td>${escapeHtml(signal.ingredient)}</td><td>${escapeHtml(signal.effect)}</td><td><span class="risk-badge risk-${risk}">${escapeHtml(signal.risk)}</span></td><td><span class="status-text">${escapeHtml(signal.status)}</span></td></tr>`;
        }).join("");
        if (noResults) noResults.classList.toggle("d-none", rows.length > 0);
    }

    function escapeHtml(value) {
        return String(value ?? "").replace(/[&<>"']/g, char => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
    }

    function drawChart(canvasId, type, labels, values, label, colors) {
        const canvas = $(canvasId);
        if (!canvas || typeof Chart === "undefined") return;
        new Chart(canvas, { type, data: { labels, datasets: [{ label, data: values, borderColor: colors?.[0] || "#0066cc", backgroundColor: type === "line" ? "rgba(0,102,204,.10)" : (colors || ["#0066cc", "#7a7a7a", "#b7c4d3"]), borderWidth: type === "line" ? 2 : 0, fill: type === "line", tension: .3, borderRadius: 5 }] }, options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: type !== "line", position: "bottom" } }, scales: type === "line" ? { y: { beginAtZero: true } } : {} } });
    }

    try {
        const [summary, ingredients, signalsData, trends] = await Promise.all([
            CurelyticsAPI.dashboardSummary(), CurelyticsAPI.topIngredients(), CurelyticsAPI.signals(), CurelyticsAPI.trends(12)
        ]);
        const kpis = document.querySelectorAll(".dashboard-page .kpi-card h2");
        if (kpis[0]) kpis[0].textContent = number(summary.total_ingredients);
        if (kpis[1]) kpis[1].textContent = number(summary.total_reports);
        if (kpis[2]) kpis[2].textContent = number(summary.total_signals);
        if (kpis[3]) kpis[3].textContent = number(summary.total_effects);
        document.querySelectorAll(".dashboard-page .kpi-caption").forEach(el => el.textContent = "Illustrative demo data");

        const list = $("top-ingredients-list");
        if (list) {
            const max = Math.max(1, ...ingredients.map(item => item.reports));
            list.innerHTML = ingredients.length ? ingredients.map(item => `<div class="ingredient-item"><div class="ingredient-info"><span>${escapeHtml(item.name)}</span><span>${number(item.reports)}</span></div><div class="ingredient-progress"><div style="width:${Math.round(item.reports / max * 100)}%"></div></div></div>`).join("") : "<p class='text-muted'>No demo ingredient data available.</p>";
        }
        signals = signalsData;
        renderSignals(signals);
        drawChart("adverseTrendChart", "line", trends.map(x => x.month), trends.map(x => x.reports), "Reports");
        const risks = ["High", "Medium", "Low"].map(level => signals.filter(s => String(s.risk).toLowerCase() === level.toLowerCase()).length);
        drawChart("riskDistributionChart", "doughnut", ["High", "Medium", "Low"], risks, "Signals", ["#d94f4f", "#e6a23c", "#5b9bd5"]);
    } catch (error) {
        console.error("CURELYTICS dashboard API:", error);
        const list = $("top-ingredients-list");
        if (list) list.innerHTML = "<p class='text-muted'>Could not load the local demo data. Refresh the page and try again.</p>";
        if (tableBody) tableBody.innerHTML = `<tr><td colspan="4">${escapeHtml(error.message)} </td></tr>`;
        if (noResults) noResults.classList.add("d-none");
    }

    searchInput?.addEventListener("input", () => {
        const q = searchInput.value.toLowerCase().trim();
        renderSignals(signals.filter(s => [s.ingredient, s.effect, s.risk, s.status].some(value => String(value).toLowerCase().includes(q))));
    });
});
