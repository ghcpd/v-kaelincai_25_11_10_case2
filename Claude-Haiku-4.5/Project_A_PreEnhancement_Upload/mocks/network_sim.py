"""
Network simulation and test helper mocks for Project A (Pre-Enhancement)
"""
import time
import random
import io
from typing import Optional, Callable


class NetworkSimulator:
    """Simulates network conditions: throttling, stalls, timeouts, corruption."""
    
    def __init__(self, profile: str = "normal", speed_mbps: float = 10.0):
        self.profile = profile
        self.speed_mbps = speed_mbps
        self.bytes_per_sec = (speed_mbps * 1024 * 1024) / 8.0
        self.stalls = []
        self.timeout_at_percent = None
        self.malformed_chunk_at_percent = None
        self.bytes_transferred = 0
        self.total_bytes = 0
        self.start_time = None
    
    def set_stalls(self, stalls):
        """Set stall points: [{'at_percent': 25, 'duration_sec': 2}, ...]"""
        self.stalls = stalls
    
    def set_timeout(self, at_percent: int):
        """Simulate timeout at given progress percent."""
        self.timeout_at_percent = at_percent
    
    def set_malformed_chunk(self, at_percent: int):
        """Simulate malformed chunk at given progress percent."""
        self.malformed_chunk_at_percent = at_percent
    
    def simulate_chunk_transfer(self, chunk_size: int, current_progress_percent: float) -> float:
        """
        Simulate transferring a chunk given network profile.
        Returns time taken to transfer in seconds.
        """
        # Check for timeout
        if self.timeout_at_percent is not None and current_progress_percent >= self.timeout_at_percent:
            raise IOError("Network timeout")
        
        # Check for malformed chunk
        if self.malformed_chunk_at_percent is not None and current_progress_percent >= self.malformed_chunk_at_percent:
            raise ValueError("Chunk CRC mismatch")
        
        # Check for stall
        for stall in self.stalls:
            if stall['at_percent'] <= current_progress_percent < stall['at_percent'] + 1:
                time.sleep(stall['duration_sec'])
                return stall['duration_sec']
        
        # Normal transfer: time = chunk_size / bytes_per_sec
        transfer_time = chunk_size / self.bytes_per_sec if self.bytes_per_sec > 0 else 0.01
        time.sleep(transfer_time)
        return transfer_time
    
    def create_test_file(self, size_bytes: int) -> bytes:
        """Generate test file content of given size."""
        # Use predictable pattern for reproducibility
        pattern = b"0123456789"
        chunks = (size_bytes // len(pattern)) + 1
        return (pattern * chunks)[:size_bytes]


class MockStorageBackend:
    """Mock storage backend that simulates file saving without actual disk I/O."""
    
    def __init__(self):
        self.files = {}
        self.metadata = {}
    
    def save_chunk(self, session_id: str, chunk_index: int, chunk_data: bytes) -> bool:
        """Save a chunk of data."""
        if session_id not in self.files:
            self.files[session_id] = {}
        self.files[session_id][chunk_index] = chunk_data
        return True
    
    def get_file_size(self, session_id: str) -> int:
        """Get total size of uploaded file so far."""
        if session_id not in self.files:
            return 0
        return sum(len(chunk) for chunk in self.files[session_id].values())
    
    def finalize_upload(self, session_id: str, filename: str) -> Optional[str]:
        """Finalize upload and return URL."""
        if session_id not in self.files:
            return None
        self.metadata[session_id] = {'filename': filename, 'finalized': True}
        return f"/uploads/{filename}"
    
    def cleanup(self, session_id: str):
        """Clean up after failed upload."""
        if session_id in self.files:
            del self.files[session_id]
        if session_id in self.metadata:
            del self.metadata[session_id]
    
    def clear(self):
        """Clear all stored data."""
        self.files.clear()
        self.metadata.clear()


class ProgressTracker:
    """Track progress events and metrics."""
    
    def __init__(self):
        self.events = []
        self.start_time = None
        self.end_time = None
    
    def record_progress(self, percent: float, bytes_transferred: int, timestamp: Optional[float] = None):
        """Record a progress event."""
        if timestamp is None:
            timestamp = time.time()
        
        self.events.append({
            'timestamp': timestamp,
            'percent': percent,
            'bytes_transferred': bytes_transferred
        })
    
    def record_complete(self, status: str, error: Optional[str] = None, timestamp: Optional[float] = None):
        """Record upload completion."""
        if timestamp is None:
            timestamp = time.time()
        
        self.events.append({
            'timestamp': timestamp,
            'type': 'complete',
            'status': status,
            'error': error
        })
        self.end_time = timestamp
    
    def start(self):
        """Mark start time."""
        self.start_time = time.time()
    
    def get_duration(self) -> float:
        """Get total upload duration in seconds."""
        if not self.start_time or not self.end_time:
            return 0
        return self.end_time - self.start_time
    
    def is_monotonic(self) -> bool:
        """Check if progress values are strictly monotonic."""
        prev_percent = -1
        for event in self.events:
            if 'percent' in event:
                if event['percent'] < prev_percent:
                    return False
                prev_percent = event['percent']
        return True
    
    def get_metrics(self) -> dict:
        """Get aggregated metrics."""
        if not self.events:
            return {}
        
        progress_events = [e for e in self.events if 'percent' in e]
        if not progress_events:
            return {}
        
        max_percent = max(e['percent'] for e in progress_events)
        final_event = self.events[-1]
        
        return {
            'total_events': len(self.events),
            'progress_events': len(progress_events),
            'max_percent': max_percent,
            'is_monotonic': self.is_monotonic(),
            'duration_sec': self.get_duration(),
            'final_status': final_event.get('status'),
            'final_error': final_event.get('error')
        }
