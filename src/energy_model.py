"""
Energy Model Module for LoRaWAN Simulation

TODO:
1. Implement accurate Time-on-Air (ToA) calculation for LoRa
2. Calculate transmission energy based on ToA and TX power
3. Model reception energy consumption
4. Add idle/sleep mode energy calculation
5. Support all SF, BW, CR combinations
6. Validate ToA against LoRa specifications
"""

import numpy as np
from typing import Dict, Optional, Tuple


class EnergyModel:
    """
    Models energy consumption for LoRa transmissions and reception.
    
    Attributes:
        config: Configuration dictionary
        tx_current_ma: Transmit current in mA
        rx_current_ma: Receive current in mA
        idle_current_ua: Idle current in µA
        voltage_v: Supply voltage in V
    """
    
    def __init__(self, config: Dict):
        """
        Initialize energy model.
        
        Args:
            config: Configuration dictionary
            
        TODO:
        - Load energy parameters from config
        - Set default values if not specified
        """
        self.config = config
        energy_config = config.get('energy_model', {})
        
        self.tx_current_ma = energy_config.get('tx_current_ma', 120)
        self.rx_current_ma = energy_config.get('rx_current_ma', 12)
        self.idle_current_ua = energy_config.get('idle_current_ua', 1.5)
        self.voltage_v = energy_config.get('voltage_v', 3.3)
        
        # LoRa parameters for ToA calculation
        lora_config = config.get('lora_parameters', {})
        self.bandwidth_khz = lora_config.get('bandwidth_khz', 125)
        self.coding_rate = lora_config.get('coding_rate', '4/5')
        
        energy_model_config = config.get('energy_model', {})
        self.preamble_symbols = energy_model_config.get('preamble_symbols', 8)
        self.header_enabled = energy_model_config.get('header_enabled', True)
        self.crc_enabled = energy_model_config.get('crc_enabled', True)
        self.low_data_rate_optimize = energy_model_config.get('low_data_rate_optimize', False)
    
    def calculate_time_on_air(self, payload_size: int, sf: int, 
                             bandwidth_khz: Optional[float] = None,
                             coding_rate: Optional[str] = None) -> float:
        """
        Calculate LoRa Time-on-Air using the official formula.
        
        Args:
            payload_size: Payload size in bytes
            sf: Spreading factor (7-12)
            bandwidth_khz: Bandwidth in kHz (default from config)
            coding_rate: Coding rate string like '4/5' (default from config)
            
        Returns:
            Time-on-Air in seconds
        """
        # Use provided or default values
        if bandwidth_khz is None:
            bandwidth_khz = self.bandwidth_khz
        if coding_rate is None:
            coding_rate = self.coding_rate
        
        # Parse coding rate
        cr_num, cr_denom = self.get_coding_rate_fraction(coding_rate)
        
        # Check if low data rate optimization is needed
        de = 1 if self.is_low_data_rate_optimization_needed(sf, bandwidth_khz) else 0
        if self.low_data_rate_optimize:
            de = 1
        
        # Header and CRC flags
        ih = 0 if self.header_enabled else 1
        crc = 1 if self.crc_enabled else 1
        
        # 1. Symbol time (in seconds)
        t_sym = (2 ** sf) / (bandwidth_khz * 1000)
        
        # 2. Preamble time
        t_preamble = (self.preamble_symbols + 4.25) * t_sym
        
        # 3. Payload symbols
        payload_numerator = 8 * payload_size - 4 * sf + 28 + 16 * crc - 20 * ih
        payload_denominator = 4 * (sf - 2 * de)
        
        if payload_denominator <= 0:
            payload_denominator = 1  # Avoid division by zero
        
        payload_symbols_calc = payload_numerator / payload_denominator
        payload_symbols = 8 + max(np.ceil(payload_symbols_calc) * cr_denom, 0)
        
        # 4. Payload time
        t_payload = payload_symbols * t_sym
        
        # 5. Total Time-on-Air
        toa = t_preamble + t_payload
        
        return toa
    
    def calculate_tx_energy(self, payload_size: int, sf: int, 
                           tx_power_dbm: float,
                           bandwidth_khz: Optional[float] = None) -> float:
        """
        Calculate transmission energy consumption.
        
        Args:
            payload_size: Payload size in bytes
            sf: Spreading factor
            tx_power_dbm: Transmission power in dBm
            bandwidth_khz: Bandwidth in kHz (optional)
            
        Returns:
            Energy consumed in joules
        """
        # Calculate Time-on-Air
        toa = self.calculate_time_on_air(payload_size, sf, bandwidth_khz)
        
        # Convert current from mA to A
        current_a = self.tx_current_ma / 1000.0
        
        # Energy = Voltage * Current * Time
        energy_j = self.voltage_v * current_a * toa
        
        return energy_j
    
    def calculate_rx_energy(self, duration_s: float) -> float:
        """
        Calculate reception energy consumption.
        
        Args:
            duration_s: Reception duration in seconds
            
        Returns:
            Energy consumed in joules
        """
        # Convert current from mA to A
        current_a = self.rx_current_ma / 1000.0
        
        # Energy = Voltage * Current * Time
        energy_j = self.voltage_v * current_a * duration_s
        
        return energy_j
    
    def calculate_idle_energy(self, duration_s: float) -> float:
        """
        Calculate idle mode energy consumption.
        
        Args:
            duration_s: Idle duration in seconds
            
        Returns:
            Energy consumed in joules
        """
        # Convert current from µA to A
        current_a = self.idle_current_ua / 1_000_000.0
        
        # Energy = Voltage * Current * Time
        energy_j = self.voltage_v * current_a * duration_s
        
        return energy_j
    
    def get_coding_rate_fraction(self, coding_rate: str) -> Tuple[int, int]:
        """
        Parse coding rate string to numerator and denominator.
        
        Args:
            coding_rate: String like '4/5', '4/6', '4/7', '4/8'
            
        Returns:
            Tuple of (numerator, denominator)
        """
        try:
            parts = coding_rate.split('/')
            numerator = int(parts[0])
            denominator = int(parts[1])
            return (numerator, denominator)
        except (ValueError, IndexError):
            # Default to 4/5
            return (4, 5)
    
    def is_low_data_rate_optimization_needed(self, sf: int, 
                                             bandwidth_khz: float) -> bool:
        """
        Determine if low data rate optimization should be enabled.
        
        Args:
            sf: Spreading factor
            bandwidth_khz: Bandwidth in kHz
            
        Returns:
            True if optimization needed (symbol time > 16 ms)
        """
        # Calculate symbol time in seconds
        t_sym = (2 ** sf) / (bandwidth_khz * 1000)
        
        # Return True if symbol time > 16 ms
        return t_sym > 0.016
    
    def calculate_data_rate(self, sf: int, bandwidth_khz: Optional[float] = None) -> float:
        """
        Calculate effective data rate in bits per second.
        
        Args:
            sf: Spreading factor
            bandwidth_khz: Bandwidth in kHz (optional)
            
        Returns:
            Data rate in bps
        """
        if bandwidth_khz is None:
            bandwidth_khz = self.bandwidth_khz
        
        bw_hz = bandwidth_khz * 1000
        cr_num, cr_denom = self.get_coding_rate_fraction(self.coding_rate)
        
        # Data rate = SF * (BW / 2^SF) * (CR_num / CR_denom)
        data_rate = sf * (bw_hz / (2 ** sf)) * (cr_num / cr_denom)
        
        return data_rate
    
    def get_energy_summary(self, payload_size: int, sf: int, 
                          tx_power_dbm: float) -> Dict[str, float]:
        """
        Get comprehensive energy consumption summary.
        
        Args:
            payload_size: Payload size in bytes
            sf: Spreading factor
            tx_power_dbm: Transmission power in dBm
            
        Returns:
            Dictionary with ToA, energy, and related metrics
        """
        toa = self.calculate_time_on_air(payload_size, sf)
        energy = self.calculate_tx_energy(payload_size, sf, tx_power_dbm)
        data_rate = self.calculate_data_rate(sf)
        
        return {
            'time_on_air_s': toa,
            'tx_energy_j': energy,
            'data_rate_bps': data_rate,
            'payload_size_bytes': payload_size,
            'spreading_factor': sf,
            'tx_power_dbm': tx_power_dbm
        }


