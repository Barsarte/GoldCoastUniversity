const imageInput = document.getElementById("image");
const photoPreview = document.getElementById("photoPreview");
const photoFileName = document.getElementById("photoFileName");

imageInput.addEventListener("change", function () {
    const file = this.files[0];

    if (!file) {
        return;
    }

    // Check that the selected file is an image
    if (!file.type.startsWith("image/")) {
        alert("Please select a valid image.");
        this.value = "";
        return;
    }

    // Display the selected filename
    photoFileName.textContent = file.name;

    // Create an image preview
    const reader = new FileReader();

    reader.onload = function (event) {
        photoPreview.innerHTML = "";

        const img = document.createElement("img");
        img.src = event.target.result;
        img.alt = "Selected student photograph";

        photoPreview.appendChild(img);
    };

    reader.readAsDataURL(file);
});