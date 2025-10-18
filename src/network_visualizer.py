"""
Network Visualization Module

Creates interactive visualizations of network topology, packet transmissions,
and performance metrics using Plotly.
"""

import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from typing import Dict, List, Optional


def create_network_graph(topology_df: pd.DataFrame, 
                         results_df: Optional[pd.DataFrame] = None,
                         show_links: bool = True) -> go.Figure:
    """
    Create interactive network topology visualization.
    
    Args:
        topology_df: DataFrame with node positions (node_id, type, x, y, is_edge)
        results_df: Optional simulation results with transmission paths
        show_links: Whether to show transmission links
    
    Returns:
        Plotly Figure object
    """
    fig = go.Figure()
    
    # Separate nodes by type
    devices = topology_df[topology_df['type'] == 'device']
    edge_devices = devices[devices['is_edge'] == True]
    normal_devices = devices[devices['is_edge'] == False]
    relays = topology_df[topology_df['type'] == 'relay']
    gateway = topology_df[topology_df['type'] == 'gateway']
    
    # Plot normal devices (blue)
    if not normal_devices.empty:
        fig.add_trace(go.Scatter(
            x=normal_devices['x'],
            y=normal_devices['y'],
            mode='markers+text',
            name='Normal Devices',
            marker=dict(
                size=12,
                color='#1f77b4',
                symbol='circle',
                line=dict(width=1, color='white')
            ),
            text=normal_devices['node_id'],
            textposition='top center',
            textfont=dict(size=8),
            hovertemplate='<b>%{text}</b><br>Position: (%{x:.2f}, %{y:.2f}) km<br>Type: Normal Device<extra></extra>'
        ))
    
    # Plot edge devices (red)
    if not edge_devices.empty:
        fig.add_trace(go.Scatter(
            x=edge_devices['x'],
            y=edge_devices['y'],
            mode='markers+text',
            name='Edge Devices (Weak Signal)',
            marker=dict(
                size=12,
                color='#d62728',
                symbol='circle',
                line=dict(width=2, color='orange')
            ),
            text=edge_devices['node_id'],
            textposition='top center',
            textfont=dict(size=8),
            hovertemplate='<b>%{text}</b><br>Position: (%{x:.2f}, %{y:.2f}) km<br>Type: Edge Device<extra></extra>'
        ))
    
    # Plot relays (orange diamonds)
    if not relays.empty:
        fig.add_trace(go.Scatter(
            x=relays['x'],
            y=relays['y'],
            mode='markers+text',
            name='Relays',
            marker=dict(
                size=20,
                color='#ff7f0e',
                symbol='diamond',
                line=dict(width=2, color='white')
            ),
            text=relays['node_id'],
            textposition='top center',
            textfont=dict(size=10, color='white'),
            hovertemplate='<b>%{text}</b><br>Position: (%{x:.2f}, %{y:.2f}) km<br>Type: Relay<extra></extra>'
        ))
    
    # Plot gateway (green star)
    fig.add_trace(go.Scatter(
        x=gateway['x'],
        y=gateway['y'],
        mode='markers+text',
        name='Gateway',
        marker=dict(
            size=30,
            color='#2ca02c',
            symbol='star',
            line=dict(width=2, color='white')
        ),
        text=gateway['node_id'],
        textposition='bottom center',
        textfont=dict(size=12, color='white'),
        hovertemplate='<b>%{text}</b><br>Position: (%{x:.2f}, %{y:.2f}) km<br>Type: Gateway<extra></extra>'
    ))
    
    # Add transmission links if results available
    if results_df is not None and show_links and 'relay_used' in results_df.columns:
        gateway_pos = gateway.iloc[0]
        
        # Group by relay usage
        direct_transmissions = results_df[results_df['relay_used'] == False]
        relay_transmissions = results_df[results_df['relay_used'] == True]
        
        # Direct transmissions (device -> gateway)
        for _, row in direct_transmissions.iterrows():
            device = topology_df[topology_df['node_id'] == row.get('device_id', '')]
            if device.empty:
                continue
            device = device.iloc[0]
            
            color = '#2ca02c' if row.get('delivered', True) else '#d62728'
            dash = 'solid' if row.get('delivered', True) else 'dash'
            
            fig.add_trace(go.Scatter(
                x=[device['x'], gateway_pos['x']],
                y=[device['y'], gateway_pos['y']],
                mode='lines',
                line=dict(color=color, width=1, dash=dash),
                showlegend=False,
                hoverinfo='skip',
                opacity=0.3
            ))
        
        # Relay transmissions (device -> relay -> gateway)
        for _, row in relay_transmissions.iterrows():
            device = topology_df[topology_df['node_id'] == row.get('device_id', '')]
            if device.empty or pd.isna(row.get('relay_node')):
                continue
            device = device.iloc[0]
            
            relay = topology_df[topology_df['node_id'] == row.get('relay_node', '')]
            if relay.empty:
                continue
            relay = relay.iloc[0]
            
            # Device -> Relay (orange dashed)
            fig.add_trace(go.Scatter(
                x=[device['x'], relay['x']],
                y=[device['y'], relay['y']],
                mode='lines',
                line=dict(color='#ff7f0e', width=1.5, dash='dot'),
                showlegend=False,
                hoverinfo='skip',
                opacity=0.4
            ))
            
            # Relay -> Gateway (orange solid)
            color = '#2ca02c' if row.get('delivered', True) else '#d62728'
            fig.add_trace(go.Scatter(
                x=[relay['x'], gateway_pos['x']],
                y=[relay['y'], gateway_pos['y']],
                mode='lines',
                line=dict(color=color, width=1.5),
                showlegend=False,
                hoverinfo='skip',
                opacity=0.4
            ))
    
    # Layout
    fig.update_layout(
        title={
            'text': '🗺️ LoRaWAN Network Topology',
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 20, 'color': '#1f77b4'}
        },
        xaxis=dict(
            title='X Position (km)',
            showgrid=True,
            gridcolor='lightgray',
            zeroline=False
        ),
        yaxis=dict(
            title='Y Position (km)',
            showgrid=True,
            gridcolor='lightgray',
            zeroline=False,
            scaleanchor='x',
            scaleratio=1
        ),
        showlegend=True,
        legend=dict(
            x=1.02,
            y=1,
            bgcolor='rgba(255, 255, 255, 0.9)',
            bordercolor='lightgray',
            borderwidth=1
        ),
        hovermode='closest',
        height=600,
        plot_bgcolor='#f8f9fa',
        paper_bgcolor='white'
    )
    
    return fig


