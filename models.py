"""
Pydantic models for data validation and schema definition.
"""
from pydantic import BaseModel, validator, HttpUrl
from typing import List, Optional
from datetime import datetime
import re


class JobListing(BaseModel):
    """Validated job listing model."""
    company: str
    title: str
    location: str
    url: str
    date_found: str
    role_type: str
    source: str
    
    @validator('company')
    def validate_company(cls, v):
        if not v or not v.strip():
            raise ValueError('Company name cannot be empty')
        return v.strip()
    
    @validator('title')
    def validate_title(cls, v):
        if not v or not v.strip():
            raise ValueError('Job title cannot be empty')
        return v.strip()
    
    @validator('url')
    def validate_url(cls, v):
        if not v or not v.strip():
            raise ValueError('URL cannot be empty')
        if not v.startswith('http'):
            raise ValueError('URL must start with http')
        return v.strip()
    
    @validator('role_type')
    def validate_role_type(cls, v):
        valid_types = ['network_engineers', 'embedded_engineers', 'data_center_engineers']
        if v not in valid_types:
            raise ValueError(f'Role type must be one of: {valid_types}')
        return v
    
    @validator('source')
    def validate_source(cls, v):
        valid_sources = ['greenhouse', 'lever', 'ashby', 'test']
        if v not in valid_sources:
            raise ValueError(f'Source must be one of: {valid_sources}')
        return v
    
    @validator('date_found')
    def validate_date_found(cls, v):
        try:
            datetime.strptime(v, '%Y-%m-%d')
        except ValueError:
            raise ValueError('Date must be in YYYY-MM-DD format')
        return v


class ScrapingConfig(BaseModel):
    """Configuration for scraping settings."""
    user_agent: str
    request_delay: float
    timeout: int
    max_retries: int
    
    @validator('request_delay')
    def validate_request_delay(cls, v):
        if v < 0:
            raise ValueError('Request delay must be non-negative')
        return v
    
    @validator('timeout')
    def validate_timeout(cls, v):
        if v <= 0:
            raise ValueError('Timeout must be positive')
        return v
    
    @validator('max_retries')
    def validate_max_retries(cls, v):
        if v < 0:
            raise ValueError('Max retries must be non-negative')
        return v


class JobKeywords(BaseModel):
    """Job keywords configuration."""
    network_engineers: List[str]
    embedded_engineers: List[str]
    data_center_engineers: List[str]
    
    @validator('*')
    def validate_keywords(cls, v):
        if not v:
            raise ValueError('Keywords list cannot be empty')
        return [kw.strip().lower() for kw in v if kw.strip()]


class TargetDomains(BaseModel):
    """Target domains configuration."""
    greenhouse: List[str]
    lever: List[str]
    ashby: List[str]
    
    @validator('*')
    def validate_domains(cls, v):
        if not v:
            raise ValueError('Domains list cannot be empty')
        return [domain.strip().lower() for domain in v if domain.strip()]


class SheetsConfig(BaseModel):
    """Google Sheets configuration."""
    spreadsheet_name: str
    tabs: List[str]
    
    @validator('spreadsheet_name')
    def validate_spreadsheet_name(cls, v):
        if not v or not v.strip():
            raise ValueError('Spreadsheet name cannot be empty')
        return v.strip()
    
    @validator('tabs')
    def validate_tabs(cls, v):
        valid_tabs = ['network_engineers', 'embedded_engineers', 'data_center_engineers']
        for tab in v:
            if tab not in valid_tabs:
                raise ValueError(f'Invalid tab: {tab}. Must be one of: {valid_tabs}')
        return v


class EmailConfig(BaseModel):
    """Email configuration."""
    subject_prefix: str
    sender_name: str
    
    @validator('subject_prefix')
    def validate_subject_prefix(cls, v):
        if not v or not v.strip():
            raise ValueError('Subject prefix cannot be empty')
        return v.strip()
    
    @validator('sender_name')
    def validate_sender_name(cls, v):
        if not v or not v.strip():
            raise ValueError('Sender name cannot be empty')
        return v.strip()


class AppConfig(BaseModel):
    """Main application configuration."""
    job_keywords: JobKeywords
    target_domains: TargetDomains
    sheets: SheetsConfig
    email: EmailConfig
    scraping: ScrapingConfig


class ScrapingResult(BaseModel):
    """Result of a scraping operation."""
    source: str
    domain: str
    jobs_found: int
    jobs_parsed: int
    errors: List[str] = []
    duration: float = 0.0
    
    @validator('jobs_found', 'jobs_parsed')
    def validate_job_counts(cls, v):
        if v < 0:
            raise ValueError('Job count must be non-negative')
        return v
    
    @validator('duration')
    def validate_duration(cls, v):
        if v < 0:
            raise ValueError('Duration must be non-negative')
        return v


class ProcessingResult(BaseModel):
    """Result of job processing."""
    total_jobs: int
    unique_jobs: int
    jobs_by_role: dict
    processing_time: float
    errors: List[str] = []
    
    @validator('total_jobs', 'unique_jobs')
    def validate_job_counts(cls, v):
        if v < 0:
            raise ValueError('Job count must be non-negative')
        return v
    
    @validator('processing_time')
    def validate_processing_time(cls, v):
        if v < 0:
            raise ValueError('Processing time must be non-negative')
        return v 