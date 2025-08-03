"""
Job board parsers for different platforms.
Each parser handles the specific HTML structure of its respective job board.
"""
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from bs4 import BeautifulSoup, Tag
import re
from datetime import datetime

from models import JobListing
from utils import (
    determine_role_type, clean_location, extract_company_from_url,
    format_date, normalize_text
)


class BaseParser(ABC):
    """Abstract base class for job board parsers."""
    
    def __init__(self, job_keywords: Dict[str, List[str]]):
        """Initialize parser with job keywords."""
        self.job_keywords = job_keywords
    
    @abstractmethod
    def parse_job_element(self, element: Tag, domain: str, base_url: str) -> Optional[JobListing]:
        """Parse a single job element and return JobListing or None."""
        pass
    
    @abstractmethod
    def find_job_elements(self, soup: BeautifulSoup) -> List[Tag]:
        """Find all job elements in the page."""
        pass
    
    def is_relevant_job(self, job: JobListing) -> bool:
        """Check if job is relevant based on keywords and location."""
        # Check if job matches any keywords
        if not determine_role_type(job.title, self.job_keywords):
            return False
        
        # Check if job is US-based (implement in utils.py)
        from utils import is_us_based_location
        if not is_us_based_location(job.location):
            return False
        
        return True


class GreenhouseParser(BaseParser):
    """Parser for Greenhouse job boards."""
    
    def find_job_elements(self, soup: BeautifulSoup) -> List[Tag]:
        """Find job elements in Greenhouse pages."""
        selectors = [
            'div.opening',
            'div.job',
            'a.posting-btn',
            'div[data-department]',
            'div[class*="opening"]'
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            if elements:
                return elements
        
        return []
    
    def parse_job_element(self, element: Tag, domain: str, base_url: str) -> Optional[JobListing]:
        """Parse a Greenhouse job element."""
        try:
            # Extract title
            title_elem = (
                element.find('a') or 
                element.find('h3') or 
                element.find('h4') or
                element.find('h5')
            )
            
            if not title_elem:
                return None
            
            title = title_elem.get_text(strip=True)
            if not title:
                return None
            
            # Extract URL
            url = title_elem.get('href')
            if url and not url.startswith('http'):
                url = f"https://boards.greenhouse.io{url}"
            
            if not url:
                return None
            
            # Extract location
            location_elem = (
                element.find('span', class_='location') or
                element.find('div', class_='location') or
                element.find('span', class_='department') or
                element.find('div', class_='department')
            )
            location = location_elem.get_text(strip=True) if location_elem else "Remote"
            location = clean_location(location)
            
            # Determine role type
            role_type = determine_role_type(title, self.job_keywords)
            if not role_type:
                return None
            
            # Create job listing
            job = JobListing(
                company=extract_company_from_url(url, "greenhouse"),
                title=title,
                location=location,
                url=url,
                date_found=format_date(datetime.now()),
                role_type=role_type,
                source="greenhouse"
            )
            
            return job if self.is_relevant_job(job) else None
            
        except Exception as e:
            # Log error but don't fail the entire parsing
            print(f"Error parsing Greenhouse job element: {e}")
            return None


class LeverParser(BaseParser):
    """Parser for Lever job boards."""
    
    def find_job_elements(self, soup: BeautifulSoup) -> List[Tag]:
        """Find job elements in Lever pages."""
        selectors = [
            'div.posting',
            'a.posting-btn',
            'div.job',
            'div[data-qa="posting"]',
            'div[class*="posting"]'
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            if elements:
                return elements
        
        return []
    
    def parse_job_element(self, element: Tag, domain: str, base_url: str) -> Optional[JobListing]:
        """Parse a Lever job element."""
        try:
            # Extract title
            title_elem = (
                element.find('h5') or 
                element.find('h3') or 
                element.find('a') or
                element.find('h4')
            )
            
            if not title_elem:
                return None
            
            title = title_elem.get_text(strip=True)
            if not title:
                return None
            
            # Extract URL
            url = title_elem.get('href') if title_elem.name == 'a' else element.get('href')
            if url and not url.startswith('http'):
                url = f"https://jobs.lever.co{url}"
            
            if not url:
                return None
            
            # Extract location
            location_elem = (
                element.find('span', class_='location') or
                element.find('div', class_='location') or
                element.find('span', class_='department') or
                element.find('div', class_='department')
            )
            location = location_elem.get_text(strip=True) if location_elem else "Remote"
            location = clean_location(location)
            
            # Determine role type
            role_type = determine_role_type(title, self.job_keywords)
            if not role_type:
                return None
            
            # Create job listing
            job = JobListing(
                company=extract_company_from_url(url, "lever"),
                title=title,
                location=location,
                url=url,
                date_found=format_date(datetime.now()),
                role_type=role_type,
                source="lever"
            )
            
            return job if self.is_relevant_job(job) else None
            
        except Exception as e:
            print(f"Error parsing Lever job element: {e}")
            return None


class AshbyParser(BaseParser):
    """Parser for Ashby job boards."""
    
    def find_job_elements(self, soup: BeautifulSoup) -> List[Tag]:
        """Find job elements in Ashby pages."""
        selectors = [
            'div.job-posting',
            'a.job-link',
            'div.position',
            'div[data-qa="job-posting"]',
            'div[class*="job"]'
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            if elements:
                return elements
        
        return []
    
    def parse_job_element(self, element: Tag, domain: str, base_url: str) -> Optional[JobListing]:
        """Parse an Ashby job element."""
        try:
            # Extract title
            title_elem = (
                element.find('h3') or 
                element.find('h4') or 
                element.find('a') or
                element.find('h5')
            )
            
            if not title_elem:
                return None
            
            title = title_elem.get_text(strip=True)
            if not title:
                return None
            
            # Extract URL
            url = title_elem.get('href') if title_elem.name == 'a' else element.get('href')
            if url and not url.startswith('http'):
                url = f"https://jobs.ashbyhq.com{url}"
            
            if not url:
                return None
            
            # Extract location
            location_elem = (
                element.find('span', class_='location') or
                element.find('div', class_='location') or
                element.find('span', class_='department') or
                element.find('div', class_='department')
            )
            location = location_elem.get_text(strip=True) if location_elem else "Remote"
            location = clean_location(location)
            
            # Determine role type
            role_type = determine_role_type(title, self.job_keywords)
            if not role_type:
                return None
            
            # Create job listing
            job = JobListing(
                company=extract_company_from_url(url, "ashby"),
                title=title,
                location=location,
                url=url,
                date_found=format_date(datetime.now()),
                role_type=role_type,
                source="ashby"
            )
            
            return job if self.is_relevant_job(job) else None
            
        except Exception as e:
            print(f"Error parsing Ashby job element: {e}")
            return None


class ParserFactory:
    """Factory for creating parsers based on source type."""
    
    @staticmethod
    def create_parser(source: str, job_keywords: Dict[str, List[str]]) -> BaseParser:
        """Create a parser for the specified source."""
        parsers = {
            'greenhouse': GreenhouseParser,
            'lever': LeverParser,
            'ashby': AshbyParser
        }
        
        if source not in parsers:
            raise ValueError(f"Unknown source: {source}")
        
        return parsers[source](job_keywords) 