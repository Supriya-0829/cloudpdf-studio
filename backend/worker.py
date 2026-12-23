"""Background worker pool consuming PDF render jobs from the queue."""

from __future__ import annotations

import logging
import threading
import time
from typing import Dict, List

from backend.pdf_engine import render_pdf
from backend.queue import JobQueue
from backend.storage import CloudObjectStorage

logger = logging.getLogger("cloudpdf.worker")


class WorkerPool:
    """Thread pool simulating scalable cloud PDF rendering workers."""

    def __init__(self, queue: JobQueue, storage: CloudObjectStorage, concurrency: int = 3) -> None:
        self.queue = queue
        self.storage = storage
        self.concurrency = max(1, concurrency)
        self._stop_event = threading.Event()
        self._threads: List[threading.Thread] = []
        self._processed_count = 0
        self._lock = threading.Lock()
        self._started_at: float | None = None

    def start(self) -> None:
        if self._threads:
            return
        self._stop_event.clear()
        self._started_at = time.time()
        for idx in range(self.concurrency):
            t = threading.Thread(target=self._run_loop, name=f"pdf-worker-{idx + 1}", daemon=True)
            t.start()
            self._threads.append(t)
        logger.info("Started %d PDF worker threads", self.concurrency)

    def stop(self, timeout: float = 3.0) -> None:
        self._stop_event.set()
        for t in self._threads:
            t.join(timeout=timeout)
        self._threads.clear()

    def process_one(self) -> bool:
        job = self.queue.claim_next()
        if job is None:
            return False

        start = time.perf_counter()
        try:
            result = render_pdf(job.template, job.payload)
            object_key = f"{job.user_id}/{job.template}/{job.job_id}.pdf"
            stored = self.storage.put_object(
                key=object_key,
                data=result.pdf_bytes,
                content_type="application/pdf",
                metadata={
                    "user_id": job.user_id,
                    "template": job.template,
                    "job_id": job.job_id,
                    "title": job.title,
                },
            )
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            self.queue.mark_completed(
                job_id=job.job_id,
                object_key=stored.key,
                etag=stored.etag,
                page_count=result.page_count,
                size_bytes=stored.size_bytes,
                render_ms=elapsed_ms,
            )
            with self._lock:
                self._processed_count += 1
        except Exception as exc:  # pragma: no cover - defensive runtime guard
            logger.exception("Job %s failed on attempt %d", job.job_id, job.attempts)
            self.queue.mark_failed(job, str(exc))
        return True

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            did_work = self.process_one()
            if not did_work:
                self._stop_event.wait(0.25)

    def health(self) -> Dict[str, object]:
        alive = sum(1 for t in self._threads if t.is_alive())
        uptime = int(time.time() - self._started_at) if self._started_at else 0
        with self._lock:
            processed = self._processed_count
        return {
            "active_workers": alive,
            "configured_concurrency": self.concurrency,
            "processed_this_session": processed,
            "uptime_seconds": uptime,
            "status": "running" if alive > 0 else "stopped",
        }
