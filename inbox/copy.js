"use strict";

const feedback = document.getElementById("feedback");
let clearMessage;

function announce(message) {
  window.clearTimeout(clearMessage);
  feedback.textContent = message;
  clearMessage = window.setTimeout(() => { feedback.textContent = ""; }, 3300);
}

for (const button of document.querySelectorAll("[data-copy]")) {
  const source = document.getElementById(button.dataset.copy);
  const icon = button.querySelector("use");
  const label = button.querySelector("span");
  const initialLabel = label.textContent;
  let reset;
  button.hidden = false;
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(source.textContent);
    } catch {
      // Keep copying possible when clipboard permission is unavailable.
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.selectAllChildren(source);
      announce("Text selected. Use your device’s Copy command.");
      return;
    }
    window.clearTimeout(reset);
    icon.setAttribute("href", "#check");
    label.textContent = "Copied";
    button.classList.add("copied");
    announce({
      endpoint: "Public MCP guide URL copied.",
      config: "Configuration copied.",
      install: "Install command copied.",
      example: "Example update copied."
    }[source.id]);
    reset = window.setTimeout(() => {
      icon.setAttribute("href", "#copy");
      label.textContent = initialLabel;
      button.classList.remove("copied");
    }, 2100);
  });
}
