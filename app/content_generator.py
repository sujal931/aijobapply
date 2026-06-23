from .config import MAX_COVER_LETTER_WORDS
from .resume_parser import CandidateProfile
from .job_analyzer import JobPosting


def _truncate_words(text: str, max_words: int) -> str:
    words = text.split()
    if len(words) <= max_words:
        return text
    return " ".join(words[:max_words])


def generate_professional_email(profile: CandidateProfile, job: JobPosting) -> str:
    skills = ", ".join(profile.skills[:6]) if profile.skills else "my relevant technical skills"

    # Build relevant experience mention
    exp_mention = ""
    if profile.experience:
        exp_mention = f"\n\nIn my previous roles, I have gained hands-on experience that aligns with your requirements. {profile.experience[0]}"

    # Build project mention
    project_mention = ""
    if profile.projects:
        project_mention = f"\n\nOne of my notable projects demonstrates my capabilities: {profile.projects[0]}"

    # Build technology mention
    tech_mention = ""
    if profile.technologies:
        tech_mention = f"\n\nKey technologies I work with include: {', '.join(profile.technologies[:8])}."

    email = (
        f"Dear Hiring Manager,\n\n"
        f"I am writing to express my strong interest in the {job.title} position at {job.company}. "
        f"With a solid foundation in {skills}, I am confident in my ability to contribute effectively to your team."
        f"{exp_mention}"
        f"{project_mention}"
        f"{tech_mention}\n\n"
        f"I believe my background aligns well with the requirements for this role, and I am excited about the opportunity "
        f"to bring my skills to {job.company}.\n\n"
        f"I have attached my resume for your review and would welcome the opportunity to discuss how my background "
        f"aligns with this role.\n\n"
        f"Thank you for your time and consideration.\n\n"
        f"Best regards,\n{profile.full_name}\n{profile.email}"
    )
    if profile.phone:
        email += f"\n{profile.phone}"
    if profile.linkedin:
        email += f"\n{profile.linkedin}"

    return email


def generate_cover_letter(profile: CandidateProfile, job: JobPosting) -> str:
    """Generate an ATS-friendly, company-specific cover letter (max 350 words)."""
    skills_text = ", ".join(profile.skills[:5]) if profile.skills else "software development"
    tech_text = ", ".join(profile.technologies[:6]) if profile.technologies else ""

    paragraphs = [
        (
            f"Dear Hiring Manager at {job.company},\n\n"
            f"I am writing to express my enthusiastic interest in the {job.title} position "
            f"at {job.company}. With a strong background in {skills_text}, I am eager to "
            f"contribute to your team and help drive impactful results."
        ),
    ]

    # Experience paragraph
    if profile.experience:
        exp_items = profile.experience[:2]
        exp_text = " ".join(exp_items)
        paragraphs.append(
            f"My professional experience has equipped me with practical skills directly "
            f"relevant to this role. {exp_text}"
        )

    # Skills alignment paragraph
    if job.required_skills:
        matching = set(s.lower() for s in profile.skills) & set(s.lower() for s in job.required_skills)
        if matching:
            paragraphs.append(
                f"I bring proficiency in key technologies your team values, including "
                f"{', '.join(sorted(matching)[:6])}. These skills have been applied "
                f"across multiple projects and professional settings."
            )

    # Project paragraph
    if profile.projects:
        paragraphs.append(
            f"One project that highlights my capabilities is: {profile.projects[0]}. "
            f"This demonstrates my ability to take ownership, solve real problems, and deliver results."
        )

    # Technology alignment
    if tech_text and not job.required_skills:
        paragraphs.append(
            f"My technical toolkit includes {tech_text}, which aligns well with the "
            f"technology stack described in the job posting."
        )

    # Closing
    paragraphs.append(
        f"I am confident that my skills and experience make me a strong candidate for the "
        f"{job.title} role at {job.company}. I would welcome the opportunity to discuss how I can "
        f"contribute to your team's success.\n\n"
        f"Thank you for considering my application.\n\n"
        f"Sincerely,\n{profile.full_name}\n{profile.email}"
    )
    if profile.linkedin:
        paragraphs[-1] += f"\n{profile.linkedin}"
    if profile.github:
        paragraphs[-1] += f"\n{profile.github}"

    full_text = "\n\n".join(paragraphs)
    return _truncate_words(full_text, MAX_COVER_LETTER_WORDS)


def generate_short_introduction(profile: CandidateProfile, job: JobPosting) -> str:
    skills = ", ".join(profile.skills[:5]) if profile.skills else "software development"
    return (
        f"Hi, I'm {profile.full_name}, a developer skilled in {skills}. "
        f"I'm applying for the {job.title} role at {job.company} because "
        "my experience aligns well with the requirements."
    )


def generate_why_join(profile: CandidateProfile, job: JobPosting) -> str:
    skills_text = ", ".join(profile.skills[:6]) if profile.skills else "software development"
    return (
        f"I am excited about the {job.title} position at {job.company} because it offers "
        f"the opportunity to apply my expertise in {skills_text} to solve meaningful challenges. "
        f"I am passionate about building impactful software and believe {job.company} "
        f"provides the ideal environment for professional growth."
    )


def generate_why_hire(profile: CandidateProfile, job: JobPosting) -> str:
    strengths = []
    if profile.skills:
        strengths.append(f"proficiency in {', '.join(profile.skills[:4])}")
    if profile.projects:
        strengths.append(f"{len(profile.projects)} completed projects demonstrating practical ability")
    if profile.experience:
        strengths.append("hands-on professional experience")
    if profile.certifications:
        strengths.append(f"{len(profile.certifications)} relevant certifications")

    strengths_text = ", ".join(strengths) if strengths else "a strong technical foundation"
    return (
        f"You should hire me because I bring {strengths_text}. "
        f"I am a quick learner who is committed to delivering high-quality work "
        f"and contributing positively to the team."
    )


def generate_about_self(profile: CandidateProfile) -> str:
    parts = [f"I am {profile.full_name}"]
    if profile.education:
        parts.append(f"with a background in {profile.education[0]}")
    if profile.skills:
        parts.append(f"skilled in {', '.join(profile.skills[:5])}")
    if profile.experience:
        parts.append(f"with professional experience including {profile.experience[0]}")
    elif profile.projects:
        parts.append(f"having built projects such as {profile.projects[0]}")
    return ". ".join(parts) + "."


def generate_common_answers(profile: CandidateProfile, job: JobPosting = None) -> dict:
    if job is None:
        job = JobPosting()

    return {
        "Why do you want to join?": generate_why_join(profile, job),
        "Tell us about yourself.": generate_about_self(profile),
        "Why should we hire you?": generate_why_hire(profile, job),
        "Relevant experience.": (
            " ".join(profile.experience[:3])
            if profile.experience
            else "I have developed relevant skills through academic projects and personal development."
        ),
    }
