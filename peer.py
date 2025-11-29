# ============================================================================
# FILE: peer.py
# ============================================================================
"""Peer that combines network and NTP."""

import threading
import time
from typing import Dict

from config import PeerInfo
from network import Network
from ntp_sync import NTPSync


class Peer:
    def __init__(self, peer_id: str, host: str, port: int, peers: Dict[str, PeerInfo]):
        self.peer_id = peer_id
        self.network = Network(peer_id, host, port, peers)
        self.ntp = NTPSync(peer_id, self.network)

        # Auto-sync state
        self.sync_interval = 60.0  # seconds
        self.auto_sync_enabled = False
        self.auto_sync_thread = None

        # Register handlers
        self.network.register_handler("ntp_request", self.ntp.handle_request)
        self.network.register_handler("ntp_response", self.ntp.handle_response)

    def start(self):
        """Start peer."""
        self.network.start()

    def sync_with(self, server_id: str):
        """Sync time with server."""
        self.ntp.sync_with(server_id)

    def enable_auto_sync(self, server_id: str, interval: float = 60.0):
        """Enable periodic background sync."""
        if self.auto_sync_enabled:
            return

        self.sync_interval = interval
        self.auto_sync_enabled = True

        def sync_loop():
            while self.auto_sync_enabled:
                time.sleep(self.sync_interval)

                if self.auto_sync_enabled:
                    print(f"\n🔄 Auto re-sync triggered...")
                    self.ntp.sync_with(server_id)

        self.auto_sync_thread = threading.Thread(target=sync_loop, daemon=True)
        self.auto_sync_thread.start()
        print(f"⏰ Auto-sync enabled (every {self.sync_interval}s)")

    def disable_auto_sync(self):
        """Disable periodic sync."""
        self.auto_sync_enabled = False
        if self.auto_sync_thread:
            print(f"⏹️  Auto-sync disabled")

    def show_time(self):
        """Display current times."""
        print(f"\n🕐 {self.peer_id}:")
        print(f"   Local time:  {self.ntp.now():.6f}")
        print(f"   Synced time: {self.ntp.synced_time():.6f}")
        print(f"   Offset:      {self.ntp.offset:.6f}s")

    def stop(self):
        """Stop peer."""
        self.disable_auto_sync()
        self.network.stop()
