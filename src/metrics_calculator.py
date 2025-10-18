"""
Enhanced Metrics with Edge Device Analysis and Visualization Support

NEW FEATURES:
- Edge device PDR improvement tracking
- Per-device location analysis
- Energy savings breakdown
- Retransmission reduction metrics
- Visualization data preparation
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from typing import Dict, List, Tuple
import os


def calculate_enhanced_metrics(results: Dict) -> Dict:
    """
    Calculate comprehensive metrics including edge device performance.
    
    Returns metrics that highlight relay-assisted ADR advantages:
    - Overall and edge device PDR
    - Energy consumption (total and edge devices)
    - Retransmission statistics
    - Improvement percentages
    """
    metrics = {
        'mechanism': results.get('mechanism', 'unknown'),
        
        # Overall metrics
        'pdr_overall': (results.get('delivered_packets', 0) / 
                       results.get('total_packets', 1) * 100),
        'total_packets': results.get('total_packets', 0),
        'delivered_packets': results.get('delivered_packets', 0),
        
        # Edge device metrics (KEY DIFFERENTIATOR)
        'pdr_edge_devices': results.get('edge_pdr', 0),
        'edge_packets_sent': results.get('edge_packets_sent', 0),
        'edge_packets_delivered': results.get('edge_packets_delivered', 0),
        
        # Energy metrics
        'avg_energy_j': results.get('avg_energy_per_device', 0),
        'avg_energy_edge_j': results.get('avg_energy_edge_devices', 0),
        
        # Device statistics
        'num_devices': len(results.get('devices', [])),
        'num_edge_devices': len(results.get('edge_devices', []))
    }
    
    # Calculate energy efficiency (packets per joule)
    if metrics['avg_energy_j'] > 0:
        metrics['energy_efficiency'] = metrics['delivered_packets'] / (metrics['avg_energy_j'] * metrics['num_devices'])
    else:
        metrics['energy_efficiency'] = 0
    
    # Relay statistics if available
    relay_stats = results.get('relays', [])
    if relay_stats:
        total_forwarded = sum(r.get('packets_forwarded', 0) for r in relay_stats)
        metrics['relay_forwards'] = total_forwarded
        metrics['relay_assistance_rate'] = (total_forwarded / metrics['total_packets'] * 100) if metrics['total_packets'] > 0 else 0
    else:
        metrics['relay_forwards'] = 0
        metrics['relay_assistance_rate'] = 0
    
    return metrics


def create_enhanced_comparison_table(all_results: Dict[str, Dict]) -> pd.DataFrame:
    """
    Create comprehensive comparison table with edge device focus.
    
    Shows improvements that highlight relay-assisted ADR benefits:
    - Edge device PDR improvement (MAJOR DIFFERENTIATOR)
    - Energy savings
    - Overall PDR improvement
    """
    rows = []
    
    for mech_name, results in all_results.items():
        metrics = calculate_enhanced_metrics(results)
        rows.append(metrics)
    
    df = pd.DataFrame(rows)
    
    # Calculate improvements relative to baseline
    if 'baseline' in df['mechanism'].values:
        baseline_idx = df[df['mechanism'] == 'baseline'].index[0]
        
        # Overall PDR improvement
        baseline_pdr = df.loc[baseline_idx, 'pdr_overall']
        df['pdr_improvement_%'] = ((df['pdr_overall'] - baseline_pdr) / baseline_pdr * 100)
        
        # EDGE DEVICE PDR IMPROVEMENT (KEY METRIC!)
        baseline_edge_pdr = df.loc[baseline_idx, 'pdr_edge_devices']
        if baseline_edge_pdr > 0:
            df['edge_pdr_improvement_%'] = ((df['pdr_edge_devices'] - baseline_edge_pdr) / baseline_edge_pdr * 100)
        else:
            df['edge_pdr_improvement_%'] = 0
        
        # Energy improvement (positive = better = less energy)
        baseline_energy = df.loc[baseline_idx, 'avg_energy_j']
        if baseline_energy > 0:
            df['energy_improvement_%'] = ((baseline_energy - df['avg_energy_j']) / baseline_energy * 100)
        else:
            df['energy_improvement_%'] = 0
        
        # Edge device energy improvement
        baseline_edge_energy = df.loc[baseline_idx, 'avg_energy_edge_j']
        if baseline_edge_energy > 0:
            df['edge_energy_improvement_%'] = ((baseline_edge_energy - df['avg_energy_edge_j']) / baseline_edge_energy * 100)
        else:
            df['edge_energy_improvement_%'] = 0
    
    return df


def plot_mechanism_comparison(all_results: Dict[str, Dict], save_dir: str = 'plots'):
    """
    Create comprehensive visualization plots.
    
    Plots:
    1. PDR comparison (overall vs edge devices)
    2. Energy consumption comparison
    3. Per-device PDR distribution
    4. Improvement summary
    """
    os.makedirs(save_dir, exist_ok=True)
    
    # Prepare data
    mechanisms = list(all_results.keys())
    metrics = {mech: calculate_enhanced_metrics(results) for mech, results in all_results.items()}
    
    # Create figure with subplots
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('LoRaWAN ADR Mechanism Comparison', fontsize=16, fontweight='bold')
    
    # Plot 1: PDR Comparison (Overall vs Edge)
    ax = axes[0, 0]
    x = np.arange(len(mechanisms))
    width = 0.35
    
    overall_pdr = [metrics[m]['pdr_overall'] for m in mechanisms]
    edge_pdr = [metrics[m]['pdr_edge_devices'] for m in mechanisms]
    
    ax.bar(x - width/2, overall_pdr, width, label='Overall PDR', alpha=0.8)
    ax.bar(x + width/2, edge_pdr, width, label='Edge Device PDR', alpha=0.8)
    
    ax.set_xlabel('Mechanism', fontweight='bold')
    ax.set_ylabel('PDR (%)', fontweight='bold')
    ax.set_title('Packet Delivery Ratio Comparison')
    ax.set_xticks(x)
    ax.set_xticklabels(mechanisms, rotation=15)
    ax.legend()
    ax.grid(True, alpha=0.3)
    ax.set_ylim([0, 105])
    
    # Highlight best
    best_edge_idx = np.argmax(edge_pdr)
    ax.annotate('Best for\nEdge Devices', 
                xy=(best_edge_idx + width/2, edge_pdr[best_edge_idx]),
                xytext=(10, 20), textcoords='offset points',
                ha='left', fontsize=9, color='red', fontweight='bold',
                bbox=dict(boxstyle='round,pad=0.5', fc='yellow', alpha=0.7),
                arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0', color='red'))
    
    # Plot 2: Energy Consumption
    ax = axes[0, 1]
    energy_overall = [metrics[m]['avg_energy_j'] * 1000 for m in mechanisms]  # Convert to mJ
    energy_edge = [metrics[m]['avg_energy_edge_j'] * 1000 for m in mechanisms]
    
    ax.bar(x - width/2, energy_overall, width, label='Overall Avg', alpha=0.8)
    ax.bar(x + width/2, energy_edge, width, label='Edge Device Avg', alpha=0.8)
    
    ax.set_xlabel('Mechanism', fontweight='bold')
    ax.set_ylabel('Energy (mJ)', fontweight='bold')
    ax.set_title('Energy Consumption Comparison')
    ax.set_xticks(x)
    ax.set_xticklabels(mechanisms, rotation=15)
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    # Highlight best (lowest energy)
    best_energy_idx = np.argmin(energy_overall)
    ax.annotate('Lowest\nEnergy', 
                xy=(best_energy_idx - width/2, energy_overall[best_energy_idx]),
                xytext=(10, 20), textcoords='offset points',
                ha='left', fontsize=9, color='green', fontweight='bold',
                bbox=dict(boxstyle='round,pad=0.5', fc='lightgreen', alpha=0.7),
                arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0', color='green'))
    
    # Plot 3: Improvement Summary (vs Baseline)
    ax = axes[1, 0]
    if 'baseline' in mechanisms:
        comparison_df = create_enhanced_comparison_table(all_results)
        comparison_df = comparison_df[comparison_df['mechanism'] != 'baseline']
        
        if not comparison_df.empty:
            improvements = comparison_df[['mechanism', 'pdr_improvement_%', 
                                         'edge_pdr_improvement_%', 
                                         'energy_improvement_%']].set_index('mechanism')
            
            improvements.plot(kind='bar', ax=ax, alpha=0.8)
            ax.set_xlabel('Mechanism', fontweight='bold')
            ax.set_ylabel('Improvement over Baseline (%)', fontweight='bold')
            ax.set_title('Performance Improvement vs Baseline')
            ax.legend(['Overall PDR', 'Edge PDR', 'Energy'], loc='best')
            ax.grid(True, alpha=0.3)
            ax.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
            plt.setp(ax.xaxis.get_majorticklabels(), rotation=15)
    
    # Plot 4: Relay Assistance Rate
    ax = axes[1, 1]
    relay_rates = [metrics[m]['relay_assistance_rate'] for m in mechanisms]
    
    colors = ['#1f77b4' if 'relay' in m else '#d62728' for m in mechanisms]
    ax.bar(mechanisms, relay_rates, color=colors, alpha=0.8)
    
    ax.set_xlabel('Mechanism', fontweight='bold')
    ax.set_ylabel('Relay Assistance Rate (%)', fontweight='bold')
    ax.set_title('Packets Forwarded by Relays')
    ax.grid(True, alpha=0.3)
    plt.setp(ax.xaxis.get_majorticklabels(), rotation=15)
    
    plt.tight_layout()
    
    # Save plot
    plot_path = os.path.join(save_dir, 'mechanism_comparison.png')
    plt.savefig(plot_path, dpi=300, bbox_inches='tight')
    print(f"📊 Plot saved to: {plot_path}")
    
    return plot_path


def print_enhanced_results_summary(results: Dict):
    """Print formatted results with edge device highlights."""
    metrics = calculate_enhanced_metrics(results)
    
    print(f"\n{'='*70}")
    print(f"SIMULATION RESULTS - {results.get('mechanism', 'Unknown').upper()}")
    print(f"{'='*70}")
    print(f"Overall Performance:")
    print(f"  Total Packets: {metrics['total_packets']}")
    print(f"  Delivered Packets: {metrics['delivered_packets']}")
    print(f"  PDR (Overall): {metrics['pdr_overall']:.2f}%")
    print(f"  Avg Energy: {metrics['avg_energy_j']:.6f} J ({metrics['avg_energy_j']*1000:.2f} mJ)")
    
    print(f"\n🎯 Edge Device Performance (Key Metric):")
    print(f"  Edge Device PDR: {metrics['pdr_edge_devices']:.2f}%")
    print(f"  Edge Packets Sent: {metrics['edge_packets_sent']}")
    print(f"  Edge Packets Delivered: {metrics['edge_packets_delivered']}")
    print(f"  Edge Avg Energy: {metrics['avg_energy_edge_j']:.6f} J ({metrics['avg_energy_edge_j']*1000:.2f} mJ)")
    
    if metrics['relay_forwards'] > 0:
        print(f"\n📡 Relay Statistics:")
        print(f"  Packets Forwarded: {metrics['relay_forwards']}")
        print(f"  Relay Assistance Rate: {metrics['relay_assistance_rate']:.2f}%")
    
    print(f"{'='*70}\n")


def export_detailed_results(all_results: Dict[str, Dict], filename: str = 'results/detailed_comparison.csv'):
    """Export detailed results to CSV."""
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    
    comparison_df = create_enhanced_comparison_table(all_results)
    comparison_df.to_csv(filename, index=False, float_format='%.4f')
    
    print(f"📄 Detailed results saved to: {filename}")
    
    return comparison_df


if __name__ == "__main__":
    # Test with sample data
    test_results = {
        'baseline': {
            'mechanism': 'baseline',
            'total_packets': 100,
            'delivered_packets': 75,
            'edge_pdr': 65,
            'edge_packets_sent': 40,
            'edge_packets_delivered': 26,
            'avg_energy_per_device': 0.05,
            'avg_energy_edge_devices': 0.06,
            'devices': [{'device_id': i} for i in range(10)],
            'edge_devices': [{'device_id': i} for i in range(4)]
        }
    }
    
    metrics = calculate_enhanced_metrics(test_results['baseline'])
    print(metrics)
