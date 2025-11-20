"""
Performance Testing Script for Warehouse Inventory System

Compares response times between:
- unselected architecture (microservices)
- selected architecture (layered)

Usage:
    python performance_test.py --architecture unselected
    python performance_test.py --architecture selected
    python performance_test.py --compare
"""

import argparse
import json
import statistics
import time
from collections import defaultdict
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple
import requests


@dataclass
class TestResult:
    """Results for a single test endpoint."""
    endpoint: str
    method: str
    iterations: int
    times: List[float]
    mean: float
    median: float
    min: float
    max: float
    std_dev: float
    p50: float
    p75: float
    p90: float
    p95: float
    p99: float
    success_count: int
    error_count: int
    errors: List[str]


@dataclass
class ArchitectureResults:
    """Results for an entire architecture."""
    architecture: str
    base_url: str
    test_results: List[TestResult]
    total_time: float


class PerformanceTester:
    """Performance testing client for both architectures."""
    
    def __init__(self, base_url: str, architecture: str, timeout: float = 10.0):
        self.base_url = base_url.rstrip("/")
        self.architecture = architecture
        self.timeout = timeout
        self.session = requests.Session()
    
    def make_request(self, method: str, endpoint: str, **kwargs) -> Tuple[float, bool, Optional[str]]:
        """
        Make an HTTP request and measure time.
        
        Returns:
            (response_time_ms, success, error_message)
        """
        url = f"{self.base_url}{endpoint}"
        start_time = time.perf_counter()
        
        try:
            response = self.session.request(
                method=method,
                url=url,
                timeout=self.timeout,
                **kwargs
            )
            elapsed = (time.perf_counter() - start_time) * 1000  # Convert to milliseconds
            
            # Consider 2xx and 3xx as success
            success = 200 <= response.status_code < 400
            error_msg = None if success else f"HTTP {response.status_code}: {response.text[:100]}"
            
            return elapsed, success, error_msg
        except requests.exceptions.RequestException as e:
            elapsed = (time.perf_counter() - start_time) * 1000
            return elapsed, False, str(e)
    
    def test_endpoint(
        self,
        endpoint: str,
        method: str = "GET",
        iterations: int = 100,
        **request_kwargs
    ) -> TestResult:
        """Test a single endpoint multiple times."""
        print(f"  Testing {method} {endpoint} ({iterations} iterations)...", end=" ", flush=True)
        
        times = []
        errors = []
        success_count = 0
        error_count = 0
        
        for i in range(iterations):
            response_time, success, error_msg = self.make_request(method, endpoint, **request_kwargs)
            times.append(response_time)
            
            if success:
                success_count += 1
            else:
                error_count += 1
                if error_msg and error_msg not in errors:
                    errors.append(error_msg)
        
        # Calculate statistics
        if times:
            mean = statistics.mean(times)
            median = statistics.median(times)
            min_time = min(times)
            max_time = max(times)
            std_dev = statistics.stdev(times) if len(times) > 1 else 0.0
            
            # Calculate percentiles
            sorted_times = sorted(times)
            p50 = sorted_times[int(len(sorted_times) * 0.50)]
            p75 = sorted_times[int(len(sorted_times) * 0.75)]
            p90 = sorted_times[int(len(sorted_times) * 0.90)]
            p95 = sorted_times[int(len(sorted_times) * 0.95)]
            p99 = sorted_times[int(len(sorted_times) * 0.99)]
        else:
            mean = median = min_time = max_time = std_dev = 0.0
            p50 = p75 = p90 = p95 = p99 = 0.0
        
        result = TestResult(
            endpoint=endpoint,
            method=method,
            iterations=iterations,
            times=times,
            mean=mean,
            median=median,
            min=min_time,
            max=max_time,
            std_dev=std_dev,
            p50=p50,
            p75=p75,
            p90=p90,
            p95=p95,
            p99=p99,
            success_count=success_count,
            error_count=error_count,
            errors=errors[:5]  # Limit to 5 error messages
        )
        
        print(f"✓ (avg: {mean:.2f}ms, median: {median:.2f}ms)")
        return result


