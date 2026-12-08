document.addEventListener("DOMContentLoaded", function () {
  const select = document.getElementById("status-select");
  if (!select) return;

  const studentId = select.dataset.studentId;
  const updateUrl = select.dataset.updateUrl;
  const feedback = document.getElementById("status-feedback");
  const currentStatus = document.getElementById("current-status");

  function showFeedback(message, ok) {
    if (!feedback) return;
    feedback.textContent = message;
    feedback.style.color = ok ? "#1E9E5A" : "#C0392B";
  }

  // Keep the pills/labels in sync once the server confirms the change.
  function reflectStatus(newStatus) {
    if (currentStatus) currentStatus.textContent = newStatus;
    document.querySelectorAll(".pill").forEach(function (pill) {
      pill.className = "pill " + newStatus;
      pill.textContent = newStatus;
    });
  }

  select.addEventListener("change", function () {
    const newStatus = this.value;
    if (!newStatus) return;
    const previousStatus = this.dataset.savedStatus || "";
    showFeedback("Saving…", true);
    select.disabled = true;

    fetch(updateUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        student_id: Number(studentId),
        status: newStatus
      })
    })
      .then(function (response) {
        return response.json().then(function (data) {
          if (!response.ok) {
            throw new Error(data.error || "Could not save admission status");
          }
          return data;
        });
      })
      .then(function (data) {
        reflectStatus(data.status);
        select.dataset.savedStatus = data.status;
        select.value = data.status;
        showFeedback("Saved.", true);
      })
      .catch(function (error) {
        console.error("Could not update student admission status", error);
        select.value = previousStatus;
        showFeedback("Could not save status. Please try again.", false);
      })
      .finally(function () {
        select.disabled = false;
      });
  });
});
