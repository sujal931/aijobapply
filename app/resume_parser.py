import os
import re
from dataclasses import dataclass, field
from typing import Optional

from PyPDF2 import PdfReader
from docx import Document


@dataclass
class CandidateProfile:
    full_name: str = ""
    email: str = ""
    phone: str = ""
    linkedin: str = ""
    portfolio: str = ""
    github: str = ""
    education: list = field(default_factory=list)
    skills: list = field(default_factory=list)
    technologies: list = field(default_factory=list)
    projects: list = field(default_factory=list)
    experience: list = field(default_factory=list)
    certifications: list = field(default_factory=list)
    achievements: list = field(default_factory=list)
    raw_text: str = ""

    def to_dict(self) -> dict:
        return {
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "linkedin": self.linkedin,
            "portfolio": self.portfolio,
            "github": self.github,
            "education": self.education,
            "skills": self.skills,
            "technologies": self.technologies,
            "projects": self.projects,
            "experience": self.experience,
            "certifications": self.certifications,
            "achievements": self.achievements,
        }


# --- Text Extraction ---

def extract_text_from_pdf(path: str) -> str:
    reader = PdfReader(path)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    return text


def extract_text_from_docx(path: str) -> str:
    doc = Document(path)
    return "\n".join([paragraph.text for paragraph in doc.paragraphs])


