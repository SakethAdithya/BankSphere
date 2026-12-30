
document.addEventListener("DOMContentLoaded", function () {

    const amountInput = document.getElementById("id_loan_amount");

    const tenureInput = document.getElementById("id_tenure_months");

    const loanTypeInput = document.getElementById("id_loan_type");

    const ratesElement = document.getElementById("loan-interest-rates");

    const currency = new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });

    let emiChart = null;

    function setText(id, value) {

        const element = document.getElementById(id);

        if (element) {
            element.textContent = value;
        }

    }

    function updateChart(principal, interest) {

        const canvas = document.getElementById("emiChart");

        if (!canvas || typeof Chart === "undefined") {
            return;
        }

        if (emiChart) {

            emiChart.data.datasets[0].data = [
                principal,
                interest
            ];

            emiChart.update();

            return;

        }

        emiChart = new Chart(canvas, {

            type: "doughnut",

            data: {

                labels: [
                    "Principal Amount",
                    "Total Interest"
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

    if (
        amountInput &&
        tenureInput &&
        loanTypeInput &&
        ratesElement
    ) {

        const rates = JSON.parse(
            ratesElement.textContent
        );

        function calculateEMI() {

            const principal = Number(amountInput.value);

            const months = Number(tenureInput.value);

            const annualRate = Number(
                rates[loanTypeInput.value] || 0
            );

            setText(
                "interestRate",
                annualRate.toFixed(2) + "%"
            );

            if (
                !Number.isFinite(principal) ||
                principal < 1000 ||
                principal > 5000000 ||
                !Number.isInteger(months) ||
                months < 6 ||
                months > 360
            ) {

                setText("emiAmount", currency.format(0));

                setText("principalAmount", currency.format(0));

                setText("totalInterest", currency.format(0));

                setText("totalPayable", currency.format(0));

                updateChart(0, 0);

                return;

            }

            const monthlyRate = annualRate / 1200;

            let emi;

            if (monthlyRate === 0) {

                emi = principal / months;

            } else {

                const factor = Math.pow(
                    1 + monthlyRate,
                    months
                );

                emi = (
                    principal *
                    monthlyRate *
                    factor
                ) / (factor - 1);

            }

            const totalPayable = emi * months;

            const totalInterest = totalPayable - principal;

            setText("emiAmount", currency.format(emi));

            setText(
                "principalAmount",
                currency.format(principal)
            );

            setText(
                "totalInterest",
                currency.format(totalInterest)
            );

            setText(
                "totalPayable",
                currency.format(totalPayable)
            );

            updateChart(
                principal,
                totalInterest
            );

        }

        amountInput.addEventListener(
            "input",
            calculateEMI
        );

        tenureInput.addEventListener(
            "input",
            calculateEMI
        );

        loanTypeInput.addEventListener(
            "change",
            calculateEMI
        );

        calculateEMI();

    }

    // LOAN APPLICATION CONFIRMATION

    const applicationForm = document.getElementById(
        "loanApplicationForm"
    );

    if (applicationForm) {

        applicationForm.addEventListener(
            "submit",
            function (event) {

                const confirmed = window.confirm(
                    "Submit this loan application?"
                );

                if (!confirmed) {

                    event.preventDefault();

                    return;

                }

                const button = applicationForm.querySelector(
                    'button[type="submit"]'
                );

                if (button) {

                    button.disabled = true;

                    button.textContent = "Submitting Application...";

                }

            }
        );

    }

    // EMI PAYMENT CONFIRMATION

    document.querySelectorAll(
        ".emi-payment-form"
    ).forEach(function (form) {

        form.addEventListener("submit", function (event) {

            const amount = Number(form.dataset.amount);

            const confirmed = window.confirm(
                "Confirm EMI payment of " +
                currency.format(amount) +
                " from your linked bank account?"
            );

            if (!confirmed) {

                event.preventDefault();

                return;

            }

            const button = form.querySelector(
                'button[type="submit"]'
            );

            if (button) {

                button.disabled = true;

                button.textContent = "Processing Payment...";

            }

        });

    });

    window.addEventListener("pageshow", function (event) {

        if (event.persisted) {
            window.location.reload();
        }

    });

    console.log("BankSphere loan module initialized.");

});
