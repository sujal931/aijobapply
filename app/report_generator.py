"""
Daily summary report generator.
"""

from datetime import datetime
from .history_manager import get_all_applications, get_stats


def generate_daily_report() -> dict:
    """Generate a daily summary report."""
    apps = get_all_applications()
    stats = get_stats()

    # Today's applications
    today = datetime.now().strftime("%Y-%m-%d")
    today_apps = [a for a in apps if a["application_date"].startswith(today)]

    # Score distributions
    excellent = [a for a in apps if a["match_score"] >= 90]
    strong = [a for a in apps if 80 <= a["match_score"] < 90]
    good = [a for a in apps if 70 <= a["match_score"] < 80]

    # Top opportunities (sorted by score, top 10)
    top_opportunities = sorted(apps, key=lambda x: x["match_score"], reverse=True)[:10]

    report = {
        "date": today,
        "generated_at": datetime.now().isoformat(),
        "summary": {
            "total_jobs_found": stats["total_applications"],
            "jobs_analyzed": len([a for a in apps if a["status"] != "error"]),
            "strong_matches": stats["strong_matches"],
            "draft_emails_created": len([a for a in apps if a.get("email_draft")]),
            "forms_prepared": len([a for a in apps if a.get("form_payload")]),
            "applications_pending_approval": stats["by_status"].get("Pending Review", 0),
            "average_match_score": stats["average_score"],
        },
        "today": {
            "new_applications": len(today_apps),
            "applications": [
                {
                    "company": a["company"],
                    "role": a["role"],
                    "match_score": a["match_score"],
                    "match_label": a.get("match_label", ""),
                    "status": a["status"],
                }
                for a in today_apps
            ],
        },
        "score_distribution": {
            "excellent_90_100": len(excellent),
            "strong_80_89": len(strong),
            "good_70_79": len(good),
            "below_70": len([a for a in apps if a["match_score"] < 70]),
        },
        "top_opportunities": [
            {
                "company": a["company"],
                "role": a["role"],
                "match_score": a["match_score"],
                "match_label": a.get("match_label", ""),
                "location": a.get("location", ""),
                "status": a["status"],
            }
            for a in top_opportunities
        ],
        "status_breakdown": stats["by_status"],
    }

    return report


def format_report_text(report: dict) -> str:
    """Format report as readable text."""
    lines = [
        "=" * 60,
        f"  AUTOAPPLY AI — DAILY REPORT ({report['date']})",
        "=" * 60,
        "",
        "SUMMARY",
        "-" * 40,
        f"  Total Jobs Found:              {report['summary']['total_jobs_found']}",
        f"  Jobs Analyzed:                 {report['summary']['jobs_analyzed']}",
        f"  Strong Matches (80+):          {report['summary']['strong_matches']}",
        f"  Draft Emails Created:          {report['summary']['draft_emails_created']}",
        f"  Forms Prepared:                {report['summary']['forms_prepared']}",
        f"  Pending Approval:              {report['summary']['applications_pending_approval']}",
        f"  Average Match Score:           {report['summary']['average_match_score']}",
        "",
    ]

    if report["top_opportunities"]:
        lines.extend([
            "TOP OPPORTUNITIES",
            "-" * 40,
        ])
        for i, opp in enumerate(report["top_opportunities"], 1):
            lines.append(
                f"  {i}. {opp['company']} — {opp['role']} "
                f"(Score: {opp['match_score']}, {opp['match_label']})"
            )
        lines.append("")

    if report["status_breakdown"]:
        lines.extend([
            "STATUS BREAKDOWN",
            "-" * 40,
        ])
        for status, count in report["status_breakdown"].items():
            lines.append(f"  {status}: {count}")
        lines.append("")

    lines.extend([
        "SCORE DISTRIBUTION",
        "-" * 40,
        f"  Excellent (90-100): {report['score_distribution']['excellent_90_100']}",
        f"  Strong (80-89):     {report['score_distribution']['strong_80_89']}",
        f"  Good (70-79):       {report['score_distribution']['good_70_79']}",
        f"  Below 70:           {report['score_distribution']['below_70']}",
        "",
        "=" * 60,
        f"  Generated at: {report['generated_at']}",
        "=" * 60,
    ])

    return "\n".join(lines)
