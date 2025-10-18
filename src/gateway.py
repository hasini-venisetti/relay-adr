"""
Gateway Module for LoRaWAN Simulation

TODO:
1. Implement Gateway class that receives packets from devices/relays
2. Track SNR measurements for each device
3. Support ADR command generation (baseline mechanism)
4. Maintain statistics: received packets, unique devices served
5. Implement packet deduplication (same packet via direct + relay)
6. Calculate overall network performance metrics
7. Handle downlink transmission scheduling (simplified)
"""

import numpy as np
from typing import Dict, List, Tuple, Optional, Set
from dataclasses import dataclass
from src.node import Packet


@dataclass
class GatewayStats:
    """Statistics for gateway performance."""
    packets_received: int = 0
    unique_packets: int = 0
    duplicate_packets: int = 0
    devices_served: int = 0
    adr_commands_sent: int = 0


class Gateway:
    """
    Represents a LoRaWAN gateway.
    
    The gateway receives uplink packets from end-devices (directly or via relays),
    tracks channel quality, and generates ADR commands in baseline mode.
    
    Attributes:
        gateway_id: Unique gateway identifier
        position: (x, y) coordinates in km
        config: Configuration dictionary
        device_snr_history: Dict mapping device_id -> list of SNR measurements
        received_packets: Set of packet IDs to detect duplicates
        statistics: Performance metrics
    """
    
    def __init__(self, gateway_id: int, position: Tuple[float, float], config: Dict):
        """
        Initialize a gateway.
        
        Args:
            gateway_id: Unique identifier
            position: (x, y) position in km
            config: Configuration dictionary
            
        TODO:
        - Initialize SNR history tracking
        - Set up duplicate detection
        - Initialize statistics
        - Load ADR parameters from config
        """
        self.gateway_id = gateway_id
        self.position = position
        self.config = config
        
        # SNR tracking: device_id -> list of (timestamp, snr, sf) tuples
        self.device_snr_history: Dict[int, List[Tuple[float, float, int]]] = {}
        
        # Duplicate detection: set of packet IDs already received
        self.received_packets: Set[int] = set()
        
        # ADR configuration
        adr_config = config.get('adr', {})
        self.history_window = adr_config.get('history_window', 20)
        self.snr_margin = adr_config.get('snr_margin_db', 10)
        self.adaptation_period = adr_config.get('adaptation_period_packets', 20)
        
        # Statistics
        self.statistics = GatewayStats()
        
    def receive_packet(self, packet: Packet, snr: float, timestamp: float, 
                       via_relay: bool = False) -> bool:
        """
        Receive a packet from device or relay.
        
        Args:
            packet: The received packet
            snr: Received SNR in dB
            timestamp: Current simulation time
            via_relay: True if packet came via relay forwarding
            
        Returns:
            True if packet successfully received (not duplicate), False otherwise
        """
        # Duplicate detection
        if packet.packet_id in self.received_packets:
            self.statistics.duplicate_packets += 1
            return False
        
        # New packet - record it
        self.received_packets.add(packet.packet_id)
        self.statistics.packets_received += 1
        self.statistics.unique_packets += 1
        
        # Record SNR for ADR
        self.record_snr(packet.source_id, snr, packet.sf, timestamp)
        
        # Track unique devices
        if packet.source_id not in [dev_id for dev_id in self.device_snr_history.keys()]:
            self.statistics.devices_served += 1
        
        return True
    
    def record_snr(self, device_id: int, snr: float, sf: int, timestamp: float):
        """
        Record SNR measurement for a device.
        
        Args:
            device_id: End-device ID
            snr: Measured SNR in dB
            sf: Spreading factor used
            timestamp: Measurement time
        """
        if device_id not in self.device_snr_history:
            self.device_snr_history[device_id] = []
        
        self.device_snr_history[device_id].append((timestamp, snr, sf))
        
        # Trim to history window
        if len(self.device_snr_history[device_id]) > self.history_window:
            self.device_snr_history[device_id] = self.device_snr_history[device_id][-self.history_window:]
    
    def generate_adr_command(self, device_id: int) -> Optional[Tuple[int, float]]:
        """
        Generate ADR command for a device (baseline ADR mechanism).
        
        Args:
            device_id: Target end-device ID
            
        Returns:
            Tuple of (recommended_sf, recommended_power) or None if insufficient data
        """
        if device_id not in self.device_snr_history:
            return None
        
        history = self.device_snr_history[device_id]
        if len(history) < self.history_window // 2:
            return None  # Insufficient data
        
        # Extract SNR values
        snr_values = [snr for (_, snr, _) in history]
        
        # Calculate statistics
        min_snr = min(snr_values)
        avg_snr = sum(snr_values) / len(snr_values)
        
        # Determine required SF based on minimum SNR with margin
        min_snr_with_margin = min_snr - self.snr_margin
        required_sf = self.compute_required_sf(min_snr_with_margin)
        
        # Determine required power
        required_power = self.compute_required_power(avg_snr, 14)  # 14 is default power
        
        self.statistics.adr_commands_sent += 1
        return (required_sf, required_power)
    
    def get_device_snr_history(self, device_id: int, window: Optional[int] = None) -> List[float]:
        """
        Get SNR history for a device.
        
        Args:
            device_id: End-device ID
            window: Number of recent measurements (default: use history_window)
            
        Returns:
            List of SNR values
        """
        if device_id not in self.device_snr_history:
            return []
        
        if window is None:
            window = self.history_window
        
        history = self.device_snr_history[device_id][-window:]
        return [snr for (_, snr, _) in history]
    
    def should_send_adr_command(self, device_id: int, packets_since_last_adr: int) -> bool:
        """
        Decide whether to send ADR command to device.
        
        Args:
            device_id: End-device ID
            packets_since_last_adr: Number of packets since last ADR command
            
        Returns:
            True if ADR command should be sent
        """
        if packets_since_last_adr < self.adaptation_period:
            return False
        
        if device_id not in self.device_snr_history:
            return False
        
        if len(self.device_snr_history[device_id]) < self.history_window // 2:
            return False
        
        return True
    
    def compute_required_sf(self, avg_snr: float) -> int:
        """
        Compute required spreading factor based on average SNR.
        
        Args:
            avg_snr: Average SNR in dB
            
        Returns:
            Required SF (7-12)
        """
        # SNR-to-SF mapping (LoRa sensitivity thresholds)
        if avg_snr >= -7.5:
            return 7
        elif avg_snr >= -10.0:
            return 8
        elif avg_snr >= -12.5:
            return 9
        elif avg_snr >= -15.0:
            return 10
        elif avg_snr >= -17.5:
            return 11
        else:
            return 12
    
    def compute_required_power(self, avg_snr: float, current_power: float) -> float:
        """
        Compute required transmission power based on SNR.
        
        Args:
            avg_snr: Average SNR in dB
            current_power: Current power setting in dBm
            
        Returns:
            Required power in dBm
        """
        target_snr = -10.0  # Target SNR
        power_step = 3  # dBm
        
        # Calculate power adjustment
        snr_diff = target_snr - avg_snr
        
        if snr_diff > 5:  # Need higher power
            new_power = current_power + power_step
        elif snr_diff < -5:  # Can reduce power
            new_power = current_power - power_step
        else:
            new_power = current_power
        
        # Clamp to valid range
        return max(2, min(14, new_power))
    
    def get_statistics(self) -> Dict:
        """
        Get gateway statistics.
        
        Returns:
            Dictionary with gateway performance metrics
        """
        stats = {
            'gateway_id': self.gateway_id,
            'packets_received': self.statistics.packets_received,
            'unique_packets': self.statistics.unique_packets,
            'duplicate_packets': self.statistics.duplicate_packets,
            'devices_served': self.statistics.devices_served,
            'adr_commands_sent': self.statistics.adr_commands_sent,
        }
        
        if self.statistics.packets_received > 0:
            stats['duplicate_ratio'] = (self.statistics.duplicate_packets / 
                                       self.statistics.packets_received)
        else:
            stats['duplicate_ratio'] = 0.0
            
        return stats
    
    def reset_statistics(self):
        """Reset all statistics counters."""
        self.statistics = GatewayStats()
        self.received_packets.clear()
    
    def __repr__(self) -> str:
        return (f"Gateway(id={self.gateway_id}, pos={self.position}, "
                f"devices_served={self.statistics.devices_served})")


if __name__ == "__main__":
    # Test code
    print("Testing Gateway class...")
    print("TODO: Add test code after implementation")
