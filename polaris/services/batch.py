import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger("polaris.services.batch")

class BatchState:
    def __init__(self, batch_id: str, total: int):
        self.batch_id = batch_id
        self.total = total
        self.status = "processing"  # processing, completed, failed
        self.created_at = datetime.now()
        self.completed_at: Optional[datetime] = None
        self.resumes: Dict[str, Dict[str, Any]] = {}
        self.speed_seconds = 0.0

    def add_resume(self, filename: str):
        self.resumes[filename] = {
            "filename": filename,
            "status": "queued",
            "result": None,
            "error": None,
            "retry_count": 0
        }

    def update_resume(self, filename: str, status: str, result: Optional[Any] = None, error: Optional[str] = None):
        if filename in self.resumes:
            self.resumes[filename]["status"] = status
            if result is not None:
                self.resumes[filename]["result"] = result
            if error is not None:
                self.resumes[filename]["error"] = error
            self._update_progress()

    def _update_progress(self):
        # Calculate overall status
        statuses = [r["status"] for r in self.resumes.values()]
        
        # If all are completed or failed
        all_done = all(s in ["completed", "failed"] for s in statuses)
        if all_done and self.status == "processing":
            self.status = "completed"
            self.completed_at = datetime.now()
            self.speed_seconds = round((self.completed_at - self.created_at).total_seconds(), 2)

    def to_dict(self) -> Dict[str, Any]:
        duration = 0.0
        if self.completed_at:
            duration = self.speed_seconds
        else:
            duration = round((datetime.now() - self.created_at).total_seconds(), 2)

        completed_count = sum(1 for r in self.resumes.values() if r["status"] == "completed")
        failed_count = sum(1 for r in self.resumes.values() if r["status"] == "failed")
        processing_count = sum(1 for r in self.resumes.values() if r["status"] == "processing")
        queued_count = sum(1 for r in self.resumes.values() if r["status"] == "queued")

        return {
            "batch_id": self.batch_id,
            "status": self.status,
            "total": self.total,
            "completed_count": completed_count,
            "failed_count": failed_count,
            "processing_count": processing_count,
            "queued_count": queued_count,
            "speed_seconds": duration,
            "resumes": list(self.resumes.values()),
            "created_at": self.created_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None
        }

class BatchManager:
    def __init__(self):
        self.batches: Dict[str, BatchState] = {}

    def create_batch(self, total: int) -> str:
        batch_id = str(uuid.uuid4())
        self.batches[batch_id] = BatchState(batch_id, total)
        return batch_id

    def get_batch(self, batch_id: str) -> Optional[BatchState]:
        return self.batches.get(batch_id)

# Singleton global instance
batch_manager = BatchManager()
