"""
Dataset Explorer - Universal Column Detection and Mapping

Automatically detects, analyzes, and maps any wireless network dataset format.
Displays column meanings, value ranges, and provides mapping suggestions.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Any


# Comprehensive column knowledge base
COLUMN_DEFINITIONS = {
    # Device/Node Identifiers
    'device_id': {
        'aliases': ['node_id', 'Node_ID', 'device', 'Device', 'DeviceID', 'device_eui', 'dev_eui', 'DevEUI'],
        'description': 'Unique device/node identifier',
        'type': 'identifier',
        'required': True
    },
    'gateway_id': {
        'aliases': ['gateway', 'Gateway', 'GatewayID', 'gw_id', 'gateway_eui', 'GW'],
        'description': 'Gateway identifier',
        'type': 'identifier',
        'required': False
    },
    
    # Signal Quality Metrics
    'SNR': {
        'aliases': ['snr', 'Snr', 'SNR_dB', 'snr_db', 'signal_noise_ratio', 'SignalToNoise'],
        'description': 'Signal-to-Noise Ratio (dB)',
        'type': 'signal',
        'range': '(-20 to +15 dB)',
        'required': True,
        'can_generate': True
    },
    'RSSI': {
        'aliases': ['rssi', 'Rssi', 'Signal_Strength', 'signal_strength', 'RSSI_dBm', 'rssi_dbm', 'SignalStrength'],
        'description': 'Received Signal Strength Indicator (dBm)',
        'type': 'signal',
        'range': '(-120 to -30 dBm)',
        'required': False,
        'can_generate': True
    },
    'path_loss': {
        'aliases': ['Path_Loss', 'PathLoss', 'pathloss', 'PL'],
        'description': 'Path loss in signal propagation (dB)',
        'type': 'signal',
        'range': '(30 to 200 dB)',
        'required': False
    },
    
    # Spatial/Location Data
    'latitude': {
        'aliases': ['GPS_Latitude', 'Latitude', 'lat', 'LAT', 'gps_lat'],
        'description': 'GPS Latitude coordinate',
        'type': 'location',
        'range': '(-90 to 90 degrees)',
        'required': False,
        'can_generate': True
    },
    'longitude': {
        'aliases': ['GPS_Longitude', 'Longitude', 'lon', 'LON', 'lng', 'gps_lon'],
        'description': 'GPS Longitude coordinate',
        'type': 'location',
        'range': '(-180 to 180 degrees)',
        'required': False,
        'can_generate': True
    },
    'x_coord': {
        'aliases': ['x', 'X', 'x_position', 'pos_x'],
        'description': 'X coordinate in local space (meters/km)',
        'type': 'location',
        'required': False,
        'can_generate': True
    },
    'y_coord': {
        'aliases': ['y', 'Y', 'y_position', 'pos_y'],
        'description': 'Y coordinate in local space (meters/km)',
        'type': 'location',
        'required': False,
        'can_generate': True
    },
    
    # LoRaWAN Parameters
    'SF': {
        'aliases': ['sf', 'spreading_factor', 'SpreadingFactor', 'datarate', 'DR'],
        'description': 'Spreading Factor (LoRa modulation)',
        'type': 'lora',
        'range': '(7 to 12)',
        'required': False
    },
    'TX_Power': {
        'aliases': ['tx_power', 'TxPower', 'power', 'transmit_power', 'TX_power'],
        'description': 'Transmission power (dBm)',
        'type': 'lora',
        'range': '(2 to 20 dBm)',
        'required': False
    },
    'bandwidth': {
        'aliases': ['BW', 'bw', 'Bandwidth', 'channel_bw'],
        'description': 'Channel bandwidth (Hz/kHz)',
        'type': 'lora',
        'required': False
    },
    
    # Energy Metrics
    'energy_level': {
        'aliases': ['Energy_Level', 'energy', 'Energy', 'battery', 'Battery'],
        'description': 'Device energy level (Joules or %)',
        'type': 'energy',
        'range': '(0 to 1500 J or 0-100%)',
        'required': False
    },
    'energy_consumed': {
        'aliases': ['energy_consumption', 'EnergyConsumption', 'consumed_energy'],
        'description': 'Energy consumed per transmission (Joules)',
        'type': 'energy',
        'required': False
    },
    
    # Network/Topology
    'relay_node': {
        'aliases': ['Relay_Node', 'is_relay', 'IsRelay', 'relay', 'RelayNode'],
        'description': 'Whether node acts as relay (Yes/No or 1/0)',
        'type': 'network',
        'required': False
    },
    'cluster_id': {
        'aliases': ['Cluster_ID', 'cluster', 'ClusterID', 'group_id', 'GroupID'],
        'description': 'Cluster/group assignment',
        'type': 'network',
        'required': False
    },
    'critical_node': {
        'aliases': ['Critical_Node', 'is_critical', 'IsCritical', 'priority'],
        'description': 'Critical node indicator (1/0)',
        'type': 'network',
        'required': False
    },
    
    # Performance Metrics
    'transmission_success': {
        'aliases': ['Transmission_Success', 'success_rate', 'SuccessRate', 'packet_success', 'PDR'],
        'description': 'Transmission success rate (%)',
        'type': 'performance',
        'range': '(0 to 100%)',
        'required': False
    },
    'delay': {
        'aliases': ['End-to-End_Delay', 'end_to_end_delay', 'Delay', 'latency', 'Latency'],
        'description': 'End-to-end delay (milliseconds)',
        'type': 'performance',
        'range': '(0 to 1000 ms)',
        'required': False
    },
    'packet_loss': {
        'aliases': ['packet_loss', 'PacketLoss', 'loss_rate', 'LossRate'],
        'description': 'Packet loss rate (%)',
        'type': 'performance',
        'required': False
    },
    
    # Temporal Data
    'timestamp': {
        'aliases': ['time', 'Time', 'datetime', 'Timestamp', 'DateTime', 'date'],
        'description': 'Measurement timestamp',
        'type': 'temporal',
        'required': False,
        'can_generate': True
    },
    'sequence_number': {
        'aliases': ['seq_num', 'SeqNum', 'sequence', 'frame_counter', 'FrameCounter'],
        'description': 'Packet sequence number',
        'type': 'temporal',
        'required': False
    }
}


def detect_column_type(df: pd.DataFrame, col_name: str) -> Dict[str, Any]:
    """
    Analyze a column and detect its type, range, and characteristics.
    
    Args:
        df: DataFrame
        col_name: Column name
        
    Returns:
        Dictionary with column analysis
    """
    col_data = df[col_name]
    analysis = {
        'column': col_name,
        'dtype': str(col_data.dtype),
        'non_null': int(col_data.notna().sum()),
        'null_count': int(col_data.isna().sum()),
        'unique_values': int(col_data.nunique()),
        'matched_type': None,
        'description': 'Unknown column',
        'value_range': None
    }
    
    # Check against known column types
    col_lower = col_name.lower().replace('_', '').replace(' ', '')
    for std_name, info in COLUMN_DEFINITIONS.items():
        aliases_lower = [a.lower().replace('_', '').replace(' ', '') for a in info['aliases']]
        if col_lower in aliases_lower or col_lower == std_name.lower():
            analysis['matched_type'] = std_name
            analysis['description'] = info['description']
            break
    
    # Compute value range for numeric columns
    if pd.api.types.is_numeric_dtype(col_data):
        valid_data = col_data.dropna()
        if len(valid_data) > 0:
            analysis['value_range'] = {
                'min': float(valid_data.min()),
                'max': float(valid_data.max()),
                'mean': float(valid_data.mean()),
                'std': float(valid_data.std())
            }
    # For categorical/string columns
    else:
        if analysis['unique_values'] <= 20:  # Show unique values if few
            analysis['sample_values'] = col_data.value_counts().head(10).to_dict()
    
    return analysis


def explore_dataset(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Comprehensive dataset exploration and analysis.
    
    Args:
        df: Input DataFrame
        
    Returns:
        Complete dataset exploration report
    """
    report = {
        'basic_info': {
            'num_rows': len(df),
            'num_columns': len(df.columns),
            'memory_usage_mb': df.memory_usage(deep=True).sum() / 1024**2
        },
        'columns': {},
        'detected_parameters': {},
        'missing_critical': [],
        'suggestions': []
    }
    
    # Analyze each column
    for col in df.columns:
        col_analysis = detect_column_type(df, col)
        report['columns'][col] = col_analysis
        
        if col_analysis['matched_type']:
            report['detected_parameters'][col_analysis['matched_type']] = col
    
    # Check for critical missing parameters
    for std_name, info in COLUMN_DEFINITIONS.items():
        if info.get('required') and std_name not in report['detected_parameters']:
            report['missing_critical'].append({
                'parameter': std_name,
                'description': info['description'],
                'can_generate': info.get('can_generate', False)
            })
    
    # Generate suggestions
    if 'device_id' not in report['detected_parameters']:
        report['suggestions'].append("⚠️ No device identifier found. First column will be used as device_id.")
    
    if 'SNR' not in report['detected_parameters']:
        if 'RSSI' in report['detected_parameters']:
            report['suggestions'].append("✓ SNR will be generated from RSSI")
        else:
            report['suggestions'].append("✓ SNR will be synthetically generated")
    
    if 'latitude' not in report['detected_parameters'] and 'x_coord' not in report['detected_parameters']:
        report['suggestions'].append("✓ Device coordinates will be randomly generated")
    
    return report


