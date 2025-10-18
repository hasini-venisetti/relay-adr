"""
End Device (Node) Module for LoRaWAN Simulation

TODO:
1. Implement EndDevice class with position, ID, and state
2. Add packet generation logic with configurable rate
3. Implement transmission with current SF and power settings
4. Track statistics: sent packets, successful deliveries, energy consumed
5. Support ADR parameter updates (SF, power)
6. Maintain packet history for ADR decision making
7. Handle retransmissions with exponential backoff
8. Implement energy accounting for TX/RX/idle states
"""

import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field
from enum import Enum


class DeviceState(Enum):
    """End device operational states."""
    IDLE = "idle"
    TRANSMITTING = "transmitting"
    RECEIVING = "receiving"
    SLEEPING = "sleeping"


@dataclass
class Packet:
    """
    Represents a LoRa packet.
    
    Attributes:
        packet_id: Unique packet identifier
        source_id: Device that generated the packet
        destination_id: Target gateway/relay ID
        payload_size: Payload size in bytes
        sf: Spreading factor (7-12)
        tx_power: Transmission power in dBm
        timestamp: Generation time
        retransmissions: Number of retransmission attempts
        success: Whether packet was successfully delivered
    """
    packet_id: int
    source_id: int
    destination_id: int
    payload_size: int
    sf: int
    tx_power: float
    timestamp: float
    retransmissions: int = 0
    success: bool = False
    delivered_at: Optional[float] = None


class EndDevice:
    """
    Represents a LoRaWAN end-device (sensor node).
    
    The end-device generates uplink packets, transmits them using configured
    LoRa parameters (SF, power), and can adapt these parameters based on
    feedback from gateways or relays.
    
    Attributes:
        device_id: Unique device identifier
        position: (x, y) coordinates in km
        config: Configuration dictionary
        sf: Current spreading factor
        tx_power: Current transmission power in dBm
        state: Current operational state
        packet_history: List of recent packets for ADR
        statistics: Performance metrics
    """
    
    def __init__(self, device_id: int, position: Tuple[float, float], config: Dict):
        """
        Initialize an end-device.
        
        Args:
            device_id: Unique identifier
            position: (x, y) position in km
            config: Configuration dictionary
            
        TODO:
        - Set initial SF and power from config
        - Initialize packet counter
        - Set up statistics tracking dict
        - Initialize packet history buffer
        """
        self.device_id = device_id
        self.position = position
        self.config = config
        
        # LoRa parameters
        lora_config = config.get('lora_parameters', {})
        self.sf = lora_config.get('default_sf', 7)
        self.tx_power = lora_config.get('default_power_dbm', 14)
        
        # State
        self.state = DeviceState.IDLE
        self.packet_counter = 0
        self.packet_history: List[Packet] = []
        
        # Statistics
        self.statistics = {
            'packets_sent': 0,
            'packets_delivered': 0,
            'packets_lost': 0,
            'retransmissions': 0,
            'energy_consumed_j': 0.0,
            'total_latency_s': 0.0
        }
        
    def generate_packet(self, timestamp: float, destination_id: int = 0) -> Packet:
        """
        Generate a new uplink packet.
        
        Args:
            timestamp: Current simulation time
            destination_id: Target gateway ID (default 0)
            
        Returns:
            New Packet object
        """
        payload_size = self.config.get('traffic', {}).get('payload_size_bytes', 51)
        
        packet = Packet(
            packet_id=self.packet_counter,
            source_id=self.device_id,
            destination_id=destination_id,
            payload_size=payload_size,
            sf=self.sf,
            tx_power=self.tx_power,
            timestamp=timestamp
        )
        
        self.packet_counter += 1
        return packet
    
    def transmit_packet(self, packet: Packet, timestamp: float) -> Dict:
        """
        Transmit a packet.
        
        Args:
            packet: Packet to transmit
            timestamp: Current simulation time
            
        Returns:
            Dictionary with transmission details (duration, energy, etc.)
        """
        from src.energy_model import EnergyModel
        
        # Change state
        self.state = DeviceState.TRANSMITTING
        
        # Calculate Time-on-Air
        energy_model = EnergyModel(self.config)
        toa = energy_model.calculate_time_on_air(packet.payload_size, packet.sf)
        energy = energy_model.calculate_tx_energy(packet.payload_size, packet.sf, packet.tx_power)
        
        # Update statistics
        self.statistics['packets_sent'] += 1
        self.statistics['energy_consumed_j'] += energy
        
        # Add to history (keep last 100 packets)
        self.packet_history.append(packet)
        if len(self.packet_history) > 100:
            self.packet_history.pop(0)
        
        # Return to idle after transmission
        self.state = DeviceState.IDLE
        
        return {
            'time_on_air': toa,
            'energy': energy,
            'end_time': timestamp + toa
        }
    
    def update_adr_parameters(self, new_sf: int, new_power: float, timestamp: float):
        """
        Update LoRa parameters based on ADR feedback.
        
        Args:
            new_sf: New spreading factor
            new_power: New transmission power in dBm
            timestamp: Time of update
        """
        # Validate and clamp SF
        new_sf = max(7, min(12, new_sf))
        
        # Validate and clamp power
        allowed_powers = self.config.get('lora_parameters', {}).get('tx_power_dbm', [2, 5, 8, 11, 14])
        new_power = min(allowed_powers, key=lambda x: abs(x - new_power))
        
        # Update parameters
        self.sf = new_sf
        self.tx_power = new_power
    
    def get_snr_history(self, window: int = 20) -> List[float]:
        """
        Get recent SNR measurements for ADR.
        
        Args:
            window: Number of recent packets to consider
            
        Returns:
            List of SNR values from recent packets
        """
        # Get SNR from recent packets that have feedback
        snr_values = []
        for packet in self.packet_history[-window:]:
            if hasattr(packet, 'snr') and packet.snr is not None:
                snr_values.append(packet.snr)
        return snr_values
    
    def record_feedback(self, snr: float, packet_id: int):
        """
        Record SNR feedback for a transmitted packet.
        
        Args:
            snr: Measured SNR at receiver
            packet_id: ID of the packet
        """
        # Find packet in history
        for packet in self.packet_history:
            if packet.packet_id == packet_id:
                # Store SNR as an attribute
                packet.snr = snr
                break
    
    def update_statistics(self, packet: Packet, success: bool, latency: float = 0.0):
        """
        Update device statistics after packet transmission attempt.
        
        Args:
            packet: The transmitted packet
            success: Whether transmission was successful
            latency: Delivery latency in seconds
        """
        if success:
            self.statistics['packets_delivered'] += 1
            self.statistics['total_latency_s'] += latency
            packet.success = True
            packet.delivered_at = packet.timestamp + latency
        else:
            self.statistics['packets_lost'] += 1
        
        if packet.retransmissions > 0:
            self.statistics['retransmissions'] += packet.retransmissions
    
    def get_statistics(self) -> Dict:
        """
        Get current device statistics.
        
        Returns:
            Dictionary with performance metrics
        """
        return self.statistics.copy()
    
    def reset_statistics(self):
        """Reset all statistics counters."""
        self.statistics = {
            'packets_sent': 0,
            'packets_delivered': 0,
            'packets_lost': 0,
            'retransmissions': 0,
            'energy_consumed_j': 0.0,
            'total_latency_s': 0.0
        }
    
    def __repr__(self) -> str:
        return (f"EndDevice(id={self.device_id}, pos={self.position}, "
                f"SF={self.sf}, power={self.tx_power}dBm)")


if __name__ == "__main__":
    # Test code
    print("Testing EndDevice class...")
    print("TODO: Add test code after implementation")
