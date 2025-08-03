"""
Main entry point for the infrastructure hiring scanner.
Orchestrates the daily execution of scraping, writing to sheets, and sending email digest.
"""
import os
import sys
from datetime import datetime
from dotenv import load_dotenv

import asyncio
from scraper import JobScraper
from async_scraper import AsyncJobScraper
from sheets_writer import SheetsWriter
from email_digest import EmailDigest
from utils import setup_logging, deduplicate_jobs
from models import ProcessingResult
from exceptions import InfraScannerError, ConfigurationError, AuthenticationError


class InfraHiringScanner:
    """Main orchestrator for the infrastructure hiring scanner."""
    
    def __init__(self):
        """Initialize the scanner with all components."""
        # Load environment variables
        load_dotenv()
        
        # Set up logging
        log_level = os.getenv('LOG_LEVEL', 'INFO')
        self.logger = setup_logging(log_level)
        
        # Initialize components
        self.scraper = JobScraper()
        
        # Initialize sheets writer only if credentials are available
        self.sheets_writer = None
        if os.getenv('GOOGLE_SERVICE_ACCOUNT_FILE'):
            try:
                self.sheets_writer = SheetsWriter()
            except Exception as e:
                self.logger.warning(f"Could not initialize sheets writer: {e}")
        else:
            self.logger.info("Google Sheets credentials not configured - skipping sheets functionality")
        
        self.email_digest = EmailDigest()
        
        self.logger.info("Infrastructure Hiring Scanner initialized")
    
    def run_daily_scan(self) -> bool:
        """Run the complete daily scanning pipeline."""
        start_time = datetime.now()
        self.logger.info("Starting daily infrastructure hiring scan")
        
        try:
            # Step 1: Scrape job listings (async)
            self.logger.info("Step 1: Scraping job listings...")
            jobs = asyncio.run(self._scrape_jobs_async())
            self.logger.info(f"Scraped {len(jobs)} total jobs")
            
            if not jobs:
                self.logger.info("No jobs found, sending empty digest")
                self.email_digest.send_daily_digest([])
                return True
            
            # Step 2: Process jobs (deduplication and grouping)
            self.logger.info("Step 2: Processing jobs...")
            processing_result = asyncio.run(self._process_jobs_async(jobs))
            self.logger.info(f"Found {processing_result.unique_jobs} unique jobs after deduplication")
            
            # Step 3: Write jobs to Google Sheets (if configured)
            if self.sheets_writer:
                self.logger.info("Step 3: Writing jobs to Google Sheets...")
                sheets_results = self.sheets_writer.write_jobs(jobs)
                
                total_written = sum(sheets_results.values())
                self.logger.info(f"Wrote {total_written} new jobs to sheets: {sheets_results}")
            else:
                self.logger.info("Step 3: Skipping Google Sheets (not configured)")
                sheets_results = {}
            
            # Step 4: Send email digest
            self.logger.info("Step 4: Sending email digest...")
            email_success = self.email_digest.send_daily_digest(jobs)
            
            if email_success:
                self.logger.info("Email digest sent successfully")
            else:
                self.logger.error("Failed to send email digest")
            
            # Log completion
            end_time = datetime.now()
            duration = end_time - start_time
            self.logger.info(f"Daily scan completed in {duration.total_seconds():.2f} seconds")
            
            return True
            
        except InfraScannerError as e:
            self.logger.error(f"Infrastructure scanner error: {e}")
            self._send_error_notification(str(e))
            return False
        except Exception as e:
            self.logger.error(f"Unexpected error during daily scan: {e}")
            self._send_error_notification(str(e))
            return False
    
    async def _scrape_jobs_async(self):
        """Scrape jobs using async scraper."""
        async with AsyncJobScraper() as scraper:
            return await scraper.scrape_all_sources()
    
    async def _process_jobs_async(self, jobs):
        """Process jobs using async processor."""
        async with AsyncJobScraper() as scraper:
            return await scraper.process_jobs_async(jobs)
    
    def _send_error_notification(self, error_message: str):
        """Send error notification email."""
        try:
            subject = "[Infra Hiring Scanner] Error Alert"
            body = f"""
Infrastructure Hiring Scanner encountered an error during execution.

Error: {error_message}

Time: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

Please check the logs for more details.
"""
            
            self.email_digest.send_email(subject, body)
            self.logger.info("Error notification sent")
            
        except Exception as e:
            self.logger.error(f"Failed to send error notification: {e}")
    
    def test_components(self) -> bool:
        """Test individual components without running the full pipeline."""
        self.logger.info("Testing scanner components...")
        
        try:
            # Test scraper
            self.logger.info("Testing scraper...")
            test_jobs = self.scraper.scrape_all_sources()
            self.logger.info(f"Scraper test: Found {len(test_jobs)} jobs")
            
            # Test sheets writer (if configured)
            if self.sheets_writer:
                self.logger.info("Testing sheets writer...")
                spreadsheet = self.sheets_writer.get_or_create_spreadsheet()
                self.logger.info(f"Sheets test: Spreadsheet URL: {spreadsheet.url}")
            else:
                self.logger.info("Skipping sheets writer test - not configured")
            
            # Test email digest
            self.logger.info("Testing email digest...")
            if test_jobs:
                email_body = self.email_digest.generate_digest(test_jobs[:3])  # Test with first 3 jobs
                self.logger.info(f"Email test: Generated digest with {len(email_body)} characters")
            
            self.logger.info("All component tests completed successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Component test failed: {e}")
            return False
    
    def get_spreadsheet_url(self) -> str:
        """Get the URL of the current spreadsheet."""
        if not self.sheets_writer:
            return "Error: Google Sheets not configured"
        
        try:
            spreadsheet = self.sheets_writer.get_or_create_spreadsheet()
            return spreadsheet.url
        except Exception as e:
            self.logger.error(f"Error getting spreadsheet URL: {e}")
            return "Error: Could not retrieve spreadsheet URL"


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Infrastructure Hiring Scanner')
    parser.add_argument('--test', action='store_true', help='Test components without running full pipeline')
    parser.add_argument('--url', action='store_true', help='Get spreadsheet URL')
    parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose logging')
    
    args = parser.parse_args()
    
    # Set up scanner
    scanner = InfraHiringScanner()
    
    if args.verbose:
        scanner.logger.setLevel('DEBUG')
    
    try:
        if args.test:
            # Test mode
            success = scanner.test_components()
            sys.exit(0 if success else 1)
        
        elif args.url:
            # Get spreadsheet URL
            url = scanner.get_spreadsheet_url()
            print(f"Spreadsheet URL: {url}")
            sys.exit(0)
        
        else:
            # Normal daily scan
            success = scanner.run_daily_scan()
            sys.exit(0 if success else 1)
            
    except KeyboardInterrupt:
        scanner.logger.info("Scan interrupted by user")
        sys.exit(1)
    except Exception as e:
        scanner.logger.error(f"Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main() 