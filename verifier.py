import fitz
import re

def extract_text(pdf_path):
    doc = fitz.open(pdf_path)

    text = ""

    for page in doc:
        text += page.get_text()

    doc.close()

    return text


def parse_details(text):
    details = {}

    lines = [line.strip() for line in text.splitlines() if line.strip()]

    # University
    details["valid_university"] = (
        "SRMJCCA" in text or
        "SRM Joint Counselling Committee for Admissions" in text
    )

    for i, line in enumerate(lines):

        if line == "Student Name" and i + 3 < len(lines):
            details["student_name"] = lines[i + 3]

        elif line == "Parent/Guardian Name" and i + 3 < len(lines):
            details["parent_name"] = lines[i + 3]

        elif line == "Academic Year" and i + 3 < len(lines):
            details["academic_year"] = lines[i + 3]

        elif line == "Student ID" and i + 1 < len(lines):
            details["student_id"] = lines[i + 1]

    return details

    return details