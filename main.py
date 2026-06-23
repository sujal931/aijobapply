"""
AutoApply AI — Entry Point
Supports both CLI and Web dashboard modes.
"""

import argparse
import sys
import webbrowser

from app.resume_parser import parse_resume
from app.job_analyzer import analyze_job
from app.matcher import generate_match_report
from app.content_generator import generate_cover_letter, generate_professional_email
from app.email_drafter import draft_email_application, print_email_draft
from app.form_filler import build_form_payload, print_form_payload
from app.history_manager import has_applied, add_application


def run_analyze(resume_path: str, job_source: str):
    profile = parse_resume(resume_path)
    job = analyze_job(job_source, skill_list=profile.skills + profile.technologies)
    report = generate_match_report(profile, job)

    print("\n1. JOB SUMMARY")
    print(f"   Title: {job.title}")
    print(f"   Company: {job.company}")
    print(f"   Location: {job.location}")
    print(f"   Employment Type: {job.employment_type}")
    print(f"   Experience Level: {job.experience_level}")
    print(f"   Salary: {job.salary or 'Not specified'}")
    print(f"   Application Method: {job.application_method}")

    print("\n2. MATCH SCORE")
    print(f"   {report['match_score']}/100 -- {report['label']}")

    print("\n3. MATCH BREAKDOWN")
    for dim_name, dim_data in report.get("dimensions", {}).items():
        print(f"   {dim_name.title()}: {dim_data['score']}/100 -- {dim_data.get('detail', '')}")

    print("\n4. RECOMMENDATION")
    print(f"   {report['recommendation']}")

    if report["strengths"]:
        print("\n   Strengths:")
        for s in report["strengths"]:
            print(f"   [+] {s}")

    if report["gaps"]:
        print("\n   Gaps:")
        for g in report["gaps"]:
            print(f"   [-] {g}")

    print(f"\n   Reasoning: {report['reasoning']}")
    return profile, job, report


def run_draft(profile, job, report, resume_path: str):
    print("\n5. DRAFT EMAIL")
    if job.contact_email:
        draft = draft_email_application(profile, job, resume_path)
        print_email_draft(draft)
    else:
        print("   No recruiter email available. Generated general inquiry email:")
        print(generate_professional_email(profile, job))

    print("\n6. COVER LETTER")
    print(generate_cover_letter(profile, job))

    print("\n7. APPLICATION ACTIONS PERFORMED")
    if job.contact_email:
        print("   - Created email draft with resume attachment")
    else:
        print("   - Generated cover letter and professional email template")
    print("   - Did not send email (user approval required)")

    print("\n8. NEXT APPROVAL REQUIRED")
    print("   Review and approve the draft email/content before sending.")

    if not has_applied(job.company, job.title):
        add_application(
            company=job.company,
            role=job.title,
            match_score=report["match_score"],
            match_label=report.get("label", ""),
            status="Draft Created",
        )
        print("   - Application history updated: Draft Created")


def run_form(profile, job, resume_path: str):
    print("\nFORM APPLICATION PREPARATION")
    payload = build_form_payload(profile, job, resume_path)
    print_form_payload(payload)

    print("\n7. APPLICATION ACTIONS PERFORMED")
    print("   - Generated form auto-fill payload")
    print("   - Stopped before submission")

    print("\n8. NEXT APPROVAL REQUIRED")
    print("   Review the payload and approve final form submission.")


def run_web():
    from app import app as flask_app
    from app.config import HOST as cfg_host, PORT as cfg_port
    print(f"\n[*] AutoApply AI Dashboard starting...")
    print(f"    Open: http://{cfg_host}:{cfg_port}")
    print(f"    Press Ctrl+C to stop\n")
    try:
        webbrowser.open(f"http://{cfg_host}:{cfg_port}")
    except Exception:
        pass
    flask_app.run(host=cfg_host, port=cfg_port, debug=True)


def main():
    parser = argparse.ArgumentParser(
        description="AutoApply AI -- Autonomous Job Application Agent"
    )
    parser.add_argument(
        "--mode",
        choices=["web", "analyze", "draft", "form"],
        default="web",
        help="Operation mode (default: web)",
    )
    parser.add_argument("--resume", help="Path to resume PDF/DOCX/TXT")
    parser.add_argument("--job", help="Job URL or job description text")

    args = parser.parse_args()

    if args.mode == "web":
        run_web()
        return

    # CLI modes require resume and job
    if not args.resume or not args.job:
        print("Error: --resume and --job are required for CLI modes.")
        parser.print_help()
        sys.exit(1)

    profile, job, report = run_analyze(args.resume, args.job)

    if report["recommendation"] == "Apply":
        if args.mode == "draft":
            run_draft(profile, job, report, args.resume)
        elif args.mode == "form":
            run_form(profile, job, args.resume)
    else:
        print("\n[X] Application content generation skipped. Match score below threshold.")


if __name__ == "__main__":
    main()
