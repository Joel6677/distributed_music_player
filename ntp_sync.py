# ============================================================================
# FILE: ntp_sync.py
# ============================================================================
"""NTP time synchronization."""

import threading
import time
from typing import List, Tuple


class NTPSync:
    def __init__(self, peer_id: str, network):
        self.peer_id = peer_id
        self.network = network
        self.offset = 0.0
        self.pending_requests = {}
        self.samples: List[Tuple[float, float]] = []
        self.lock = threading.Lock()

    def now(self):
        """Local time."""
        return time.time()

    def synced_time(self):
        """Synchronized time."""
        return self.now() + self.offset

    def sync_with(self, server_id: str, num_samples=8):
        """Sync time with server."""
        print(f"\n⏱️  {self.peer_id}: Starting NTP sync with {server_id}...")
        print(f"📡 Sending {num_samples} NTP requests...")

        with self.lock:
            self.samples = []

        for i in range(num_samples):
            t0 = self.now()
            req_id = f"{self.peer_id}_{t0}_{i}"

            request = {
                "type": "ntp_request",
                "from": self.peer_id,
                "request_id": req_id,
                "t0": t0,
            }
            self.pending_requests[req_id] = t0
            self.network.send(server_id, request)
            time.sleep(0.05)

        time.sleep(1.0)  # Wait for responses

        with self.lock:
            if self.samples:
                best_offset, best_delay = min(self.samples, key=lambda x: x[1])
                self.offset = best_offset

                print(f"\n✅ {self.peer_id}: Sync complete!")
                print(f"   Samples collected: {len(self.samples)}/{num_samples}")
                print(f"   Best offset: {best_offset:.6f}s")
                print(f"   Best delay: {best_delay:.6f}s")
                print(f"   Local time: {self.now():.3f}")
                print(f"   Synced time: {self.synced_time():.3f}")
            else:
                print(f"⚠️  {self.peer_id}: No samples received!")

    def handle_request(self, msg: dict, addr):
        """Handle NTP request."""
        t1 = self.now()
        t2 = self.now()

        response = {
            "type": "ntp_response",
            "from": self.peer_id,
            "request_id": msg.get("request_id"),
            "t0": msg.get("t0"),
            "t1": t1,
            "t2": t2,
        }

        requester = msg.get("from")
        if requester:
            self.network.send(requester, response)

    def handle_response(self, msg: dict, addr):
        """Handle NTP response."""
        req_id = msg.get("request_id")
        if req_id not in self.pending_requests:
            return

        t0 = msg.get("t0")
        t1 = msg.get("t1")
        t2 = msg.get("t2")
        t3 = self.now()

        if None in [t0, t1, t2]:
            return

        offset = ((t1 - t0) + (t2 - t3)) / 2
        delay = (t3 - t0) - (t2 - t1)

        with self.lock:
            self.samples.append((offset, delay))

        print(
            f"   📊 Sample #{len(self.samples)}: offset={offset:.6f}s, delay={delay:.6f}s"
        )

        del self.pending_requests[req_id]
