
document.addEventListener("DOMContentLoaded", function () {

    const amountInput = document.getElementById(
        "id_deposit_amount"
    );

    const tenureInput = document.getElementById(
        "id_tenure_months"
    );

    const ratesElement = document.getElementById(
        "fd-interest-rates"
    );

    const currency = new Intl.NumberFormat("en-IN", {

        style: "currency",

        currency: "INR",

        minimumFractionDigits: 2,

        maximumFractionDigits: 2

    });

    let fdChart = null;

    function setText(id, value) {

        const element = document.getElementById(id);

        if (element) {

            element.textContent = value;

        }

    }

    function updateChart(principal, interest) {

        const canvas = document.getElementById("fdChart");

        if (!canvas || typeof Chart === "undefined") {

            return;

        }

        if (fdChart) {

            fdChart.data.datasets[0].data = [
                principal,
                interest
            ];

            fdChart.update();

            return;

        }

        fdChart = new Chart(canvas, {

            type: "doughnut",

            data: {

                labels: [
                    "Principal Amount",
                    "Interest Earned"
                ],

                datasets: [{

                    data: [principal, interest],

                    backgroundColor: [
                        "#059669",
                        "#f59e0b"
                    ],

                    borderWidth: 3,

                    borderColor: "#ffffff",

                    hoverOffset: 5

                }]

            },

            options: {

                responsive: true,

                maintainAspectRatio: false,

                cutout: "70%",

                plugins: {

                    legend: {
                        position: "bottom"
                    },

                    tooltip: {

                        callbacks: {

                            label: function (context) {

                                return context.label + ": " +
                                    currency.format(context.raw);

                            }

                        }

                    }

                }

            }

        });

    }

    if (amountInput && tenureInput && ratesElement) {

        const rates = JSON.parse(
            ratesElement.textContent
        );

        function calculateFD() {

            const principal = Number(amountInput.value);

            const months = Number(tenureInput.value);

            const rate = Number(
                rates[tenureInput.value] || 0
            );

            setText(
                "fdRate",
                rate.toFixed(2) + "%"
            );

            if (
                !Number.isFinite(principal) ||
                principal < 1000 ||
                principal > 1000000 ||
                !Object.hasOwn(rates, tenureInput.value)
            ) {

                setText("fdPrincipal", currency.format(0));

                setText("fdInterest", currency.format(0));

                setText("fdTotal", currency.format(0));

                setText(
                    "fdMaturityAmount",
                    currency.format(0)
                );

                updateChart(0, 0);

                return;

            }

            const interest = (
                principal * rate * months
            ) / 1200;

            const maturityAmount = principal + interest;

            setText(
                "fdPrincipal",
                currency.format(principal)
            );

            setText(
                "fdInterest",
                currency.format(interest)
            );

            setText(
                "fdTotal",
                currency.format(maturityAmount)
            );

            setText(
                "fdMaturityAmount",
                currency.format(maturityAmount)
            );

            updateChart(principal, interest);

        }

        amountInput.addEventListener(
            "input",
            calculateFD
        );

        tenureInput.addEventListener(
            "change",
            calculateFD
        );

        calculateFD();

    }

    const creationForm = document.getElementById(
        "fdCreationForm"
    );

    if (creationForm) {

        creationForm.addEventListener(
            "submit",
            function (event) {

                if (!window.confirm(
                    "Create this fixed deposit and deduct " +
                    "the principal from your account?"
                )) {

                    event.preventDefault();

                    return;

                }

                const button = creationForm.querySelector(
                    'button[type="submit"]'
                );

                if (button) {

                    button.disabled = true;

                    button.textContent = "Creating Deposit...";

                }

            }
        );

    }

    document.querySelectorAll(
        ".fd-redeem-form"
    ).forEach(function (form) {

        form.addEventListener("submit", function (event) {

            if (!window.confirm(
                "Redeem this fixed deposit?"
            )) {

                event.preventDefault();

                return;

            }

            const button = form.querySelector(
                'button[type="submit"]'
            );

            if (button) {

                button.disabled = true;

                button.textContent = "Processing Redemption...";

            }

        });

    });

    window.addEventListener("pageshow", function (event) {

        if (event.persisted) {

            window.location.reload();

        }

    });

    console.log("BankSphere fixed deposit module initialized.");

});
