"""
Async job scraper for infrastructure hiring scanner.
Provides concurrent scraping capabilities for better performance.
"""
import asyncio
import aiohttp
import time
from typing import List, Dict, Optional, Set
from datetime import datetime
import yaml
from bs4 import BeautifulSoup
from asyncio_throttle import Throttler

from models import JobListing, ScrapingResult, ProcessingResult
from parsers import ParserFactory
from utils import setup_logging, deduplicate_jobs, group_jobs_by_role_type


class AsyncJobScraper:
    """Async scraper for job listings with concurrent processing."""
    
    def __init__(self, config_path: str = "config.yaml"):
        """Initialize the async scraper."""
        self.logger = setup_logging()
        self.config = self._load_config(config_path)
        self.throttler = Throttler(rate_limit=10, period=1)  # 10 requests per second
        self.session = None
        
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
    
    async def __aenter__(self):
        """Async context manager entry."""
        timeout = aiohttp.ClientTimeout(total=self.config['scraping']['timeout'])
        connector = aiohttp.TCPConnector(limit=50, limit_per_host=10)
        self.session = aiohttp.ClientSession(
            timeout=timeout,
            connector=connector,
            headers={'User-Agent': self.config['scraping']['user_agent']}
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.close()
    
    async def scrape_all_sources(self) -> List[JobListing]:
        """Scrape jobs from all configured sources concurrently."""
        all_jobs = []
        scraping_results = []
        
        # Create tasks for each source
        tasks = []
        
        # Greenhouse scraping
        if self.config['target_domains']['greenhouse']:
            tasks.append(self._scrape_greenhouse_async())
        
        # Lever scraping
        if self.config['target_domains']['lever']:
            tasks.append(self._scrape_lever_async())
        
        # Ashby scraping
        if self.config['target_domains']['ashby']:
            tasks.append(self._scrape_ashby_async())
        
        # Execute all scraping tasks concurrently
        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for result in results:
                if isinstance(result, Exception):
                    self.logger.error(f"Scraping task failed: {result}")
                else:
                    all_jobs.extend(result)
        
        self.logger.info(f"Total jobs found: {len(all_jobs)}")
        return all_jobs
    
    async def _scrape_greenhouse_async(self) -> List[JobListing]:
        """Scrape jobs from Greenhouse boards concurrently."""
        domains = self.config['target_domains']['greenhouse']
        return await self._scrape_domains_async(domains, "greenhouse")
    
    async def _scrape_lever_async(self) -> List[JobListing]:
        """Scrape jobs from Lever boards concurrently."""
        domains = self.config['target_domains']['lever']
        return await self._scrape_domains_async(domains, "lever")
    
    async def _scrape_ashby_async(self) -> List[JobListing]:
        """Scrape jobs from Ashby boards concurrently."""
        domains = self.config['target_domains']['ashby']
        return await self._scrape_domains_async(domains, "ashby")
    
    async def _scrape_domains_async(self, domains: List[str], source: str) -> List[JobListing]:
        """Scrape multiple domains concurrently for a given source."""
        jobs = []
        
        # Create tasks for each domain
        tasks = []
        for domain in domains:
            task = self._scrape_single_domain_async(domain, source)
            tasks.append(task)
        
        # Execute domain scraping tasks concurrently
        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    self.logger.error(f"Error scraping {source} for {domains[i]}: {result}")
                else:
                    jobs.extend(result)
        
        return jobs
    
    async def _scrape_single_domain_async(self, domain: str, source: str) -> List[JobListing]:
        """Scrape a single domain."""
        start_time = time.time()
        jobs = []
        
        try:
            # Build URL based on source
            if source == "greenhouse":
                url = f"https://boards.greenhouse.io/{domain}"
            elif source == "lever":
                url = f"https://jobs.lever.co/{domain}"
            elif source == "ashby":
                url = f"https://jobs.ashbyhq.com/{domain}"
            else:
                raise ValueError(f"Unknown source: {source}")
            
            self.logger.info(f"Scraping {source}: {url}")
            
            # Make request with throttling
            async with self.throttler:
                response = await self._make_request_async(url)
                
                if response:
                    html = await response.text()
                    company_jobs = await self._parse_page_async(html, domain, url, source)
                    jobs.extend(company_jobs)
                    
                    # Add delay between requests
                    await asyncio.sleep(self.config['scraping']['request_delay'])
            
        except Exception as e:
            self.logger.error(f"Error scraping {source} for {domain}: {e}")
        
        duration = time.time() - start_time
        self.logger.info(f"Scraped {source}/{domain}: {len(jobs)} jobs in {duration:.2f}s")
        
        return jobs
    
    async def _make_request_async(self, url: str) -> Optional[aiohttp.ClientResponse]:
        """Make async HTTP request with retry logic."""
        for attempt in range(self.config['scraping']['max_retries']):
            try:
                async with self.session.get(url) as response:
                    response.raise_for_status()
                    return response
            except aiohttp.ClientError as e:
                self.logger.warning(f"Request failed (attempt {attempt + 1}): {e}")
                if attempt < self.config['scraping']['max_retries'] - 1:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
                else:
                    self.logger.error(f"Failed to fetch {url} after {self.config['scraping']['max_retries']} attempts")
                    return None
            except Exception as e:
                self.logger.error(f"Unexpected error fetching {url}: {e}")
                return None
    
    async def _parse_page_async(self, html: str, domain: str, base_url: str, source: str) -> List[JobListing]:
        """Parse HTML page asynchronously."""
        jobs = []
        
        try:
            soup = BeautifulSoup(html, 'lxml')
            
            # Create parser for this source
            parser = ParserFactory.create_parser(source, self.config['job_keywords'])
            
            # Find job elements
            job_elements = parser.find_job_elements(soup)
            
            # Parse each job element
            for job_elem in job_elements:
                try:
                    job = parser.parse_job_element(job_elem, domain, base_url)
                    if job:
                        jobs.append(job)
                except Exception as e:
                    self.logger.warning(f"Error parsing job element: {e}")
                    continue
        
        except Exception as e:
            self.logger.error(f"Error parsing page for {domain}: {e}")
        
        return jobs
    
    async def process_jobs_async(self, jobs: List[JobListing]) -> ProcessingResult:
        """Process jobs asynchronously with deduplication and grouping."""
        start_time = time.time()
        
        try:
            # Deduplicate jobs
            unique_jobs = deduplicate_jobs(jobs)
            
            # Group jobs by role type
            grouped_jobs = group_jobs_by_role_type(unique_jobs)
            
            processing_time = time.time() - start_time
            
            return ProcessingResult(
                total_jobs=len(jobs),
                unique_jobs=len(unique_jobs),
                jobs_by_role=grouped_jobs,
                processing_time=processing_time
            )
        
        except Exception as e:
            self.logger.error(f"Error processing jobs: {e}")
            return ProcessingResult(
                total_jobs=len(jobs),
                unique_jobs=0,
                jobs_by_role={},
                processing_time=time.time() - start_time,
                errors=[str(e)]
            )


async def main():
    """Test the async scraper."""
    async with AsyncJobScraper() as scraper:
        # Scrape jobs
        jobs = await scraper.scrape_all_sources()
        
        # Process jobs
        result = await scraper.process_jobs_async(jobs)
        
        print(f"Scraped {result.total_jobs} total jobs")
        print(f"Found {result.unique_jobs} unique jobs")
        print(f"Processing time: {result.processing_time:.2f}s")
        
        for role_type, role_jobs in result.jobs_by_role.items():
            print(f"{role_type}: {len(role_jobs)} jobs")


if __name__ == "__main__":
    asyncio.run(main()) 