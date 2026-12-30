
document.addEventListener("DOMContentLoaded", function () {

    const printButton = document.getElementById(
        "printStatement"
    );

    if (printButton) {

        printButton.addEventListener("click", function () {

            window.print();

        });

    }

    console.log("BankSphere statement module initialized.");

});
