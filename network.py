# ============================================================================
# FILE: network.py
# ============================================================================
"""UDP network communication."""

import json
import socket
import threading
from typing import Callable, Dict, Optional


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
        """Register message handler."""
        self.handlers[msg_type] = handler

    def start(self):
        """Start listening."""
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.socket.bind((self.host, self.port))
        self.socket.settimeout(1.0)
        self.running = True

        print(f"🌐 {self.peer_id} listening on {self.host}:{self.port}")

        thread = threading.Thread(target=self._listen, daemon=True)
        thread.start()

    def _listen(self):
        """Listen for messages."""
        while self.running:
            try:
                data, addr = self.socket.recvfrom(4096)
                msg = json.loads(data.decode("utf-8"))
                msg_type = msg.get("type")
                if msg_type in self.handlers:
                    self.handlers[msg_type](msg, addr)
            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    print(f"❌ Error: {e}")

    def send(self, peer_id: str, message: dict):
        """Send message to peer."""
        if peer_id not in self.peers:
            return
        peer = self.peers[peer_id]
        try:
            data = json.dumps(message).encode("utf-8")
            self.socket.sendto(data, (peer.host, peer.port))
        except Exception as e:
            print(f"❌ Send error to {peer_id}: {e}")

    def stop(self):
        """Stop network."""
        self.running = False
        if self.socket:
            self.socket.close()





           self.socket.close()
