"""Bound status outages without hiding competing workloads or retrying calls."""
import unittest
from unittest.mock import Mock

from local_llm_benchmark.comprehensive_qualification_monitor import StatusMonitor


class StatusMonitorTests(unittest.TestCase):
    def test_short_transport_outage_is_recorded_and_health_resets_window(self):
        client = Mock(timeout_seconds=15)
        clock = Mock(side_effect=[0, 15, 20, 25, 40])
        call = Mock(side_effect=[{"metadata_transport_unavailable": "TimeoutError"},
                                 {"running": {"models": []}},
                                 {"metadata_transport_unavailable": "TimeoutError"}])
        monitor = StatusMonitor(call=call, clock=clock)
        first = monitor(client, "model", [])
        self.assertEqual(first["transport_unavailable_seconds"], 15)
        monitor(client, "model", [])
        self.assertIsNone(monitor.unavailable_since)
        self.assertEqual(monitor(client, "model", [])["transport_unavailable_seconds"], 15)
        self.assertEqual(client.timeout_seconds, 15)
        self.assertEqual(call.call_count, 3)

    def test_persistent_outage_stops_and_does_not_make_another_request(self):
        client = Mock(timeout_seconds=15)
        call = Mock(return_value={"metadata_transport_unavailable": "TimeoutError"})
        monitor = StatusMonitor(call=call, clock=Mock(side_effect=[0, 15, 60]))
        monitor(client, "m", [])
        with self.assertRaisesRegex(TimeoutError, "60s"):
            monitor(client, "m", [])
        self.assertEqual(call.call_count, 1)

    def test_last_status_request_uses_only_remaining_window_and_restores_timeout(self):
        client = Mock(timeout_seconds=15)
        def call(client, *args, **kwargs):
            self.assertEqual(client.timeout_seconds, 5)
            return {"metadata_transport_unavailable": "TimeoutError"}
        monitor = StatusMonitor(call=call, clock=Mock(side_effect=[55, 60]))
        monitor.model, monitor.unavailable_since = "m", 0
        with self.assertRaises(TimeoutError):
            monitor(client, "m", [])
        self.assertEqual(client.timeout_seconds, 15)

    def test_foreign_workload_remains_immediately_fatal(self):
        client = Mock(timeout_seconds=15)
        call = Mock(side_effect=ValueError("Competing workload"))
        monitor = StatusMonitor(call=call, clock=lambda: 0)
        with self.assertRaisesRegex(ValueError, "Competing"):
            monitor(client, "m", [])
        self.assertEqual(call.call_count, 1)
        self.assertEqual(client.timeout_seconds, 15)


if __name__ == "__main__":
    unittest.main()
