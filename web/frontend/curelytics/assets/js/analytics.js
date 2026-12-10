document.addEventListener("DOMContentLoaded", () => {
    const periodFilter = document.getElementById("period-filter");
    const ingredientFilter = document.getElementById("ingredient-filter");
    const chartInstances = {};
    const colors = ["#0066cc", "#7a7a7a", "#a8b6c8", "#5b9bd5", "#d9a441", "#7a6fb0"];
    const common = { responsive: true, maintainAspectRatio: false, plugins: { legend: { labels: { usePointStyle: true, padding: 16 } } }, scales: { x: { grid: { display: false } }, y: { beginAtZero: true } } };

    function chart(id, type, labels, values, label, options = {}) {
        const canvas = document.getElementById(id);
        if (!canvas || typeof Chart === "undefined") return;
        chartInstances[id]?.destroy();
        chartInstances[id] = new Chart(canvas, { type, data: { labels, datasets: [{ label, data: values, backgroundColor: type === "line" ? "rgba(0,102,204,.10)" : colors, borderColor: type === "line" ? colors[0] : undefined, borderWidth: type === "line" ? 2 : 0, fill: type === "line", tension: .3, borderRadius: 5 }] }, options: { ...common, ...options } });
    }

    async function load() {
        const months = Number(periodFilter?.value || 12);
        const ingredient = ingredientFilter?.value || "all";
        try {
            const data = await CurelyticsAPI.analytics(months * 30, ingredient);
            document.getElementById("total-reports").textContent = Number(data.total_reports).toLocaleString();
            document.getElementById("total-ingredients").textContent = data.total_ingredients;
            document.getElementById("total-signals").textContent = data.total_signals;
            document.getElementById("total-effects").textContent = data.total_effects;
            document.querySelectorAll(".analytics-stat small").forEach(el => el.textContent = "Illustrative demo data");
            chart("effects-trend-chart", "line", data.trend.map(x => x.month), data.trend.map(x => x.reports), "Reports");
            chart("risk-chart", "doughnut", data.risk_distribution.map(x => x.risk), data.risk_distribution.map(x => x.count), "Signals", { cutout: "68%", scales: {} });
            chart("ingredient-chart", "bar", data.ingredients.map(x => x.name), data.ingredients.map(x => x.reports), "Reports", { plugins: { legend: { display: false } } });
            chart("effects-category-chart", "bar", data.effects.map(x => x.name), data.effects.map(x => x.reports), "Reports", { indexAxis: "y", plugins: { legend: { display: false } } });
        } catch (error) {
            console.error("Analytics API:", error);
            document.querySelectorAll(".analytics-stat h3").forEach(el => el.textContent = "—");
        }
    }

    CurelyticsAPI.searchIngredients().then(items => {
        if (!ingredientFilter) return;
        const current = ingredientFilter.value;
        ingredientFilter.innerHTML = '<option value="all">All Ingredients</option>' + items.map(item => `<option value="${escapeHtml(item.name)}">${escapeHtml(item.name)}</option>`).join("");
        ingredientFilter.value = items.some(item => item.name === current) ? current : "all";
    }).catch(() => {});

    function escapeHtml(value) { return String(value).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }
    periodFilter?.addEventListener("change", load);
    ingredientFilter?.addEventListener("change", load);
    load();
});
