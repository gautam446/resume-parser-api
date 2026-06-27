from fastapi import FastAPI, UploadFile, File
import PyPDF2
import re
import os

app = FastAPI()

os.makedirs(
    "uploads",
    exist_ok=True
)


@app.post("/parse-resume")
async def parse_resume(
    file: UploadFile = File(...)
):

    file_path = f"uploads/{file.filename}"

    with open(
        file_path,
        "wb"
    ) as f:

        f.write(
            await file.read()
        )

    text = ""

    with open(
        file_path,
        "rb"
    ) as pdf:

        reader = PyPDF2.PdfReader(
            pdf
        )

        for page in reader.pages:

            page_text = page.extract_text()

            if page_text:
                text += page_text

    email = re.findall(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        text
    )

    phone = re.findall(
        r"\d{10}",
        text
    )

    skills = []

    skill_list = [
        "Python",
        "FastAPI",
        "SQL",
        "SQLAlchemy",
        "Java",
        "C++",
        "Docker",
        "Git",
        "Machine Learning",
        "Pandas",
        "NumPy"
    ]

    for skill in skill_list:

        if skill.lower() in text.lower():

            skills.append(skill)

    return {
        "email": email,
        "phone": phone,
        "skills": skills,
        "resume_text": text
    }