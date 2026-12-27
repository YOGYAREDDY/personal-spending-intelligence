
document.addEventListener("DOMContentLoaded", () => {

    const lampSwitch = document.getElementById("lampSwitch");
    const authCard = document.querySelector(".auth-card");

    if (!lampSwitch || !authCard) return;

    lampSwitch.addEventListener("click", () => {

        // Toggle lamp light
        document.body.classList.toggle("lamp-on");

        const isOn = document.body.classList.contains("lamp-on");

        // Update accessibility state
        lampSwitch.setAttribute("aria-pressed", String(isOn));
        lampSwitch.setAttribute(
            "aria-label",
            isOn ? "Pull cord to turn lamp off" : "Pull cord to turn lamp on"
        );

        // Show or hide login form
        authCard.setAttribute("aria-hidden", String(!isOn));

    });

});
