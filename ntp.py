import json
import socket
import threading
import time
from dataclasses import dataclass
from typing import Callable, Dict, Optional


@dataclass
class PeerInfo:
    peer_id: str
    host: str
    port: int


class Network:
    def __init__(self, peer_id: str, host: str, port: int, peers: Dict):
        self.peer_id = peer_id
        self.host = host
        self.port = port
        self.peers = peers
        self.socket: Optional[socket.socket] = None
        self.running = False
        self.handlers: Dict[str, Callable] = {}

    def register_handler(self, msg_type: str, handler: Callable):
        self.handlers[msg_type] = handler

    def start(self):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.socket.bind((self.host, self.port))
        self.socket.settimeout(1.0)
        self.running = True
        print(f"[{self.peer_id}] Network started on {self.host}:{self.port}")
        threading.Thread(target=self._listen, daemon=True).start()

    def _listen(self):
        while self.running:
            try:
                data, addr = self.socket.recvfrom(4096)
                msg = json.loads(data.decode("utf-8"))
                msg_type = msg.get("type")
                if msg_type in self.handlers:
                    self.handlers[msg_type](msg, addr)
            except socket.timeout:
                continue
            except:
                pass

    def send(self, peer_id: str, message: dict):
        if peer_id not in self.peers:
            return
        peer = self.peers[peer_id]
        try:
            data = json.dumps(message).encode("utf-8")
            self.socket.sendto(data, (peer.host, peer.port))
        except:
            pass

    def stop(self):
        self.running = False
        if self.socket:
            self.socket.close()


class Peer:
    def __init__(self, peer_id: str, host: str, port: int, peers: Dict):
        self.peer_id = peer_id
        self.network = Network(peer_id, host, port, peers)
        self.offset = 0.0
        self.samples = []
        self.lock = threading.Lock()  # Needed for thread-safe access to samples

        self.network.register_handler("ntp_request", self.handle_request)
        self.network.register_handler("ntp_response", self.handle_response)

    def start(self):
        self.network.start()

    def now(self):
        return time.time()

    def synced_time(self):
        return self.now() + self.offset

    def sync_with(self, server_id: str, num_samples=8):
        print(
            f"[{self.peer_id}] Starting NTP sync with {server_id}, requesting {num_samples} samples..."
        )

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
            self.network.send(server_id, request)
            time.sleep(0.05)

        time.sleep(1.0)

        with self.lock:
            if self.samples:
                best_offset, best_delay = min(self.samples, key=lambda x: x[1])
                self.offset = best_offset
                print(
                    f"[{self.peer_id}] NTP sync complete: collected {len(self.samples)}/{num_samples} samples"
                )
                print(
                    f"[{self.peer_id}] Best offset: {best_offset:.6f}s, delay: {best_delay:.6f}s"
                )
            else:
                print(f"[{self.peer_id}] WARNING: No NTP samples received!")

    def handle_request(self, msg: dict, addr):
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

    def calculate_offset_and_delay(self, t0, t1, t2, t3):
        offset = ((t1 - t0) + (t2 - t3)) / 2
        delay = (t3 - t0) - (t2 - t1)
        return offset, delay

    def handle_response(self, msg: dict, addr):
        t0 = msg.get("t0")
        t1 = msg.get("t1")
        t2 = msg.get("t2")
        t3 = self.now()

        if None in [t0, t1, t2]:
            return

        offset, delay = self.calculate_offset_and_delay(t0, t1, t2, t3)

        with self.lock:
            self.samples.append((offset, delay))
            print(
                f"[{self.peer_id}] Sample #{len(self.samples)}: offset={offset:.6f}s, delay={delay:.6f}s"
            )

    def stop(self):
        self.network.stop()


def main():
    # CONFIGURATION FOR VIRTUAL MACHINES
    # Change these IPs to match your VM setup
    peers_config = {
        "peer_ref": PeerInfo("peer_ref", "127.0.0.1", 7000),
        "peer_1": PeerInfo("peer_1", "127.0.0.1", 7001),
        "peer_2": PeerInfo("peer_2", "127.0.0.1", 7002),
    }

    # FOR NETWORK/VM TESTING, UNCOMMENT AND EDIT:
    # peers_config = {
    #     "peer_ref": PeerInfo("peer_ref", "192.168.1.10", 7000),
    #     "peer_1": PeerInfo("peer_1", "192.168.1.11", 7000),
    #     "peer_2": PeerInfo("peer_2", "192.168.1.12", 7000),
    # }

    import sys

    if len(sys.argv) < 2:
        print("Usage: python script.py <peer_id>")
        print("Available peers:", list(peers_config.keys()))
        sys.exit(1)

    peer_id = sys.argv[1]
    if peer_id not in peers_config:
        print(f"ERROR: Unknown peer '{peer_id}'")
        print("Available peers:", list(peers_config.keys()))
        sys.exit(1)

    config = peers_config[peer_id]
    peer = Peer(peer_id, config.host, config.port, peers_config)

    print(f"\n========================================")
    print(f"Starting {peer_id}")
    print(f"========================================\n")

    peer.start()
    time.sleep(1)

    if peer_id != "peer_ref":
        time.sleep(2)
        peer.sync_with("peer_ref")
        time.sleep(1)
        print(f"\n[{peer_id}] Initial sync results:")
        print(f"  Local time:  {peer.now():.6f}")
        print(f"  Synced time: {peer.synced_time():.6f}")
        print(f"  Offset:      {peer.offset:.6f}s\n")

    print(f"[{peer_id}] Running... Press Ctrl+C to stop\n")

    try:
        while True:
            time.sleep(10)
            if peer_id != "peer_ref":
                print(
                    f"[{peer_id}] Current state: local={peer.now():.6f}, synced={peer.synced_time():.6f}, offset={peer.offset:.6f}s"
                )
    except KeyboardInterrupt:
        print(f"\n[{peer_id}] Shutting down...")
        peer.stop()


if __name__ == "__main__":
    main()
