"""
analyzer.py
------------
Core logic of the Resume/ATS Analyzer.

Kept separate from app.py on purpose:
- app.py  -> handles web requests (Flask routes)
- analyzer.py -> pure logic (text extraction, keyword matching, scoring)

This separation is a good talking point in an interview:
"I separated business logic from the web layer so the analyzer
can be tested independently of Flask."
"""

import re
import pdfplumber

# A small set of "stop words" we ignore while comparing keywords.
# In a real ATS system this list would be much bigger (or use a library like NLTK).
STOP_WORDS = {
    "a", "an", "the", "and", "or", "to", "of", "in", "for", "with",
    "on", "at", "by", "is", "are", "as", "be", "this", "that", "will",
    "we", "you", "your", "our", "from", "will", "have", "has", "it",
}

# Common resume section headers we look for, to give extra feedback.
IMPORTANT_SECTIONS = [
    "experience", "education", "skills", "projects",
    "certification", "summary", "objective"
]


def extract_text_from_pdf(file_path: str) -> str:
    """Extract raw text from a PDF resume using pdfplumber."""
    text = ""
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text


def clean_and_tokenize(text: str) -> set:
    """
    Lowercase the text, remove punctuation/numbers, split into words,
    and remove stop words. Returns a SET of unique keywords.
    """
    text = text.lower()
    text = re.sub(r"[^a-z\s]", " ", text)  # keep only letters
    words = text.split()
    keywords = {w for w in words if w not in STOP_WORDS and len(w) > 2}
    return keywords


def check_sections(resume_text: str) -> dict:
    """Check which important resume sections are present."""
    lower_text = resume_text.lower()
    found = {}
    for section in IMPORTANT_SECTIONS:
        found[section] = section in lower_text
    return found


def check_formatting_issues(resume_text: str) -> list:
    """
    Very simple, rule-based formatting checks that commonly break
    real ATS parsers. This is intentionally simple for a beginner project.
    """
    issues = []

    if len(resume_text.strip()) < 200:
        issues.append("রেজুমে থেকে খুব কম টেক্সট পাওয়া গেছে — সম্ভবত এটি ইমেজ/স্ক্যান করা PDF, যা ATS পড়তে পারে না।")

    if re.search(r"\t{2,}", resume_text):
        issues.append("অতিরিক্ত জটিল টেবিল/কলাম ফরম্যাট মনে হচ্ছে, যা কিছু ATS ঠিকমতো পড়তে পারে না।")

    email_found = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", resume_text)
    if not email_found:
        issues.append("কোনো ইমেইল অ্যাড্রেস খুঁজে পাওয়া যায়নি।")

    phone_found = re.search(r"(\+?\d[\d\s-]{8,}\d)", resume_text)
    if not phone_found:
        issues.append("কোনো ফোন নম্বর খুঁজে পাওয়া যায়নি।")

    return issues


def calculate_match_score(resume_keywords: set, jd_keywords: set) -> dict:
    """
    Compare resume keywords with job-description keywords.
    Returns match percentage + matched/missing keyword lists.
    """
    if not jd_keywords:
        return {"score": 0, "matched": [], "missing": []}

    matched = resume_keywords & jd_keywords
    missing = jd_keywords - resume_keywords

    score = round((len(matched) / len(jd_keywords)) * 100, 1)

    return {
        "score": score,
        "matched": sorted(matched),
        "missing": sorted(missing),
    }


def analyze_resume(pdf_path: str, job_description: str) -> dict:
    """
    Main entry point that ties everything together.
    This is the function app.py will call.
    """
    resume_text = extract_text_from_pdf(pdf_path)

    resume_keywords = clean_and_tokenize(resume_text)
    jd_keywords = clean_and_tokenize(job_description)

    match_result = calculate_match_score(resume_keywords, jd_keywords)
    sections = check_sections(resume_text)
    formatting_issues = check_formatting_issues(resume_text)

    return {
        "score": match_result["score"],
        "matched_keywords": match_result["matched"],
        "missing_keywords": match_result["missing"],
        "sections_found": sections,
        "formatting_issues": formatting_issues,
        "resume_word_count": len(resume_text.split()),
    }