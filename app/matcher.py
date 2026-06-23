import re
from .config import MATCH_WEIGHTS, MATCH_THRESHOLD, PRIORITY_KEYWORDS, SCORE_LABELS
from .resume_parser import CandidateProfile
from .job_analyzer import JobPosting


def normalize_skills(skills: list) -> set:
    return set(skill.lower().strip() for skill in skills if skill.strip())


def get_score_label(score: int) -> str:
    for (low, high), label in SCORE_LABELS.items():
        if low <= score <= high:
            return label
    return "Skip"


def calculate_skill_score(profile: CandidateProfile, job: JobPosting) -> dict:
    """Skill Match — 40% weight."""
    required = normalize_skills(job.required_skills)
    preferred = normalize_skills(job.preferred_skills)
    candidate = normalize_skills(profile.skills + profile.technologies)

    if not required and not preferred:
        return {"score": 70, "matched": [], "missing": [], "detail": "No specific skills listed in job posting."}

    required_matches = candidate.intersection(required)
    preferred_matches = candidate.intersection(preferred)

    all_job_skills = required | preferred
    all_matches = candidate.intersection(all_job_skills)

    if required:
        ratio = len(required_matches) / len(required)
    else:
        ratio = len(all_matches) / max(len(all_job_skills), 1)

    # Bonus for preferred
    preferred_bonus = (len(preferred_matches) / max(len(preferred), 1)) * 15 if preferred else 0

    score = min(100, ratio * 85 + preferred_bonus)

    return {
        "score": round(score),
        "matched": sorted(required_matches | preferred_matches),
        "missing": sorted((required | preferred) - candidate),
        "detail": f"Matched {len(all_matches)}/{len(all_job_skills)} skills.",
    }


def calculate_experience_score(profile: CandidateProfile, job: JobPosting) -> dict:
    """Experience Match — 25% weight."""
    score = 50  # Default if can't determine

    # Count experience entries
    exp_count = len(profile.experience)
    has_experience = exp_count > 0

    # Check job's experience requirements
    required_years = 0
    for req in job.experience_requirements:
        numbers = re.findall(r"(\d+)", req)
        if numbers:
            required_years = max(required_years, int(numbers[0]))

    if not job.experience_requirements:
        # No specific experience required
        score = 80 if has_experience else 60
    elif required_years <= 1:
        score = 90 if has_experience else 70
    elif required_years <= 3:
        score = 80 if exp_count >= 2 else (60 if has_experience else 40)
    elif required_years <= 5:
        score = 70 if exp_count >= 3 else (50 if has_experience else 30)
    else:
        score = 60 if exp_count >= 4 else (40 if has_experience else 20)

    # Check role relevance
    exp_text = " ".join(profile.experience).lower()
    job_title_words = set(job.title.lower().split())
    common_words = {"the", "a", "an", "and", "or", "at", "in", "for", "of", "to"}
    relevant_words = job_title_words - common_words
    relevance_hits = sum(1 for w in relevant_words if w in exp_text)
    if relevant_words:
        relevance_bonus = (relevance_hits / len(relevant_words)) * 20
        score = min(100, score + relevance_bonus)

    detail = f"{exp_count} experience entries."
    if required_years:
        detail += f" Job requires {required_years}+ years."

    return {"score": round(score), "detail": detail}


def calculate_education_score(profile: CandidateProfile, job: JobPosting) -> dict:
    """Education Match — 15% weight."""
    edu_text = " ".join(profile.education).lower()
    job_text = job.description.lower()

    score = 50  # Default

    # Check degree levels
    degree_levels = {
        "phd": 100, "doctorate": 100,
        "master": 90, "m.s.": 90, "m.tech": 90, "mba": 85,
        "bachelor": 75, "b.s.": 75, "b.tech": 75, "b.e.": 75, "bca": 70,
        "associate": 60, "diploma": 55,
    }

    candidate_level = 0
    for degree, level in degree_levels.items():
        if degree in edu_text:
            candidate_level = max(candidate_level, level)

    if candidate_level > 0:
        score = candidate_level
    elif profile.education:
        score = 60  # Has education but couldn't determine level

    # Check field relevance
    cs_fields = ["computer", "software", "engineering", "technology", "information", "it", "data", "science"]
    field_match = any(f in edu_text for f in cs_fields)
    if field_match:
        score = min(100, score + 10)

    return {"score": round(score), "detail": f"Education entries: {len(profile.education)}."}


def calculate_project_score(profile: CandidateProfile, job: JobPosting) -> dict:
    """Project Relevance — 10% weight."""
    if not profile.projects:
        return {"score": 30, "detail": "No projects listed."}

    project_text = " ".join(profile.projects).lower()
    job_skills = normalize_skills(job.required_skills + job.preferred_skills)

    if not job_skills:
        return {"score": 70 if profile.projects else 30, "detail": f"{len(profile.projects)} projects listed."}

    matches = sum(1 for skill in job_skills if skill in project_text)
    ratio = matches / len(job_skills)

    score = min(100, 40 + ratio * 60)

    return {"score": round(score), "detail": f"{matches}/{len(job_skills)} job skills found in projects."}