# Module-level convenience functions
def get_time_on_air(payload_size: int, sf: int, config: Dict) -> float:
    """
    Convenience function to calculate Time-on-Air.
    
    Args:
        payload_size: Payload size in bytes
        sf: Spreading factor
        config: Configuration dictionary
        
    Returns:
        Time-on-Air in seconds
    """
    energy_model = EnergyModel(config)
    return energy_model.calculate_time_on_air(payload_size, sf)


def get_tx_energy(payload_size: int, sf: int, tx_power_dbm: float, 
                  config: Dict) -> float:
    """
    Convenience function to calculate transmission energy.
    
    Args:
        payload_size: Payload size in bytes
        sf: Spreading factor
        tx_power_dbm: Transmission power in dBm
        config: Configuration dictionary
        
    Returns:
        Energy in joules
    """
    energy_model = EnergyModel(config)
    return energy_model.calculate_tx_energy(payload_size, sf, tx_power_dbm)


if __name__ == "__main__":
    # Test code
    import yaml
    
    print("Testing EnergyModel class...")
    print("TODO: Add test code after implementation")
    
    # Example: verify ToA calculation
    # For SF7, BW=125kHz, PL=51 bytes, ToA should be ~56.6 ms
    # For SF12, BW=125kHz, PL=51 bytes, ToA should be ~2.793 s
