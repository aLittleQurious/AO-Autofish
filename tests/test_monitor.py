# tests/test_monitor.py
import os
import time
from fisher.monitor import FishingMonitor

def test_initial_state(tmp_path):
    log_path = tmp_path / "fish_log.txt"
    monitor = FishingMonitor(scan_log_file=str(log_path))

    assert monitor.scans_since_last_fish == 0
    assert monitor.total_fish_caught == 0
    assert os.path.exists(log_path)

    with open(log_path) as f:
        header = f.readline()
        assert "Fish Count" in header

def test_scanning_and_fish_catch(tmp_path):
    log_path = tmp_path / "fish_log.txt"
    monitor = FishingMonitor(scan_log_file=str(log_path))

    # Simulate 5 scans
    for _ in range(5):
        monitor.scanned()
    
    assert monitor.scans_since_last_fish == 5

    # Simulate a fish catch
    time.sleep(1)
    monitor.fish_caught()

    assert monitor.total_fish_caught == 1
    assert monitor.scans_since_last_fish == 0

    # Check log file has header + 1 entry
    with open(log_path) as f:
        lines = f.readlines()
        assert len(lines) == 2
        assert "Fish Count" in lines[0]
        assert "1" in lines[1]  # total_fish_caught should be logged as 1

def test_logging_output(tmp_path):
    log_path = tmp_path / "fish_log.txt"
    monitor = FishingMonitor(scan_log_file=str(log_path))

    for _ in range(3):
        monitor.scanned()
    monitor.fish_caught()

    assert log_path.exists()

    with open(log_path) as f:
        lines = f.readlines()
        print("\n--- Log Contents ---")
        print("".join(lines))
        print("--- End Log ---")

        assert len(lines) == 2
        assert "3" in lines[1] or "Fish Caught" in lines[0]  # Optional clarity
