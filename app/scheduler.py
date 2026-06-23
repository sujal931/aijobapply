"""
Workflow orchestrator — runs the full daily job application pipeline.
"""

import json
import traceback
from datetime import datetime

from .resume_parser import CandidateProfile
from .job_analyzer import analyze_job
from .job_scanner import scan_website
from .matcher import generate_match_report
from .content_generator import generate_cover_letter
from .email_drafter import draft_email_application
from .form_filler import build_form_payload
from .history_manager import (
    has_applied, add_application, update_application_drafts,
    get_all_applications,
)
from .report_generator import generate_daily_report
from .config import MATCH_THRESHOLD


class WorkflowResult:
    def __init__(self):
        self.jobs_found = 0
        self.jobs_analyzed = 0
        self.jobs_matched = 0
        self.drafts_created = 0
        self.forms_prepared = 0
        self.errors = []
        self.results = []

    def to_dict(self) -> dict:
        return {
            "jobs_found": self.jobs_found,
            "jobs_analyzed": self.jobs_analyzed,
            "jobs_matched": self.jobs_matched,
            "drafts_created": self.drafts_created,
            "forms_prepared": self.forms_prepared,
            "errors": self.errors,
            "results": self.results,
        }


def run_single_job_workflow(
    profile: CandidateProfile,
    job_source: str,
    resume_path: str = "",
) -> dict:
    """Analyze a single job and prepare application materials if matched."""
    try:
        # Step 1: Analyze job
        job = analyze_job(job_source, skill_list=profile.skills + profile.technologies)

        # Step 2: Match
        report = generate_match_report(profile, job)

        result = {
            "job": job.to_dict(),
            "match": report,
            "email_draft": None,
            "cover_letter": None,
            "form_payload": None,
            "status": "Analyzed",
        }

        # Step 3: Skip if below threshold
        if report["recommendation"] == "Skip":
            result["status"] = "Skipped"
            result["skip_reason"] = report["reasoning"]
            return result

        # Step 4: Generate application materials
        cover_letter = generate_cover_letter(profile, job)
        result["cover_letter"] = cover_letter

        # Email draft
        if job.contact_email:
            try:
                draft = draft_email_application(profile, job, resume_path)
                result["email_draft"] = draft.to_dict()
            except Exception:
                pass

        # Form payload
        form = build_form_payload(profile, job, resume_path)
        result["form_payload"] = form

        result["status"] = "Draft Ready"

        # Step 5: Save to history
        if not has_applied(job.company, job.title):
            app_id = add_application(
                company=job.company,
                role=job.title,
                match_score=report["match_score"],
                match_label=report.get("label", ""),
                status="Draft Ready",
                location=job.location,
                job_url=job_source if job_source.startswith("http") else "",
                application_method=job.application_method,
                email_draft=json.dumps(result["email_draft"]) if result["email_draft"] else "",
                cover_letter=cover_letter,
                form_payload=json.dumps(result["form_payload"]),
                job_data=json.dumps(job.to_dict()),
            )
            result["application_id"] = app_id

        return result

    except Exception as e:
        return {
            "job": {"title": "", "company": ""},
            "match": {"match_score": 0},
            "status": "Error",
            "error": str(e),
        }


def run_scan_workflow(
    profile: CandidateProfile,
    urls: list,
    resume_path: str = "",
) -> WorkflowResult:
    """Run the full scan → analyze → match → draft workflow on multiple URLs."""
    workflow = WorkflowResult()

    for url in urls:
        try:
            scan_results = scan_website(url, skill_list=profile.skills + profile.technologies)
            workflow.jobs_found += len(scan_results)

            for scan_result in scan_results:
                if scan_result["status"].startswith("error"):
                    workflow.errors.append(f"{scan_result['url']}: {scan_result['status']}")
                    continue

                job = scan_result.get("job")
                if not job:
                    continue

                workflow.jobs_analyzed += 1

                # Check duplicate
                if has_applied(job.company, job.title):
                    continue

                # Match
                report = generate_match_report(profile, job)

                if report["match_score"] >= MATCH_THRESHOLD:
                    workflow.jobs_matched += 1

                    # Generate materials
                    cover_letter = generate_cover_letter(profile, job)
                    email_draft = None
                    if job.contact_email:
                        try:
                            draft = draft_email_application(profile, job, resume_path)
                            email_draft = draft.to_dict()
                            workflow.drafts_created += 1
                        except Exception:
                            pass

                    form = build_form_payload(profile, job, resume_path)
                    workflow.forms_prepared += 1

                    # Save
                    app_id = add_application(
                        company=job.company,
                        role=job.title,
                        match_score=report["match_score"],
                        match_label=report.get("label", ""),
                        status="Draft Ready",
                        location=job.location,
                        job_url=scan_result["url"],
                        application_method=job.application_method,
                        email_draft=json.dumps(email_draft) if email_draft else "",
                        cover_letter=cover_letter,
                        form_payload=json.dumps(form),
                        job_data=json.dumps(job.to_dict()),
                    )

                    workflow.results.append({
                        "application_id": app_id,
                        "company": job.company,
                        "role": job.title,
                        "score": report["match_score"],
                        "label": report.get("label", ""),
                        "url": scan_result["url"],
                    })

        except Exception as e:
            workflow.errors.append(f"{url}: {str(e)[:200]}")

    return workflow
