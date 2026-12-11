document.addEventListener("DOMContentLoaded", () => {
    const input = document.getElementById("ingredient-search");
    const button = document.getElementById("search-button");
    const states = ["empty-state", "loading-state", "explorer-results", "not-found-state"].map(id => document.getElementById(id));
    const hideAll = () => states.forEach(node => node?.classList.add("d-none"));

    function showProfile(profile) {
        document.getElementById("result-ingredient-name").textContent = profile.name;
        document.getElementById("profile-name").textContent = profile.name;
        const list = document.getElementById("adverse-effects-list");
        list.innerHTML = profile.effects.length ? profile.effects.map(effect => `<div class="effect-item"><div class="effect-icon"><i class="bi bi-activity"></i></div><span>${escapeHtml(effect.name)} <small class="text-muted">(${effect.reports} reports)</small></span><i class="bi bi-chevron-right effect-arrow"></i></div>`).join("") : "<p class='text-muted'>No illustrative adverse-effect data is available for this ingredient.</p>";
        states[2]?.classList.remove("d-none");
    }
    function escapeHtml(value) { return String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }

    async function search() {
        const query = input.value.trim();
        if (!query) return input.focus();
        hideAll(); states[1]?.classList.remove("d-none");
        try {
            const profile = await CurelyticsAPI.ingredientProfile(query);
            hideAll(); showProfile(profile);
        } catch (error) {
            hideAll();
            if (error.status === 404) states[3]?.classList.remove("d-none");
            else { states[3]?.classList.remove("d-none"); const p = states[3]?.querySelector("p"); if (p) p.textContent = "Could not load the local demo data. Please try again."; }
        }
    }
    button?.addEventListener("click", search);
    input?.addEventListener("keydown", event => { if (event.key === "Enter") search(); });
    document.querySelectorAll(".example-btn").forEach(btn => btn.addEventListener("click", () => { input.value = btn.dataset.ingredient; search(); }));
});
