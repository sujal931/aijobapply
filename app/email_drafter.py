from .resume_parser import CandidateProfile
from .job_analyzer import JobPosting
from .content_generator import generate_professional_email


class EmailDraft:
    def __init__(self, subject: str, body: str, recipient: str, attachments: list):
        self.subject = subject
        self.body = body
        self.recipient = recipient
        self.attachments = attachments

    def to_dict(self) -> dict:
        return {
            "subject": self.subject,
            "body": self.body,
            "recipient": self.recipient,
            "attachments": self.attachments,
        }


def draft_email_application(profile: CandidateProfile, job: JobPosting, resume_path: str) -> EmailDraft:
    if not job.contact_email:
        raise ValueError("No recruiter email available. Cannot draft email application.")

    subject = f"Application for {job.title}"

    # Build structured email body
    sections = [
        f"Dear Hiring Manager,",
        "",
        f"I hope this message finds you well. I am writing to apply for the {job.title} position at {job.company}.",
    ]

    # Relevant experience
    if profile.experience:
        sections.append("")
        sections.append("Relevant Experience:")
        for exp in profile.experience[:3]:
            sections.append(f"• {exp}")

    # Relevant projects
    if profile.projects:
        sections.append("")
        sections.append("Relevant Projects:")
        for proj in profile.projects[:3]:
            sections.append(f"• {proj}")

    # Key technologies
    if profile.technologies or profile.skills:
        tech_list = profile.technologies[:8] if profile.technologies else profile.skills[:8]
        sections.append("")
        sections.append(f"Key Technologies: {', '.join(tech_list)}")

    # Why candidate fits
    matching_skills = set(s.lower() for s in profile.skills) & set(s.lower() for s in job.required_skills)
    if matching_skills:
        sections.append("")
        sections.append(
            f"I bring direct experience with {', '.join(sorted(matching_skills)[:5])}, "
            f"which are core to this role."
        )

    # Closing
    sections.extend([
        "",
        "I have attached my resume for your review and would appreciate the opportunity "
        "to discuss my application further.",
        "",
        "Thank you for your time and consideration.",
        "",
        "Best regards,",
        profile.full_name,
        profile.email,
    ])
    if profile.phone:
        sections.append(profile.phone)
    if profile.linkedin:
        sections.append(profile.linkedin)
    if profile.github:
        sections.append(profile.github)

    body = "\n".join(sections)

    return EmailDraft(
        subject=subject,
        body=body,
        recipient=job.contact_email,
        attachments=[resume_path],
    )


def print_email_draft(draft: EmailDraft):
    print("=" * 60)
    print("DRAFT EMAIL — NOT SENT")
    print("=" * 60)
    print(f"To: {draft.recipient}")
    print(f"Subject: {draft.subject}")
    print(f"Attachments: {', '.join(draft.attachments)}")
    print("-" * 60)
    print(draft.body)
    print("=" * 60)
