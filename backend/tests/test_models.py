"""Tests for domain models in backend/models.py."""

import pytest
from pathlib import Path

from backend.models import (
    Job,
    JobConfiguration,
    JobId,
    JobStatus,
    Segment,
    Transcript,
)


class TestJobId:
    """Tests for JobId NewType."""

    def test_job_id_creation(self):
        job_id = JobId("test-123")
        assert job_id == "test-123"
        assert isinstance(job_id, str)


class TestJobStatus:
    """Tests for JobStatus enum."""

    def test_enum_values(self):
        assert JobStatus.PENDING.value == "pending"
        assert JobStatus.PROCESSING.value == "processing"
        assert JobStatus.COMPLETED.value == "completed"
        assert JobStatus.FAILED.value == "failed"

    def test_enum_members(self):
        assert JobStatus.PENDING.name == "PENDING"
        assert JobStatus.PROCESSING.name == "PROCESSING"
        assert JobStatus.COMPLETED.name == "COMPLETED"
        assert JobStatus.FAILED.name == "FAILED"


class TestJobConfiguration:
    """Tests for JobConfiguration model."""

    def test_default_num_speakers(self):
        config = JobConfiguration(asr_model="test", language="en")
        assert config.num_speakers == 2

    def test_custom_num_speakers(self):
        config = JobConfiguration(asr_model="test", language="en", num_speakers=3)
        assert config.num_speakers == 3

    def test_num_speakers_validation_minimum(self):
        with pytest.raises(ValueError):
            JobConfiguration(asr_model="test", language="en", num_speakers=0)

    def test_num_speakers_validation_negative(self):
        with pytest.raises(ValueError):
            JobConfiguration(asr_model="test", language="en", num_speakers=-1)

    def test_serialization(self):
        config = JobConfiguration(asr_model="test", language="en", num_speakers=2)
        data = config.model_dump()
        assert data == {"asr_model": "test", "language": "en", "num_speakers": 2}


class TestSegment:
    """Tests for Segment model."""

    def test_valid_segment(self):
        segment = Segment(start=0.0, end=5.0, text="Hello", speaker="SPEAKER_00")
        assert segment.start == 0.0
        assert segment.end == 5.0
        assert segment.text == "Hello"
        assert segment.speaker == "SPEAKER_00"

    def test_end_equals_start(self):
        # end == start is valid (zero-duration segment)
        segment = Segment(start=1.0, end=1.0, text="", speaker="SPEAKER_00")
        assert segment.end == 1.0

    def test_end_less_than_start_raises(self):
        with pytest.raises(ValueError, match="end must be >= start"):
            Segment(start=5.0, end=0.0, text="Hello", speaker="SPEAKER_00")

    def test_end_less_than_start_negative(self):
        with pytest.raises(ValueError, match="end must be >= start"):
            Segment(start=10.0, end=5.0, text="Hello", speaker="SPEAKER_00")

    def test_serialization(self):
        segment = Segment(start=0.0, end=5.0, text="Hello", speaker="SPEAKER_00")
        data = segment.model_dump()
        assert data["start"] == 0.0
        assert data["end"] == 5.0
        assert data["text"] == "Hello"
        assert data["speaker"] == "SPEAKER_00"


class TestTranscript:
    """Tests for Transcript model."""

    def test_empty_transcript(self):
        transcript = Transcript(segments=[])
        assert transcript.segments == []

    def test_transcript_with_segments(self):
        segments = [
            Segment(start=0.0, end=2.0, text="Hello", speaker="SPEAKER_00"),
            Segment(start=2.0, end=4.0, text="World", speaker="SPEAKER_01"),
        ]
        transcript = Transcript(segments=segments)
        assert len(transcript.segments) == 2
        assert transcript.segments[0].text == "Hello"
        assert transcript.segments[1].speaker == "SPEAKER_01"

    def test_serialization(self):
        segments = [Segment(start=0.0, end=2.0, text="Hi", speaker="SPEAKER_00")]
        transcript = Transcript(segments=segments)
        data = transcript.model_dump()
        assert "segments" in data
        assert len(data["segments"]) == 1
        assert data["segments"][0]["text"] == "Hi"


class TestJob:
    """Tests for Job model."""

    def test_pending_job(self):
        config = JobConfiguration(asr_model="test", language="en")
        job = Job(
            id=JobId("job-1"),
            audio_path=Path("/data/audio/test.wav"),
            config=config,
            status=JobStatus.PENDING,
        )
        assert job.id == JobId("job-1")
        assert job.status == JobStatus.PENDING
        assert job.transcript is None
        assert job.error is None

    def test_completed_job_with_transcript(self):
        config = JobConfiguration(asr_model="test", language="en")
        transcript = Transcript(segments=[])
        job = Job(
            id=JobId("job-2"),
            audio_path=Path("/data/audio/test.wav"),
            config=config,
            status=JobStatus.COMPLETED,
            transcript=transcript,
        )
        assert job.status == JobStatus.COMPLETED
        assert job.transcript == transcript

    def test_failed_job_with_error(self):
        config = JobConfiguration(asr_model="test", language="en")
        job = Job(
            id=JobId("job-3"),
            audio_path=Path("/data/audio/test.wav"),
            config=config,
            status=JobStatus.FAILED,
            error="GPU not available",
        )
        assert job.status == JobStatus.FAILED
        assert job.error == "GPU not available"

    def test_serialization(self):
        config = JobConfiguration(asr_model="test", language="en")
        job = Job(
            id=JobId("job-4"),
            audio_path=Path("/data/audio/test.wav"),
            config=config,
            status=JobStatus.PENDING,
        )
        data = job.model_dump()
        assert data["id"] == "job-4"
        assert str(data["audio_path"]) == "/data/audio/test.wav"
        assert data["status"] == JobStatus.PENDING
        assert data["config"]["asr_model"] == "test"


class TestIntegration:
    """Integration tests across multiple models."""

    def test_full_job_lifecycle(self):
        # Create configuration
        config = JobConfiguration(asr_model="openai/whisper-large-v3", language="en")

        # Create transcript with segments
        transcript = Transcript(
            segments=[
                Segment(start=0.0, end=2.5, text="Hello world", speaker="SPEAKER_00"),
                Segment(start=2.5, end=5.0, text="How are you?", speaker="SPEAKER_01"),
            ]
        )

        # Create job
        job = Job(
            id=JobId("test-job"),
            audio_path=Path("/data/audio/sample.wav"),
            config=config,
            status=JobStatus.COMPLETED,
            transcript=transcript,
        )

        # Verify full structure
        assert job.id == JobId("test-job")
        assert job.config.asr_model == "openai/whisper-large-v3"
        assert job.status == JobStatus.COMPLETED
        assert len(job.transcript.segments) == 2
        assert job.transcript.segments[0].text == "Hello world"

        # Verify JSON serialization roundtrip
        data = job.model_dump()
        assert data["id"] == "test-job"
        assert data["status"] == JobStatus.COMPLETED
        assert len(data["transcript"]["segments"]) == 2
