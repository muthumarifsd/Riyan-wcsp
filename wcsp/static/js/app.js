document.addEventListener("DOMContentLoaded", () => {
    if (window.AOS) AOS.init({ duration: 650, once: true, offset: 40 });

    const loader = document.getElementById("loader");
    if (loader) setTimeout(() => loader.classList.add("hidden"), 250);

    setupSidebar();
    setupFlashAlerts();
    setupLogin();
    setupDeleteConfirmations();
    setupPaymentAmount();
    animateCounters();
    buildDashboardCharts();
});

function setupSidebar() {
    const menuBtn = document.getElementById("menu-toggle");
    const backdrop = document.getElementById("sidebar-backdrop");
    if (!menuBtn) return;

    const setOpen = (open) => document.body.classList.toggle("sidebar-open", open);
    setOpen(window.innerWidth >= 1180);

    menuBtn.addEventListener("click", () => {
        document.body.classList.toggle("sidebar-open");
    });
    if (backdrop) backdrop.addEventListener("click", () => setOpen(false));
    document.querySelectorAll(".sidebar a").forEach((link) => {
        link.addEventListener("click", () => {
            if (window.innerWidth < 1180) setOpen(false);
        });
    });
}

function setupFlashAlerts() {
    const stack = document.querySelector(".toast-stack");
    if (!stack || !window.Swal) return;

    let messages = [];
    try {
        messages = JSON.parse(stack.dataset.flashes || "[]");
    } catch (error) {
        messages = [];
    }
    const iconMap = { success: "success", danger: "error", warning: "warning", info: "info" };
    messages.forEach(([category, message], index) => {
        setTimeout(() => {
            Swal.fire({
                toast: true,
                position: "top-end",
                icon: iconMap[category] || "info",
                title: message,
                showConfirmButton: false,
                timer: 2600,
                timerProgressBar: true
            });
        }, index * 250);
    });
}

function setupLogin() {
    const form = document.getElementById("loginForm");
    const password = document.getElementById("password");
    const toggle = document.getElementById("passwordToggle");

    if (toggle && password) {
        toggle.addEventListener("click", () => {
            const visible = password.type === "text";
            password.type = visible ? "password" : "text";
            toggle.innerHTML = `<i class="fa-solid ${visible ? "fa-eye" : "fa-eye-slash"}"></i>`;
            toggle.setAttribute("aria-label", visible ? "Show password" : "Hide password");
        });
    }

    if (form) {
        form.addEventListener("submit", () => {
            const button = form.querySelector(".login-submit");
            if (button) {
                button.classList.add("loading");
                button.disabled = true;
            }
        });
    }

    const forgot = document.querySelector(".forgot-link");
    if (forgot && window.Swal) {
        forgot.addEventListener("click", (event) => {
            event.preventDefault();
            Swal.fire("Password Help", "Please contact the administrator to reset your password.", "info");
        });
    }
}

function setupDeleteConfirmations() {
    document.querySelectorAll(".delete-form").forEach((form) => {
        form.addEventListener("submit", (event) => {
            event.preventDefault();
            Swal.fire({
                title: "Delete customer?",
                text: "This will remove related orders, payments, and deliveries.",
                icon: "warning",
                showCancelButton: true,
                confirmButtonColor: "#dc2626",
                confirmButtonText: "Delete"
            }).then((result) => {
                if (result.isConfirmed) form.submit();
            });
        });
    });
}

function setupPaymentAmount() {
    const cans = document.getElementById("numberOfCans");
    const amount = document.getElementById("amount");
    const updateAmount = () => {
        if (cans && amount) amount.value = `₹${((Number(cans.value) || 0) * 40).toFixed(2)}`;
    };
    if (cans) {
        cans.addEventListener("input", updateAmount);
        updateAmount();
    }

    if (window.paymentSaved && window.Swal) {
        Swal.fire("Payment Saved", "The payment has been stored successfully.", "success");
    }
}

function animateCounters() {
    document.querySelectorAll(".counter[data-count]").forEach((counter) => {
        const target = Number(counter.dataset.count);
        if (!Number.isFinite(target) || target <= 0) return;

        const duration = 900;
        const start = performance.now();
        const format = new Intl.NumberFormat();
        const tick = (now) => {
            const progress = Math.min((now - start) / duration, 1);
            const value = Math.round(target * progress);
            counter.textContent = format.format(value);
            if (progress < 1) requestAnimationFrame(tick);
        };
        requestAnimationFrame(tick);
    });
}

function chartColors() {
    return ["#0f766e", "#06b6d4", "#2563eb", "#f59e0b", "#e11d48", "#16a34a", "#7c3aed"];
}

function parseDataset(el, key, fallback) {
    try {
        return JSON.parse(el.dataset[key] || fallback);
    } catch (error) {
        return JSON.parse(fallback);
    }
}

function buildDashboardCharts() {
    if (!window.Chart) return;

    const revenue = document.getElementById("revenueChart");
    if (revenue) {
        new Chart(revenue, {
            type: "line",
            data: {
                labels: parseDataset(revenue, "labels", "[]"),
                datasets: [{
                    label: "Revenue",
                    data: parseDataset(revenue, "values", "[]"),
                    borderColor: "#0f766e",
                    backgroundColor: "rgba(20,184,166,.18)",
                    tension: .35,
                    fill: true,
                    pointRadius: 3
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: { y: { beginAtZero: true } }
            }
        });
    }

    const revenuePie = document.getElementById("revenuePieChart");
    if (revenuePie) {
        const stats = parseDataset(revenuePie, "stats", "{}");
        new Chart(revenuePie, {
            type: "pie",
            data: { labels: Object.keys(stats), datasets: [{ data: Object.values(stats), backgroundColor: chartColors(), borderColor: "#ffffff", borderWidth: 2 }] },
            options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } }
        });
    }

    const deliveryStatus = document.getElementById("deliveryStatusChart");
    if (deliveryStatus) {
        const stats = parseDataset(deliveryStatus, "stats", "{}");
        new Chart(deliveryStatus, {
            type: "doughnut",
            data: { labels: Object.keys(stats), datasets: [{ data: Object.values(stats), backgroundColor: chartColors(), borderColor: "#ffffff", borderWidth: 2 }] },
            options: { responsive: true, maintainAspectRatio: false, cutout: "62%", plugins: { legend: { position: "bottom" } } }
        });
    }
}
