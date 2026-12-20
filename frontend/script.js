const form = document.getElementById("questionForm");

const loading = document.getElementById("loading");
const resultBox = document.getElementById("result");
const questionOutput = document.getElementById("questionOutput");
const verificationBox = document.getElementById("verification");

const generateButton = document.getElementById("generateBtn");

const unitSelection = document.getElementById("unitSelection");
const unitList = document.getElementById("unitList");

let detectedUnits = [];


// Display detected units
function displayUnits(units) {

    detectedUnits = units;

    unitList.innerHTML = "";

    units.forEach((unit, index) => {

        const div = document.createElement("div");
        div.className = "unit-option";

        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.id = `unit${index}`;
        checkbox.value = unit;
        checkbox.checked = true;

        const label = document.createElement("label");
        label.htmlFor = `unit${index}`;
        label.textContent = unit;

        div.appendChild(checkbox);
        div.appendChild(label);

        unitList.appendChild(div);
    });

    unitSelection.classList.remove("hidden");
}
// Detect units when syllabus PDF is uploaded

document.getElementById("syllabus_file").addEventListener("change", async function() {

    const file = this.files[0];

    if (!file) {
        return;
    }

    if (!file.name.toLowerCase().endsWith(".pdf")) {
        alert("Please upload a PDF file.");
        this.value = "";
        return;
    }

    const formData = new FormData();

    formData.append("syllabus_file", file);

    unitSelection.classList.add("hidden");

    loading.textContent = "Reading syllabus and detecting units...";
    loading.classList.remove("hidden");

    try {

        const response = await fetch("https://ai-question-paper-generator-o488.onrender.com/extract-units", {
            method: "POST",
            body: formData
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Unit detection failed");
        }

        displayUnits(result.units);

        alert("Units detected successfully!");

    } catch (error) {

        alert(error.message);
        console.error(error);

    } finally {

        loading.classList.add("hidden");
        loading.textContent = "Generating your question paper... Please wait.";

    }

});

// Get selected units
function getSelectedUnits() {

    return Array.from(
        unitList.querySelectorAll("input:checked")
    ).map(input => input.value);
}


// Generate Question Paper
form.addEventListener("submit", async function(event) {

    event.preventDefault();

    const subject = document.getElementById("subject").value.trim();
    const topic = document.getElementById("topic").value.trim();
    const difficulty = document.getElementById("difficulty").value;

    const total_questions = document.getElementById("total_questions").value;
    const maximum_marks = document.getElementById("maximum_marks").value;
    const exam_duration = document.getElementById("exam_duration").value;

    const number_of_sections = document.getElementById("number_of_sections").value;
    const question_type = document.getElementById("question_type").value;

    const syllabusFile = document.getElementById("syllabus_file").files[0];

    const formData = new FormData();

    formData.append("subject", subject);
    formData.append("topic", topic);
    formData.append("difficulty", difficulty);
    formData.append("total_questions", total_questions);
    formData.append("maximum_marks", maximum_marks);
    formData.append("exam_duration", exam_duration);
    formData.append("number_of_sections", number_of_sections);
    formData.append("question_type", question_type);

    if (syllabusFile) {
        formData.append("syllabus_file", syllabusFile);
    }

    const selectedUnits = getSelectedUnits();

    formData.append("selected_units", JSON.stringify(selectedUnits));

    loading.classList.remove("hidden");
    resultBox.classList.add("hidden");

    generateButton.disabled = true;
    generateButton.textContent = "Generating...";

    try {

        const response = await fetch("https://ai-question-paper-generator-o488.onrender.com/generate", {
            method: "POST",
            body: formData
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Question generation failed");
        }

        questionOutput.textContent = result.generated_questions;

        const verification = result.verification;

        verificationBox.className = verification.is_valid ? "valid" : "invalid";

        verificationBox.innerHTML = `
            <h3>Question Paper Verification</h3>
            <p>Questions: ${verification.question_count} / ${result.total_questions}</p>
            <p>Total Marks: ${verification.total_marks} / ${result.maximum_marks}</p>
            <strong>
                ${verification.is_valid ? "Valid Question Paper" : "Invalid Question Paper"}
            </strong>
        `;

        resultBox.classList.remove("hidden");

    } catch (error) {

        alert(error.message || "Backend connection failed!");

        console.error(error);

    } finally {

        loading.classList.add("hidden");

        generateButton.disabled = false;
        generateButton.textContent = "Generate Question Paper";
    }
});


document.getElementById("downloadPdf").addEventListener("click", function() {
    window.print();
});