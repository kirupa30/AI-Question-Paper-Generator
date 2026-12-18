
import os
import re
from io import BytesIO

from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from google import genai
from pypdf import PdfReader

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)

# Maximum PDF upload size: 10 MB
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

# Connect to Gemini
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("Gemini API key not found in .env file")

client = genai.Client(api_key=api_key)


# Verify question count and total marks
def verify_question_paper(text, expected_questions, expected_marks):

    marks_pattern = r"[\(\[]\s*(\d+)\s*(?:marks?)?\s*[\)\]]"

    marks = re.findall(marks_pattern, text, re.IGNORECASE)
    marks = [int(mark) for mark in marks]

    actual_question_count = len(marks)
    actual_total_marks = sum(marks)

    return {
        "question_count": actual_question_count,
        "total_marks": actual_total_marks,
        "question_count_correct": actual_question_count == expected_questions,
        "marks_correct": actual_total_marks == expected_marks,
        "is_valid": (
            actual_question_count == expected_questions
            and actual_total_marks == expected_marks
        )
    }


# Extract text from uploaded syllabus PDF
def extract_pdf_text(pdf_file):

    pdf_content = pdf_file.read()

    reader = PdfReader(BytesIO(pdf_content))

    extracted_text = ""

    for page in reader.pages:

        page_text = page.extract_text()

        if page_text:
            extracted_text += page_text + "\n"

    if not extracted_text.strip():
        raise ValueError(
            "No readable text found in the PDF. Please upload a text-based PDF."
        )

    return extracted_text


# Home route
@app.route("/")
def home():

    return jsonify({
        "message": "AI Question Paper Generator Backend is Running!",
        "status": "Success"
    })

# Extract units from uploaded syllabus PDF
@app.route("/extract-units", methods=["POST"])
def extract_units():

    try:

        syllabus_file = request.files.get("syllabus_file")

        if not syllabus_file:
            return jsonify({
                "error": "Please upload a syllabus PDF"
            }), 400

        if not syllabus_file.filename.lower().endswith(".pdf"):
            return jsonify({
                "error": "Please upload a PDF file only"
            }), 400

        syllabus_text = extract_pdf_text(syllabus_file)

        prompt = f"""
Read the following syllabus carefully.

Identify all units or modules present in the syllabus.

Return ONLY a valid JSON array of unit names.

Example:
["Unit 1 - Introduction", "Unit 2 - Fundamentals"]

Do not include explanations or markdown.

SYLLABUS:
{syllabus_text}
"""

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        import json

        units = json.loads(response.text.strip())

        if not isinstance(units, list) or not units:
            raise ValueError("No units found in the syllabus")

        return jsonify({
            "status": "Success",
            "units": units
        })

    except Exception as e:

        print("Unit Extraction Error:", str(e))

        return jsonify({
            "error": "Unable to extract units. Please try again."
        }), 500
    
