// Interacciones ligeras para cerrar mensajes flash
document.addEventListener("DOMContentLoaded", () => {
    const closeButtons = document.querySelectorAll(".alert-close");
    closeButtons.forEach((btn) => {
        btn.addEventListener("click", () => {
            const alertBox = btn.closest(".alert");
            if (alertBox) {
                alertBox.remove();
            }
        });
    });
});