def print_exploration_report(report: Dict[str, Any]) -> None:
    """
    Print formatted exploration report to console.
    
    Args:
        report: Exploration report from explore_dataset()
    """
    print("\n" + "="*80)
    print("📊 DATASET EXPLORATION REPORT")
    print("="*80)
    
    # Basic info
    print(f"\n📋 Dataset Overview:")
    print(f"   Rows: {report['basic_info']['num_rows']:,}")
    print(f"   Columns: {report['basic_info']['num_columns']}")
    print(f"   Memory: {report['basic_info']['memory_usage_mb']:.2f} MB")
    
    # Detected parameters
    print(f"\n✅ Detected Parameters ({len(report['detected_parameters'])}):")
    for std_name, col_name in report['detected_parameters'].items():
        desc = COLUMN_DEFINITIONS[std_name]['description']
        print(f"   • {std_name:20s} → '{col_name}' ({desc})")
    
    # Column details
    print(f"\n📑 Column Details:")
    for col_name, analysis in report['columns'].items():
        print(f"\n   Column: '{col_name}'")
        print(f"      Type: {analysis['dtype']}")
        print(f"      Non-null: {analysis['non_null']} / {analysis['non_null'] + analysis['null_count']}")
        print(f"      Unique: {analysis['unique_values']}")
        print(f"      Meaning: {analysis['description']}")
        
        if analysis.get('value_range'):
            vr = analysis['value_range']
            print(f"      Range: [{vr['min']:.2f}, {vr['max']:.2f}] (mean: {vr['mean']:.2f}, std: {vr['std']:.2f})")
        
        if analysis.get('sample_values'):
            print(f"      Sample values: {list(analysis['sample_values'].keys())[:5]}")
    
    # Missing critical
    if report['missing_critical']:
        print(f"\n⚠️  Missing Critical Parameters:")
        for missing in report['missing_critical']:
            status = "✓ Can auto-generate" if missing['can_generate'] else "❌ Cannot generate"
            print(f"   • {missing['parameter']:20s} - {missing['description']} ({status})")
    
    # Suggestions
    if report['suggestions']:
        print(f"\n💡 Processing Suggestions:")
        for suggestion in report['suggestions']:
            print(f"   {suggestion}")
    
    print("\n" + "="*80 + "\n")


