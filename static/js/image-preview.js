// Show a chosen picture straight away, before the form is saved.
document.querySelectorAll("input[type=file][data-preview]").forEach(function (input) {
  input.addEventListener("change", function () {
    var file = input.files && input.files[0];
    if (!file) return;

    var label = document.querySelector('[data-file-name="' + input.id + '"]');
    if (!file.type.startsWith("image/")) {
      if (label) label.textContent = "That file isn't a picture. Choose a JPG or PNG.";
      input.value = "";
      return;
    }

    var preview = document.getElementById(input.dataset.preview);
    if (preview) preview.src = URL.createObjectURL(file);
    if (label) label.textContent = "Selected: " + file.name + " (save to keep it)";
  });
});
