#!/usr/bin/env python3
"""Test script to verify API functionality."""
import requests
import sys
from datetime import datetime, timedelta


def test_health():
    """Test health endpoint."""
    print("Testing /health endpoint...")
    try:
        response = requests.get("http://localhost:8000/health", timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Health check passed")
            print(f"  Status: {data['status']}")
            print(f"  Database: {data['database']}")
            print(f"  Total Fills: {data['totalFills']}")
            return True
        else:
            print(f"✗ Health check failed with status {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Health check failed: {e}")
        return False


def test_root():
    """Test root endpoint."""
    print("\nTesting / endpoint...")
    try:
        response = requests.get("http://localhost:8000/", timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Root endpoint passed")
            print(f"  API: {data['name']}")
            print(f"  Version: {data['version']}")
            return True
        else:
            print(f"✗ Root endpoint failed with status {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Root endpoint failed: {e}")
        return False


def test_sync_status():
    """Test sync status endpoint."""
    print("\nTesting /sync/status endpoint...")
    try:
        response = requests.get("http://localhost:8000/sync/status", timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Sync status endpoint passed")
            print(f"  Status: {data.get('status', 'unknown')}")
            if data.get('lastSyncTime'):
                print(f"  Last Sync: {data['lastSyncTime']}")
            return True
        else:
            print(f"✗ Sync status failed with status {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Sync status failed: {e}")
        return False


def test_user_query(user_address):
    """Test user TWAP query."""
    print(f"\nTesting /twaps/{user_address} endpoint...")
    try:
        response = requests.get(
            f"http://localhost:8000/twaps/{user_address}",
            params={"limit": 10},
            timeout=10
        )
        if response.status_code == 200:
            data = response.json()
            print(f"✓ User query passed")
            print(f"  Found {len(data)} fills (limited to 10)")
            if data:
                print(f"  Sample fill: TWAP {data[0]['twapId']}, {data[0]['coin']}")
            return True
        elif response.status_code == 404:
            print(f"✓ User query endpoint works (no data found for this address)")
            return True
        else:
            print(f"✗ User query failed with status {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ User query failed: {e}")
        return False


def test_grouped_query(user_address):
    """Test grouped TWAP query."""
    print(f"\nTesting /twaps/{user_address}/grouped endpoint...")
    try:
        response = requests.get(
            f"http://localhost:8000/twaps/{user_address}/grouped",
            timeout=10
        )
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Grouped query passed")
            print(f"  Found {len(data)} unique TWAPs")
            if data:
                print(f"  Sample TWAP: ID {data[0]['twapId']}, {data[0]['totalFills']} fills")
            return True
        elif response.status_code == 404:
            print(f"✓ Grouped query endpoint works (no data found for this address)")
            return True
        else:
            print(f"✗ Grouped query failed with status {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Grouped query failed: {e}")
        return False


def test_stats_query(user_address):
    """Test stats query."""
    print(f"\nTesting /twaps/{user_address}/stats endpoint...")
    try:
        response = requests.get(
            f"http://localhost:8000/twaps/{user_address}/stats",
            timeout=10
        )
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Stats query passed")
            print(f"  Total TWAPs: {data['totalTwaps']}")
            print(f"  Total Fills: {data['totalFills']}")
            print(f"  Total Volume: ${data['totalVolume']}")
            print(f"  Coins: {', '.join(data['coins']) if data['coins'] else 'None'}")
            return True
        else:
            print(f"✗ Stats query failed with status {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Stats query failed: {e}")
        return False


def test_docs():
    """Test API documentation."""
    print("\nTesting /docs endpoint...")
    try:
        response = requests.get("http://localhost:8000/docs", timeout=10)
        if response.status_code == 200:
            print(f"✓ API docs accessible")
            print(f"  Visit: http://localhost:8000/docs")
            return True
        else:
            print(f"✗ API docs failed with status {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ API docs failed: {e}")
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("Hyperliquid TWAP API Test Suite")
    print("=" * 60)

    # Test user address (replace with actual address if available)
    test_user = "0x0000000000000000000000000000000000000000"

    if len(sys.argv) > 1:
        test_user = sys.argv[1]
        print(f"\nUsing test address: {test_user}")

    tests = [
        test_health,
        test_root,
        test_sync_status,
        lambda: test_user_query(test_user),
        lambda: test_grouped_query(test_user),
        lambda: test_stats_query(test_user),
        test_docs,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            if test():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"✗ Test failed with exception: {e}")
            failed += 1

    print("\n" + "=" * 60)
    print(f"Test Results: {passed} passed, {failed} failed")
    print("=" * 60)

    if failed > 0:
        print("\n⚠️  Some tests failed. Check the API is running:")
        print("  docker-compose ps")
        print("  docker-compose logs api")
        sys.exit(1)
    else:
        print("\n✓ All tests passed!")
        sys.exit(0)


if __name__ == '__main__':
    main()
