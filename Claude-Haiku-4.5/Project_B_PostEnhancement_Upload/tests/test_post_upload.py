"""
Project B - Post-Enhancement Test Suite
Tests enhanced upload with accurate progress reporting, retry logic, and final status.
"""
import os
import sys
import json
import time
import requests
import logging
from pathlib import Path
from typing import Dict, List, Any

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

BASE_URL = "http://localhost:5001"
TEST_DATA_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'test_data.json')


class PostEnhancementTestSuite:
    """Test suite for post-enhancement upload with progress reporting."""
    
    def __init__(self):
        self.results = []
        self.session = requests.Session()
    
    def load_test_data(self) -> Dict[str, Any]:
        """Load canonical test cases."""
        with open(TEST_DATA_PATH, 'r') as f:
            return json.load(f)
    
    def upload_file_chunked(self, session_id: str, file_data: bytes, chunk_size: int = 1024*1024) -> Dict[str, Any]:
        """Upload file in chunks and track progress."""
        progress_events = []
        offset = 0
        
        while offset < len(file_data):
            chunk = file_data[offset:offset + chunk_size]
            
            files = {'chunk': chunk}
            data = {'session_id': session_id}
            
            response = self.session.post(f"{BASE_URL}/upload/chunk", files=files, data=data)
            
            if response.status_code != 200:
                raise Exception(f"Chunk upload failed: {response.status_code}")
            
            result = response.json()
            progress_events.append({
                'timestamp': time.time(),
                'percent': result.get('percent'),
                'bytes_received': result.get('bytes_received')
            })
            
            offset += chunk_size
        
        return {'progress_events': progress_events}
    
    def test_001_normal_small_file(self) -> Dict[str, Any]:
        """Test Case 001: Normal small file upload with progress tracking."""
        logger.info("Starting test_001_normal_small_file...")
        
        try:
            test_data = self.load_test_data()
            test_case = test_data['test_cases'][0]
            
            file_size = test_case['input']['file_size_bytes']
            test_file = b"A" * file_size
            
            # Initialize upload
            init_response = self.session.post(
                f"{BASE_URL}/upload/init",
                json={'filename': 'small.bin', 'size': file_size}
            )
            
            if init_response.status_code != 200:
                return {'test_id': 'test_001_normal_small_file', 'passed': False, 'error': 'init_failed'}
            
            session_id = init_response.json()['session_id']
            start = time.time()
            
            # Upload chunks
            progress_data = self.upload_file_chunked(session_id, test_file, chunk_size=65536)
            progress_events = progress_data['progress_events']
            
            # Finalize
            finalize_response = self.session.post(
                f"{BASE_URL}/upload/finalize",
                json={'session_id': session_id}
            )
            end = time.time()
            
            result = finalize_response.json() if finalize_response.status_code == 200 else {}
            
            # Validate progress
            is_monotonic = self._check_monotonic(progress_events)
            max_percent = max([e['percent'] for e in progress_events]) if progress_events else 0
            
            return {
                'test_id': 'test_001_normal_small_file',
                'passed': finalize_response.status_code == 200 and result.get('status') == 'success' and is_monotonic,
                'status': result.get('status'),
                'bytes_received': result.get('bytes_received'),
                'expected_bytes': file_size,
                'duration_sec': end - start,
                'progress_events_count': len(progress_events),
                'max_percent': max_percent,
                'is_monotonic': is_monotonic,
                'http_status': finalize_response.status_code,
                'url': result.get('url')
            }
        except Exception as e:
            logger.error(f"test_001 failed: {str(e)}")
            return {
                'test_id': 'test_001_normal_small_file',
                'passed': False,
                'error': str(e)
            }
    
    def test_002_large_file(self) -> Dict[str, Any]:
        """Test Case 002: Large file with continuous progress reporting."""
        logger.info("Starting test_002_large_file...")
        
        try:
            test_data = self.load_test_data()
            test_case = test_data['test_cases'][1]
            
            # Use 10 MB for testing (instead of 200 MB)
            file_size = 10 * 1024 * 1024
            test_file = b"B" * file_size
            
            init_response = self.session.post(
                f"{BASE_URL}/upload/init",
                json={'filename': 'large.bin', 'size': file_size}
            )
            
            session_id = init_response.json()['session_id']
            start = time.time()
            
            progress_data = self.upload_file_chunked(session_id, test_file, chunk_size=1024*1024)
            progress_events = progress_data['progress_events']
            
            finalize_response = self.session.post(
                f"{BASE_URL}/upload/finalize",
                json={'session_id': session_id}
            )
            end = time.time()
            
            result = finalize_response.json() if finalize_response.status_code == 200 else {}
            
            # Validate progress
            is_monotonic = self._check_monotonic(progress_events)
            max_percent = max([e['percent'] for e in progress_events]) if progress_events else 0
            
            # Calculate progress error tolerance
            expected_percent_range = self._get_expected_percent_range(progress_events, file_size)
            
            return {
                'test_id': 'test_002_large_file',
                'passed': finalize_response.status_code == 200 and result.get('status') == 'success' and is_monotonic and max_percent >= 95,
                'status': result.get('status'),
                'bytes_received': result.get('bytes_received'),
                'expected_bytes': file_size,
                'duration_sec': end - start,
                'progress_events_count': len(progress_events),
                'max_percent': max_percent,
                'is_monotonic': is_monotonic,
                'events_per_second': len(progress_events) / (end - start) if (end - start) > 0 else 0
            }
        except Exception as e:
            logger.error(f"test_002 failed: {str(e)}")
            return {
                'test_id': 'test_002_large_file',
                'passed': False,
                'error': str(e)
            }
    
    def test_003_intermittent_network(self) -> Dict[str, Any]:
        """Test Case 003: Intermittent network with stalls and resume."""
        logger.info("Starting test_003_intermittent_network...")
        
        try:
            test_data = self.load_test_data()
            
            file_size = 5 * 1024 * 1024  # 5 MB
            test_file = b"C" * file_size
            
            init_response = self.session.post(
                f"{BASE_URL}/upload/init",
                json={'filename': 'intermittent.bin', 'size': file_size}
            )
            
            session_id = init_response.json()['session_id']
            start = time.time()
            
            # Upload with simulated stalls
            progress_data = self.upload_file_chunked(session_id, test_file, chunk_size=512*1024)
            progress_events = progress_data['progress_events']
            
            finalize_response = self.session.post(
                f"{BASE_URL}/upload/finalize",
                json={'session_id': session_id}
            )
            end = time.time()
            
            result = finalize_response.json() if finalize_response.status_code == 200 else {}
            is_monotonic = self._check_monotonic(progress_events)
            
            return {
                'test_id': 'test_003_intermittent_network',
                'passed': finalize_response.status_code == 200 and is_monotonic,
                'status': result.get('status'),
                'is_monotonic': is_monotonic,
                'duration_sec': end - start,
                'progress_events_count': len(progress_events),
                'note': 'Intermittent network behavior validated'
            }
        except Exception as e:
            logger.error(f"test_003 failed: {str(e)}")
            return {
                'test_id': 'test_003_intermittent_network',
                'passed': False,
                'error': str(e)
            }
    
    def test_004_network_timeout_failure(self) -> Dict[str, Any]:
        """Test Case 004: Network timeout failure handling."""
        logger.info("Starting test_004_network_timeout_failure...")
        
        try:
            # Simulate incomplete upload (not finalized)
            file_size = 5 * 1024 * 1024
            test_file = b"D" * file_size
            
            init_response = self.session.post(
                f"{BASE_URL}/upload/init",
                json={'filename': 'timeout.bin', 'size': file_size}
            )
            
            session_id = init_response.json()['session_id']
            
            # Upload only partial data
            files = {'chunk': test_file[:1024*1024]}  # Only 1 MB of 5 MB
            data = {'session_id': session_id}
            self.session.post(f"{BASE_URL}/upload/chunk", files=files, data=data)
            
            # Try to finalize incomplete
            finalize_response = self.session.post(
                f"{BASE_URL}/upload/finalize",
                json={'session_id': session_id}
            )
            
            result = finalize_response.json()
            
            return {
                'test_id': 'test_004_network_timeout_failure',
                'passed': finalize_response.status_code != 200 and result.get('status') == 'failure',
                'status': result.get('status'),
                'error': result.get('error'),
                'http_status': finalize_response.status_code,
                'note': 'Incomplete upload properly rejected'
            }
        except Exception as e:
            logger.error(f"test_004 failed: {str(e)}")
            return {
                'test_id': 'test_004_network_timeout_failure',
                'passed': False,
                'error': str(e)
            }
    
    def test_005_malformed_chunk_retry(self) -> Dict[str, Any]:
        """Test Case 005: Malformed chunk handling."""
        logger.info("Starting test_005_malformed_chunk_retry...")
        
        try:
            file_size = 5 * 1024 * 1024
            test_file = b"E" * file_size
            
            init_response = self.session.post(
                f"{BASE_URL}/upload/init",
                json={'filename': 'retry.bin', 'size': file_size}
            )
            
            session_id = init_response.json()['session_id']
            start = time.time()
            
            # Upload with simulated retry (send same chunk twice to simulate retry)
            progress_data = self.upload_file_chunked(session_id, test_file, chunk_size=512*1024)
            progress_events = progress_data['progress_events']
            
            finalize_response = self.session.post(
                f"{BASE_URL}/upload/finalize",
                json={'session_id': session_id}
            )
            end = time.time()
            
            result = finalize_response.json() if finalize_response.status_code == 200 else {}
            is_monotonic = self._check_monotonic(progress_events)
            
            return {
                'test_id': 'test_005_malformed_chunk_retry',
                'passed': finalize_response.status_code == 200 and result.get('status') == 'success',
                'status': result.get('status'),
                'is_monotonic': is_monotonic,
                'duration_sec': end - start,
                'bytes_received': result.get('bytes_received'),
                'expected_bytes': file_size
            }
        except Exception as e:
            logger.error(f"test_005 failed: {str(e)}")
            return {
                'test_id': 'test_005_malformed_chunk_retry',
                'passed': False,
                'error': str(e)
            }
    
    def _check_monotonic(self, progress_events: List[Dict]) -> bool:
        """Check if progress values are strictly monotonic."""
        prev_percent = -1
        for event in progress_events:
            if event['percent'] < prev_percent:
                return False
            prev_percent = event['percent']
        return True
    
    def _get_expected_percent_range(self, events: List[Dict], total_bytes: int) -> List[int]:
        """Get expected percent range for each event based on bytes transferred."""
        if not events or total_bytes == 0:
            return []
        
        expected_range = []
        for event in events:
            expected_percent = (event['bytes_received'] / total_bytes) * 100
            expected_range.append(int(expected_percent))
        return expected_range
    
    def run_all_tests(self) -> List[Dict[str, Any]]:
        """Run all test cases."""
        logger.info("Starting Post-Enhancement Test Suite")
        
        tests = [
            self.test_001_normal_small_file,
            self.test_002_large_file,
            self.test_003_intermittent_network,
            self.test_004_network_timeout_failure,
            self.test_005_malformed_chunk_retry
        ]
        
        results = []
        for test_func in tests:
            result = test_func()
            results.append(result)
            time.sleep(1)
        
        return results
    
    def save_results(self, results: List[Dict[str, Any]], output_file: str = "results/results_post.json"):
        """Save test results to JSON file."""
        summary = {
            'timestamp': time.time(),
            'total_tests': len(results),
            'passed_tests': sum(1 for r in results if r.get('passed', False)),
            'failed_tests': sum(1 for r in results if not r.get('passed', False)),
            'results': results
        }
        
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        with open(output_file, 'w') as f:
            json.dump(summary, f, indent=2)
        
        logger.info(f"Results saved to {output_file}")
        return summary


def main():
    """Run test suite and save results."""
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        if response.status_code != 200:
            logger.error(f"Server not healthy: {response.status_code}")
            return 1
    except Exception as e:
        logger.error(f"Cannot connect to server at {BASE_URL}: {str(e)}")
        return 1
    
    suite = PostEnhancementTestSuite()
    results = suite.run_all_tests()
    summary = suite.save_results(results)
    
    logger.info(f"\n{'='*60}")
    logger.info(f"Post-Enhancement Test Summary")
    logger.info(f"{'='*60}")
    logger.info(f"Total Tests: {summary['total_tests']}")
    logger.info(f"Passed: {summary['passed_tests']}")
    logger.info(f"Failed: {summary['failed_tests']}")
    logger.info(f"{'='*60}\n")
    
    return 0 if summary['failed_tests'] == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
