"""
In-memory job storage for plagiarism detection results
"""

import uuid
from typing import Dict, Optional, Any
from datetime import datetime
import pandas as pd


class JobStorage:
    """Simple in-memory storage for detection jobs"""
    
    def __init__(self):
        self.jobs: Dict[str, Dict[str, Any]] = {}
    
    def create_job(self) -> str:
        """Create a new job and return its ID"""
        job_id = str(uuid.uuid4())
        self.jobs[job_id] = {
            'job_id': job_id,
            'status': 'pending',
            'created_at': datetime.now().isoformat(),
            'results_df': None,
            'submissions': None,
            'languages': None,
            'parameters': None,
            'error': None
        }
        return job_id
    
    def update_job(self, job_id: str, **kwargs):
        """Update job with new data"""
        if job_id in self.jobs:
            self.jobs[job_id].update(kwargs)
    
    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get job by ID"""
        return self.jobs.get(job_id)
    
    def get_results_df(self, job_id: str) -> Optional[pd.DataFrame]:
        """Get results DataFrame for a job"""
        job = self.get_job(job_id)
        if job:
            return job.get('results_df')
        return None
    
    def get_submissions(self, job_id: str) -> Optional[Dict[str, str]]:
        """Get submissions for a job"""
        job = self.get_job(job_id)
        if job:
            return job.get('submissions')
        return None
    
    def job_exists(self, job_id: str) -> bool:
        """Check if job exists"""
        return job_id in self.jobs
    
    def clear_old_jobs(self, max_jobs: int = 100):
        """Clear old jobs to prevent memory overflow"""
        if len(self.jobs) > max_jobs:
            # Keep only the most recent jobs
            sorted_jobs = sorted(
                self.jobs.items(),
                key=lambda x: x[1]['created_at'],
                reverse=True
            )
            self.jobs = dict(sorted_jobs[:max_jobs])


# Global storage instance
storage = JobStorage()
