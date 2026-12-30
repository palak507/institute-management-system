/**
 * Main JavaScript for Institute Management System
 */

document.addEventListener("DOMContentLoaded", function () {
  // 1. Auto-dismiss alerts after 5 seconds
  const alerts = document.querySelectorAll(".alert.alert-dismissible");
  alerts.forEach(function (alert) {
    setTimeout(function () {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
      if (bsAlert) {
        bsAlert.close();
      }
    }, 5000);
  });

  // 2. Receipt Layout Switcher (Full Page / Half Page)
  const toggleLayoutBtn = document.getElementById("toggleLayoutBtn");
  const receiptCard = document.querySelector(".receipt-card");

  if (toggleLayoutBtn && receiptCard) {
    toggleLayoutBtn.addEventListener("click", function () {
      receiptCard.classList.toggle("half-page");
      if (receiptCard.classList.contains("half-page")) {
        toggleLayoutBtn.innerHTML = '<i class="bi bi-aspect-ratio"></i> Switch to Full A4';
      } else {
        toggleLayoutBtn.innerHTML = '<i class="bi bi-file-earmark-break"></i> Switch to Half Page (A5)';
      }
    });
  }

  // 3. Dynamic Batch Filter in Student Add/Edit Form
  const courseSelect = document.getElementById("student_course_select");
  const batchSelect = document.getElementById("student_batch_select");
  const courseFeeInput = document.getElementById("student_total_fee");
  const discountInput = document.getElementById("student_discount");

  if (courseSelect && batchSelect) {
    function updateBatches() {
      const selectedOption = courseSelect.options[courseSelect.selectedIndex];
      const selectedCourseId = courseSelect.value;
      const baseFee = parseFloat(selectedOption ? selectedOption.getAttribute("data-fee") || 0 : 0);

      // Filter batch options
      let firstVisibleFound = false;
      Array.from(batchSelect.options).forEach(function (opt) {
        if (!opt.value) return; // Keep placeholder
        const optCourseId = opt.getAttribute("data-course-id");
        if (optCourseId === selectedCourseId) {
          opt.style.display = "";
          if (!firstVisibleFound && !opt.disabled) {
            batchSelect.value = opt.value;
            firstVisibleFound = true;
          }
        } else {
          opt.style.display = "none";
        }
      });

      // Recalculate fee if add form
      if (courseFeeInput && !courseFeeInput.dataset.manualEdited) {
        const discount = parseFloat(discountInput ? discountInput.value || 0 : 0);
        courseFeeInput.value = Math.max(baseFee - discount, 0);
      }
    }

    courseSelect.addEventListener("change", updateBatches);

    if (discountInput && courseFeeInput) {
      discountInput.addEventListener("input", function () {
        const selectedOption = courseSelect.options[courseSelect.selectedIndex];
        const baseFee = parseFloat(selectedOption ? selectedOption.getAttribute("data-fee") || 0 : 0);
        const discount = parseFloat(discountInput.value || 0);
        courseFeeInput.value = Math.max(baseFee - discount, 0);
      });
    }
  }

  // 4. Dynamic Fee Details in Fee Collection Form
  const feeStudentSelect = document.getElementById("fee_student_select");
  if (feeStudentSelect) {
    const feeTotalDisplay = document.getElementById("disp_total_fee");
    const feePaidDisplay = document.getElementById("disp_paid_fee");
    const feePendingDisplay = document.getElementById("disp_pending_fee");
    const feeAmountInput = document.getElementById("fee_amount_input");
    const feeStatusBadge = document.getElementById("disp_fee_status");
    const fullPayBtn = document.getElementById("btn_pay_full_pending");

    function updateStudentFeeInfo() {
      const opt = feeStudentSelect.options[feeStudentSelect.selectedIndex];
      if (!opt || !opt.value) {
        if (feeTotalDisplay) feeTotalDisplay.textContent = "₹ 0.00";
        if (feePaidDisplay) feePaidDisplay.textContent = "₹ 0.00";
        if (feePendingDisplay) feePendingDisplay.textContent = "₹ 0.00";
        if (feeStatusBadge) feeStatusBadge.className = "badge bg-secondary";
        return;
      }

      const totalFee = parseFloat(opt.getAttribute("data-total-fee") || 0);
      const totalPaid = parseFloat(opt.getAttribute("data-paid") || 0);
      const pending = parseFloat(opt.getAttribute("data-pending") || 0);
      const roll = opt.getAttribute("data-roll") || "";

      if (feeTotalDisplay) feeTotalDisplay.textContent = "₹ " + totalFee.toLocaleString("en-IN", { minimumFractionDigits: 2 });
      if (feePaidDisplay) feePaidDisplay.textContent = "₹ " + totalPaid.toLocaleString("en-IN", { minimumFractionDigits: 2 });
      if (feePendingDisplay) feePendingDisplay.textContent = "₹ " + pending.toLocaleString("en-IN", { minimumFractionDigits: 2 });

      if (feeStatusBadge) {
        if (pending <= 0) {
          feeStatusBadge.textContent = "Fully Paid";
          feeStatusBadge.className = "badge bg-success";
        } else if (totalPaid > 0) {
          feeStatusBadge.textContent = "Partial Due: ₹ " + pending.toLocaleString("en-IN");
          feeStatusBadge.className = "badge bg-warning text-dark";
        } else {
          feeStatusBadge.textContent = "Unpaid Due: ₹ " + pending.toLocaleString("en-IN");
          feeStatusBadge.className = "badge bg-danger";
        }
      }

      // Default amount to pending if amount input is empty or zero
      if (feeAmountInput && pending > 0 && (!feeAmountInput.value || parseFloat(feeAmountInput.value) === 0)) {
        feeAmountInput.value = pending;
      }
    }

    feeStudentSelect.addEventListener("change", updateStudentFeeInfo);

    if (fullPayBtn && feeAmountInput) {
      fullPayBtn.addEventListener("click", function () {
        const opt = feeStudentSelect.options[feeStudentSelect.selectedIndex];
        if (opt && opt.value) {
          const pending = parseFloat(opt.getAttribute("data-pending") || 0);
          feeAmountInput.value = pending;
        }
      });
    }

    // Initialize if preselected
    if (feeStudentSelect.value) {
      updateStudentFeeInfo();
    }
  }
});
