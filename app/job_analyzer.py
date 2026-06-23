import re
from dataclasses import dataclass, field
from typing import Optional

import requests
from bs4 import BeautifulSoup


@dataclass
class JobPosting:
    title: str = ""
    company: str = ""
    location: str = ""
    salary: str = ""
    experience_level: str = ""
    employment_type: str = ""
    required_skills: list = field(default_factory=list)
    preferred_skills: list = field(default_factory=list)
    experience_requirements: list = field(default_factory=list)
    responsibilities: list = field(default_factory=list)
    application_method: str = ""
    application_url: str = ""
    contact_email: str = ""
    description: str = ""

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "company": self.company,
            "location": self.location,
            "salary": self.salary,
            "experience_level": self.experience_level,
            "employment_type": self.employment_type,
            "required_skills": self.required_skills,
            "preferred_skills": self.preferred_skills,
            "experience_requirements": self.experience_requirements,
            "responsibilities": self.responsibilities,
            "application_method": self.application_method,
            "application_url": self.application_url,
            "contact_email": self.contact_email,
        }


def fetch_html(url: str) -> str:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    return response.text


def extract_text_from_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for script in soup(["script", "style"]):
        script.decompose()
    return soup.get_text(separator="\n")


def extract_structured_data(html: str) -> dict:
    """Extract structured data from JSON-LD, meta tags, and Open Graph."""
    soup = BeautifulSoup(html, "html.parser")
    data = {}

    # JSON-LD (schema.org JobPosting)
    import json
    for script in soup.find_all("script", {"type": "application/ld+json"}):
        try:
            ld = json.loads(script.string or "")
            if isinstance(ld, list):
                for item in ld:
                    if isinstance(item, dict) and item.get("@type") == "JobPosting":
                        data["ld_job"] = item
                        break
            elif isinstance(ld, dict):
                if ld.get("@type") == "JobPosting":
                    data["ld_job"] = ld
        except (json.JSONDecodeError, TypeError):
            pass

    # Open Graph tags
    for meta in soup.find_all("meta", {"property": re.compile(r"^og:")}):
        key = meta.get("property", "").replace("og:", "")
        data[f"og_{key}"] = meta.get("content", "")

    # Standard meta tags
    title_tag = soup.find("title")
    if title_tag:
        data["page_title"] = title_tag.get_text(strip=True)

    meta_desc = soup.find("meta", {"name": "description"})
    if meta_desc:
        data["meta_description"] = meta_desc.get("content", "")

    return data


def extract_email_from_text(text: str) -> str:
    match = re.search(r"[\w\.\-]+@[\w\.\-]+\.\w+", text)
    return match.group(0) if match else ""


