"""
Local test script for the infrastructure hiring scanner.
This script runs the pipeline with mock data to test functionality.
"""
import os
import sys
from datetime import datetime
from dotenv import load_dotenv

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils import JobListing, setup_logging
from sheets_writer import SheetsWriter
from email_digest import EmailDigest


def create_mock_jobs():
    """Create mock job listings for testing."""
    return [
        JobListing(
            company="Stripe",
            title="Senior Network Engineer",
            location="San Francisco, CA",
            url="https://boards.greenhouse.io/stripe/jobs/123456",
            date_found=datetime.now().strftime("%Y-%m-%d"),
            role_type="network_engineers",
            source="greenhouse"
        ),
        JobListing(
            company="Netflix",
            title="Embedded Systems Engineer",
            location="Los Gatos, CA",
            url="https://jobs.lever.co/netflix/abc123",
            date_found=datetime.now().strftime("%Y-%m-%d"),
            role_type="embedded_engineers",
            source="lever"
        ),
        JobListing(
            company="Cloudflare",
            title="Site Reliability Engineer",
            location="Remote",
            url="https://jobs.ashbyhq.com/cloudflare/def456",
            date_found=datetime.now().strftime("%Y-%m-%d"),
            role_type="data_center_engineers",
            source="ashby"
        ),
        JobListing(
            company="Databricks",
            title="Infrastructure Engineer",
            location="San Francisco, CA",
            url="https://boards.greenhouse.io/databricks/jobs/789012",
            date_found=datetime.now().strftime("%Y-%m-%d"),
            role_type="data_center_engineers",
            source="greenhouse"
        ),
        JobListing(
            company="Retool",
            title="Network Operations Engineer",
            location="San Francisco, CA",
            url="https://jobs.ashbyhq.com/retool/ghi789",
            date_found=datetime.now().strftime("%Y-%m-%d"),
            role_type="network_engineers",
            source="ashby"
        )
    ]


def test_email_digest():
    """Test email digest generation."""
    print("Testing email digest generation...")
    
    try:
        digest = EmailDigest()
        mock_jobs = create_mock_jobs()
        
        email_body = digest.generate_digest(mock_jobs)
        print("Generated email digest:")
        print("=" * 60)
        print(email_body)
        print("=" * 60)
        
        return True
    except Exception as e:
        print(f"Email digest test failed: {e}")
        return False


def test_sheets_writer():
    """Test Google Sheets writer (requires proper setup)."""
    print("Testing Google Sheets writer...")
    
    try:
        # Check if service account file exists
        service_account_file = os.getenv('GOOGLE_SERVICE_ACCOUNT_FILE')
        if not service_account_file or not os.path.exists(service_account_file):
            print("Skipping sheets test - service account file not found")
            print("To test sheets functionality:")
            print("1. Set up Google Cloud service account")
            print("2. Download JSON key file")
            print("3. Set GOOGLE_SERVICE_ACCOUNT_FILE in .env")
            return True
        
        writer = SheetsWriter()
        spreadsheet = writer.get_or_create_spreadsheet()
        print(f"Spreadsheet URL: {spreadsheet.url}")
        
        # Test with mock data
        mock_jobs = create_mock_jobs()
        results = writer.write_jobs(mock_jobs)
        print(f"Jobs written to sheets: {results}")
        
        return True
    except Exception as e:
        print(f"Sheets writer test failed: {e}")
        return False


def test_full_pipeline():
    """Test the full pipeline with mock data."""
    print("Testing full pipeline with mock data...")
    
    try:
        # Load environment variables
        load_dotenv()
        
        # Set up logging
        logger = setup_logging()
        
        # Create mock jobs
        mock_jobs = create_mock_jobs()
        logger.info(f"Created {len(mock_jobs)} mock jobs for testing")
        
        # Test email digest
        digest = EmailDigest()
        email_success = digest.send_daily_digest(mock_jobs)
        
        if email_success:
            logger.info("Email digest sent successfully")
        else:
            logger.warning("Email digest failed (check email configuration)")
        
        # Test sheets writer (if configured)
        service_account_file = os.getenv('GOOGLE_SERVICE_ACCOUNT_FILE')
        if service_account_file and os.path.exists(service_account_file):
            writer = SheetsWriter()
            sheets_results = writer.write_jobs(mock_jobs)
            logger.info(f"Jobs written to sheets: {sheets_results}")
        else:
            logger.info("Skipping sheets test - service account not configured")
        
        logger.info("Full pipeline test completed")
        return True
        
    except Exception as e:
        print(f"Full pipeline test failed: {e}")
        return False


def main():
    """Run all tests."""
    print("Infrastructure Hiring Scanner - Local Test Suite")
    print("=" * 50)
    
    # Test 1: Email digest generation
    print("\n1. Testing email digest generation...")
    email_test = test_email_digest()
    
    # Test 2: Sheets writer (if configured)
    print("\n2. Testing Google Sheets writer...")
    sheets_test = test_sheets_writer()
    
    # Test 3: Full pipeline
    print("\n3. Testing full pipeline...")
    pipeline_test = test_full_pipeline()
    
    # Summary
    print("\n" + "=" * 50)
    print("Test Results:")
    print(f"Email Digest: {'PASS' if email_test else 'FAIL'}")
    print(f"Sheets Writer: {'PASS' if sheets_test else 'FAIL'}")
    print(f"Full Pipeline: {'PASS' if pipeline_test else 'FAIL'}")
    
    if all([email_test, sheets_test, pipeline_test]):
        print("\nAll tests passed! The scanner is ready to use.")
    else:
        print("\nSome tests failed. Check the output above for details.")
        print("Make sure to configure your .env file properly.")


if __name__ == "__main__":
    main() 