def get_unselected_endpoints() -> List[Tuple[str, str, dict]]:
    """Get test endpoints for unselected architecture (via Presentation Service)."""
    return [
        # Simple GET requests
        ("/inventory", "GET", {}),
        ("/auth/users", "GET", {}),
        ("/notifications", "GET", {}),
        ("/inventory/alerts", "GET", {}),
        ("/reports/dashboard", "GET", {}),
        # Note: POST endpoints would require valid data, so we'll skip them for now
        # or add them as optional tests
    ]


def get_selected_endpoints() -> List[Tuple[str, str, dict]]:
    """Get test endpoints for selected architecture (via Logic Interface)."""
    return [
        # Simple GET requests
        ("/inventory", "GET", {}),
        ("/users", "GET", {}),
        ("/notifications", "GET", {}),
        ("/inventory/alerts", "GET", {}),
        ("/reports/dashboard", "GET", {}),
    ]


def test_architecture(architecture: str, iterations: int = 100, warmup: int = 5) -> ArchitectureResults:
    """Test a single architecture."""
    print(f"\n{'='*60}")
    print(f"Testing {architecture.upper()} Architecture")
    print(f"{'='*60}\n")
    
    # Configure based on architecture
    if architecture == "unselected":
        base_url = "http://localhost:8002"  # Orchestrating Service
        endpoints = get_unselected_endpoints()
        health_endpoint = "/health"
    elif architecture == "selected":
        base_url = "http://localhost:9001"  # Logic Interface
        endpoints = get_selected_endpoints()
        health_endpoint = "/health"
    else:
        raise ValueError(f"Unknown architecture: {architecture}")
    
    # Check if service is running
    print(f"Checking if service is running at {base_url}...")
    tester = PerformanceTester(base_url, architecture)
    response_time, success, error = tester.make_request("GET", health_endpoint)
    
    if not success:
        print(f"⚠️  Warning: Health check failed ({error})")
        print("  Continuing anyway, but results may be inaccurate.\n")
    else:
        print(f"✓ Service is running (health check: {response_time:.2f}ms)\n")
    test_results = []
    
    total_start = time.perf_counter()
    
    # Warmup requests (to avoid cold start penalties)
    if warmup > 0:
        print(f"Warming up ({warmup} requests per endpoint)...")
        for endpoint, method, kwargs in endpoints:
            for _ in range(warmup):
                tester.make_request(method, endpoint, **kwargs)
        print("Warmup complete.\n")
    
    # Test each endpoint
    for endpoint, method, kwargs in endpoints:
        result = tester.test_endpoint(endpoint, method, iterations, **kwargs)
        test_results.append(result)
    
    total_time = (time.perf_counter() - total_start) * 1000
    
    return ArchitectureResults(
        architecture=architecture,
        base_url=base_url,
        test_results=test_results,
        total_time=total_time
    )


def print_results(results: ArchitectureResults):
    """Print formatted results for an architecture."""
    print(f"\n{'='*60}")
    print(f"{results.architecture.upper()} Architecture Results")
    print(f"{'='*60}\n")
    
    print(f"Base URL: {results.base_url}")
    print(f"Total Test Time: {results.total_time:.2f}ms\n")
    
    print(f"{'Endpoint':<30} {'Method':<8} {'Mean':<10} {'Median':<10} {'Min':<10} {'Max':<10} {'P95':<10} {'Success':<10}")
    print("-" * 110)
    
    for result in results.test_results:
        print(
            f"{result.endpoint:<30} "
            f"{result.method:<8} "
            f"{result.mean:<10.2f} "
            f"{result.median:<10.2f} "
            f"{result.min:<10.2f} "
            f"{result.max:<10.2f} "
            f"{result.p95:<10.2f} "
            f"{result.success_count}/{result.iterations}"
        )
    
    if any(r.error_count > 0 for r in results.test_results):
        print("\nErrors:")
        for result in results.test_results:
            if result.error_count > 0:
                print(f"  {result.endpoint}: {result.error_count} errors")
                for error in result.errors:
                    print(f"    - {error}")