def calculate_technology_score(profile: CandidateProfile, job: JobPosting) -> dict:
    """Technology Alignment — 10% weight."""
    candidate_tech = normalize_skills(profile.technologies)
    job_tech = normalize_skills(job.required_skills + job.preferred_skills)

    if not job_tech:
        return {"score": 70 if candidate_tech else 40, "detail": "No specific technologies listed in job."}

    matches = candidate_tech.intersection(job_tech)
    ratio = len(matches) / len(job_tech)

    score = min(100, ratio * 100)

    return {"score": round(score), "matched": sorted(matches), "detail": f"Tech alignment: {len(matches)}/{len(job_tech)}."}


def calculate_match_score(profile: CandidateProfile, job: JobPosting) -> dict:
    """Weighted 5-dimension scoring."""
    dimensions = {
        "skill": calculate_skill_score(profile, job),
        "experience": calculate_experience_score(profile, job),
        "education": calculate_education_score(profile, job),
        "project": calculate_project_score(profile, job),
        "technology": calculate_technology_score(profile, job),
    }

    # Calculate weighted total
    total = 0
    for dimension, weight in MATCH_WEIGHTS.items():
        dim_score = dimensions[dimension]["score"]
        total += (dim_score * weight) / 100

    total = max(0, min(100, round(total)))

    # Priority keyword bonus
    candidate_text = " ".join(
        profile.skills + profile.experience + profile.projects + profile.technologies
    ).lower()
    priority_bonus = 0
    for keyword in PRIORITY_KEYWORDS:
        if keyword.lower() in candidate_text and keyword.lower() in job.description.lower():
            priority_bonus += 1
    priority_bonus = min(priority_bonus, 5)
    total = min(100, total + priority_bonus)

    label = get_score_label(total)
    recommendation = "Apply" if total >= MATCH_THRESHOLD else "Skip"

    # Skill details
    skill_data = dimensions["skill"]
    required = normalize_skills(job.required_skills)
    preferred = normalize_skills(job.preferred_skills)
    candidate_skills = normalize_skills(profile.skills + profile.technologies)

    return {
        "match_score": total,
        "label": label,
        "recommendation": recommendation,
        "dimensions": {k: {"score": v["score"], "detail": v.get("detail", "")} for k, v in dimensions.items()},
        "required_matched": sorted(candidate_skills.intersection(required)),
        "required_missing": sorted(required - candidate_skills),
        "preferred_matched": sorted(candidate_skills.intersection(preferred)),
        "preferred_missing": sorted(preferred - candidate_skills),
        "priority_bonus": priority_bonus,
    }


def generate_match_report(profile: CandidateProfile, job: JobPosting) -> dict:
    score_details = calculate_match_score(profile, job)

    strengths = []
    if score_details["required_matched"]:
        strengths.append(f"Matches required skills: {', '.join(score_details['required_matched'])}")
    if score_details["preferred_matched"]:
        strengths.append(f"Matches preferred skills: {', '.join(score_details['preferred_matched'])}")
    if profile.projects:
        strengths.append(f"Has {len(profile.projects)} relevant projects")
    if profile.experience:
        strengths.append(f"Has {len(profile.experience)} experience entries")
    if score_details["priority_bonus"] > 0:
        strengths.append("Strong alignment with priority role keywords")

    gaps = []
    if score_details["required_missing"]:
        gaps.append(f"Missing required skills: {', '.join(score_details['required_missing'])}")
    if score_details["preferred_missing"]:
        gaps.append(f"Missing preferred skills: {', '.join(score_details['preferred_missing'])}")
    if not profile.projects:
        gaps.append("No projects listed in resume")
    if not profile.experience:
        gaps.append("No work experience listed")

    reasoning = (
        f"The candidate scored {score_details['match_score']}/100 ({score_details['label']}). "
    )
    dims = score_details["dimensions"]
    reasoning += (
        f"Breakdown — Skills: {dims['skill']['score']}/100, "
        f"Experience: {dims['experience']['score']}/100, "
        f"Education: {dims['education']['score']}/100, "
        f"Projects: {dims['project']['score']}/100, "
        f"Technology: {dims['technology']['score']}/100. "
    )
    reasoning += (
        "Recommendation is to apply."
        if score_details["recommendation"] == "Apply"
        else "Recommendation is to skip unless the candidate wants to stretch for the role."
    )

    return {
        "match_score": score_details["match_score"],
        "label": score_details["label"],
        "recommendation": score_details["recommendation"],
        "dimensions": score_details["dimensions"],
        "strengths": strengths,
        "gaps": gaps,
        "reasoning": reasoning,
    }
