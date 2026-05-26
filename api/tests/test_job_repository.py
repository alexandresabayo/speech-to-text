"""Tests for JobRepository in api/jobs.py."""

from pathlib import Path

import pytest

from api.jobs import JobRepository
from api.models import JobConfiguration, JobId, JobStatus


class TestJobRepositoryCreate:
    """Tests for JobRepository.create()."""

    def test_create_returns_job_id(self):
        repo = JobRepository()
        config = JobConfiguration(asr_model="test", language="en")
        job_id = repo.create(Path("/audio/test.wav"), config)
        # JobId is a NewType from typing - at runtime it's just a str
        assert isinstance(job_id, str)
        assert len(job_id) > 0  # UUID should not be empty

    def test_create_stores_job(self):
        repo = JobRepository()
        config = JobConfiguration(asr_model="test", language="en")
        job_id = repo.create(Path("/audio/test.wav"), config)
        job = repo.get(job_id)
        assert job is not None

    def test_create_job_has_pending_status(self):
        repo = JobRepository()
        config = JobConfiguration(asr_model="test", language="en")
        job_id = repo.create(Path("/audio/test.wav"), config)
        job = repo.get(job_id)
        assert job.status == JobStatus.PENDING

    def test_create_job_has_correct_config(self):
        repo = JobRepository()
        config = JobConfiguration(asr_model="model-v1", language="fr", num_speakers=3)
        job_id = repo.create(Path("/audio/test.wav"), config)
        job = repo.get(job_id)
        assert job.config.asr_model == "model-v1"
        assert job.config.language == "fr"
        assert job.config.num_speakers == 3

    def test_create_job_has_correct_audio_path(self):
        repo = JobRepository()
        config = JobConfiguration(asr_model="test", language="en")
        audio_path = Path("/audio/sample.wav")
        job_id = repo.create(audio_path, config)
        job = repo.get(job_id)
        assert job.audio_path == audio_path

    def test_create_multiple_jobs(self):
        repo = JobRepository()
        config = JobConfiguration(asr_model="test", language="en")
        job_id_1 = repo.create(Path("/audio/1.wav"), config)
        job_id_2 = repo.create(Path("/audio/2.wav"), config)
        assert job_id_1 != job_id_2
        assert repo.get(job_id_1) is not None
        assert repo.get(job_id_2) is not None


class TestJobRepositoryGet:
    """Tests for JobRepository.get()."""

    def test_get_existing_job(self):
        repo = JobRepository()
        config = JobConfiguration(asr_model="test", language="en")
        job_id = repo.create(Path("/audio/test.wav"), config)
        job = repo.get(job_id)
        assert job is not None
        assert job.id == job_id

    def test_get_nonexistent_job_returns_none(self):
        repo = JobRepository()
        job = repo.get(JobId("nonexistent"))
        assert job is None

    def test_get_returns_job_with_all_fields(self):
        repo = JobRepository()
        config = JobConfiguration(asr_model="test", language="en")
        job_id = repo.create(Path("/audio/test.wav"), config)
        job = repo.get(job_id)
        assert job.id == job_id
        assert job.audio_path == Path("/audio/test.wav")
        assert job.config == config
        assert job.status == JobStatus.PENDING
        assert job.transcript is None
        assert job.error is None


class TestJobRepositoryUpdate:
    """Tests for JobRepository.update()."""

    def test_update_existing_job(self):
        repo = JobRepository()
        config = JobConfiguration(asr_model="test", language="en")
        job_id = repo.create(Path("/audio/test.wav"), config)
        job = repo.get(job_id)
        job.status = JobStatus.PROCESSING
        repo.update(job)
        updated_job = repo.get(job_id)
        assert updated_job.status == JobStatus.PROCESSING

    def test_update_job_with_transcript(self):
        repo = JobRepository()
        config = JobConfiguration(asr_model="test", language="en")
        job_id = repo.create(Path("/audio/test.wav"), config)
        from api.models import Segment, Transcript
        transcript = Transcript(
            segments=[
                Segment(start=0.0, end=2.0, text="Hello", speaker="SPEAKER_00")
            ]
        )
        job = repo.get(job_id)
        job.status = JobStatus.COMPLETED
        job.transcript = transcript
        repo.update(job)
        updated_job = repo.get(job_id)
        assert updated_job.status == JobStatus.COMPLETED
        assert updated_job.transcript == transcript

    def test_update_nonexistent_job_raises(self):
        repo = JobRepository()
        config = JobConfiguration(asr_model="test", language="en")
        from api.models import Job
        job = Job(
            id=JobId("nonexistent"),
            audio_path=Path("/audio/test.wav"),
            config=config,
            status=JobStatus.PENDING,
        )
        with pytest.raises(KeyError, match="not found in repository"):
            repo.update(job)


class TestJobRepositoryListAll:
    """Tests for JobRepository.list_all()."""

    def test_list_all_empty(self):
        repo = JobRepository()
        jobs = repo.list_all()
        assert jobs == []

    def test_list_all_returns_all_jobs(self):
        repo = JobRepository()
        config = JobConfiguration(asr_model="test", language="en")
        job_id_1 = repo.create(Path("/audio/1.wav"), config)
        job_id_2 = repo.create(Path("/audio/2.wav"), config)
        jobs = repo.list_all()
        assert len(jobs) == 2
        ids = {job.id for job in jobs}
        assert job_id_1 in ids
        assert job_id_2 in ids


class TestJobRepositoryIsolation:
    """Tests for repository isolation between instances."""

    def test_repositories_are_isolated(self):
        repo1 = JobRepository()
        repo2 = JobRepository()
        config = JobConfiguration(asr_model="test", language="en")
        job_id = repo1.create(Path("/audio/test.wav"), config)
        assert repo1.get(job_id) is not None
        assert repo2.get(job_id) is None
