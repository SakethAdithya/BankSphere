
document.addEventListener("DOMContentLoaded", function () {

    const amountInput = document.getElementById("id_amount");

    const quickButtons = document.querySelectorAll(
        ".transfer-quick"
    );

    quickButtons.forEach(function (button) {

        button.addEventListener("click", function () {

            if (!amountInput) {
                return;
            }

            amountInput.value = button.dataset.amount;

            quickButtons.forEach(function (item) {

                item.classList.remove("active");

            });

            button.classList.add("active");

        });

    });

    if (amountInput) {

        amountInput.addEventListener("input", function () {

            quickButtons.forEach(function (button) {

                button.classList.toggle(
                    "active",
                    Number(button.dataset.amount) ===
                    Number(amountInput.value)
                );

            });

        });

    }


    // REMOVE BENEFICIARY CONFIRMATION

    const removeForms = document.querySelectorAll(
        ".remove-beneficiary-form"
    );

    removeForms.forEach(function (form) {

        form.addEventListener("submit", function (event) {

            const confirmed = window.confirm(
                "Are you sure you want to remove this beneficiary?"
            );

            if (!confirmed) {

                event.preventDefault();

            }

        });

    });


    // FUND TRANSFER CONFIRMATION

    const transferForm = document.getElementById(
        "fundTransferForm"
    );

    if (transferForm) {

        let submitting = false;

        transferForm.addEventListener("submit", function (event) {

            if (submitting) {

                event.preventDefault();

                return;

            }

            const amount = Number(amountInput.value);

            const formattedAmount = new Intl.NumberFormat(
                "en-IN",
                {
                    style: "currency",
                    currency: "INR"
                }
            ).format(amount);

            const beneficiary = document.getElementById(
                "id_beneficiary"
            );

            const recipient = beneficiary.options[
                beneficiary.selectedIndex
            ].text;

            const confirmed = window.confirm(
                `Confirm transfer of ${formattedAmount} to ${recipient}?`
            );

            if (!confirmed) {

                event.preventDefault();

                return;

            }

            submitting = true;

            const submitButton = transferForm.querySelector(
                'button[type="submit"]'
            );

            if (submitButton) {

                submitButton.disabled = true;

                submitButton.innerHTML = `
                    <span class="spinner-border spinner-border-sm me-2">
                    </span>
                    Processing Transfer...
                `;

            }

        });

        window.addEventListener("pageshow", function (event) {

            if (event.persisted) {

                window.location.reload();

            }

        });

    }


    // PRINT RECEIPT

    const printButton = document.getElementById(
        "printReceipt"
    );

    if (printButton) {

        printButton.addEventListener("click", function () {

            window.print();

        });

    }

    console.log("BankSphere fund transfer initialized.");

});