def create_performance_plots(comparison_df: pd.DataFrame) -> Dict[str, go.Figure]:
    """
    Create performance comparison plots.
    
    Args:
        comparison_df: DataFrame with mechanism comparison metrics
    
    Returns:
        Dictionary of Plotly figures
    """
    figures = {}
    
    # PDR Comparison
    fig_pdr = go.Figure()
    
    fig_pdr.add_trace(go.Bar(
        x=comparison_df['mechanism'],
        y=comparison_df['pdr_overall'],
        name='Overall PDR',
        marker_color='#1f77b4',
        text=comparison_df['pdr_overall'].round(1),
        texttemplate='%{text}%',
        textposition='outside'
    ))
    
    if 'pdr_edge_devices' in comparison_df.columns:
        fig_pdr.add_trace(go.Bar(
            x=comparison_df['mechanism'],
            y=comparison_df['pdr_edge_devices'],
            name='Edge Device PDR',
            marker_color='#ff7f0e',
            text=comparison_df['pdr_edge_devices'].round(1),
            texttemplate='%{text}%',
            textposition='outside'
        ))
    
    fig_pdr.update_layout(
        title='📊 Packet Delivery Ratio Comparison',
        xaxis_title='Mechanism',
        yaxis_title='PDR (%)',
        barmode='group',
        height=400,
        yaxis=dict(range=[0, 105])
    )
    
    figures['pdr'] = fig_pdr
    
    # Energy Comparison
    fig_energy = go.Figure()
    
    fig_energy.add_trace(go.Bar(
        x=comparison_df['mechanism'],
        y=comparison_df['avg_energy_j'] * 1000,  # Convert to mJ
        marker_color=['#adb5bd', '#6c757d', '#2ca02c'],
        text=(comparison_df['avg_energy_j'] * 1000).round(2),
        texttemplate='%{text} mJ',
        textposition='outside'
    ))
    
    fig_energy.update_layout(
        title='⚡ Energy Consumption Comparison',
        xaxis_title='Mechanism',
        yaxis_title='Average Energy (mJ)',
        height=400
    )
    
    figures['energy'] = fig_energy
    
    # Improvement Summary (if available)
    if 'pdr_improvement_%' in comparison_df.columns:
        improvement_df = comparison_df[comparison_df['mechanism'] != 'baseline'].copy()
        
        if not improvement_df.empty:
            fig_improvement = go.Figure()
            
            metrics = ['pdr_improvement_%', 'edge_pdr_improvement_%', 'energy_improvement_%']
            colors = ['#1f77b4', '#ff7f0e', '#2ca02c']
            names = ['Overall PDR', 'Edge PDR', 'Energy Savings']
            
            for metric, color, name in zip(metrics, colors, names):
                if metric in improvement_df.columns:
                    fig_improvement.add_trace(go.Bar(
                        x=improvement_df['mechanism'],
                        y=improvement_df[metric],
                        name=name,
                        marker_color=color
                    ))
            
            fig_improvement.update_layout(
                title='📈 Performance Improvement vs Baseline',
                xaxis_title='Mechanism',
                yaxis_title='Improvement (%)',
                barmode='group',
                height=400
            )
            
            # Add zero line
            fig_improvement.add_hline(y=0, line_dash='dash', line_color='gray')
            
            figures['improvement'] = fig_improvement
    
    return figures


