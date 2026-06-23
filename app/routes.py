"""
AutoApply AI — Flask REST API Server
"""

import json
import os
import traceback
from datetime import datetime

from flask import Flask, request, jsonify, render_template, send_from_directory
from werkzeug.utils import secure_filename

from .config import (
    HOST, PORT, DEBUG, SECRET_KEY, UPLOAD_DIR,
    SUPPORTED_RESUME_EXTENSIONS, MATCH_THRESHOLD,
)
from .resume_parser import parse_resume, CandidateProfile
from .job_analyzer import analyze_job
from .matcher import generate_match_report
from .content_generator import (
    generate_cover_letter, generate_professional_email, generate_common_answers,
)
from .email_drafter import draft_email_application
from .form_filler import build_form_payload
from .history_manager import (
    get_all_applications, get_application_by_id,
    update_application_status, get_stats, add_application,
    update_application_drafts, delete_application,
)
from .scheduler import run_single_job_workflow, run_scan_workflow
from .report_generator import generate_daily_report

_project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

app = Flask(
    __name__,
    template_folder=os.path.join(_project_root, "templates"),
    static_folder=os.path.join(_project_root, "static"),
)
app.secret_key = SECRET_KEY

# In-memory session profile store (per-server-lifetime)
_current_profile: CandidateProfile = None
_current_resume_path: str = ""


# --- Dashboard ---

@app.route("/")
def index():
    return render_template("index.html")


# --- Resume Endpoints ---

@app.route("/api/resume/upload", methods=["POST"])
def upload_resume():
    global _current_profile, _current_resume_path

    if "resume" not in request.files:
        return jsonify({"error": "No resume file provided"}), 400

    file = request.files["resume"]
    if not file.filename:
        return jsonify({"error": "No file selected"}), 400

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in SUPPORTED_RESUME_EXTENSIONS:
        return jsonify({"error": f"Unsupported format: {ext}. Use PDF, DOCX, or TXT"}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(UPLOAD_DIR, filename)
    file.save(filepath)

    try:
        _current_profile = parse_resume(filepath)
        _current_resume_path = filepath
        return jsonify({
            "success": True,
            "profile": _current_profile.to_dict(),
            "resume_path": filepath,
        })
    except Exception as e:
        return jsonify({"error": f"Failed to parse resume: {str(e)}"}), 500


@app.route("/api/resume/profile", methods=["GET"])
def get_profile():
    if _current_profile is None:
        return jsonify({"error": "No resume uploaded yet"}), 404
    return jsonify({
        "profile": _current_profile.to_dict(),
        "resume_path": _current_resume_path,
    })


# --- Job Analysis Endpoints ---

@app.route("/api/jobs/analyze", methods=["POST"])
def analyze_job_endpoint():
    if _current_profile is None:
        return jsonify({"error": "Upload a resume first"}), 400

    data = request.get_json()
    if not data or not data.get("source"):
        return jsonify({"error": "Provide 'source' (URL or text)"}), 400

    source = data["source"]

    try:
        result = run_single_job_workflow(
            profile=_current_profile,
            job_source=source,
            resume_path=_current_resume_path,
        )
        return jsonify({"success": True, "result": result})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/jobs/scan", methods=["POST"])
def scan_jobs_endpoint():
    if _current_profile is None:
        return jsonify({"error": "Upload a resume first"}), 400

    data = request.get_json()
    urls = data.get("urls", [])
    if not urls:
        return jsonify({"error": "Provide 'urls' list"}), 400

    try:
        result = run_scan_workflow(
            profile=_current_profile,
            urls=urls,
            resume_path=_current_resume_path,
        )
        return jsonify({"success": True, "result": result.to_dict()})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# --- Application Tracking Endpoints ---

@app.route("/api/applications", methods=["GET"])
def get_applications():
    apps = get_all_applications()
    return jsonify({"applications": apps})


@app.route("/api/applications/<int:app_id>", methods=["GET"])
def get_application(app_id):
    app_data = get_application_by_id(app_id)
    if not app_data:
        return jsonify({"error": "Application not found"}), 404

    # Parse JSON fields
    for field in ["email_draft", "form_payload", "job_data"]:
        if app_data.get(field):
            try:
                app_data[field] = json.loads(app_data[field])
            except (json.JSONDecodeError, TypeError):
                pass

    return jsonify({"application": app_data})


@app.route("/api/applications/<int:app_id>/status", methods=["PUT"])
def update_status(app_id):
    data = request.get_json()
    status = data.get("status")
    if not status:
        return jsonify({"error": "Provide 'status'"}), 400

    success = update_application_status(app_id, status)
    if success:
        return jsonify({"success": True, "message": f"Status updated to '{status}'"})
    return jsonify({"error": "Application not found"}), 404


@app.route("/api/applications/<int:app_id>", methods=["DELETE"])
def remove_application(app_id):
    success = delete_application(app_id)
    if success:
        return jsonify({"success": True})
    return jsonify({"error": "Application not found"}), 404


@app.route("/api/applications/<int:app_id>/draft", methods=["GET"])
def get_draft(app_id):
    app_data = get_application_by_id(app_id)
    if not app_data:
        return jsonify({"error": "Application not found"}), 404

    draft = app_data.get("email_draft", "")
    if draft:
        try:
            draft = json.loads(draft)
        except (json.JSONDecodeError, TypeError):
            pass

    return jsonify({
        "email_draft": draft,
        "cover_letter": app_data.get("cover_letter", ""),
    })


@app.route("/api/applications/<int:app_id>/form", methods=["GET"])
def get_form(app_id):
    app_data = get_application_by_id(app_id)
    if not app_data:
        return jsonify({"error": "Application not found"}), 404

    payload = app_data.get("form_payload", "")
    if payload:
        try:
            payload = json.loads(payload)
        except (json.JSONDecodeError, TypeError):
            pass

    return jsonify({"form_payload": payload})


# --- Report Endpoints ---

@app.route("/api/report/daily", methods=["GET"])
def daily_report():
    report = generate_daily_report()
    return jsonify({"report": report})


@app.route("/api/report/stats", methods=["GET"])
def dashboard_stats():
    stats = get_stats()
    return jsonify({"stats": stats})


# --- Workflow Endpoint ---

@app.route("/api/workflow/run", methods=["POST"])
def run_workflow():
    if _current_profile is None:
        return jsonify({"error": "Upload a resume first"}), 400

    data = request.get_json() or {}
    urls = data.get("urls", [])

    if not urls:
        return jsonify({"error": "Provide 'urls' list of websites to scan"}), 400

    try:
        result = run_scan_workflow(
            profile=_current_profile,
            urls=urls,
            resume_path=_current_resume_path,
        )
        report = generate_daily_report()
        return jsonify({
            "success": True,
            "workflow": result.to_dict(),
            "report": report,
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


def start_server():
    app.run(host=HOST, port=PORT, debug=DEBUG)


if __name__ == "__main__":
    start_server()
