
from fastapi import FastAPI, UploadFile, File, HTTPException
from PyPDF2 import PdfReader
from io import BytesIO
import re

app = FastAPI(
    title="Resume Parser API",
    description="Secure PDF Resume Parser",
    version="2.0.0"
)

# Security configuration
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
MAX_PAGES = 50
CHUNK_SIZE = 64 * 1024  # 64 KB

# Email extraction pattern
EMAIL_PATTERN = re.compile(
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
)

# Phone extraction pattern
PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:\+?\d{1,3}[\s.-]?)?"
    r"(?:\(?\d{2,5}\)?[\s.-]?)?"
    r"\d{3,4}[\s.-]?\d{3,4}(?!\d)"
)

# Supported skills
SKILL_LIST = [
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


def extract_emails(text: str):
    """Extract unique email addresses."""
    emails = EMAIL_PATTERN.findall(text)

    return list(dict.fromkeys(
        email.lower() for email in emails
    ))


def extract_phones(text: str):
    """Extract unique phone numbers."""

    matches = PHONE_PATTERN.findall(text)

    phones = []

    for number in matches:
        digits = re.sub(r"\D", "", number)

        if 10 <= len(digits) <= 15:
            if digits not in phones:
                phones.append(digits)

    return phones


def extract_skills(text: str):
    """Detect supported technical skills."""

    normalized_text = re.sub(
        r"\s+", " ", text
    ).lower()

    skills = []

    for skill in SKILL_LIST:
        pattern = (
            r"(?<!\w)"
            + re.escape(skill.lower())
            + r"(?!\w)"
        )

        if re.search(pattern, normalized_text):
            skills.append(skill)

    return skills


async def read_pdf_safely(file: UploadFile):
    """Read PDF with upload size limits."""

    content = bytearray()

    while True:
        chunk = await file.read(CHUNK_SIZE)

        if not chunk:
            break

        if len(content) + len(chunk) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="PDF file exceeds the 10 MB limit."
            )

        content.extend(chunk)

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty."
        )

    # Validate PDF signature.
    # PDF header should appear within the first 1024 bytes.
    if b"%PDF-" not in content[:1024]:
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file."
        )

    return bytes(content)


@app.get("/")
async def home():
    return {
        "message": "Resume Parser API is running",
        "version": "2.0.0"
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy"
    }


@app.post("/parse-resume")
async def parse_resume(
    file: UploadFile = File(...)
):
    try:
        # Read and validate uploaded PDF
        pdf_data = await read_pdf_safely(file)

        # Read PDF from memory, not permanent disk storage
        pdf_stream = BytesIO(pdf_data)

        try:
            reader = PdfReader(
                pdf_stream,
                strict=False
            )

            # Reject password-protected PDFs
            if reader.is_encrypted:
                raise HTTPException(
                    status_code=400,
                    detail="Password-protected PDFs are not supported."
                )

            # Limit PDF page count
            if len(reader.pages) > MAX_PAGES:
                raise HTTPException(
                    status_code=400,
                    detail="PDF exceeds the 50-page limit."
                )

            if len(reader.pages) == 0:
                raise HTTPException(
                    status_code=400,
                    detail="PDF contains no pages."
                )

            # Extract text from PDF pages
            extracted_pages = []

            for page in reader.pages:
                page_text = page.extract_text()

                if page_text:
                    extracted_pages.append(page_text)

            text = "\n".join(extracted_pages)

        except HTTPException:
            raise

        except Exception:
            raise HTTPException(
                status_code=400,
                detail="Unable to read PDF. Please upload a valid PDF."
            )

        # Extract resume information
        emails = extract_emails(text)
        phones = extract_phones(text)
        skills = extract_skills(text)

        # Preserve original response fields
        return {
            "email": emails,
            "phone": phones,
            "skills": skills,
            "resume_text": text
        }

    finally:
        # Close uploaded file
        await file.close()
        