# Generate question paper
@app.route("/generate", methods=["POST"])
def generate():

    try:

        # Receive form data
        subject = request.form.get("subject", "").strip()
        topic = request.form.get("topic", "").strip()
        difficulty = request.form.get("difficulty", "Medium").strip()

        total_questions = int(request.form.get("total_questions", 5))
        maximum_marks = int(request.form.get("maximum_marks", 25))
        exam_duration = float(request.form.get("exam_duration", 3))

        number_of_sections = int(
            request.form.get("number_of_sections", 3)
        )

        question_type = request.form.get(
            "question_type", "Mixed"
        ).strip()

        # Validate inputs
        if not subject or not topic:
            return jsonify({
                "error": "Please enter subject name and topic"
            }), 400

        if difficulty not in ["Easy", "Medium", "Hard"]:
            return jsonify({
                "error": "Invalid difficulty level"
            }), 400

        if total_questions < 1 or total_questions > 50:
            return jsonify({
                "error": "Total questions must be between 1 and 50"
            }), 400

        if maximum_marks < total_questions:
            return jsonify({
                "error": "Maximum marks must be at least equal to the number of questions"
            }), 400

        if exam_duration < 0.5 or exam_duration > 10:
            return jsonify({
                "error": "Exam duration must be between 0.5 and 10 hours"
            }), 400

        if number_of_sections < 1 or number_of_sections > 5:
            return jsonify({
                "error": "Number of sections must be between 1 and 5"
            }), 400

        if question_type not in [
            "Mixed",
            "MCQ",
            "Short Answer",
            "Long Answer"
        ]:
            return jsonify({
                "error": "Invalid question type"
            }), 400

        # Read uploaded syllabus PDF
        syllabus_text = ""

        syllabus_file = request.files.get("syllabus_file")

        if syllabus_file and syllabus_file.filename:

            if not syllabus_file.filename.lower().endswith(".pdf"):
                return jsonify({
                    "error": "Please upload a PDF file only"
                }), 400

            syllabus_text = extract_pdf_text(syllabus_file)

        # Prepare syllabus instructions
                # Prepare syllabus instructions

        import json

        selected_units = request.form.get("selected_units", "[]")

        try:
            selected_units = json.loads(selected_units)
        except json.JSONDecodeError:
            selected_units = []

        if syllabus_text:

            if selected_units:

                selected_units_text = "\n".join(
                    f"- {unit}" for unit in selected_units
                )

                syllabus_information = f"""
UPLOADED SYLLABUS CONTENT:
{syllabus_text}

SELECTED UNITS:
{selected_units_text}

Generate questions ONLY from the selected units.
Do not include questions from unselected units.
"""

            else:

                syllabus_information = f"""
UPLOADED SYLLABUS CONTENT:
{syllabus_text}

Generate questions based on the uploaded syllabus.
"""

        else:

            syllabus_information = f"""
TOPIC:
{topic}

Generate questions based on the given topic.
"""

                # Gemini prompt

        prompt = f"""
You are an experienced university examination question paper setter.

Generate a professional and well-structured question paper.

EXAM DETAILS:

Subject: {subject}
Topic: {topic}
Difficulty Level: {difficulty}
Total Questions: {total_questions}
Maximum Marks: {maximum_marks}
Exam Duration: {exam_duration} hours
Number of Sections: {number_of_sections}
Question Type: {question_type}

{syllabus_information}

STRICT REQUIREMENTS:

1. Generate exactly {total_questions} questions.
2. Number questions sequentially.
3. Total marks must equal exactly {maximum_marks}.
4. Assign marks to every question.
5. Create exactly {number_of_sections} sections.
6. Distribute questions across the sections.
7. Do not create empty sections.
8. Match the selected question type.
9. Use clear academic language.
10. Avoid duplicate questions.
11. Do not provide answers.
12. Generate questions only from the selected units when units are selected.

FORMATTING:

QUESTION PAPER

Subject: {subject}
Topic: {topic}
Time Duration: {exam_duration} Hours
Maximum Marks: {maximum_marks}
Total Questions: {total_questions}

Create {number_of_sections} sections with suitable headings.
Place questions under appropriate sections.
Show marks beside every question.

TOTAL MARKS: {maximum_marks}

Return only the formatted question paper.
"""
        
        # Generate using Gemini
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        generated_questions = response.text

        if not generated_questions:
            return jsonify({
                "error": "Gemini returned an empty response"
            }), 500

        # Verify generated question paper
        verification = verify_question_paper(
            generated_questions,
            total_questions,
            maximum_marks
        )

        print("Question Paper Verification:", verification)
        print("Generated Question Paper:")
        print(generated_questions)

        return jsonify({
            "status": "Success",
            "subject": subject,
            "topic": topic,
            "difficulty": difficulty,
            "total_questions": total_questions,
            "maximum_marks": maximum_marks,
            "exam_duration": exam_duration,
            "number_of_sections": number_of_sections,
            "question_type": question_type,
            "generated_questions": generated_questions,
            "verification": verification,
            "is_valid": verification["is_valid"]
        })

    except ValueError as e:

        return jsonify({
            "error": str(e) or "Please enter valid numeric values"
        }), 400

    except Exception as e:

        print("Backend Error:", str(e))

        return jsonify({
            "error": "Question generation failed. Check the backend terminal."
        }), 500


# Run Flask server
if __name__ == "__main__":

    app.run(debug=True, port=5000)