def extract_employment_type(text: str) -> str:
    patterns = [
        r"(?i)(full[-\s]?time|part[-\s]?time|contract|freelance|internship|co[-\s]?op|temporary)"
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(1).title()
    return ""


def extract_work_mode(text: str) -> str:
    pattern = r"(?i)(remote|hybrid|on[-\s]?site|in[-\s]?office|work from home)"
    match = re.search(pattern, text)
    return match.group(1).title() if match else ""


def extract_experience_level(text: str) -> str:
    patterns = {
        "Entry Level": r"(?i)(entry[\s-]?level|junior|graduate|fresh)",
        "Mid Level": r"(?i)(mid[\s-]?level|intermediate|2-5\s*years?)",
        "Senior": r"(?i)(senior|lead|principal|staff|5\+?\s*years?)",
    }
    for level, pattern in patterns.items():
        if re.search(pattern, text):
            return level
    return ""


def extract_salary(text: str) -> str:
    patterns = [
        r"(?i)(?:salary|compensation|pay|ctc|package)\s*[:\-]?\s*(\$?\d[\d,\.]*\s*(?:k|K|lpa|LPA|per\s+(?:year|annum|month|hour))[\s\S]{0,30})",
        r"\$\s*\d[\d,]*(?:\s*-\s*\$?\s*\d[\d,]*)?\s*(?:per\s+(?:year|annum|month|hour)|/(?:yr|mo|hr)|k|K)",
        r"(?:₹|INR|Rs\.?)\s*\d[\d,\.]*\s*(?:-\s*(?:₹|INR|Rs\.?)?\s*\d[\d,\.]*\s*)?(?:lpa|LPA|per\s+(?:year|annum|month))",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(0).strip()
    return ""


def extract_experience_requirements(text: str) -> list:
    pattern = r"(?i)(\d+\+?\s*(?:-\s*\d+\+?)?\s*years?\s+(?:of\s+)?experience(?:[^.\n]*))"
    return [match.strip() for match in re.findall(pattern, text)]


def extract_location(text: str) -> str:
    """Extract location from text."""
    # Common location patterns
    patterns = [
        r"(?i)(?:location|based\s+in|office)\s*[:\-]\s*([^\n,]{3,50})",
        r"(?i)([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*,\s*(?:[A-Z]{2}|[A-Z][a-z]+))",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            loc = match.group(1).strip()
            if len(loc) < 60:
                return loc

    work_mode = extract_work_mode(text)
    if work_mode:
        return work_mode

    return ""


def extract_skills(text: str, known_skills: list) -> tuple:
    text_lower = text.lower()
    required = []
    preferred = []

    for skill in known_skills:
        skill_lower = skill.lower()
        pos = text_lower.find(skill_lower)
        if pos == -1:
            continue

        # Look at surrounding context
        context_start = max(0, pos - 300)
        context_end = min(len(text_lower), pos + 300)
        context = text_lower[context_start:context_end]

        # Check if in preferred/nice-to-have section
        preferred_markers = ["preferred", "nice to have", "bonus", "plus", "desirable", "optional"]
        required_markers = ["required", "must have", "essential", "mandatory", "minimum"]

        is_preferred = any(marker in context for marker in preferred_markers)
        is_required = any(marker in context for marker in required_markers)

        if is_preferred and not is_required:
            preferred.append(skill)
        else:
            required.append(skill)

    return required, preferred


def extract_responsibilities(text: str) -> list:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    responsibilities = []
    in_responsibilities = False
    for line in lines:
        if re.search(r"(?i)responsibilities|what you.ll do|duties|your role|you will", line):
            in_responsibilities = True
            continue
        if in_responsibilities:
            if re.match(r"(?i)requirements|qualifications|preferred|about us|benefits|who you are|what we offer", line):
                break
            if line.startswith(("-", "•", "*", ">", "+")) or re.match(r"^\d+\.", line):
                cleaned = line.lstrip("-•*>+ ").strip()
                cleaned = re.sub(r"^\d+\.\s*", "", cleaned)
                if cleaned:
                    responsibilities.append(cleaned)
    return responsibilities


def extract_application_url(html: str, source_url: str) -> str:
    """Find the apply button/link URL."""
    soup = BeautifulSoup(html, "html.parser")
    apply_patterns = re.compile(r"(?i)apply|submit\s+application")

    # Check links
    for a in soup.find_all("a", href=True):
        if apply_patterns.search(a.get_text() or ""):
            href = a["href"]
            if href.startswith("http"):
                return href
            elif href.startswith("/"):
                from urllib.parse import urljoin
                return urljoin(source_url, href)

    # Check buttons with onclick
    for btn in soup.find_all("button"):
        if apply_patterns.search(btn.get_text() or ""):
            onclick = btn.get("onclick", "")
            url_match = re.search(r"(?:window\.location|href)\s*=\s*['\"]([^'\"]+)", onclick)
            if url_match:
                return url_match.group(1)

    return source_url


def analyze_job(source: str, skill_list: list = None) -> JobPosting:
    html = ""
    text = ""

    if source.startswith("http://") or source.startswith("https://"):
        try:
            html = fetch_html(source)
            text = extract_text_from_html(html)
        except Exception:
            text = source
    else:
        text = source

    structured = extract_structured_data(html) if html else {}

    # Extract from structured data first, fallback to text
    ld_job = structured.get("ld_job", {})

    title = (
        ld_job.get("title", "")
        or structured.get("og_title", "")
        or structured.get("page_title", "")
    )
    if not title:
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        title = lines[0] if lines else ""

    company = ""
    if ld_job.get("hiringOrganization"):
        org = ld_job["hiringOrganization"]
        company = org.get("name", "") if isinstance(org, dict) else str(org)
    if not company:
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        company = lines[1] if len(lines) > 1 else ""

    location = ""
    if ld_job.get("jobLocation"):
        loc = ld_job["jobLocation"]
        if isinstance(loc, dict):
            addr = loc.get("address", {})
            if isinstance(addr, dict):
                location = f"{addr.get('addressLocality', '')}, {addr.get('addressRegion', '')}".strip(", ")
    if not location:
        location = extract_location(text)

    known_skills = skill_list or [
        "Python", "JavaScript", "TypeScript", "React", "Next.js", "Node.js",
        "Express", "MongoDB", "SQL", "PostgreSQL", "GraphQL", "REST",
        "AWS", "Docker", "Kubernetes", "Git", "CI/CD", "MERN", "HTML", "CSS",
        "Tailwind", "Bootstrap", "Redux", "Jest", "Pytest", "Linux", "AI",
        "Machine Learning", "TensorFlow", "PyTorch", "OpenAI", "LangChain",
        "FastAPI", "Flask", "Django", "Java", "C++", "C#", "Go", "Rust",
        "Full Stack", "Frontend", "Backend", "Vue.js", "Angular", "Svelte",
        "Firebase", "Supabase", "Redis", "MySQL", "Selenium",
    ]

    required, preferred = extract_skills(text, known_skills)

    application_url = ""
    if html:
        application_url = extract_application_url(html, source if source.startswith("http") else "")

    application_method = "Email" if extract_email_from_text(text) else "Online Form"
    if "apply" in text.lower():
        application_method = "Online Form"

    return JobPosting(
        title=title,
        company=company,
        location=location,
        salary=extract_salary(text),
        experience_level=extract_experience_level(text),
        employment_type=extract_employment_type(text),
        required_skills=required,
        preferred_skills=preferred,
        experience_requirements=extract_experience_requirements(text),
        responsibilities=extract_responsibilities(text),
        application_method=application_method,
        application_url=application_url,
        contact_email=extract_email_from_text(text),
        description=text,
    )
