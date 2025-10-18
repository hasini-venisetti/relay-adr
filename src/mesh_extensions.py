"""
Mesh Network Extensions for Advanced Analysis

Optional module for enhanced mesh network features:
- Clustering analysis
- Critical node identification
- Multi-hop routing
- Path loss modeling
- Network coverage analysis
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from sklearn.cluster import KMeans, DBSCAN


def identify_clusters(topology_df: pd.DataFrame, n_clusters: int = None, method: str = 'kmeans') -> pd.DataFrame:
    """
    Identify device clusters in network topology.
    
    Args:
        topology_df: Network topology DataFrame
        n_clusters: Number of clusters (auto-detect if None)
        method: 'kmeans' or 'dbscan'
        
    Returns:
        Topology with cluster assignments
    """
    devices = topology_df[topology_df['type'].isin(['end_device', 'edge_device'])].copy()
    
    if len(devices) < 3:
        print("⚠ Too few devices for clustering")
        topology_df['cluster_id'] = -1
        return topology_df
    
    # Extract coordinates
    X = devices[['x', 'y']].values
    
    if method == 'kmeans':
        if n_clusters is None:
            # Auto-determine optimal clusters (elbow method)
            n_clusters = min(5, max(2, len(devices) // 10))
        
        kmeans = KMeans(n_clusters=n_clusters, random_state=42)
        clusters = kmeans.fit_predict(X)
        
    elif method == 'dbscan':
        # Density-based clustering
        eps = (devices['x'].std() + devices['y'].std()) / 4  # Auto-determine eps
        dbscan = DBSCAN(eps=eps, min_samples=3)
        clusters = dbscan.fit_predict(X)
    
    else:
        raise ValueError(f"Unknown clustering method: {method}")
    
    # Assign clusters
    topology_df = topology_df.copy()
    topology_df['cluster_id'] = -1
    
    device_indices = topology_df[topology_df['type'].isin(['end_device', 'edge_device'])].index
    topology_df.loc[device_indices, 'cluster_id'] = clusters
    
    print(f"✓ Identified {len(set(clusters)) - (1 if -1 in clusters else 0)} clusters using {method}")
    
    return topology_df


def identify_critical_nodes(topology_df: pd.DataFrame, df: pd.DataFrame = None) -> pd.DataFrame:
    """
    Identify critical nodes based on connectivity and traffic.
    
    Critical criteria:
    - High centrality (many nearby devices)
    - High traffic volume
    - Edge devices with poor connectivity
    
    Args:
        topology_df: Network topology
        df: Optional dataset for traffic analysis
        
    Returns:
        Topology with is_critical flag
    """
    topology_df = topology_df.copy()
    topology_df['is_critical'] = False
    
    devices = topology_df[topology_df['type'].isin(['end_device', 'edge_device'])]
    
    # Criterion 1: Centrality (devices with many nearby neighbors)
    for idx, device in devices.iterrows():
        x, y = device['x'], device['y']
        
        # Count nearby devices (within 2 km)
        distances = np.sqrt((devices['x'] - x)**2 + (devices['y'] - y)**2)
        nearby_count = (distances < 2.0).sum() - 1  # Exclude self
        
        if nearby_count >= len(devices) * 0.2:  # 20% threshold
            topology_df.loc[idx, 'is_critical'] = True
    
    # Criterion 2: Edge devices (far from gateway)
    gateway = topology_df[topology_df['type'] == 'gateway'].iloc[0]
    gw_x, gw_y = gateway['x'], gateway['y']
    
    for idx, device in devices.iterrows():
        distance_to_gw = np.sqrt((device['x'] - gw_x)**2 + (device['y'] - gw_y)**2)
        
        # Mark as critical if in outer 30% of coverage area
        if distance_to_gw > 0.7 * topology_df['x'].max():
            topology_df.loc[idx, 'is_critical'] = True
    
    # Criterion 3: Traffic volume (if dataset provided)
    if df is not None and 'device_id' in df.columns:
        traffic_counts = df['device_id'].value_counts()
        high_traffic_threshold = traffic_counts.quantile(0.8)
        
        for idx, device in devices.iterrows():
            if device['node_id'] in traffic_counts:
                if traffic_counts[device['node_id']] >= high_traffic_threshold:
                    topology_df.loc[idx, 'is_critical'] = True
    
    critical_count = topology_df['is_critical'].sum()
    print(f"✓ Identified {critical_count} critical nodes ({critical_count/len(devices)*100:.1f}% of devices)")
    
    return topology_df


def calculate_path_loss(distance_km: float, frequency_mhz: float = 868, 
                       environment: str = 'suburban') -> float:
    """
    Calculate path loss using Okumura-Hata model.
    
    Args:
        distance_km: Distance in kilometers
        frequency_mhz: Frequency in MHz (default: 868 MHz for LoRa EU)
        environment: 'urban', 'suburban', or 'rural'
        
    Returns:
        Path loss in dB
    """
    d = max(distance_km, 0.001)  # Minimum 1 meter
    f = frequency_mhz
    
    # Okumura-Hata model
    if environment == 'urban':
        a_hm = 3.2 * (np.log10(11.75 * 1.5))**2 - 4.97  # Mobile height correction
        pl = 69.55 + 26.16 * np.log10(f) - 13.82 * np.log10(30) + (44.9 - 6.55 * np.log10(30)) * np.log10(d) - a_hm
    elif environment == 'suburban':
        pl = 127.41 + 2.8 * np.log10(d * 1000)  # Simplified suburban model
    else:  # rural
        pl = 100.0 + 23.5 * np.log10(f / 100) + 40 * np.log10(d) - 18 * np.log10(1.5) - 18 * np.log10(30)
    
    return pl


def analyze_network_coverage(topology_df: pd.DataFrame, max_distance_km: float = 10.0) -> Dict:
    """
    Analyze network coverage and connectivity.
    
    Args:
        topology_df: Network topology
        max_distance_km: Maximum coverage distance
        
    Returns:
        Dictionary with coverage metrics
    """
    gateway = topology_df[topology_df['type'] == 'gateway'].iloc[0]
    gw_x, gw_y = gateway['x'], gateway['y']
    
    devices = topology_df[topology_df['type'].isin(['end_device', 'edge_device'])]
    relays = topology_df[topology_df['type'] == 'relay']
    
    # Calculate distances to gateway
    distances_to_gw = np.sqrt((devices['x'] - gw_x)**2 + (devices['y'] - gw_y)**2)
    
    # Device coverage
    devices_in_range = (distances_to_gw <= max_distance_km).sum()
    devices_out_of_range = len(devices) - devices_in_range
    
    # Relay coverage
    devices_covered_by_relay = 0
    for _, relay in relays.iterrows():
        distances_to_relay = np.sqrt((devices['x'] - relay['x'])**2 + (devices['y'] - relay['y'])**2)
        devices_covered_by_relay += (distances_to_relay <= max_distance_km / 2).sum()
    
    # Overlap (devices covered by both gateway and relay)
    overlap = devices_covered_by_relay - devices_out_of_range if devices_covered_by_relay > devices_out_of_range else 0
    
    metrics = {
        'total_devices': len(devices),
        'devices_in_gw_range': devices_in_range,
        'devices_out_of_gw_range': devices_out_of_range,
        'devices_covered_by_relay': min(devices_covered_by_relay, len(devices)),
        'coverage_ratio': devices_in_range / len(devices),
        'relay_coverage_ratio': min(devices_covered_by_relay / len(devices), 1.0),
        'avg_distance_to_gw': distances_to_gw.mean(),
        'max_distance_to_gw': distances_to_gw.max()
    }
    
    print("\n📡 Network Coverage Analysis:")
    print(f"   • Total Devices: {metrics['total_devices']}")
    print(f"   • In Gateway Range: {metrics['devices_in_gw_range']} ({metrics['coverage_ratio']*100:.1f}%)")
    print(f"   • Relay-Assisted: {metrics['devices_covered_by_relay']} ({metrics['relay_coverage_ratio']*100:.1f}%)")
    print(f"   • Avg Distance to GW: {metrics['avg_distance_to_gw']:.2f} km")
    
    return metrics


def calculate_multi_hop_paths(topology_df: pd.DataFrame, source_id: str, target_id: str, 
                              max_hops: int = 3) -> List[List[str]]:
    """
    Calculate multi-hop relay paths between nodes.
    
    Args:
        topology_df: Network topology
        source_id: Source node ID
        target_id: Target node ID (usually gateway)
        max_hops: Maximum number of hops
        
    Returns:
        List of paths (each path is list of node IDs)
    """
    import networkx as nx
    
    # Build network graph
    G = nx.Graph()
    
    # Add all nodes
    for _, node in topology_df.iterrows():
        G.add_node(node['node_id'], pos=(node['x'], node['y']), type=node['type'])
    
    # Add edges based on proximity (simplified connectivity model)
    max_link_distance = 5.0  # km
    
    for i, node1 in topology_df.iterrows():
        for j, node2 in topology_df.iterrows():
            if i >= j:
                continue
            
            distance = np.sqrt((node1['x'] - node2['x'])**2 + (node1['y'] - node2['y'])**2)
            
            if distance <= max_link_distance:
                G.add_edge(node1['node_id'], node2['node_id'], weight=distance)
    
    # Find paths
    try:
        all_paths = list(nx.all_simple_paths(G, source_id, target_id, cutoff=max_hops))
        return all_paths[:5]  # Return top 5 shortest paths
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return []


def enhance_topology_with_mesh_features(topology_df: pd.DataFrame, df: pd.DataFrame = None) -> pd.DataFrame:
    """
    Add all mesh network features to topology.
    
    Args:
        topology_df: Base topology
        df: Optional dataset
        
    Returns:
        Enhanced topology with clustering, critical nodes, etc.
    """
    print("\n🔧 Enhancing topology with mesh features...")
    
    topology = topology_df.copy()
    
    # Add clusters
    topology = identify_clusters(topology, method='kmeans')
    
    # Add critical nodes
    topology = identify_critical_nodes(topology, df)
    
    # Analyze coverage
    coverage = analyze_network_coverage(topology)
    
    print("✅ Mesh features added\n")
    
    return topology


if __name__ == "__main__":
    print("Testing Mesh Extensions...")
    
    # Create test topology
    test_topology = pd.DataFrame([
        {'node_id': 'GW1', 'type': 'gateway', 'x': 6, 'y': 6},
        {'node_id': 'R1', 'type': 'relay', 'x': 3, 'y': 3},
        {'node_id': 'R2', 'type': 'relay', 'x': 9, 'y': 9},
    ] + [
        {'node_id': f'D{i:03d}', 'type': 'end_device' if i % 2 == 0 else 'edge_device',
         'x': np.random.uniform(0, 12), 'y': np.random.uniform(0, 12)}
        for i in range(1, 21)
    ])
    
    # Test mesh features
    enhanced = enhance_topology_with_mesh_features(test_topology)
    
    print("\n📊 Enhanced Topology Columns:")
    print(enhanced.columns.tolist())
    print(f"\n✓ Clusters: {enhanced['cluster_id'].nunique() - 1}")
    print(f"✓ Critical Nodes: {enhanced['is_critical'].sum()}")
    
    print("\n✅ Mesh extensions test complete!")
