"""
Relay Node Module for LoRaWAN Simulation

TODO:
1. Implement RelayNode class that can receive and forward packets
2. Add packet forwarding logic with SNR threshold checking
3. Implement feedback generation for relay-assisted ADR
4. Track relay statistics: forwarded packets, success rate, energy
5. Support both relay-only and relay-assisted ADR modes
6. Maintain channel quality estimates to nearby end-devices
7. Implement intelligent forwarding decisions
8. Calculate energy consumption for RX and TX operations
"""

import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from src.node import Packet


@dataclass
class RelayStats:
    """Statistics for relay node performance."""
    packets_received: int = 0
    packets_forwarded: int = 0
    packets_dropped: int = 0
    feedback_sent: int = 0
    energy_consumed_j: float = 0.0


class RelayNode:
    """
    Represents a LoRa relay node.
    
    A relay node listens for transmissions from end-devices and can:
    1. Forward failed packets to the gateway (relay-only mode)
    2. Provide feedback to end-devices about optimal SF/power (relay-assisted ADR)
    
    Attributes:
        relay_id: Unique relay identifier
        position: (x, y) coordinates in km
        config: Configuration dictionary
        snr_threshold: Minimum SNR to successfully receive packet
        feedback_enabled: Whether relay provides ADR feedback
        device_channel_quality: Dict tracking SNR history per device
        statistics: Performance metrics
    """
    
    def __init__(self, relay_id: int, position: Tuple[float, float], config: Dict):
        """
        Initialize a relay node.
        
        Args:
            relay_id: Unique identifier
            position: (x, y) position in km
            config: Configuration dictionary
            
        TODO:
        - Load relay-specific config (SNR threshold, feedback mode)
        - Initialize channel quality tracking dict
        - Set up statistics
        - Configure forwarding parameters
        """
        self.relay_id = relay_id
        self.position = position
        self.config = config
        
        # Relay configuration
        relay_config = config.get('relay', {})
        self.snr_threshold = relay_config.get('relay_snr_threshold_db', -15)
        self.feedback_enabled = relay_config.get('relay_feedback_enabled', True)
        
        # Channel quality tracking: device_id -> list of recent SNRs
        self.device_channel_quality: Dict[int, List[float]] = {}
        
        # Statistics
        self.statistics = RelayStats()
        
    def can_receive_packet(self, snr: float) -> bool:
        """
        Check if relay can successfully receive packet based on SNR.
        
        Args:
            snr: Received SNR in dB
            
        Returns:
            True if SNR exceeds threshold, False otherwise
        """
        return snr >= self.snr_threshold
    
    def receive_packet(self, packet: Packet, snr: float, timestamp: float) -> bool:
        """
        Attempt to receive a packet from an end-device.
        
        Args:
            packet: The transmitted packet
            snr: Received SNR in dB
            timestamp: Current simulation time
            
        Returns:
            True if successfully received, False otherwise
        """
        if not self.can_receive_packet(snr):
            return False
        
        # Update channel quality
        self.update_channel_quality(packet.source_id, snr)
        
        # Update statistics
        self.statistics.packets_received += 1
        
        return True
    
    def should_forward_packet(self, packet: Packet) -> bool:
        """
        Decide whether to forward a packet to the gateway.
        
        Args:
            packet: The received packet
            
        Returns:
            True if packet should be forwarded
        """
        # Forward all successfully received packets
        # The simulation engine will handle duplicate detection at gateway
        return True
    
    def forward_packet(self, packet: Packet, timestamp: float) -> Packet:
        """
        Forward a packet to the gateway.
        
        Args:
            packet: Original packet from end-device
            timestamp: Current simulation time
            
        Returns:
            Forwarded packet (potentially with modified headers)
        """
        from src.energy_model import EnergyModel
        
        # Calculate energy for forwarding
        energy_model = EnergyModel(self.config)
        toa = energy_model.calculate_time_on_air(packet.payload_size, packet.sf)
        energy = energy_model.calculate_tx_energy(packet.payload_size, packet.sf, packet.tx_power)
        
        # Update statistics
        self.statistics.packets_forwarded += 1
        self.statistics.energy_consumed_j += energy
        
        return packet
    
    def generate_adr_feedback(self, device_id: int) -> Optional[Tuple[int, float]]:
        """
        Generate ADR feedback for an end-device based on channel quality.
        
        Args:
            device_id: Target end-device ID
            
        Returns:
            Tuple of (recommended_sf, recommended_power) or None if insufficient data
        """
        if not self.feedback_enabled:
            return None
        
        avg_snr = self.get_average_snr(device_id, window=10)
        if avg_snr is None:
            return None
        
        # Map SNR to optimal SF
        sf_thresholds = {7: -7.5, 8: -10.0, 9: -12.5, 10: -15.0, 11: -17.5, 12: -20.0}
        margin = 5  # dB safety margin
        
        optimal_sf = 12
        for sf in [7, 8, 9, 10, 11, 12]:
            if avg_snr >= sf_thresholds[sf] + margin:
                optimal_sf = sf
                break
        
        # Adjust power based on SNR
        target_snr = -10.0
        power_adjustment = target_snr - avg_snr
        base_power = 14
        recommended_power = max(2, min(14, base_power + power_adjustment))
        
        self.statistics.feedback_sent += 1
        return (optimal_sf, recommended_power)
    
    def update_channel_quality(self, device_id: int, snr: float, max_history: int = 20):
        """
        Update channel quality estimate for a device.
        
        Args:
            device_id: End-device ID
            snr: Latest SNR measurement in dB
            max_history: Maximum history size to maintain
        """
        if device_id not in self.device_channel_quality:
            self.device_channel_quality[device_id] = []
        
        self.device_channel_quality[device_id].append(snr)
        
        # Trim to max_history
        if len(self.device_channel_quality[device_id]) > max_history:
            self.device_channel_quality[device_id] = self.device_channel_quality[device_id][-max_history:]
    
    def get_average_snr(self, device_id: int, window: int = 10) -> Optional[float]:
        """
        Get average SNR for a device over recent window.
        
        Args:
            device_id: End-device ID
            window: Number of recent measurements to average
            
        Returns:
            Average SNR or None if insufficient data
        """
        if device_id not in self.device_channel_quality:
            return None
        
        snr_values = self.device_channel_quality[device_id][-window:]
        if not snr_values:
            return None
        
        return np.mean(snr_values)
    
    def calculate_energy_consumption(self, operation: str, duration: float) -> float:
        """
        Calculate energy consumption for relay operation.
        
        Args:
            operation: 'rx' or 'tx'
            duration: Operation duration in seconds
            
        Returns:
            Energy consumed in joules
        """
        from src.energy_model import EnergyModel
        energy_model = EnergyModel(self.config)
        
        if operation == 'rx':
            energy = energy_model.calculate_rx_energy(duration)
        elif operation == 'tx':
            # Approximate with default parameters
            energy = energy_model.calculate_tx_energy(51, 7, 14) # defaults
        else:
            energy = 0.0
        
        self.statistics.energy_consumed_j += energy
        return energy
    
    def get_statistics(self) -> Dict:
        """
        Get relay statistics.
        
        Returns:
            Dictionary with relay performance metrics
        """
        return {
            'relay_id': self.relay_id,
            'packets_received': self.statistics.packets_received,
            'packets_forwarded': self.statistics.packets_forwarded,
            'packets_dropped': self.statistics.packets_dropped,
            'feedback_sent': self.statistics.feedback_sent,
            'energy_consumed_j': self.statistics.energy_consumed_j,
            'forwarding_ratio': (self.statistics.packets_forwarded / 
                                self.statistics.packets_received 
                                if self.statistics.packets_received > 0 else 0.0)
        }
    
    def reset_statistics(self):
        """Reset all statistics counters."""
        self.statistics = RelayStats()
    
    def __repr__(self) -> str:
        return (f"RelayNode(id={self.relay_id}, pos={self.position}, "
                f"feedback={'enabled' if self.feedback_enabled else 'disabled'})")


if __name__ == "__main__":
    # Test code
    print("Testing RelayNode class...")
    print("TODO: Add test code after implementation")
