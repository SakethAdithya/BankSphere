
/* ==========================================
   BANKSPHERE - PROFESSIONAL DASHBOARD
   JavaScript and Chart.js Integration
========================================== */

"use strict";

document.addEventListener("DOMContentLoaded", function () {

    /* ==========================================
       1. DASHBOARD CONFIGURATION
    ========================================== */

    const COLORS = {
        navy: "#0b1f35",
        navyLight: "#102c49",
        green: "#059669",
        greenLight: "#34d399",
        red: "#ef4444",
        blue: "#2563eb",
        purple: "#8b5cf6",
        orange: "#f59e0b",
        muted: "#64748b",
        border: "#e2e8f0",
        white: "#ffffff"
    };

    const reducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    );

    const mobileScreen = window.matchMedia(
        "(max-width: 991px)"
    );


    /* ==========================================
       2. INDIAN RUPEE FORMATTING
    ========================================== */

    const currencyFormatter = new Intl.NumberFormat(
        "en-IN",
        {
            style: "currency",
            currency: "INR",
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        }
    );

    function formatINR(value) {

        const amount = Number(value);

        if (!Number.isFinite(amount)) {
            return "Unavailable";
        }

        return currencyFormatter.format(amount);
    }


    /* Compact formatting for chart axes */

    function formatCompactINR(value) {

        const amount = Number(value);
        const absoluteAmount = Math.abs(amount);

        if (!Number.isFinite(amount)) {
            return "";
        }

        if (absoluteAmount >= 10000000) {
            return "₹" +
                (amount / 10000000).toFixed(1) + "Cr";
        }

        if (absoluteAmount >= 100000) {
            return "₹" +
                (amount / 100000).toFixed(1) + "L";
        }

        if (absoluteAmount >= 1000) {
            return "₹" +
                (amount / 1000).toFixed(1) + "K";
        }

        return "₹" + amount.toLocaleString("en-IN");
    }


    /* ==========================================
       3. READ SECURE DJANGO JSON DATA
    ========================================== */

    function readJSONData(elementId) {

        const element = document.getElementById(elementId);

        if (!element) {
            throw new Error(
                "JSON data element not found: " + elementId
            );
        }

        const data = JSON.parse(element.textContent);

        if (!data || typeof data !== "object") {
            throw new Error(
                "Invalid JSON data: " + elementId
            );
        }

        return data;
    }


    /* Validate numerical chart data */

    function validateNumbers(values, expectedLength) {

        if (
            !Array.isArray(values) ||
            values.length !== expectedLength
        ) {
            throw new Error("Invalid chart data length.");
        }

        return values.map(function (value) {

            if (
                value === null ||
                value === "" ||
                typeof value === "boolean"
            ) {
                throw new Error("Missing financial value.");
            }

            const number = Number(value);

            if (!Number.isFinite(number)) {
                throw new Error("Invalid financial value.");
            }

            return number;
        });
    }


    function validateLabels(labels) {

        if (!Array.isArray(labels)) {
            throw new Error("Invalid chart labels.");
        }

        return labels.map(function (label) {
            return String(label);
        });
    }


    /* ==========================================
       4. EMPTY DATA AND ERROR MESSAGES
    ========================================== */

    function showChartMessage(
        canvasId,
        messageId,
        message
    ) {

        const canvas = document.getElementById(canvasId);
        const messageElement =
            document.getElementById(messageId);

        if (canvas) {

            const container =
                canvas.closest(".chart-container");

            if (container) {
                container.classList.add("d-none");
            } else {
                canvas.classList.add("d-none");
            }
        }

        if (messageElement) {

            messageElement.textContent = message;

            messageElement.classList.remove("d-none");

            messageElement.setAttribute(
                "role",
                "status"
            );
        }
    }


    function showChart(canvasId, messageId) {

        const canvas = document.getElementById(canvasId);
        const messageElement =
            document.getElementById(messageId);

        if (canvas) {

            canvas.classList.remove("d-none");

            const container =
                canvas.closest(".chart-container");

            if (container) {
                container.classList.remove("d-none");
            }
        }

        if (messageElement) {
            messageElement.classList.add("d-none");
        }
    }


    /* ==========================================
       5. CHART.JS GLOBAL CONFIGURATION
    ========================================== */

    function configureChartDefaults() {

        Chart.defaults.font.family =
            '"Segoe UI", Arial, sans-serif';

        Chart.defaults.font.size = 12;

        Chart.defaults.color = COLORS.muted;

        Chart.defaults.borderColor = COLORS.border;

        Chart.defaults.responsive = true;

        Chart.defaults.maintainAspectRatio = false;
    }


    /* ==========================================
       6. MONTHLY CASH FLOW BAR CHART
    ========================================== */

    function initializeCashFlowChart() {

        const canvasId = "cashFlowChart";
        const messageId = "cashFlowEmpty";

        const canvas = document.getElementById(canvasId);

        if (!canvas) {
            console.warn("Cash flow canvas not found.");
            return;
        }

        try {

            const data = readJSONData("cash-flow-data");

            const labels = validateLabels(data.labels);

            const credits = validateNumbers(
                data.credits,
                labels.length
            );

            const debits = validateNumbers(
                data.debits,
                labels.length
            );


            /* Credits and debits represent positive amounts */

            if (
                credits.some(value => value < 0) ||
                debits.some(value => value < 0)
            ) {
                throw new Error(
                    "Credit or debit amount is negative."
                );
            }


            /* Check whether financial activity exists */

            const hasActivity =
                credits.some(value => value > 0) ||
                debits.some(value => value > 0);

            if (!labels.length || !hasActivity) {

                showChartMessage(
                    canvasId,
                    messageId,
                    "No completed credit or debit activity " +
                    "in this period."
                );

                return;
            }

            showChart(canvasId, messageId);


            /* Prevent duplicate Chart.js instances */

            const existingChart = Chart.getChart(canvas);

            if (existingChart) {
                existingChart.destroy();
            }


            /* Create grouped bar chart */

            new Chart(canvas, {

                type: "bar",

                data: {

                    labels: labels,

                    datasets: [

                        {
                            label: "Credits",
                            data: credits,
                            backgroundColor: COLORS.green,
                            hoverBackgroundColor: "#047857",
                            borderRadius: 6,
                            borderSkipped: false,
                            maxBarThickness: 35
                        },

                        {
                            label: "Debits",
                            data: debits,
                            backgroundColor: COLORS.red,
                            hoverBackgroundColor: "#dc2626",
                            borderRadius: 6,
                            borderSkipped: false,
                            maxBarThickness: 35
                        }

                    ]
                },

                options: {

                    responsive: true,

                    maintainAspectRatio: false,

                    animation: reducedMotion.matches
                        ? false
                        : { duration: 800 },

                    interaction: {
                        mode: "index",
                        intersect: false
                    },

                    plugins: {

                        legend: {

                            position: "top",
                            align: "end",

                            labels: {
                                usePointStyle: true,
                                pointStyle: "circle",
                                padding: 18,
                                boxWidth: 10
                            }
                        },

                        tooltip: {

                            backgroundColor: COLORS.navy,

                            titleColor: COLORS.white,

                            bodyColor: COLORS.white,

                            padding: 12,

                            cornerRadius: 8,

                            callbacks: {

                                label: function (context) {

                                    return context.dataset.label +
                                        ": " +
                                        formatINR(context.parsed.y);
                                }
                            }
                        }
                    },

                    scales: {

                        x: {

                            grid: {
                                display: false
                            },

                            ticks: {
                                maxRotation: 0,
                                autoSkip: true
                            },

                            border: {
                                display: false
                            }
                        },

                        y: {

                            beginAtZero: true,

                            ticks: {

                                callback: function (value) {
                                    return formatCompactINR(value);
                                }
                            },

                            grid: {
                                color: "#edf2f7"
                            },

                            border: {
                                display: false
                            }
                        }
                    }
                }
            });

            console.info("Cash flow chart initialized.");

        } catch (error) {

            console.error(
                "Cash flow chart error:",
                error
            );

            showChartMessage(
                canvasId,
                messageId,
                "Unable to load the cash flow chart. " +
                "Please refresh the page."
            );
        }
    }


    /* ==========================================
       7. DOUGHNUT CHART CENTER TEXT PLUGIN
    ========================================== */

    const doughnutCenterText = {

        id: "doughnutCenterText",

        afterDraw: function (chart) {

            const dataset = chart.data.datasets[0];

            if (!dataset || !chart.chartArea) {
                return;
            }

            const total = dataset.data.reduce(
                function (sum, value, index) {

                    return chart.getDataVisibility(index)
                        ? sum + Number(value)
                        : sum;

                },
                0
            );

            const arc = chart.getDatasetMeta(0).data[0];

            if (!arc) {
                return;
            }

            const ctx = chart.ctx;

            const centerX = arc.x;
            const centerY = arc.y;

            const availableWidth = arc.innerRadius * 1.7;

            const amountText = formatINR(total);

            let fontSize = 20;

            ctx.save();

            ctx.textAlign = "center";
            ctx.textBaseline = "middle";

            ctx.font = '12px "Segoe UI", Arial';
            ctx.fillStyle = COLORS.muted;

            ctx.fillText(
                "Positive balance",
                centerX,
                centerY - 12,
                availableWidth
            );

            ctx.font =
                'bold ' + fontSize + 'px "Segoe UI", Arial';

            while (
                ctx.measureText(amountText).width >
                availableWidth &&
                fontSize > 10
            ) {

                fontSize--;

                ctx.font =
                    'bold ' + fontSize +
                    'px "Segoe UI", Arial';
            }

            ctx.fillStyle = COLORS.navy;

            ctx.fillText(
                amountText,
                centerX,
                centerY + 12,
                availableWidth
            );

            ctx.restore();
        }
    };


    /* ==========================================
       8. ACCOUNT DISTRIBUTION DOUGHNUT CHART
    ========================================== */

    function initializeAccountDistributionChart() {

        const canvasId = "accountDistributionChart";
        const messageId = "accountChartEmpty";

        const canvas = document.getElementById(canvasId);

        if (!canvas) {
            console.warn("Account chart canvas not found.");
            return;
        }

        try {

            const data = readJSONData(
                "account-chart-data"
            );

            const labels = validateLabels(data.labels);

            const balances = validateNumbers(
                data.balances,
                labels.length
            );


            /* Doughnut charts represent positive balances */

            const positiveAccounts = labels.map(
                function (label, index) {

                    return {
                        label: label,
                        balance: balances[index]
                    };
                }
            ).filter(function (account) {
                return account.balance > 0;
            });


            if (!positiveAccounts.length) {

                showChartMessage(
                    canvasId,
                    messageId,
                    "No positive account balance " +
                    "available to display."
                );

                return;
            }

            const chartLabels = positiveAccounts.map(
                account => account.label
            );

            const chartBalances = positiveAccounts.map(
                account => account.balance
            );

            const totalBalance = chartBalances.reduce(
                (sum, value) => sum + value,
                0
            );

            const palette = [
                COLORS.green,
                COLORS.blue,
                COLORS.navyLight,
                COLORS.orange,
                COLORS.purple,
                COLORS.greenLight
            ];

            const chartColors = chartLabels.map(
                (label, index) =>
                    palette[index % palette.length]
            );

            showChart(canvasId, messageId);


            /* Clarify excluded negative balances */

            if (balances.some(value => value < 0)) {

                const notice =
                    document.getElementById(messageId);

                if (notice) {

                    notice.textContent =
                        "Negative balances are excluded " +
                        "from this distribution chart.";

                    notice.classList.remove("d-none");
                }
            }


            /* Destroy any previous chart instance */

            const existingChart = Chart.getChart(canvas);

            if (existingChart) {
                existingChart.destroy();
            }


            /* Create doughnut chart */

            new Chart(canvas, {

                type: "doughnut",

                data: {

                    labels: chartLabels,

                    datasets: [

                        {
                            data: chartBalances,
                            backgroundColor: chartColors,
                            borderColor: COLORS.white,
                            borderWidth: 3,
                            hoverOffset: 6
                        }

                    ]
                },

                plugins: [
                    doughnutCenterText
                ],

                options: {

                    responsive: true,

                    maintainAspectRatio: false,

                    cutout: "72%",

                    layout: {
                        padding: 8
                    },

                    animation: reducedMotion.matches
                        ? false
                        : { duration: 900 },

                    plugins: {

                        legend: {

                            position: "bottom",

                            labels: {
                                usePointStyle: true,
                                pointStyle: "circle",
                                padding: 18,
                                boxWidth: 10
                            }
                        },

                        tooltip: {

                            backgroundColor: COLORS.navy,

                            titleColor: COLORS.white,

                            bodyColor: COLORS.white,

                            padding: 12,

                            cornerRadius: 8,

                            callbacks: {

                                label: function (context) {

                                    const value =
                                        Number(context.raw);

                                    const percentage =
                                        totalBalance > 0
                                        ? (
                                            value /
                                            totalBalance *
                                            100
                                        ).toFixed(1)
                                        : "0.0";

                                    return [
                                        formatINR(value),
                                        percentage +
                                        "% of positive balances"
                                    ];
                                }
                            }
                        }
                    }
                }
            });

            console.info(
                "Account distribution chart initialized."
            );

        } catch (error) {

            console.error(
                "Account distribution chart error:",
                error
            );

            showChartMessage(
                canvasId,
                messageId,
                "Unable to load the account distribution " +
                "chart. Please refresh the page."
            );
        }
    }


    /* ==========================================
       9. RESPONSIVE MOBILE SIDEBAR
    ========================================== */

    const sidebar = document.getElementById(
        "dashboardSidebar"
    ) || document.querySelector(".dashboard-sidebar");

    const sidebarToggle = document.getElementById(
        "sidebarToggle"
    );

    const sidebarOverlay = document.querySelector(
        ".sidebar-overlay"
    );


    function openSidebar() {

        if (!sidebar || !mobileScreen.matches) {
            return;
        }

        sidebar.inert = false;

        sidebar.classList.add("active");

        document.body.classList.add("sidebar-open");

        if (sidebarOverlay) {
            sidebarOverlay.classList.add("active");
        }

        if (sidebarToggle) {

            sidebarToggle.setAttribute(
                "aria-expanded",
                "true"
            );
        }

        const firstLink = sidebar.querySelector(
            ".sidebar-link"
        );

        if (firstLink) {
            firstLink.focus({ preventScroll: true });
        }
    }


    function closeSidebar(restoreFocus = false) {

        if (!sidebar) {
            return;
        }

        sidebar.classList.remove("active");
        sidebar.classList.remove("open");

        document.body.classList.remove("sidebar-open");

        if (sidebarOverlay) {

            sidebarOverlay.classList.remove("active");
            sidebarOverlay.classList.remove("show");
        }

        if (sidebarToggle) {

            sidebarToggle.setAttribute(
                "aria-expanded",
                "false"
            );

            if (restoreFocus && mobileScreen.matches) {
                sidebarToggle.focus();
            }
        }

        sidebar.inert = mobileScreen.matches;
    }


    function initializeSidebar() {

        if (!sidebar || !sidebarToggle) {
            console.warn("Sidebar controls not found.");
            return;
        }

        sidebarToggle.addEventListener(
            "click",
            function () {

                if (sidebar.classList.contains("active")) {
                    closeSidebar(true);
                } else {
                    openSidebar();
                }
            }
        );

        if (sidebarOverlay) {

            sidebarOverlay.addEventListener(
                "click",
                function () {
                    closeSidebar(true);
                }
            );
        }


        /* Close sidebar using Escape key */

        document.addEventListener(
            "keydown",
            function (event) {

                if (
                    event.key === "Escape" &&
                    sidebar.classList.contains("active")
                ) {
                    closeSidebar(true);
                }
            }
        );


        /* Reset sidebar when screen size changes */

        mobileScreen.addEventListener(
            "change",
            function () {
                closeSidebar();
            }
        );

        closeSidebar();
    }


    /* ==========================================
       10. ACTIVE NAVIGATION HIGHLIGHTING
    ========================================== */

    const navigationLinks = Array.from(
        document.querySelectorAll(
            '.sidebar-link[href^="#"]'
        )
    );

    const navigationSections = navigationLinks.map(
        function (link) {

            const sectionId =
                link.getAttribute("href").substring(1);

            return {
                link: link,
                section: document.getElementById(sectionId)
            };
        }
    ).filter(function (item) {
        return item.section !== null;
    });


    function setActiveNavigation(sectionId) {

        navigationLinks.forEach(function (link) {

            const isActive =
                link.getAttribute("href") ===
                "#" + sectionId;

            link.classList.toggle(
                "active",
                isActive
            );

            if (isActive) {

                link.setAttribute(
                    "aria-current",
                    "location"
                );

            } else {

                link.removeAttribute("aria-current");
            }
        });
    }


    /* ==========================================
       11. SMOOTH SCROLLING
    ========================================== */

    function initializeSmoothScrolling() {

        navigationSections.forEach(function (item) {

            item.link.addEventListener(
                "click",
                function (event) {

                    if (
                        event.ctrlKey ||
                        event.metaKey ||
                        event.shiftKey ||
                        event.altKey
                    ) {
                        return;
                    }

                    event.preventDefault();

                    closeSidebar();

                    setActiveNavigation(item.section.id);

                    item.section.scrollIntoView({

                        behavior: reducedMotion.matches
                            ? "auto"
                            : "smooth",

                        block: "start"
                    });

                    if (window.history.replaceState) {

                        window.history.replaceState(
                            null,
                            "",
                            "#" + item.section.id
                        );
                    }

                    if (!item.section.hasAttribute("tabindex")) {
                        item.section.setAttribute("tabindex", "-1");
                    }

                    item.section.focus({
                        preventScroll: true
                    });
                }
            );
        });
    }


    /* ==========================================
       12. AUTOMATIC SECTION HIGHLIGHTING
    ========================================== */

    function initializeScrollTracking() {

        if (!navigationSections.length) {
            return;
        }

        let ticking = false;

        function updateActiveSection() {

            const topbar = document.querySelector(
                ".dashboard-topbar"
            );

            const offset = topbar
                ? topbar.getBoundingClientRect().height + 30
                : 110;

            let currentSection =
                navigationSections[0].section.id;

            const sortedSections =
                navigationSections.slice().sort(
                    function (a, b) {

                        return (
                            a.section.getBoundingClientRect().top -
                            b.section.getBoundingClientRect().top
                        );
                    }
                );

            sortedSections.forEach(function (item) {

                if (
                    item.section.getBoundingClientRect().top
                    <= offset
                ) {
                    currentSection = item.section.id;
                }
            });


            /* Highlight final section at bottom of page */

            const atBottom =
                window.scrollY + window.innerHeight >=
                document.documentElement.scrollHeight - 5;

            if (
                atBottom &&
                document.documentElement.scrollHeight >
                window.innerHeight
            ) {

                currentSection =
                    sortedSections[
                        sortedSections.length - 1
                    ].section.id;
            }

            setActiveNavigation(currentSection);

            ticking = false;
        }

        window.addEventListener(
            "scroll",
            function () {

                if (!ticking) {

                    window.requestAnimationFrame(
                        updateActiveSection
                    );

                    ticking = true;
                }
            },
            { passive: true }
        );

        window.addEventListener(
            "resize",
            updateActiveSection
        );

        updateActiveSection();
    }


    /* ==========================================
       13. INITIALIZE DASHBOARD INTERACTIONS
    ========================================== */

    try {

        initializeSidebar();

        initializeSmoothScrolling();

        initializeScrollTracking();

    } catch (error) {

        console.error(
            "Dashboard navigation error:",
            error
        );
    }


    /* ==========================================
       14. VERIFY CHART.JS LIBRARY
    ========================================== */

    if (typeof window.Chart === "undefined") {

        console.error(
            "Chart.js library could not be loaded."
        );

        showChartMessage(
            "cashFlowChart",
            "cashFlowEmpty",
            "Chart library unavailable. " +
            "Check your internet connection and refresh."
        );

        showChartMessage(
            "accountDistributionChart",
            "accountChartEmpty",
            "Chart library unavailable. " +
            "Check your internet connection and refresh."
        );

    } else {

        configureChartDefaults();

        initializeCashFlowChart();

        initializeAccountDistributionChart();
    }


    /* ==========================================
       15. DASHBOARD INITIALIZATION COMPLETE
    ========================================== */

    console.info(
        "BankSphere dashboard initialization complete."
    );

});
