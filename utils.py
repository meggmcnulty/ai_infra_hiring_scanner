"""
Shared utility functions for the infrastructure hiring scanner.
"""
import re
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class JobListing:
    """Data class for job listing information."""
    company: str
    title: str
    location: str
    url: str
    date_found: str
    role_type: str
    source: str


def setup_logging(level: str = "INFO") -> logging.Logger:
    """Set up logging configuration."""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('infra_scanner.log')
        ]
    )
    return logging.getLogger(__name__)


def normalize_text(text: str) -> str:
    """Normalize text for comparison (lowercase, remove extra whitespace)."""
    if not text:
        return ""
    return re.sub(r'\s+', ' ', text.lower().strip())


def matches_keywords(title: str, keywords: List[str]) -> bool:
    """Check if job title matches any of the given keywords."""
    normalized_title = normalize_text(title)
    return any(keyword.lower() in normalized_title for keyword in keywords)


def determine_role_type(title: str, job_keywords: Dict[str, List[str]]) -> Optional[str]:
    """Determine the role type based on job title and keywords."""
    normalized_title = normalize_text(title)
    
    for role_type, keywords in job_keywords.items():
        if any(keyword.lower() in normalized_title for keyword in keywords):
            return role_type
    
    return None


def deduplicate_jobs(jobs: List[JobListing]) -> List[JobListing]:
    """Remove duplicate jobs based on company name and job title."""
    seen = set()
    unique_jobs = []
    
    for job in jobs:
        # Create a unique identifier for deduplication
        identifier = f"{normalize_text(job.company)}|{normalize_text(job.title)}"
        
        if identifier not in seen:
            seen.add(identifier)
            unique_jobs.append(job)
    
    return unique_jobs


def format_date(date_obj: datetime) -> str:
    """Format date object to string."""
    return date_obj.strftime("%Y-%m-%d")


def clean_location(location: str) -> str:
    """Clean and standardize location text."""
    if not location:
        return "Remote"
    
    # Remove common prefixes and clean up
    location = re.sub(r'^(location|location:)\s*', '', location, flags=re.IGNORECASE)
    location = location.strip()
    
    # Handle remote indicators
    if any(remote_indicator in location.lower() for remote_indicator in 
           ['remote', 'work from home', 'wfh', 'virtual']):
        return "Remote"
    
    return location if location else "Remote"


def extract_company_from_url(url: str, source: str) -> str:
    """Extract company name from job URL."""
    if source == "greenhouse":
        # URL pattern: boards.greenhouse.io/companyname
        match = re.search(r'boards\.greenhouse\.io/([^/]+)', url)
        if match:
            return match.group(1).replace('-', ' ').title()
    
    elif source == "lever":
        # URL pattern: jobs.lever.co/companyname
        match = re.search(r'jobs\.lever\.co/([^/]+)', url)
        if match:
            return match.group(1).replace('-', ' ').title()
    
    elif source == "ashby":
        # URL pattern: jobs.ashbyhq.com/companyname
        match = re.search(r'jobs\.ashbyhq\.com/([^/]+)', url)
        if match:
            return match.group(1).replace('-', ' ').title()
    
    return "Unknown Company"


def validate_job_listing(job: JobListing) -> bool:
    """Validate that a job listing has all required fields."""
    required_fields = ['company', 'title', 'url']
    
    for field in required_fields:
        if not getattr(job, field) or getattr(job, field).strip() == "":
            return False
    
    return True


def group_jobs_by_role_type(jobs: List[JobListing]) -> Dict[str, List[JobListing]]:
    """Group jobs by their role type."""
    grouped = {}
    
    for job in jobs:
        if job.role_type not in grouped:
            grouped[job.role_type] = []
        grouped[job.role_type].append(job)
    
    return grouped


def format_job_for_sheets(job: JobListing) -> List[str]:
    """Format job listing for Google Sheets row format."""
    return [
        job.company,
        job.title,
        job.location,
        job.url,
        job.date_found
    ]


def is_us_based_location(location: str) -> bool:
    """Check if location indicates US-based position."""
    if not location:
        return True  # Assume US if no location specified
    
    location_lower = location.lower()
    
    # Common US location indicators
    us_indicators = [
        'united states', 'usa', 'us', 'america',
        'california', 'ca', 'new york', 'ny', 'texas', 'tx',
        'washington', 'wa', 'massachusetts', 'ma', 'illinois', 'il',
        'colorado', 'co', 'georgia', 'ga', 'florida', 'fl',
        'remote', 'work from home', 'wfh'
    ]
    
    return any(indicator in location_lower for indicator in us_indicators) 