def extract_text(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        return extract_text_from_pdf(path)
    if ext == ".docx":
        return extract_text_from_docx(path)
    if ext == ".txt":
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    raise ValueError(f"Unsupported resume format: {ext}")


# --- Contact Info Extraction ---

def extract_email(text: str) -> str:
    match = re.search(r"[\w\.\-]+@[\w\.\-]+\.\w+", text)
    return match.group(0) if match else ""


def extract_phone(text: str) -> str:
    match = re.search(
        r"[\+]?[(]?[0-9]{1,4}[)]?[-\s\.]?[0-9]{1,4}[-\s\.]?[0-9]{1,4}[-\s\.]?[0-9]{1,9}",
        text,
    )
    return match.group(0) if match else ""


def extract_link(text: str, platform: str) -> str:
    pattern = rf"https?://(?:www\.)?{re.escape(platform)}[^\s\")]+"
    match = re.search(pattern, text, re.IGNORECASE)
    return match.group(0).rstrip(".,;:") if match else ""


def extract_name(text: str) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in lines[:10]:
        if re.match(r"^[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+", line) and len(line.split()) <= 4:
            return line
    return lines[0] if lines else ""


# --- Section Extraction (heading-based) ---

SECTION_HEADINGS = [
    "education", "experience", "work experience", "professional experience",
    "projects", "project", "skills", "technical skills", "core skills",
    "certifications", "certification", "achievements", "accomplishments",
    "technologies", "tech stack", "tools", "summary", "objective",
]


def extract_sections(text: str) -> dict:
    """Split resume text into sections using heading-based detection."""
    lines = text.splitlines()
    sections = {}
    current_section = None
    current_lines = []

    heading_pattern = re.compile(
        r"^\s*(?:[-=*#]+\s*)?"
        r"(" + "|".join(re.escape(h) for h in SECTION_HEADINGS) + r")"
        r"(?:\s*[-=*:#]+)?\s*$",
        re.IGNORECASE,
    )

    for line in lines:
        match = heading_pattern.match(line.strip())
        if match:
            # Save previous section
            if current_section:
                sections[current_section] = "\n".join(current_lines).strip()
            current_section = match.group(1).strip().lower()
            # Normalize section names
            if current_section in ("work experience", "professional experience"):
                current_section = "experience"
            elif current_section in ("technical skills", "core skills"):
                current_section = "skills"
            elif current_section in ("project",):
                current_section = "projects"
            elif current_section in ("certification",):
                current_section = "certifications"
            elif current_section in ("accomplishments",):
                current_section = "achievements"
            elif current_section in ("tech stack", "tools"):
                current_section = "technologies"
            current_lines = []
        elif current_section:
            current_lines.append(line)

    # Save last section
    if current_section:
        sections[current_section] = "\n".join(current_lines).strip()

    # Fallback: if heading-based extraction found nothing, use regex
    if not sections:
        sections = _extract_sections_regex(text)

    return sections


def _extract_sections_regex(text: str) -> dict:
    """Fallback regex-based section extraction."""
    section_patterns = {
        "education": re.compile(
            r"(?i)education[\s\S]*?(?=experience|projects|skills|certifications|achievements|$)",
            re.DOTALL,
        ),
        "experience": re.compile(
            r"(?i)experience[\s\S]*?(?=education|projects|skills|certifications|achievements|$)",
            re.DOTALL,
        ),
        "projects": re.compile(
            r"(?i)projects?[\s\S]*?(?=education|experience|skills|certifications|achievements|$)",
            re.DOTALL,
        ),
        "skills": re.compile(
            r"(?i)skills[\s\S]*?(?=education|experience|projects|certifications|achievements|$)",
            re.DOTALL,
        ),
        "certifications": re.compile(
            r"(?i)certifications?[\s\S]*?(?=education|experience|projects|skills|achievements|$)",
            re.DOTALL,
        ),
        "achievements": re.compile(
            r"(?i)achievements?[\s\S]*?(?=education|experience|projects|skills|certifications|$)",
            re.DOTALL,
        ),
    }
    sections = {}
    for key, pattern in section_patterns.items():
        match = pattern.search(text)
        if match:
            sections[key] = match.group(0).strip()
    return sections


# --- Skill & Technology Parsing ---

KNOWN_TECHNOLOGIES = [
    "Python", "JavaScript", "TypeScript", "Java", "C++", "C#", "Go", "Rust", "Ruby",
    "PHP", "Swift", "Kotlin", "Dart", "Scala", "R", "MATLAB",
    "React", "Next.js", "Vue.js", "Angular", "Svelte", "Nuxt.js",
    "Node.js", "Express", "Express.js", "FastAPI", "Flask", "Django", "Spring Boot",
    "MongoDB", "PostgreSQL", "MySQL", "SQLite", "Redis", "Firebase", "Supabase",
    "GraphQL", "REST", "gRPC",
    "AWS", "Azure", "GCP", "Google Cloud", "Heroku", "Vercel", "Netlify",
    "Docker", "Kubernetes", "Terraform", "Jenkins", "GitHub Actions",
    "Git", "CI/CD", "Linux", "Nginx", "Apache",
    "TensorFlow", "PyTorch", "OpenAI", "LangChain", "Hugging Face",
    "Tailwind", "Bootstrap", "Material UI", "Chakra UI",
    "Redux", "Zustand", "MobX",
    "Jest", "Pytest", "Mocha", "Cypress", "Selenium",
    "HTML", "CSS", "SASS", "LESS",
    "MERN", "MEAN", "JAMstack",
    "Figma", "Postman", "Jira", "Notion",
    "Machine Learning", "Deep Learning", "NLP", "Computer Vision",
    "Pandas", "NumPy", "Scikit-learn", "Matplotlib",
    "Socket.io", "WebSocket", "RabbitMQ", "Kafka",
    "Stripe", "Twilio", "SendGrid",
]


def parse_skills(section_text: str) -> list:
    text = re.sub(r"(?i)^(?:technical\s+)?skills:?\s*", "", section_text)
    items = re.split(r"[,;|\n•\-\*]+", text)
    return [item.strip() for item in items if item.strip() and len(item.strip()) > 1]


def extract_technologies(text: str) -> list:
    """Extract known technologies mentioned anywhere in resume."""
    found = []
    text_lower = text.lower()
    for tech in KNOWN_TECHNOLOGIES:
        if tech.lower() in text_lower:
            found.append(tech)
    return sorted(set(found))


def parse_list_items(section_text: str) -> list:
    """Parse bullet-pointed or line-separated list items from a section."""
    lines = section_text.splitlines()
    items = []
    current_item = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if current_item:
                items.append(" ".join(current_item))
                current_item = []
            continue

        # Check if this line starts a new item
        is_new_item = (
            stripped.startswith(("-", "•", "*", ">", "+"))
            or re.match(r"^\d+[\.\)]\s", stripped)
            or (stripped[0].isupper() and not current_item)
        )

        if is_new_item:
            if current_item:
                items.append(" ".join(current_item))
            cleaned = re.sub(r"^[-•*>+]\s*", "", stripped)
            cleaned = re.sub(r"^\d+[\.\)]\s*", "", cleaned)
            current_item = [cleaned]
        else:
            current_item.append(stripped)

    if current_item:
        items.append(" ".join(current_item))

    return [item for item in items if item and len(item) > 2]


# --- Main Parser ---

def parse_resume(path: str) -> CandidateProfile:
    text = extract_text(path)
    sections = extract_sections(text)

    skills_text = sections.get("skills", "") or sections.get("technologies", "")
    skills = parse_skills(skills_text)

    profile = CandidateProfile(
        full_name=extract_name(text),
        email=extract_email(text),
        phone=extract_phone(text),
        linkedin=extract_link(text, "linkedin.com"),
        github=extract_link(text, "github.com"),
        portfolio=extract_link(text, "portfolio") or extract_link(text, "github.io"),
        education=parse_list_items(sections.get("education", "")),
        experience=parse_list_items(sections.get("experience", "")),
        projects=parse_list_items(sections.get("projects", "")),
        certifications=parse_list_items(sections.get("certifications", "")),
        achievements=parse_list_items(sections.get("achievements", "")),
        skills=skills,
        technologies=extract_technologies(text),
        raw_text=text,
    )
    return profile
