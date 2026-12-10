document.addEventListener("DOMContentLoaded", async () => {
    const navbar = `
    <nav class="navbar navbar-expand-lg main-navbar" aria-label="Main navigation">
        <div class="container">
            <a class="navbar-brand curelytics-brand" href="index.html" aria-label="Curelytics home"><img src="assets/images/curelytics-logo.png" alt="" class="brand-logo"><span>Curelytics</span></a>
            <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#mainNavigation" aria-controls="mainNavigation" aria-expanded="false" aria-label="Toggle navigation"><span class="navbar-toggler-icon"></span></button>
            <div class="collapse navbar-collapse" id="mainNavigation">
                <ul class="navbar-nav ms-auto align-items-lg-center">
                    <li class="nav-item"><a class="nav-link" href="index.html">Dashboard</a></li>
                    <li class="nav-item"><a class="nav-link" href="drug-explorer.html">Drug Explorer</a></li>
                    <li class="nav-item"><a class="nav-link" href="intelligence.html">AI Intelligence</a></li>
                    <li class="nav-item"><a class="nav-link" href="analytics.html">Analytics</a></li>
                    <li class="nav-item"><a class="nav-link" href="about.html">About</a></li>
                    <li class="nav-item"><a class="nav-link" href="team.html">Our Team</a></li>
                </ul>
                <div class="ms-lg-4"><span class="api-status" id="api-status"><span class="status-dot"></span> Checking API...</span></div>
            </div>
        </div>
    </nav>`;
    const container = document.getElementById("navbar-container");
    if (container) container.innerHTML = navbar;
    const currentPage = window.location.pathname.split("/").pop() || "index.html";
    document.querySelectorAll(".nav-link").forEach(link => { if (link.getAttribute("href") === currentPage) link.classList.add("active"); });
    const status = document.getElementById("api-status");
    if (status && window.CurelyticsAPI?.isDemo) {
        status.innerHTML = '<span class="status-dot"></span> Demo Data';
        status.classList.add("is-demo");
        status.setAttribute("title", "Showing illustrative local demo data — not live medical records");
    }
});
