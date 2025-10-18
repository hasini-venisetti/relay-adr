"""
Network Topology Generator for Visualization

Creates spatial network layouts for devices, relays, and gateways.
Compatible with enhanced simulation engine.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple


def generate_topology(num_devices: int, num_relays: int, 
                     area_size_km: float = 8.0, 
                     gateway_position: List[float] = None,
                     edge_device_percentage: int = 40,
                     strategic_positioning: bool = True,
                     random_seed: int = 42) -> pd.DataFrame:
    """
    Generate network topology with strategic relay placement.
    
    Args:
        num_devices: Number of end devices
        num_relays: Number of relay nodes
        area_size_km: Square area side length in km
        gateway_position: [x, y] coordinates of gateway (default: center)
        edge_device_percentage: Percentage of devices in weak signal areas
        strategic_positioning: Place relays near edge devices
        random_seed: Random seed for reproducibility
    
    Returns:
        DataFrame with columns: node_id, type, x, y, is_edge
    """
    np.random.seed(random_seed)
    
    # Gateway at center (default)
    if gateway_position is None:
        gateway_position = [area_size_km / 2, area_size_km / 2]
    
    topology = []
    
    # Gateway
    topology.append({
        'node_id': 'GW1',
        'type': 'gateway',
        'x': gateway_position[0],
        'y': gateway_position[1],
        'is_edge': False
    })
    
    # Determine number of edge devices
    num_edge = int(num_devices * edge_device_percentage / 100)
    num_normal = num_devices - num_edge
    
    # Normal devices (closer to gateway, 0-60% of area)
    normal_devices = []
    for i in range(num_normal):
        angle = np.random.uniform(0, 2 * np.pi)
        radius = np.random.uniform(0, area_size_km * 0.3)  # Inner 30%
        
        x = gateway_position[0] + radius * np.cos(angle)
        y = gateway_position[1] + radius * np.sin(angle)
        
        # Keep within bounds
        x = np.clip(x, 0, area_size_km)
        y = np.clip(y, 0, area_size_km)
        
        normal_devices.append({
            'node_id': f'D{i+1}',
            'type': 'device',
            'x': x,
            'y': y,
            'is_edge': False
        })
    
    # Edge devices (far from gateway, 60-100% of area)
    edge_devices = []
    for i in range(num_edge):
        angle = np.random.uniform(0, 2 * np.pi)
        radius = np.random.uniform(area_size_km * 0.6, area_size_km * 0.9)  # Outer ring
        
        x = gateway_position[0] + radius * np.cos(angle)
        y = gateway_position[1] + radius * np.sin(angle)
        
        # Keep within bounds
        x = np.clip(x, 0, area_size_km)
        y = np.clip(y, 0, area_size_km)
        
        edge_devices.append({
            'node_id': f'D{num_normal + i + 1}',
            'type': 'device',
            'x': x,
            'y': y,
            'is_edge': True
        })
    
    # Relays - strategic positioning near edge devices
    relays = []
    if strategic_positioning and num_edge > 0:
        # Place relays halfway between edge devices and gateway
        for i in range(num_relays):
            if i < len(edge_devices):
                # Choose an edge device
                edge_dev = edge_devices[i % len(edge_devices)]
                
                # Place relay halfway to gateway
                x = (edge_dev['x'] + gateway_position[0]) / 2
                y = (edge_dev['y'] + gateway_position[1]) / 2
                
                # Add some randomness
                x += np.random.uniform(-area_size_km * 0.1, area_size_km * 0.1)
                y += np.random.uniform(-area_size_km * 0.1, area_size_km * 0.1)
                
                x = np.clip(x, 0, area_size_km)
                y = np.clip(y, 0, area_size_km)
            else:
                # Circular pattern for extra relays
                angle = 2 * np.pi * i / num_relays
                radius = area_size_km * 0.4
                x = gateway_position[0] + radius * np.cos(angle)
                y = gateway_position[1] + radius * np.sin(angle)
            
            relays.append({
                'node_id': f'R{i+1}',
                'type': 'relay',
                'x': x,
                'y': y,
                'is_edge': False
            })
    else:
        # Circular pattern around gateway
        for i in range(num_relays):
            angle = 2 * np.pi * i / num_relays
            radius = area_size_km * 0.4
            x = gateway_position[0] + radius * np.cos(angle)
            y = gateway_position[1] + radius * np.sin(angle)
            
            relays.append({
                'node_id': f'R{i+1}',
                'type': 'relay',
                'x': x,
                'y': y,
                'is_edge': False
            })
    
    # Combine all nodes
    topology.extend(normal_devices)
    topology.extend(edge_devices)
    topology.extend(relays)
    
    return pd.DataFrame(topology)


def calculate_distance(x1: float, y1: float, x2: float, y2: float) -> float:
    """Calculate Euclidean distance between two points (in km)."""
    return np.sqrt((x1 - x2)**2 + (y1 - y2)**2)


def get_node_position(topology_df: pd.DataFrame, node_id: str) -> Tuple[float, float]:
    """Get (x, y) position of a node."""
    node = topology_df[topology_df['node_id'] == node_id]
    if node.empty:
        return (0, 0)
    return (node.iloc[0]['x'], node.iloc[0]['y'])


def calculate_network_statistics(topology_df: pd.DataFrame) -> Dict:
    """Calculate network statistics."""
    gateway = topology_df[topology_df['type'] == 'gateway'].iloc[0]
    devices = topology_df[topology_df['type'] == 'device']
    relays = topology_df[topology_df['type'] == 'relay']
    
    # Calculate distances to gateway
    distances = []
    for _, device in devices.iterrows():
        dist = calculate_distance(device['x'], device['y'], gateway['x'], gateway['y'])
        distances.append(dist)
    
    stats = {
        'num_devices': len(devices),
        'num_relays': len(relays),
        'num_edge_devices': devices['is_edge'].sum(),
        'avg_distance_to_gw': np.mean(distances),
        'max_distance_to_gw': np.max(distances),
        'min_distance_to_gw': np.min(distances)
    }
    
    return stats


if __name__ == "__main__":
    # Test topology generation
    topology = generate_topology(
        num_devices=30,
        num_relays=8,
        area_size_km=8.0,
        edge_device_percentage=40,
        strategic_positioning=True
    )
    
    print("Network Topology Generated:")
    print(topology.head(10))
    print(f"\nStatistics:")
    print(calculate_network_statistics(topology))
