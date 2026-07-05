const widget = document.querySelector(".chat-widget");
const panel = document.querySelector("#chat-panel");
const toggle = document.querySelector(".chat-toggle");
const closeButton = document.querySelector(".chat-close");
const form = document.querySelector("#chat-form");
const input = document.querySelector("#chat-input");
const messages = document.querySelector("#chat-messages");
const promptButtons = document.querySelectorAll("[data-prompt]");

function appendMessage(text, role) {
  const bubble = document.createElement("div");
  bubble.className = `message ${role}`;
  bubble.textContent = text;
  messages.appendChild(bubble);
  messages.scrollTop = messages.scrollHeight;
  return bubble;
}

function setCollapsed(collapsed) {
  widget.classList.toggle("is-collapsed", collapsed);
  toggle.setAttribute("aria-expanded", String(!collapsed));
  if (!collapsed) {
    input.focus();
  }
}

async function sendMessage(message) {
  appendMessage(message, "user");
  const pending = appendMessage("Thinking through the CRM context...", "assistant");

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ message }),
    });

    if (!response.ok) {
      throw new Error("Chat request failed");
    }

    const data = await response.json();
    pending.textContent = data.reply;
  } catch (error) {
    pending.textContent = "I could not reach the CRM assistant API. Please check the FastAPI server and try again.";
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message) {
    return;
  }
  input.value = "";
  await sendMessage(message);
});

input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

closeButton.addEventListener("click", () => setCollapsed(true));
toggle.addEventListener("click", () => setCollapsed(false));

promptButtons.forEach((button) => {
  button.addEventListener("click", async () => {
    setCollapsed(false);
    const prompt = button.dataset.prompt || "";
    input.value = prompt;
    await sendMessage(prompt);
    input.value = "";
  });
});
