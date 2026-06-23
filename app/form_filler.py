from .resume_parser import CandidateProfile
from .job_analyzer import JobPosting
from .content_generator import generate_common_answers, generate_cover_letter


def build_form_payload(profile: CandidateProfile, job: JobPosting, resume_path: str = "") -> dict:
    answers = generate_common_answers(profile, job)
    cover_letter = generate_cover_letter(profile, job)

    payload = {
        "name": profile.full_name,
        "email": profile.email,
        "phone": profile.phone,
        "linkedin": profile.linkedin,
        "github": profile.github,
        "portfolio": profile.portfolio,
        "website": profile.portfolio,
        "resume": resume_path or "<PATH_TO_RESUME>",
        "cover_letter": cover_letter,
        "question_answers": answers,
    }
    return payload


def print_form_payload(payload: dict):
    print("=" * 60)
    print("FORM AUTO-FILL PAYLOAD — STOPPING BEFORE SUBMISSION")
    print("=" * 60)
    for key, value in payload.items():
        if key == "question_answers":
            print(f"{key}:")
            for q, a in value.items():
                print(f"  Q: {q}")
                print(f"  A: {a}")
        elif key == "cover_letter":
            print(f"{key}: [Generated — {len(value.split())} words]")
        else:
            print(f"{key}: {value}")
    print("=" * 60)
    print("User approval required before final submission.")
