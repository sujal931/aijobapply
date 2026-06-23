"""
Multi-site job scanner — crawls career pages and extracts job postings.
Uses requests + BeautifulSoup for static pages.
"""

import re
import time
from typing import List
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from .job_analyzer import JobPosting, analyze_job, extract_text_from_html
from .config import PRIORITY_ROLES, PRIORITY_KEYWORDS, SECONDARY_PRIORITY


def _fetch_page(url: str, timeout: int = 30) -> str:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }
    response = requests.get(url, headers=headers, timeout=timeout)
    response.raise_for_status()
    return response.text


def find_career_links(base_url: str) -> list:
    """Find career/jobs page links from a website."""
    try:
        html = _fetch_page(base_url)
    except Exception:
        return []

    soup = BeautifulSoup(html, "html.parser")
    career_patterns = re.compile(
        r"(?i)(career|jobs|openings|hiring|work.with.us|join.us|positions|opportunities|vacancies)"
    )

    links = set()
    for a in soup.find_all("a", href=True):
        href = a["href"]
        text = a.get_text(strip=True)
        if career_patterns.search(href) or career_patterns.search(text):
            full_url = urljoin(base_url, href)
            if urlparse(full_url).netloc == urlparse(base_url).netloc:
                links.add(full_url)

    return list(links)


def extract_job_links(career_url: str) -> list:
    """Extract individual job posting links from a career/jobs page."""
    try:
        html = _fetch_page(career_url)
    except Exception:
        return []

    soup = BeautifulSoup(html, "html.parser")
    job_links = set()

    # Look for links that might be job postings
    job_patterns = re.compile(
        r"(?i)(job|position|role|opening|apply|detail|posting)"
    )

    for a in soup.find_all("a", href=True):
        href = a["href"]
        text = a.get_text(strip=True)

        # Check if link looks like a job posting
        if job_patterns.search(href) or _is_role_title(text):
            full_url = urljoin(career_url, href)
            if len(text) > 5 and len(text) < 200:
                job_links.add((full_url, text))

    return list(job_links)


def _is_role_title(text: str) -> bool:
    """Check if text looks like a job role title."""
    text_lower = text.lower()
    role_keywords = [r.lower() for r in PRIORITY_ROLES]
    general_keywords = [
        "engineer", "developer", "designer", "analyst", "manager",
        "intern", "associate", "specialist", "architect", "lead",
    ]
    return any(k in text_lower for k in role_keywords + general_keywords)


def _is_relevant_job(title: str) -> bool:
    """Check if a job title is relevant based on priority roles and keywords."""
    title_lower = title.lower()

    # Check against priority roles
    for role in PRIORITY_ROLES:
        if role.lower() in title_lower:
            return True

    # Check against priority keywords
    for keyword in PRIORITY_KEYWORDS:
        if keyword.lower() in title_lower:
            return True

    # Check secondary priority
    for sec in SECONDARY_PRIORITY:
        if sec.lower() in title_lower:
            return True

    # General software roles
    general = ["engineer", "developer", "programmer", "coder", "software"]
    return any(g in title_lower for g in general)


def scan_website(url: str, skill_list: list = None) -> List[dict]:
    """
    Scan a website for relevant job postings.
    Returns a list of dicts with job info and analysis status.
    """
    results = []
    scanned_urls = set()

    # Step 1: Find career pages
    career_links = find_career_links(url)
    if not career_links:
        # Maybe the URL itself is a career page
        career_links = [url]

    # Step 2: Extract job links from career pages
    all_job_links = []
    for career_url in career_links[:5]:  # Limit career pages
        job_links = extract_job_links(career_url)
        all_job_links.extend(job_links)
        time.sleep(0.5)  # Be respectful

    # Step 3: Analyze relevant jobs
    for job_url, job_title in all_job_links:
        if job_url in scanned_urls:
            continue
        scanned_urls.add(job_url)

        if not _is_relevant_job(job_title):
            continue

        try:
            job = analyze_job(job_url, skill_list=skill_list)
            if not job.title:
                job.title = job_title
            results.append({
                "url": job_url,
                "title": job.title or job_title,
                "company": job.company,
                "job": job,
                "status": "analyzed",
            })
        except Exception as e:
            results.append({
                "url": job_url,
                "title": job_title,
                "company": "",
                "job": None,
                "status": f"error: {str(e)[:100]}",
            })

        time.sleep(0.5)  # Rate limiting

        if len(results) >= 50:  # Safety limit
            break

    return results


def scan_multiple_sites(urls: list, skill_list: list = None) -> List[dict]:
    """Scan multiple websites and aggregate results."""
    all_results = []
    for url in urls:
        try:
            results = scan_website(url, skill_list=skill_list)
            all_results.extend(results)
        except Exception as e:
            all_results.append({
                "url": url,
                "title": "",
                "company": "",
                "job": None,
                "status": f"site_error: {str(e)[:100]}",
            })
    return all_results
