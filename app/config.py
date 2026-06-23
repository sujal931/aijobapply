import os
from dotenv import load_dotenv

load_dotenv()

# --- Server ---
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "5000"))
DEBUG = os.getenv("DEBUG", "True").lower() == "true"
SECRET_KEY = os.getenv("SECRET_KEY", "autoapply-ai-secret-key-change-me")

# --- Paths ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")
DB_PATH = os.path.join(DATA_DIR, "applications.db")
HISTORY_FILE = os.getenv("HISTORY_FILE", os.path.join(DATA_DIR, "application_history.json"))

SUPPORTED_RESUME_EXTENSIONS = {".pdf", ".docx", ".txt"}

# --- Match Score Weights (must sum to 100) ---
MATCH_WEIGHTS = {
    "skill": 40,
    "experience": 25,
    "education": 15,
    "project": 10,
    "technology": 10,
}

MATCH_THRESHOLD = 75

# --- Score Interpretation ---
SCORE_LABELS = {
    (90, 100): "Excellent Match",
    (80, 89): "Strong Match",
    (70, 79): "Good Match",
    (60, 69): "Possible Match",
    (0, 59): "Skip",
}

# --- Contact Field Mapping ---
CONTACT_FIELDS = {
    "name": "full_name",
    "email": "email",
    "phone": "phone",
    "linkedin": "linkedin",
    "github": "github",
    "portfolio": "portfolio",
    "website": "portfolio",
}

# --- Priority Roles (ordered) ---
PRIORITY_ROLES = [
    "Software Engineer",
    "Full Stack Developer",
    "MERN Developer",
    "React Developer",
    "Next.js Developer",
    "Frontend Developer",
    "Backend Developer",
    "AI Engineer",
    "Software Development Intern",
    "Web Developer",
]

PRIORITY_KEYWORDS = [
    "Full Stack", "MERN", "React", "Next.js", "JavaScript", "Node.js",
    "AI", "Software Engineering", "Python", "TypeScript", "MongoDB",
    "Express", "FastAPI", "Django", "Flask",
]

# --- Secondary Priority Filters ---
SECONDARY_PRIORITY = [
    "Remote",
    "Entry Level",
    "Graduate",
    "Internship",
]

# --- Application Statuses ---
APPLICATION_STATUSES = [
    "Analyzed",
    "Draft Ready",
    "Form Filled",
    "Pending Review",
    "Applied",
    "Rejected",
]

# --- Cover Letter ---
MAX_COVER_LETTER_WORDS = 350

# --- Job Sites (configurable) ---
JOB_SITES = os.getenv("JOB_SITES", "").split(",") if os.getenv("JOB_SITES") else []

# --- Selenium ---
SELENIUM_HEADLESS = os.getenv("SELENIUM_HEADLESS", "True").lower() == "true"
SELENIUM_TIMEOUT = int(os.getenv("SELENIUM_TIMEOUT", "30"))

# Ensure directories exist
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)
