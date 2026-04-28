

document.addEventListener("DOMContentLoaded", function () {
  const flashes = document.querySelectorAll(".flash");
  flashes.forEach(function (flash) {
    setTimeout(function () {
      flash.style.transition = "opacity 0.6s";
      flash.style.opacity = "0";
      setTimeout(() => flash.remove(), 600);
    }, 4000);
  });

  
  const startInput = document.getElementById("start_time");
  const endInput   = document.getElementById("end_time");

  if (startInput && endInput) {
    endInput.addEventListener("change", function () {
      if (startInput.value && endInput.value) {
        if (endInput.value <= startInput.value) {
          alert("End time must be after start time.");
          endInput.value = "";
        }
      }
    });

    startInput.addEventListener("change", function () {
      
      if (endInput.value && endInput.value <= startInput.value) {
        alert("End time must be after the new start time. Please re-enter.");
        endInput.value = "";
      }
    });
  }

  
  const dateInput = document.getElementById("reservation_date");
  if (dateInput) {
    const today = new Date().toISOString().split("T")[0];
    dateInput.setAttribute("min", today);
  }

  
  const currentPath = window.location.pathname;
  document.querySelectorAll(".sidebar-nav a").forEach(function (link) {
    if (link.getAttribute("href") === currentPath) {
      link.classList.add("active");
    }
  });
});

function confirmAction(message) {
  return confirm(message || "Are you sure?");
}

function confirmDeleteAccount() {
  return confirm(
    "⚠️ WARNING: Deleting your account is permanent.\n" +
    "All your reservations will also be removed.\n\n" +
    "Are you absolutely sure?"
  );
}

function confirmStatus(action) {
  return confirm("Are you sure you want to " + action + " this reservation?");
}
