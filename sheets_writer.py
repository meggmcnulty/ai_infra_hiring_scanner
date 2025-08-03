"""
Google Sheets writer for infrastructure hiring scanner.
Handles authentication and writing job data to Google Sheets.
"""
import os
import gspread
from google.oauth2.service_account import Credentials
from typing import List, Dict, Optional
import yaml

from utils import (
    JobListing, setup_logging, format_job_for_sheets, 
    group_jobs_by_role_type, deduplicate_jobs
)


class SheetsWriter:
    """Google Sheets writer for job listings."""
    
    def __init__(self, config_path: str = "config.yaml"):
        """Initialize the sheets writer with configuration."""
        self.logger = setup_logging()
        self.config = self._load_config(config_path)
        self.client = self._authenticate()
        self.spreadsheet = None
        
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
    
    def _authenticate(self) -> gspread.Client:
        """Authenticate with Google Sheets API."""
        try:
            # Get service account file path from environment
            service_account_file = os.getenv('GOOGLE_SERVICE_ACCOUNT_FILE')
            if not service_account_file:
                raise ValueError("GOOGLE_SERVICE_ACCOUNT_FILE environment variable not set")
            
            if not os.path.exists(service_account_file):
                raise FileNotFoundError(f"Service account file not found: {service_account_file}")
            
            # Define the scope
            scope = [
                'https://spreadsheets.google.com/feeds',
                'https://www.googleapis.com/auth/drive'
            ]
            
            # Authenticate using service account
            credentials = Credentials.from_service_account_file(
                service_account_file, 
                scopes=scope
            )
            
            # Create gspread client
            client = gspread.authorize(credentials)
            self.logger.info("Successfully authenticated with Google Sheets API")
            return client
            
        except Exception as e:
            self.logger.error(f"Authentication failed: {e}")
            raise
    
    def get_or_create_spreadsheet(self) -> gspread.Spreadsheet:
        """Get existing spreadsheet or create a new one."""
        try:
            spreadsheet_name = self.config['sheets']['spreadsheet_name']
            
            # Try to open existing spreadsheet
            try:
                self.spreadsheet = self.client.open(spreadsheet_name)
                self.logger.info(f"Opened existing spreadsheet: {spreadsheet_name}")
            except gspread.SpreadsheetNotFound:
                # Create new spreadsheet
                self.spreadsheet = self.client.create(spreadsheet_name)
                self.logger.info(f"Created new spreadsheet: {spreadsheet_name}")
                
                # Set up tabs
                self._setup_tabs()
            
            return self.spreadsheet
            
        except Exception as e:
            self.logger.error(f"Error getting/creating spreadsheet: {e}")
            raise
    
    def _setup_tabs(self):
        """Set up the required tabs in the spreadsheet."""
        try:
            tabs = self.config['sheets']['tabs']
            
            for tab_name in tabs:
                try:
                    # Try to get existing worksheet
                    worksheet = self.spreadsheet.worksheet(tab_name)
                    self.logger.info(f"Tab '{tab_name}' already exists")
                except gspread.WorksheetNotFound:
                    # Create new worksheet
                    worksheet = self.spreadsheet.add_worksheet(
                        title=tab_name,
                        rows=1000,
                        cols=10
                    )
                    self.logger.info(f"Created new tab: {tab_name}")
                    
                    # Add headers
                    headers = ['Company', 'Title', 'Location', 'URL', 'Date Found']
                    worksheet.append_row(headers)
                    self.logger.info(f"Added headers to tab: {tab_name}")
            
        except Exception as e:
            self.logger.error(f"Error setting up tabs: {e}")
            raise
    
    def write_jobs(self, jobs: List[JobListing]) -> Dict[str, int]:
        """Write jobs to appropriate tabs in the spreadsheet."""
        if not jobs:
            self.logger.info("No jobs to write")
            return {}
        
        # Ensure spreadsheet is loaded
        if not self.spreadsheet:
            self.get_or_create_spreadsheet()
        
        # Deduplicate jobs
        unique_jobs = deduplicate_jobs(jobs)
        self.logger.info(f"Writing {len(unique_jobs)} unique jobs to sheets")
        
        # Group jobs by role type
        grouped_jobs = group_jobs_by_role_type(unique_jobs)
        
        # Track how many jobs were written to each tab
        jobs_written = {}
        
        for role_type, role_jobs in grouped_jobs.items():
            try:
                count = self._write_jobs_to_tab(role_type, role_jobs)
                jobs_written[role_type] = count
                self.logger.info(f"Wrote {count} jobs to {role_type} tab")
            except Exception as e:
                self.logger.error(f"Error writing jobs to {role_type} tab: {e}")
                jobs_written[role_type] = 0
        
        return jobs_written
    
    def _write_jobs_to_tab(self, tab_name: str, jobs: List[JobListing]) -> int:
        """Write jobs to a specific tab, avoiding duplicates."""
        try:
            worksheet = self.spreadsheet.worksheet(tab_name)
            
            # Get existing data to check for duplicates
            existing_data = worksheet.get_all_values()
            existing_jobs = set()
            
            # Skip header row and build set of existing company+title combinations
            for row in existing_data[1:]:  # Skip header
                if len(row) >= 2:
                    company = row[0].strip().lower()
                    title = row[1].strip().lower()
                    existing_jobs.add(f"{company}|{title}")
            
            # Filter out jobs that already exist
            new_jobs = []
            for job in jobs:
                job_key = f"{job.company.strip().lower()}|{job.title.strip().lower()}"
                if job_key not in existing_jobs:
                    new_jobs.append(job)
            
            if not new_jobs:
                self.logger.info(f"No new jobs to write to {tab_name} tab")
                return 0
            
            # Format jobs for sheets
            rows_to_add = []
            for job in new_jobs:
                row = format_job_for_sheets(job)
                rows_to_add.append(row)
            
            # Add all new jobs at once
            if rows_to_add:
                worksheet.append_rows(rows_to_add)
                self.logger.info(f"Added {len(rows_to_add)} new jobs to {tab_name} tab")
            
            return len(rows_to_add)
            
        except Exception as e:
            self.logger.error(f"Error writing to {tab_name} tab: {e}")
            raise
    
    def get_existing_jobs(self, tab_name: str) -> List[Dict]:
        """Get existing jobs from a specific tab."""
        try:
            worksheet = self.spreadsheet.worksheet(tab_name)
            data = worksheet.get_all_records()
            return data
        except Exception as e:
            self.logger.error(f"Error getting existing jobs from {tab_name}: {e}")
            return []
    
    def clear_tab(self, tab_name: str):
        """Clear all data from a specific tab (keeping headers)."""
        try:
            worksheet = self.spreadsheet.worksheet(tab_name)
            # Clear all data except header row
            if worksheet.row_count > 1:
                worksheet.delete_rows(2, worksheet.row_count)
            self.logger.info(f"Cleared {tab_name} tab")
        except Exception as e:
            self.logger.error(f"Error clearing {tab_name} tab: {e}")
            raise
    
    def get_spreadsheet_url(self) -> Optional[str]:
        """Get the URL of the current spreadsheet."""
        if self.spreadsheet:
            return self.spreadsheet.url
        return None


def main():
    """Test the sheets writer functionality."""
    try:
        writer = SheetsWriter()
        spreadsheet = writer.get_or_create_spreadsheet()
        print(f"Spreadsheet URL: {spreadsheet.url}")
        
        # Test with sample data
        from utils import JobListing
        from datetime import datetime
        
        sample_jobs = [
            JobListing(
                company="Test Company",
                title="Network Engineer",
                location="San Francisco, CA",
                url="https://example.com/job1",
                date_found="2024-01-15",
                role_type="network_engineers",
                source="test"
            ),
            JobListing(
                company="Another Company",
                title="Embedded Systems Engineer",
                location="Remote",
                url="https://example.com/job2",
                date_found="2024-01-15",
                role_type="embedded_engineers",
                source="test"
            )
        ]
        
        results = writer.write_jobs(sample_jobs)
        print(f"Jobs written: {results}")
        
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main() 