def create_heatmap(topology_df: pd.DataFrame, 
                   metric_values: Dict[str, float],
                   metric_name: str = 'PDR') -> go.Figure:
    """
    Create heatmap of network metric distribution.
    
    Args:
        topology_df: Network topology
        metric_values: Dict mapping node_id to metric value
        metric_name: Name of metric being visualized
    
    Returns:
        Plotly Figure
    """
    # Create grid
    devices = topology_df[topology_df['type'] == 'device']
    
    x_vals = []
    y_vals = []
    z_vals = []
    
    for node_id, value in metric_values.items():
        node = topology_df[topology_df['node_id'] == node_id]
        if not node.empty:
            x_vals.append(node.iloc[0]['x'])
            y_vals.append(node.iloc[0]['y'])
            z_vals.append(value)
    
    fig = go.Figure(data=go.Scatter(
        x=x_vals,
        y=y_vals,
        mode='markers',
        marker=dict(
            size=20,
            color=z_vals,
            colorscale='RdYlGn',
            showscale=True,
            colorbar=dict(title=metric_name)
        ),
        text=[f'{v:.1f}%' for v in z_vals],
        hovertemplate='Position: (%{x:.2f}, %{y:.2f})<br>' + metric_name + ': %{text}<extra></extra>'
    ))
    
    fig.update_layout(
        title=f'🌡️ {metric_name} Heatmap',
        xaxis_title='X Position (km)',
        yaxis_title='Y Position (km)',
        height=500
    )
    
    return fig


if __name__ == "__main__":
    # Test visualization
    from network_topology import generate_topology
    
    topology = generate_topology(30, 8, 8.0, edge_device_percentage=40)
    
    fig = create_network_graph(topology)
    print("Network graph created successfully!")
