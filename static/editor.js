function syncEditorContent() {
  const editor = document.getElementById("editor");
  const contentInput = document.getElementById("content-input");
  if (editor && contentInput) {
    contentInput.value = editor.innerHTML;
  }
}

function formatDoc(command) {
  document.execCommand(command, false, null);
}

function setBlock(tagName) {
  document.execCommand("formatBlock", false, tagName);
}

document.addEventListener("DOMContentLoaded", () => {
  const forms = document.querySelectorAll("form[action*='/save']");
  forms.forEach((form) => {
    form.addEventListener("submit", syncEditorContent);
  });
});
