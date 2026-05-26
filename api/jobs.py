"""Job module for transcription app.

Encapsulates job lifecycle management using domain models.
Provides a clean interface for job creation and retrieval, separated from HTTP concerns.
"""

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from api.models import Job, JobConfiguration, JobId, JobStatus


class JobRepository:
    """Repository for managing Job lifecycle.
    
    Provides create() and get() operations with in-memory storage.
    Storage is a seam for future database persistence.
    """

    def __init__(self) -> None:
        """Initialize with empty in-memory storage."""
        self._store: dict[str, "Job"] = {}

    def create(self, audio_path: Path, config: "JobConfiguration") -> "JobId":
        """Create a new Job in PENDING state.
        
        Args:
            audio_path: Path to the audio file
            config: Job configuration (model, language, num_speakers)
            
        Returns:
            JobId: The unique identifier for the created job
        """
        from uuid import uuid4
        
        from api.models import Job, JobId, JobStatus
        
        job_id = JobId(str(uuid4()))
        job = Job(
            id=job_id,
            audio_path=audio_path,
            config=config,
            status=JobStatus.PENDING,
        )
        self._store[job_id] = job
        return job_id

    def get(self, job_id: "JobId") -> "Job | None":
        """Retrieve a Job by its ID.
        
        Args:
            job_id: The job identifier
            
        Returns:
            Job if found, None otherwise
        """
        return self._store.get(job_id)

    def update(self, job: "Job") -> None:
        """Update a Job in the repository.
        
        Args:
            job: The job to update (must have id already set)
        """
        if job.id not in self._store:
            raise KeyError(f"Job {job.id} not found in repository")
        self._store[job.id] = job

    def list_all(self) -> list["Job"]:
        """Return all jobs in the repository.
        
        Returns:
            List of all Job objects
        """
        return list(self._store.values())
