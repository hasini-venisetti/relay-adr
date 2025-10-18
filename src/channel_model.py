"""
Channel Model Module for LoRaWAN Simulation

TODO:
1. Implement path loss calculation (log-distance model)
2. Add log-normal shadowing for realistic fading
3. Calculate received power and SNR
4. Map SNR to packet success probability
5. Support both empirical (from dataset) and analytical models
6. Implement SF-specific sensitivity thresholds
7. Add functions for link budget calculation
"""

import numpy as np
from typing import Dict, Tuple, Optional


class ChannelModel:
    """
    Models wireless channel propagation and packet success probability.
    
    Attributes:
        config: Configuration dictionary
        path_loss_exponent: Path loss exponent (typically 2-4)
        shadowing_std: Shadowing standard deviation in dB
        noise_floor: Noise floor in dBm
        random_state: Random number generator for reproducibility
    """
    
    def __init__(self, config: Dict):
        """
        Initialize channel model.
        
        Args:
            config: Configuration dictionary
            
        TODO:
        - Load channel model parameters from config
        - Initialize random state with seed
        - Set up SNR-to-probability mapping parameters
        """
        self.config = config
        channel_config = config.get('channel_model', {})
        
        self.path_loss_exponent = channel_config.get('path_loss_exponent', 2.8)
        self.shadowing_std = channel_config.get('shadowing_std_db', 7.7)
        self.d0 = channel_config.get('d0_meters', 1000)
        self.pl0 = channel_config.get('pl0_db', 127.41)
        self.noise_floor = channel_config.get('noise_floor_dbm', -174)
        
        # Random state for shadowing
        seed = config.get('simulation', {}).get('random_seed', 42)
        self.random_state = np.random.RandomState(seed)
        
        # SNR thresholds for different SFs (from LoRa specs)
        self.sf_sensitivity = {
            7: -7.5,
            8: -10.0,
            9: -12.5,
            10: -15.0,
            11: -17.5,
            12: -20.0
        }
    
    def calculate_distance(self, pos1: Tuple[float, float], 
                          pos2: Tuple[float, float]) -> float:
        """
        Calculate Euclidean distance between two positions.
        
        Args:
            pos1: (x, y) position in km
            pos2: (x, y) position in km
            
        Returns:
            Distance in meters
        """
        dx = pos1[0] - pos2[0]
        dy = pos1[1] - pos2[1]
        distance_km = np.sqrt(dx**2 + dy**2)
        return distance_km * 1000  # Convert to meters
    
    def calculate_path_loss(self, distance_m: float) -> float:
        """
        Calculate path loss using log-distance model.
        
        Args:
            distance_m: Distance in meters
            
        Returns:
            Path loss in dB
        """
        # Ensure distance is at least d0
        d = max(distance_m, self.d0)
        
        # Log-distance path loss model: PL(d) = PL0 + 10*n*log10(d/d0)
        path_loss = self.pl0 + 10 * self.path_loss_exponent * np.log10(d / self.d0)
        return path_loss
    
    def calculate_shadowing(self) -> float:
        """
        Generate log-normal shadowing component.
        
        Returns:
            Shadowing value in dB (can be positive or negative)
        """
        # Sample from normal distribution with 0 mean and shadowing_std
        shadowing = self.random_state.normal(0, self.shadowing_std)
        return shadowing
    
    def calculate_received_power(self, tx_power_dbm: float, distance_m: float) -> float:
        """
        Calculate received signal power.
        
        Args:
            tx_power_dbm: Transmission power in dBm
            distance_m: Distance in meters
            
        Returns:
            Received power in dBm
        """
        path_loss = self.calculate_path_loss(distance_m)
        shadowing = self.calculate_shadowing()
        
        # RX power = TX power - path loss + shadowing (shadowing can be + or -)
        rx_power = tx_power_dbm - path_loss + shadowing
        return rx_power
    
    def calculate_snr(self, rx_power_dbm: float, bandwidth_khz: float = 125) -> float:
        """
        Calculate Signal-to-Noise Ratio.
        
        Args:
            rx_power_dbm: Received signal power in dBm
            bandwidth_khz: Bandwidth in kHz
            
        Returns:
            SNR in dB
        """
        # Convert bandwidth to Hz
        bandwidth_hz = bandwidth_khz * 1000
        
        # Noise power = noise floor + 10*log10(BW)
        noise_power_dbm = self.noise_floor + 10 * np.log10(bandwidth_hz)
        
        # SNR = RX power - noise power
        snr = rx_power_dbm - noise_power_dbm
        return snr
    
    def get_link_snr(self, tx_power_dbm: float, 
                     pos_tx: Tuple[float, float],
                     pos_rx: Tuple[float, float],
                     bandwidth_khz: float = 125) -> float:
        """
        Calculate end-to-end SNR for a transmission.
        
        Args:
            tx_power_dbm: Transmission power in dBm
            pos_tx: Transmitter position (x, y) in km
            pos_rx: Receiver position (x, y) in km
            bandwidth_khz: Bandwidth in kHz
            
        Returns:
            SNR in dB
        """
        distance_m = self.calculate_distance(pos_tx, pos_rx)
        rx_power = self.calculate_received_power(tx_power_dbm, distance_m)
        snr = self.calculate_snr(rx_power, bandwidth_khz)
        return snr
    
    def get_packet_success_probability(self, snr_db: float, sf: int, 
                                       use_empirical: bool = False) -> float:
        """
        Calculate probability of successful packet reception.
        
        Args:
            snr_db: Received SNR in dB
            sf: Spreading factor (7-12)
            use_empirical: Use empirical model if available
            
        Returns:
            Success probability [0, 1]
        """
        # Get SF-specific sensitivity threshold
        threshold = self.sf_sensitivity.get(sf, -10.0)
        
        # Logistic function for smooth probability transition
        # P_success = 1 / (1 + exp(-(SNR - threshold) / scale))
        scale = 2.5  # dB - controls steepness of transition
        
        prob = 1.0 / (1.0 + np.exp(-(snr_db - threshold) / scale))
        
        # Clamp to [0, 1]
        return np.clip(prob, 0.0, 1.0)
    
    def is_packet_successful(self, snr_db: float, sf: int) -> bool:
        """
        Determine if a packet transmission is successful.
        
        Args:
            snr_db: Received SNR in dB
            sf: Spreading factor
            
        Returns:
            True if packet successfully received, False otherwise
        """
        prob = self.get_packet_success_probability(snr_db, sf)
        random_val = self.random_state.uniform(0, 1)
        return random_val < prob
    
    def get_sensitivity_threshold(self, sf: int) -> float:
        """
        Get receiver sensitivity threshold for given SF.
        
        Args:
            sf: Spreading factor (7-12)
            
        Returns:
            Sensitivity threshold in dB
        """
        return self.sf_sensitivity.get(sf, -10.0)
    
    def calculate_link_budget(self, tx_power_dbm: float, distance_m: float, 
                             sf: int) -> Dict[str, float]:
        """
        Calculate complete link budget for a transmission.
        
        Args:
            tx_power_dbm: Transmission power in dBm
            distance_m: Distance in meters
            sf: Spreading factor
            
        Returns:
            Dictionary with link budget components
        """
        path_loss = self.calculate_path_loss(distance_m)
        shadowing = self.calculate_shadowing()
        rx_power = tx_power_dbm - path_loss + shadowing
        
        bandwidth_hz = self.config.get('lora_parameters', {}).get('bandwidth_khz', 125) * 1000
        noise_power = self.noise_floor + 10 * np.log10(bandwidth_hz)
        snr = rx_power - noise_power
        
        sensitivity = self.get_sensitivity_threshold(sf)
        margin = snr - sensitivity
        
        return {
            'tx_power_dbm': tx_power_dbm,
            'path_loss_db': path_loss,
            'shadowing_db': shadowing,
            'rx_power_dbm': rx_power,
            'noise_power_dbm': noise_power,
            'snr_db': snr,
            'sensitivity_db': sensitivity,
            'margin_db': margin,
            'distance_m': distance_m
        }


# Module-level convenience functions
def get_snr(tx_power_dbm: float, pos_tx: Tuple[float, float], 
            pos_rx: Tuple[float, float], config: Dict) -> float:
    """
    Convenience function to get SNR.
    
    Args:
        tx_power_dbm: Transmission power in dBm
        pos_tx: Transmitter position
        pos_rx: Receiver position
        config: Configuration dictionary
        
    Returns:
        SNR in dB
    """
    channel = ChannelModel(config)
    return channel.get_link_snr(tx_power_dbm, pos_tx, pos_rx)


def is_successful(snr_db: float, sf: int, config: Dict) -> bool:
    """
    Convenience function to check packet success.
    
    Args:
        snr_db: SNR in dB
        sf: Spreading factor
        config: Configuration dictionary
        
    Returns:
        True if successful
    """
    channel = ChannelModel(config)
    return channel.is_packet_successful(snr_db, sf)


if __name__ == "__main__":
    # Test code
    print("Testing ChannelModel class...")
    print("TODO: Add test code after implementation")
