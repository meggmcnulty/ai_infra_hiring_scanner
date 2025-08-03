"""
Job scraper for infrastructure hiring scanner.
Scrapes job listings from Greenhouse, Lever, and Ashby platforms.
"""
import requests
import time
import yaml
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
from datetime import datetime

from utils import (
    JobListing, setup_logging, matches_keywords, determine_role_type,
    clean_location, extract_company_from_url, validate_job_listing,
    is_us_based_location, format_date
)


class JobScraper:
    """Main scraper class for job listings."""
    
    def __init__(self, config_path: str = "config.yaml"):
        """Initialize the scraper with configuration."""
        self.logger = setup_logging()
        self.config = self._load_config(config_path)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': self.config['scraping']['user_agent']
        })
        
    def _load_config(self, config_path: str) -> Dict:
        """Load configuration from YAML file."""
        try:
            with open(config_path, 'r') as file:
                return yaml.safe_load(file)
        except FileNotFoundError:
            self.logger.error(f"Configuration file {config_path} not found")
            raise
        except yaml.YAMLError as e:
            self.logger.error(f"Error parsing configuration file: {e}")
            raise
    
    def scrape_all_sources(self) -> List[JobListing]:
        """Scrape jobs from all configured sources."""
        all_jobs = []
        
        # Scrape Greenhouse jobs
        self.logger.info("Starting Greenhouse scraping...")
        greenhouse_jobs = self._scrape_greenhouse()
        all_jobs.extend(greenhouse_jobs)
        
        # Scrape Lever jobs
        self.logger.info("Starting Lever scraping...")
        lever_jobs = self._scrape_lever()
        all_jobs.extend(lever_jobs)
        
        # Scrape Ashby jobs
        self.logger.info("Starting Ashby scraping...")
        ashby_jobs = self._scrape_ashby()
        all_jobs.extend(ashby_jobs)
        
        self.logger.info(f"Total jobs found: {len(all_jobs)}")
        return all_jobs
    
    def _scrape_greenhouse(self) -> List[JobListing]:
        """Scrape jobs from Greenhouse boards."""
        jobs = []
        domains = self.config['target_domains']['greenhouse']
        
        for domain in domains:
            try:
                url = f"https://boards.greenhouse.io/{domain}"
                self.logger.info(f"Scraping Greenhouse: {url}")
                
                response = self._make_request(url)
                if response:
                    company_jobs = self._parse_greenhouse_page(response.text, domain, url)
                    jobs.extend(company_jobs)
                
                time.sleep(self.config['scraping']['request_delay'])
                
            except Exception as e:
                self.logger.error(f"Error scraping Greenhouse for {domain}: {e}")
                continue
        
        return jobs
    
    def _scrape_lever(self) -> List[JobListing]:
        """Scrape jobs from Lever boards."""
        jobs = []
        domains = self.config['target_domains']['lever']
        
        for domain in domains:
            try:
                url = f"https://jobs.lever.co/{domain}"
                self.logger.info(f"Scraping Lever: {url}")
                
                response = self._make_request(url)
                if response:
                    company_jobs = self._parse_lever_page(response.text, domain, url)
                    jobs.extend(company_jobs)
                
                time.sleep(self.config['scraping']['request_delay'])
                
            except Exception as e:
                self.logger.error(f"Error scraping Lever for {domain}: {e}")
                continue
        
        return jobs
    
    def _scrape_ashby(self) -> List[JobListing]:
        """Scrape jobs from Ashby boards."""
        jobs = []
        domains = self.config['target_domains']['ashby']
        
        for domain in domains:
            try:
                url = f"https://jobs.ashbyhq.com/{domain}"
                self.logger.info(f"Scraping Ashby: {url}")
                
                response = self._make_request(url)
                if response:
                    company_jobs = self._parse_ashby_page(response.text, domain, url)
                    jobs.extend(company_jobs)
                
                time.sleep(self.config['scraping']['request_delay'])
                
            except Exception as e:
                self.logger.error(f"Error scraping Ashby for {domain}: {e}")
                continue
        
        return jobs
    
    def _make_request(self, url: str) -> Optional[requests.Response]:
        """Make HTTP request with retry logic."""
        for attempt in range(self.config['scraping']['max_retries']):
            try:
                response = self.session.get(
                    url, 
                    timeout=self.config['scraping']['timeout']
                )
                response.raise_for_status()
                return response
            except requests.RequestException as e:
                self.logger.warning(f"Request failed (attempt {attempt + 1}): {e}")
                if attempt < self.config['scraping']['max_retries'] - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                else:
                    self.logger.error(f"Failed to fetch {url} after {self.config['scraping']['max_retries']} attempts")
                    return None
    
    def _parse_greenhouse_page(self, html: str, domain: str, base_url: str) -> List[JobListing]:
        """Parse Greenhouse job listings from HTML."""
        jobs = []
        soup = BeautifulSoup(html, 'lxml')
        
        # Greenhouse typically uses specific selectors for job listings
        job_elements = soup.find_all('div', class_='opening') or \
                      soup.find_all('div', class_='job') or \
                      soup.find_all('a', class_='posting-btn')
        
        for job_elem in job_elements:
            try:
                job = self._extract_greenhouse_job(job_elem, domain, base_url)
                if job and self._is_relevant_job(job):
                    jobs.append(job)
            except Exception as e:
                self.logger.warning(f"Error parsing Greenhouse job: {e}")
                continue
        
        return jobs
    
    def _parse_lever_page(self, html: str, domain: str, base_url: str) -> List[JobListing]:
        """Parse Lever job listings from HTML."""
        jobs = []
        soup = BeautifulSoup(html, 'lxml')
        
        # Lever uses specific selectors for job postings
        job_elements = soup.find_all('div', class_='posting') or \
                      soup.find_all('a', class_='posting-btn') or \
                      soup.find_all('div', class_='job')
        
        for job_elem in job_elements:
            try:
                job = self._extract_lever_job(job_elem, domain, base_url)
                if job and self._is_relevant_job(job):
                    jobs.append(job)
            except Exception as e:
                self.logger.warning(f"Error parsing Lever job: {e}")
                continue
        
        return jobs
    
    def _parse_ashby_page(self, html: str, domain: str, base_url: str) -> List[JobListing]:
        """Parse Ashby job listings from HTML."""
        jobs = []
        soup = BeautifulSoup(html, 'lxml')
        
        # Ashby uses specific selectors for job postings
        job_elements = soup.find_all('div', class_='job-posting') or \
                      soup.find_all('a', class_='job-link') or \
                      soup.find_all('div', class_='position')
        
        for job_elem in job_elements:
            try:
                job = self._extract_ashby_job(job_elem, domain, base_url)
                if job and self._is_relevant_job(job):
                    jobs.append(job)
            except Exception as e:
                self.logger.warning(f"Error parsing Ashby job: {e}")
                continue
        
        return jobs
    
    def _extract_greenhouse_job(self, job_elem, domain: str, base_url: str) -> Optional[JobListing]:
        """Extract job information from Greenhouse job element."""
        try:
            # Extract title
            title_elem = job_elem.find('a') or job_elem.find('h3') or job_elem.find('h4')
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
            location_elem = job_elem.find('span', class_='location') or \
                           job_elem.find('div', class_='location') or \
                           job_elem.find('span', class_='department')
            location = location_elem.get_text(strip=True) if location_elem else "Remote"
            location = clean_location(location)
            
            # Determine role type
            role_type = determine_role_type(title, self.config['job_keywords'])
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
            
            return job if validate_job_listing(job) else None
            
        except Exception as e:
            self.logger.warning(f"Error extracting Greenhouse job: {e}")
            return None
    
    def _extract_lever_job(self, job_elem, domain: str, base_url: str) -> Optional[JobListing]:
        """Extract job information from Lever job element."""
        try:
            # Extract title
            title_elem = job_elem.find('h5') or job_elem.find('h3') or job_elem.find('a')
            if not title_elem:
                return None
            
            title = title_elem.get_text(strip=True)
            if not title:
                return None
            
            # Extract URL
            url = title_elem.get('href') if title_elem.name == 'a' else job_elem.get('href')
            if url and not url.startswith('http'):
                url = f"https://jobs.lever.co{url}"
            
            if not url:
                return None
            
            # Extract location
            location_elem = job_elem.find('span', class_='location') or \
                           job_elem.find('div', class_='location') or \
                           job_elem.find('span', class_='department')
            location = location_elem.get_text(strip=True) if location_elem else "Remote"
            location = clean_location(location)
            
            # Determine role type
            role_type = determine_role_type(title, self.config['job_keywords'])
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
            
            return job if validate_job_listing(job) else None
            
        except Exception as e:
            self.logger.warning(f"Error extracting Lever job: {e}")
            return None
    
    def _extract_ashby_job(self, job_elem, domain: str, base_url: str) -> Optional[JobListing]:
        """Extract job information from Ashby job element."""
        try:
            # Extract title
            title_elem = job_elem.find('h3') or job_elem.find('h4') or job_elem.find('a')
            if not title_elem:
                return None
            
            title = title_elem.get_text(strip=True)
            if not title:
                return None
            
            # Extract URL
            url = title_elem.get('href') if title_elem.name == 'a' else job_elem.get('href')
            if url and not url.startswith('http'):
                url = f"https://jobs.ashbyhq.com{url}"
            
            if not url:
                return None
            
            # Extract location
            location_elem = job_elem.find('span', class_='location') or \
                           job_elem.find('div', class_='location') or \
                           job_elem.find('span', class_='department')
            location = location_elem.get_text(strip=True) if location_elem else "Remote"
            location = clean_location(location)
            
            # Determine role type
            role_type = determine_role_type(title, self.config['job_keywords'])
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
            
            return job if validate_job_listing(job) else None
            
        except Exception as e:
            self.logger.warning(f"Error extracting Ashby job: {e}")
            return None
    
    def _is_relevant_job(self, job: JobListing) -> bool:
        """Check if job is relevant (matches keywords and is US-based)."""
        # Check if job matches any keywords
        if not determine_role_type(job.title, self.config['job_keywords']):
            return False
        
        # Check if job is US-based
        if not is_us_based_location(job.location):
            return False
        
        return True


def main():
    """Test the scraper functionality."""
    scraper = JobScraper()
    jobs = scraper.scrape_all_sources()
    
    print(f"Found {len(jobs)} relevant jobs:")
    for job in jobs[:5]:  # Show first 5 jobs
        print(f"- {job.company}: {job.title} ({job.location})")


if __name__ == "__main__":
    main() 