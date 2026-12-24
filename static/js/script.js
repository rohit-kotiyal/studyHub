// Account dropdown menu with click-outside and Escape close
const dropdownMenu = document.querySelector(".dropdown-menu");
const dropdownButton = document.querySelector(".dropdown-button");

if (dropdownButton && dropdownMenu) {
  const closeDropdown = () => {
    dropdownMenu.classList.remove("show");
    dropdownButton.setAttribute("aria-expanded", "false");
  };

  dropdownButton.addEventListener("click", (event) => {
    event.stopPropagation();
    const isOpen = dropdownMenu.classList.toggle("show");
    dropdownButton.setAttribute("aria-expanded", String(isOpen));
  });

  document.addEventListener("click", (event) => {
    if (!dropdownMenu.contains(event.target) && !dropdownButton.contains(event.target)) {
      closeDropdown();
    }
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      closeDropdown();
    }
  });
}

// Live avatar preview
const photoInput = document.querySelector("#avatar");
const photoPreview = document.querySelector("#preview-avatar");
if (photoInput && photoPreview) {
  photoInput.addEventListener("change", () => {
    const [file] = photoInput.files || [];
    if (file) {
      photoPreview.src = URL.createObjectURL(file);
    }
  });
}

// Auto-scroll room conversation to latest message (bottom)
const conversationThread = document.querySelector(".room__conversation .threads");
const roomBox = document.querySelector(".room__box");
if (conversationThread) {
  conversationThread.scrollTop = conversationThread.scrollHeight;
}
if (roomBox) {
  roomBox.scrollTop = roomBox.scrollHeight;
}

// Dismissible toast notifications (auto-dismiss after 5s)
document.querySelectorAll(".toast").forEach((toast) => {
  const closeBtn = toast.querySelector(".toast__close");
  const removeToast = () => {
    toast.classList.add("toast--hiding");
    setTimeout(() => toast.remove(), 250);
  };
  if (closeBtn) {
    closeBtn.addEventListener("click", removeToast);
  }
  setTimeout(removeToast, 5000);
});

// Copy room share link
document.querySelectorAll(".copy-link-btn").forEach((button) => {
  button.addEventListener("click", async () => {
    const url = button.dataset.url || window.location.href;
    const originalText = button.textContent;
    try {
      await navigator.clipboard.writeText(url);
      button.textContent = "Copied!";
    } catch {
      const temp = document.createElement("input");
      temp.value = url;
      document.body.appendChild(temp);
      temp.select();
      document.execCommand("copy");
      temp.remove();
      button.textContent = "Copied!";
    }
    setTimeout(() => {
      button.textContent = originalText;
    }, 1800);
  });
});

// Submit room chat textarea on Enter (Shift+Enter inserts newline)
const messageForm = document.querySelector(".room__messageForm");
if (messageForm) {
  const textarea = messageForm.querySelector("textarea");
  if (textarea) {
    textarea.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        if (textarea.value.trim()) {
          messageForm.submit();
        }
      }
    });
  }
}
