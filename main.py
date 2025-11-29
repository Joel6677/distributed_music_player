# ============================================================================
# FILE: main.py
# ============================================================================
"""Main entry point for NTP test."""

import sys
import time

from config import load_config
from peer import Peer


def main():
    if len(sys.argv) < 2:
        print("Usage: python main.py <peer_id> [sync_interval]")
        print("\nAvailable peers:")
        for pid in load_config().keys():
            print(f"  - {pid}")
        print("\nExamples:")
        print("  python main.py peer_1")
        print("  python main.py peer_1 30    # Auto-sync every 30 seconds")
        sys.exit(1)

    peer_id = sys.argv[1]
    sync_interval = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0

    peers_config = load_config()

    if peer_id not in peers_config:
        print(f"❌ Unknown peer: {peer_id}")
        print(f"Available: {list(peers_config.keys())}")
        sys.exit(1)

    my_config = peers_config[peer_id]
    peer = Peer(peer_id, my_config.host, my_config.port, peers_config)

    print(f"\n{'='*70}")
    print(f"NTP TEST - Starting {peer_id}")
    print(f"{'='*70}")

    peer.start()
    time.sleep(1)

    # Show initial time
    peer.show_time()

    # If not server, sync with server
    if peer_id != "server":
        time.sleep(2)

        # Initial sync
        peer.sync_with("server")
        time.sleep(1)
        peer.show_time()

        # Enable auto-sync
        time.sleep(1)
        peer.enable_auto_sync("server", interval=sync_interval)

    # Keep running and show time every 10 seconds
    print(f"\n{'='*70}")
    print("Running... Press Ctrl+C to stop")
    print("Time will be displayed every 10 seconds")
    print(f"{'='*70}\n")

    try:
        while True:
            time.sleep(10)
            peer.show_time()
    except KeyboardInterrupt:
        print("\n\n💀 Shutting down...")
        peer.stop()


if __name__ == "__main__":
    main()
