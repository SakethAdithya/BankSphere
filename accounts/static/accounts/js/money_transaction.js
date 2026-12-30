
document.addEventListener("DOMContentLoaded", function () {

    const amountInput = document.getElementById("id_amount");

    const quickAmountButtons = document.querySelectorAll(
        ".quick-amount"
    );

    const form = document.querySelector(".money-form-card form");

    if (amountInput) {

        quickAmountButtons.forEach(function (button) {

            button.addEventListener("click", function () {

                amountInput.value = button.dataset.amount;

                quickAmountButtons.forEach(function (item) {

                    item.classList.remove("active");

                });

                button.classList.add("active");

                amountInput.focus();

            });

        });

        amountInput.addEventListener("input", function () {

            quickAmountButtons.forEach(function (button) {

                button.classList.toggle(
                    "active",
                    Number(button.dataset.amount) ===
                    Number(amountInput.value)
                );

            });

        });

    }

    if (form) {

        let submitting = false;

        form.addEventListener("submit", function (event) {

            if (submitting) {

                event.preventDefault();

                return;

            }

            submitting = true;

            const submitButton = form.querySelector(
                'button[type="submit"]'
            );

            if (submitButton) {

                submitButton.disabled = true;

                submitButton.innerHTML = `
                    <span class="spinner-border spinner-border-sm me-2">
                    </span>
                    Processing Transaction...
                `;

            }

        });

        window.addEventListener("pageshow", function (event) {

            if (event.persisted) {

                window.location.reload();

            }

        });

    }

    console.log("BankSphere money transaction initialized.");

});