def compare_results(unselected_results: ArchitectureResults, selected_results: ArchitectureResults):
    """Compare results from both architectures."""
    print(f"\n{'='*60}")
    print("PERFORMANCE COMPARISON")
    print(f"{'='*60}\n")
    
    # Create a mapping of endpoints (they might have different paths)
    endpoint_map = {
        "/inventory": ("/inventory", "/inventory"),
        "/users": ("/auth/users", "/users"),
        "/notifications": ("/notifications", "/notifications"),
        "/inventory/alerts": ("/inventory/alerts", "/inventory/alerts"),
        "/reports/dashboard": ("/reports/dashboard", "/reports/dashboard"),
    }
    
    print(f"{'Endpoint':<30} {'unselected (ms)':<20} {'selected (ms)':<20} {'Difference':<15} {'Winner':<10}")
    print("-" * 95)
    
    for key, (unsel_endpoint, sel_endpoint) in endpoint_map.items():
        unsel_result = next((r for r in unselected_results.test_results if r.endpoint == unsel_endpoint), None)
        sel_result = next((r for r in selected_results.test_results if r.endpoint == sel_endpoint), None)
        
        if unsel_result and sel_result:
            unsel_mean = unsel_result.mean
            sel_mean = sel_result.mean
            
            if unsel_mean > 0 and sel_mean > 0:
                diff = unsel_mean - sel_mean
                diff_pct = (diff / sel_mean) * 100 if sel_mean > 0 else 0
                winner = "selected" if sel_mean < unsel_mean else "unselected"
                
                print(
                    f"{key:<30} "
                    f"{unsel_mean:<20.2f} "
                    f"{sel_mean:<20.2f} "
                    f"{diff:+.2f} ({diff_pct:+.1f}%)".ljust(15) + " "
                    f"{winner:<10}"
                )
            else:
                print(f"{key:<30} {'N/A':<20} {'N/A':<20} {'N/A':<15} {'N/A':<10}")
    
    # Overall comparison
    unsel_total = sum(r.mean for r in unselected_results.test_results)
    sel_total = sum(r.mean for r in selected_results.test_results)
    
    print("\n" + "-" * 95)
    print(f"{'TOTAL (sum of means)':<30} {unsel_total:<20.2f} {sel_total:<20.2f} ", end="")
    if unsel_total > 0 and sel_total > 0:
        diff = unsel_total - sel_total
        diff_pct = (diff / sel_total) * 100 if sel_total > 0 else 0
        winner = "selected" if sel_total < unsel_total else "unselected"
        print(f"{diff:+.2f} ({diff_pct:+.1f}%)".ljust(15) + f" {winner:<10}")
    else:
        print("N/A")


def save_results(results: ArchitectureResults, filename: str):
    """Save results to JSON file."""
    data = {
        "architecture": results.architecture,
        "base_url": results.base_url,
        "total_time_ms": results.total_time,
        "test_results": [asdict(result) for result in results.test_results]
    }
    
    with open(filename, 'w') as f:
        json.dump(data, f, indent=2)
    
    print(f"\nResults saved to {filename}")


def main():
    parser = argparse.ArgumentParser(description="Performance testing for Warehouse Inventory System")
    parser.add_argument(
        "--architecture",
        choices=["unselected", "selected"],
        help="Architecture to test"
    )
    parser.add_argument(
        "--compare",
        action="store_true",
        help="Test both architectures and compare"
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=100,
        help="Number of iterations per endpoint (default: 100)"
    )
    parser.add_argument(
        "--warmup",
        type=int,
        default=5,
        help="Number of warmup requests per endpoint (default: 5)"
    )
    parser.add_argument(
        "--save",
        action="store_true",
        help="Save results to JSON files"
    )
    
    args = parser.parse_args()
    
    if args.compare:
        # Test both architectures
        unselected_results = test_architecture("unselected", args.iterations, args.warmup)
        selected_results = test_architecture("selected", args.iterations, args.warmup)
        
        print_results(unselected_results)
        print_results(selected_results)
        compare_results(unselected_results, selected_results)
        
        if args.save:
            save_results(unselected_results, "unselected_results.json")
            save_results(selected_results, "selected_results.json")
    elif args.architecture:
        # Test single architecture
        results = test_architecture(args.architecture, args.iterations, args.warmup)
        print_results(results)
        
        if args.save:
            filename = f"{args.architecture}_results.json"
            save_results(results, filename)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()

