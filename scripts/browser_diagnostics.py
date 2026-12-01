"""Bounded, privacy-safe diagnostics for owned headless browser processes."""
from contextlib import contextmanager
import json
import subprocess
import threading
import time

# Count stderr chunks, not individual messages. Never retain or emit raw output.
MARKERS = {
    "sandbox": (b"sandbox",),
    "gpu": (b"gpu", b"gl_context"),
    "memory": (b"out of memory", b"oom", b"allocation failed"),
    "network": (b"network", b"connection refused", b"ssl", b"dns"),
    "profile": (b"profile", b"user data dir", b"singleton"),
    "devtools": (b"devtools",),
    "fatal": (b"fatal", b"crash", b"segmentation fault"),
    "error": (b"error",),
}


def drain(stream, stats):
    try:
        while chunk := stream.readline(4096):
            stats["stderr_bytes"] += len(chunk)
            stats["stderr_chunks"] += 1
            lower = chunk.lower()
            for name, markers in MARKERS.items():
                if any(marker in lower for marker in markers):
                    stats["stderr_categories"][name] += 1
    except (OSError, ValueError):
        stats["stderr_read_failed"] = True
    finally:
        stream.close()


@contextmanager
def browser_process(command, label):
    start = time.monotonic()
    stats = {"event": "browser_check", "check": label,
             "stderr_bytes": 0, "stderr_chunks": 0,
             "stderr_categories": dict.fromkeys(MARKERS, 0),
             "stderr_read_failed": False}
    proc = reader = None
    failed = None
    try:
        proc = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        reader = threading.Thread(target=drain, args=(proc.stderr, stats), daemon=True)
        reader.start()
        yield proc
    except BaseException as exc:
        failed = type(exc).__name__
        raise
    finally:
        try:
            if proc is not None and proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=8)
        except (OSError, subprocess.SubprocessError) as exc:
            stats["cleanup_error"] = type(exc).__name__
            if failed is None:
                raise
        finally:
            if reader is not None and reader.ident is not None:
                reader.join(timeout=2)
            elif proc is not None and proc.stderr is not None:
                proc.stderr.close()
            complete = reader is not None and reader.ident is not None and not reader.is_alive()
            stats.update(duration_ms=round((time.monotonic() - start) * 1000),
                         failure_type=failed, returncode=proc.poll() if proc is not None else None,
                         stderr_complete=complete)
            # Snapshot counters; an inherited pipe may still be open in a child.
            stats["stderr_categories"] = dict(stats["stderr_categories"])
            print(json.dumps(stats, sort_keys=True), flush=True)
            if failed is None and proc is not None and not complete:
                raise RuntimeError("Browser diagnostic pipe did not close")