def create_column_mapping(df: pd.DataFrame) -> Dict[str, str]:
    """
    Create automatic column mapping from dataset to standard names.
    
    Args:
        df: Input DataFrame
        
    Returns:
        Mapping dictionary {original_col: standard_name}
    """
    mapping = {}
    
    for col in df.columns:
        col_lower = col.lower().replace('_', '').replace(' ', '')
        for std_name, info in COLUMN_DEFINITIONS.items():
            aliases_lower = [a.lower().replace('_', '').replace(' ', '') for a in info['aliases']]
            if col_lower in aliases_lower or col_lower == std_name.lower():
                mapping[col] = std_name
                break
    
    return mapping


def apply_column_mapping(df: pd.DataFrame, mapping: Dict[str, str] = None) -> pd.DataFrame:
    """
    Apply column mapping to standardize dataset.
    
    Args:
        df: Input DataFrame
        mapping: Optional custom mapping (auto-detected if None)
        
    Returns:
        DataFrame with standardized column names
    """
    if mapping is None:
        mapping = create_column_mapping(df)
    
    df_result = df.copy()
    
    # Apply renaming
    rename_dict = {}
    for original, standard in mapping.items():
        if original in df_result.columns:
            rename_dict[original] = standard
    
    if rename_dict:
        df_result = df_result.rename(columns=rename_dict)
        print(f"✓ Mapped {len(rename_dict)} columns to standard names")
    
    return df_result


if __name__ == "__main__":
    # Test with sample data
    print("Testing dataset explorer...")
    
    # Create test dataset
    test_df = pd.DataFrame({
        'Node_ID': [f'N{i:04d}' for i in range(1, 101)],
        'GPS_Latitude': np.random.uniform(27, 35, 100),
        'GPS_Longitude': np.random.uniform(85, 95, 100),
        'Signal_Strength': np.random.uniform(-90, -50, 100),
        'Path_Loss': np.random.uniform(30, 60, 100),
        'Relay_Node': np.random.choice(['Yes', 'No'], 100),
        'Energy_Level': np.random.uniform(500, 1500, 100)
    })
    
    # Explore
    report = explore_dataset(test_df)
    print_exploration_report(report)
    
    # Test mapping
    mapped_df = apply_column_mapping(test_df)
    print(f"\nMapped columns: {list(mapped_df.columns)}")
    
    print("\n✅ Dataset explorer test complete!")
