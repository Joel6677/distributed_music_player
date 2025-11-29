# ============================================================================
# FILE: config.py
# ============================================================================
"""Configuration for NTP test."""

from dataclasses import dataclass
from typing import Dict


@dataclass
class PeerInfo:
    peer_id: str
    host: str
    port: int


class MessageType:
    NTP_REQUEST = "ntp_request"
    NTP_RESPONSE = "ntp_response"


def load_config() -> Dict[str, PeerInfo]:
    """
    Configure your peers here.

    For localhost: Use 127.0.0.1
    For network: Use actual IP addresses
    """
    return {
        "server": PeerInfo("server", "127.0.0.1", 6000),
        "peer_1": PeerInfo("peer_1", "127.0.0.1", 6001),
        "peer_2": PeerInfo("peer_2", "127.0.0.1", 6002),
        "peer_3": PeerInfo("peer_3", "127.0.0.1", 6003),
    }
