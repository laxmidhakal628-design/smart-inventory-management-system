document.addEventListener("DOMContentLoaded", function () {

    // ==========================================
    // 1. PASSWORD VISIBILITY
    // ==========================================

    const passwordInput = document.getElementById("password");
    const togglePassword = document.getElementById("togglePassword");

    if (passwordInput && togglePassword) {

        togglePassword.addEventListener("click", function () {

            const isPassword = passwordInput.type === "password";

            passwordInput.type = isPassword ? "text" : "password";

            const icon = togglePassword.querySelector("i");

            if (icon) {
                icon.classList.toggle("fa-eye");
                icon.classList.toggle("fa-eye-slash");
            }

        });

    }


    // ==========================================
    // 2. AUTOMATICALLY CLOSE ALERT MESSAGES
    // ==========================================

    const alerts = document.querySelectorAll(".alert");

    alerts.forEach(function (alert) {

        setTimeout(function () {

            const closeButton = alert.querySelector(".btn-close");

            if (closeButton) {
                closeButton.click();
            }

        }, 5000);

    });


    // ==========================================
    // 3. SALES MANAGEMENT
    // ==========================================

    const saleItems = document.getElementById("saleItems");
    const addProductButton = document.getElementById("addProduct");
    const grandTotal = document.getElementById("grandTotal");
    const saleForm = document.getElementById("saleForm");

    if (saleItems && addProductButton && grandTotal) {

        // Calculate total for all products

        function updateSaleTotal() {

            let total = 0;

            const rows = saleItems.querySelectorAll(".sale-item-row");

            rows.forEach(function (row) {

                const productSelect = row.querySelector(".product-select");
                const quantityInput = row.querySelector(".quantity-input");
                const priceDisplay = row.querySelector(".price-display");
                const subtotalDisplay = row.querySelector(".subtotal-display");

                const selectedOption = productSelect.selectedOptions[0];

                let price = 0;
                let stock = 0;

                if (selectedOption && selectedOption.value) {

                    price = parseFloat(selectedOption.dataset.price || 0);
                    stock = parseInt(selectedOption.dataset.stock || 0);

                }

                const quantity = parseInt(quantityInput.value || 0);

                // Display unit price

                priceDisplay.value = price.toFixed(2);

                // Calculate subtotal

                const subtotal = price * quantity;

                subtotalDisplay.value = subtotal.toFixed(2);

                total += subtotal;

                // Validate available stock

                if (selectedOption && selectedOption.value && quantity > stock) {

                    quantityInput.setCustomValidity(
                        "Only " + stock + " units are available."
                    );

                    quantityInput.classList.add("is-invalid");

                } else {

                    quantityInput.setCustomValidity("");

                    quantityInput.classList.remove("is-invalid");

                }

            });

            // Display grand total

            grandTotal.textContent = total.toFixed(2);

        }


        // Attach events to each product row

        function attachRowEvents(row) {

            const productSelect = row.querySelector(".product-select");
            const quantityInput = row.querySelector(".quantity-input");
            const removeButton = row.querySelector(".remove-item");

            productSelect.addEventListener("change", function () {

                updateSaleTotal();

            });

            quantityInput.addEventListener("input", function () {

                updateSaleTotal();

            });

            removeButton.addEventListener("click", function () {

                const rows = saleItems.querySelectorAll(".sale-item-row");

                if (rows.length > 1) {

                    row.remove();

                    updateSaleTotal();

                } else {

                    alert("At least one product is required.");

                }

            });

        }


        // Attach events to the first row

        const firstRow = saleItems.querySelector(".sale-item-row");

        if (firstRow) {

            attachRowEvents(firstRow);

        }


        // Add another product row

        addProductButton.addEventListener("click", function () {

            const originalRow = saleItems.querySelector(".sale-item-row");

            if (!originalRow) {
                return;
            }

            const newRow = originalRow.cloneNode(true);

            // Reset product selection

            const productSelect = newRow.querySelector(".product-select");

            productSelect.selectedIndex = 0;

            // Reset quantity

            const quantityInput = newRow.querySelector(".quantity-input");

            quantityInput.value = 1;

            quantityInput.setCustomValidity("");

            quantityInput.classList.remove("is-invalid");

            // Reset price and subtotal

            newRow.querySelector(".price-display").value = "";

            newRow.querySelector(".subtotal-display").value = "";

            // Add row to the form

            saleItems.appendChild(newRow);

            // Attach events to the new row

            attachRowEvents(newRow);

            updateSaleTotal();

        });


        // Validate the sale before submitting

        if (saleForm) {

            saleForm.addEventListener("submit", function (event) {

                const rows = saleItems.querySelectorAll(".sale-item-row");

                let valid = true;

                rows.forEach(function (row) {

                    const productSelect = row.querySelector(".product-select");
                    const quantityInput = row.querySelector(".quantity-input");

                    const selectedOption = productSelect.selectedOptions[0];

                    if (!selectedOption || !selectedOption.value) {

                        productSelect.setCustomValidity(
                            "Please select a product."
                        );

                        valid = false;

                    } else {

                        productSelect.setCustomValidity("");

                    }

                    const quantity = parseInt(quantityInput.value || 0);

                    const stock = parseInt(
                        selectedOption?.dataset.stock || 0
                    );

                    if (quantity <= 0 || quantity > stock) {

                        quantityInput.setCustomValidity(
                            "Enter a valid quantity within available stock."
                        );

                        valid = false;

                    } else {

                        quantityInput.setCustomValidity("");

                    }

                });

                if (!valid) {

                    event.preventDefault();

                    saleForm.reportValidity();

                }

            });

        }


        // Initial calculation

        updateSaleTotal();

    }


    // ==========================================
    // 4. DELETE CONFIRMATION
    // ==========================================

    const deleteForms = document.querySelectorAll(
        'form[data-confirm-delete="true"]'
    );

    deleteForms.forEach(function (form) {

        form.addEventListener("submit", function (event) {

            const confirmed = confirm(
                "Are you sure you want to delete this record?"
            );

            if (!confirmed) {

                event.preventDefault();

            }

        });

    });


    // ==========================================
    // 5. DASHBOARD REFRESH
    // ==========================================

    const refreshButtons = document.querySelectorAll(
        "[data-refresh-dashboard]"
    );

    refreshButtons.forEach(function (button) {

        button.addEventListener("click", function () {

            window.location.reload();

        });

    });


    // ==========================================
    // 6. ACTIVE SIDEBAR LINK
    // ==========================================

    const currentPath = window.location.pathname;

    const menuLinks = document.querySelectorAll(".menu-link");

    menuLinks.forEach(function (link) {

        const linkPath = new URL(link.href).pathname;

        if (linkPath === currentPath) {

            link.classList.add("active");

        } else {

            link.classList.remove("active");

        }

    });


    // ==========================================
    // 7. SEARCH INPUT CLEAR SUPPORT
    // ==========================================

    const searchInputs = document.querySelectorAll(
        '.search-form input[type="text"]'
    );

    searchInputs.forEach(function (input) {

        input.addEventListener("keydown", function (event) {

            if (event.key === "Escape") {

                input.value = "";

            }

        });

    });


    console.log("SmartStock JavaScript loaded successfully.");

});