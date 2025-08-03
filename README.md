# Infrastructure Hiring Scanner

An automated Python tool that scrapes infrastructure job listings from Greenhouse, Lever, and Ashby job boards, writes them to Google Sheets, and sends daily email digests.

## Features

- **Multi-platform scraping**: Scrapes job listings from Greenhouse, Lever, and Ashby
- **Smart filtering**: Filters for network engineering, embedded systems, and data center roles
- **US-focused**: Only captures jobs in the United States
- **Deduplication**: Prevents duplicate job entries
- **Google Sheets integration**: Automatically writes to organized spreadsheet tabs
- **Email digests**: Sends daily summary emails with new job listings
- **Error handling**: Robust error handling and logging
- **Configurable**: Easy configuration via YAML and environment variables

## Requirements

- Python 3.9+
- Google Cloud Platform account (for Google Sheets API)
- Email service (SendGrid or SMTP)

## Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd infra_hiring_scanner
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up Google Cloud Platform**:
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project or select existing one
   - Enable the Google Sheets API and Google Drive API
   - Create a service account:
     - Go to "IAM & Admin" > "Service Accounts"
     - Click "Create Service Account"
     - Give it a name (e.g., "infra-scanner")
     - Grant "Editor" role
     - Create and download the JSON key file
   - Place the JSON file in the project root as `service-account-key.json`

4. **Configure environment variables**:
   ```bash
   cp env.example .env
   ```
   
   Edit `.env` with your configuration:
   ```bash
   # Google Sheets API credentials
   GOOGLE_SERVICE_ACCOUNT_FILE=service-account-key.json
   
   # Email configuration (choose SendGrid OR SMTP)
   SENDGRID_API_KEY=your_sendgrid_api_key_here
   SENDER_EMAIL=your_sender_email@example.com
   RECIPIENT_EMAIL=recipient@example.com
   
   # OR for SMTP
   SMTP_SERVER=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USERNAME=your_email@gmail.com
   SMTP_PASSWORD=your_app_password_here
   ```

5. **Customize configuration** (optional):
   - Edit `config.yaml` to modify job keywords, target companies, or other settings
   - Add/remove companies from the target domains lists
   - Adjust scraping parameters (timeouts, delays, etc.)

## Usage

### Daily Execution

Run the complete pipeline:
```bash
python main.py
```

### Testing Components

Test individual components without running the full pipeline:
```bash
python main.py --test
```

### Get Spreadsheet URL

Get the URL of the Google Sheets spreadsheet:
```bash
python main.py --url
```

### Verbose Logging

Enable detailed logging:
```bash
python main.py --verbose
```

### Individual Component Testing

Test specific components:

```bash
# Test scraper
python scraper.py

# Test sheets writer
python sheets_writer.py

# Test email digest
python email_digest.py
```

## Configuration

### Job Keywords

The scanner looks for these keywords in job titles (case-insensitive):

**Network Engineers:**
- network engineer
- network engineering
- network administrator
- network architect
- network operations
- networking

**Embedded Engineers:**
- embedded systems
- embedded engineer
- embedded software
- firmware engineer
- hardware engineer
- iot engineer
- embedded linux

**Data Center Engineers:**
- data center
- datacenter
- infrastructure engineer
- site reliability engineer
- sre
- devops engineer
- platform engineer
- infrastructure operations

### Target Companies

The scanner monitors job boards for these companies:

**Greenhouse:**
- Stripe, Databricks, Snowflake, Palantir, Robinhood, Coinbase, Plaid, Figma, Notion, Airtable, Linear, Vercel, Netlify, Cloudflare, Fastly, Datadog, New Relic, Splunk, Elastic, MongoDB

**Lever:**
- Netflix, Spotify, Slack, Zoom, Uber, Lyft, Airbnb, DoorDash, Instacart, Pinterest, Snap, Twitter, LinkedIn, Salesforce, Workday, ServiceNow, Atlassian, Box, Dropbox, Twilio

**Ashby:**
- Retool, Supabase, PlanetScale, Railway, Render, Fly, Vercel, Netlify, Cloudflare, Fastly

### Google Sheets Structure

The scanner creates a spreadsheet called "Infra Hiring Leads" with three tabs:
- `network_engineers`
- `embedded_engineers`
- `data_center_engineers`

Each tab contains columns:
- Company
- Title
- Location
- URL
- Date Found

## Email Digest Format

Daily emails include:
- Summary of new jobs found
- Jobs grouped by role type
- Company name, job title, location, and application URL for each job
- Plain text format for maximum compatibility

## Scheduling

### Cron Job (Linux/macOS)

Add to crontab for daily execution at 9 AM:
```bash
0 9 * * * cd /path/to/infra_hiring_scanner && python main.py
```

### Windows Task Scheduler

1. Open Task Scheduler
2. Create Basic Task
3. Set trigger to daily at 9:00 AM
4. Set action to start program: `python`
5. Add arguments: `main.py`
6. Set start in: `/path/to/infra_hiring_scanner`

## Troubleshooting

### Common Issues

1. **Google Sheets Authentication Error**:
   - Verify service account JSON file exists and is named correctly
   - Check that Google Sheets API is enabled
   - Ensure service account has Editor permissions

2. **Email Sending Failed**:
   - Verify SendGrid API key or SMTP credentials
   - Check sender email is verified (for SendGrid)
   - For Gmail, use App Password instead of regular password

3. **No Jobs Found**:
   - Check internet connection
   - Verify target company URLs are accessible
   - Review job keywords in config.yaml
   - Check logs for scraping errors

4. **Duplicate Jobs**:
   - The system automatically deduplicates based on company + title
   - Check if jobs are being added multiple times due to different URLs

### Logs

Logs are written to:
- Console output
- `infra_scanner.log` file

Set `LOG_LEVEL=DEBUG` in `.env` for detailed logging.

## Development

### Project Structure

```
infra_hiring_scanner/
├── main.py                 # Entry point for daily execution
├── scraper.py              # Scrapes job listings from job boards
├── sheets_writer.py        # Handles Google Sheets operations
├── email_digest.py         # Generates and sends email digests
├── utils.py                # Shared helper functions
├── config.yaml             # Configuration file
├── requirements.txt        # Python dependencies
├── env.example             # Environment variables template
└── README.md               # This file
```

### Adding New Companies

1. Edit `config.yaml`
2. Add company domain to appropriate platform section
3. Test with `python main.py --test`

### Adding New Job Keywords

1. Edit `config.yaml`
2. Add keywords to appropriate role type section
3. Test with `python scraper.py`

### Customizing Email Format

Edit `email_digest.py` to modify email content and formatting.

## Security Notes

- Never commit `.env` file or service account JSON to version control
- Use environment variables for all sensitive data
- Regularly rotate API keys and credentials
- Monitor API usage to stay within rate limits

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review logs for error details
3. Open an issue on the repository 