"""
Report Generator for Relay-Assisted ADR Platform

Generates comprehensive analysis reports including:
- Summary tables (PDR, energy, retransmissions, relay usage)
- Comparative visualizations (bar charts, line plots)
- Export functions (CSV, PNG, HTML)
- Statistical analysis
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import plotly.graph_objects as go
import plotly.express as px
from typing import Dict, List, Optional
from pathlib import Path


class ReportGenerator:
    """Generate comprehensive analysis reports from simulation results."""
    
    def __init__(self, output_dir: str = 'results'):
        """
        Initialize report generator.
        
        Args:
            output_dir: Directory for saving reports
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
    
    def create_summary_table(self, all_results: Dict) -> pd.DataFrame:
        """
        Create summary comparison table.
        
        Args:
            all_results: Dictionary of mechanism results
            
        Returns:
            DataFrame with comparative metrics
        """
        data = []
        
        for mech_name, results in all_results.items():
            data.append({
                'Mechanism': mech_name.replace('_', ' ').title(),
                'PDR (%)': round(results['pdr'], 2),
                'Packets Delivered': results['delivered_packets'],
                'Total Packets': results['total_packets'],
                'Avg Energy (mJ)': round(results['avg_energy_j'] * 1000, 2),
                'Avg Retransmissions': round(results['avg_retransmissions'], 2),
                'Relay Usage (%)': round(results.get('relay_usage', 0), 2)
            })
        
        df = pd.DataFrame(data)
        
        # Calculate improvements vs baseline
        if 'Baseline' in df['Mechanism'].values:
            baseline_pdr = df[df['Mechanism'] == 'Baseline']['PDR (%)'].values[0]
            baseline_energy = df[df['Mechanism'] == 'Baseline']['Avg Energy (mJ)'].values[0]
            
            df['PDR Improvement (%)'] = round(((df['PDR (%)'] - baseline_pdr) / baseline_pdr) * 100, 1)
            df['Energy Savings (%)'] = round(((baseline_energy - df['Avg Energy (mJ)']) / baseline_energy) * 100, 1)
        
        return df
    
    def create_comparison_charts(self, all_results: Dict) -> Dict[str, go.Figure]:
        """
        Create interactive comparison charts using Plotly.
        
        Args:
            all_results: Dictionary of mechanism results
            
        Returns:
            Dictionary of Plotly figures
        """
        figures = {}
        summary_df = self.create_summary_table(all_results)
        
        # PDR Comparison
        fig_pdr = px.bar(
            summary_df,
            x='Mechanism',
            y='PDR (%)',
            title='Packet Delivery Ratio Comparison',
            color='Mechanism',
            text='PDR (%)',
            color_discrete_sequence=px.colors.qualitative.Set2
        )
        fig_pdr.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
        fig_pdr.update_layout(showlegend=False, yaxis_range=[0, 100])
        figures['pdr'] = fig_pdr
        
        # Energy Comparison
        fig_energy = px.bar(
            summary_df,
            x='Mechanism',
            y='Avg Energy (mJ)',
            title='Average Energy Consumption',
            color='Mechanism',
            text='Avg Energy (mJ)',
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        fig_energy.update_traces(texttemplate='%{text:.1f} mJ', textposition='outside')
        fig_energy.update_layout(showlegend=False)
        figures['energy'] = fig_energy
        
        # Relay Usage
        if summary_df['Relay Usage (%)'].sum() > 0:
            fig_relay = px.bar(
                summary_df[summary_df['Relay Usage (%)'] > 0],
                x='Mechanism',
                y='Relay Usage (%)',
                title='Relay Node Utilization',
                color='Mechanism',
                text='Relay Usage (%)',
                color_discrete_sequence=px.colors.qualitative.Safe
            )
            fig_relay.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
            fig_relay.update_layout(showlegend=False, yaxis_range=[0, 100])
            figures['relay'] = fig_relay
        
        # Combined Metrics
        fig_combined = go.Figure()
        
        for mech in summary_df['Mechanism']:
            mech_data = summary_df[summary_df['Mechanism'] == mech].iloc[0]
            fig_combined.add_trace(go.Scatterpolar(
                r=[
                    mech_data['PDR (%)'],
                    100 - mech_data['Avg Energy (mJ)'] / 4,  # Normalize energy
                    100 - mech_data['Avg Retransmissions'] * 33,  # Normalize retrans
                    mech_data['Relay Usage (%)'] if mech_data['Relay Usage (%)'] > 0 else 50
                ],
                theta=['PDR', 'Energy Efficiency', 'Reliability', 'Relay Usage'],
                fill='toself',
                name=mech
            ))
        
        fig_combined.update_layout(
            polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
            title='Multi-Metric Performance Comparison',
            showlegend=True
        )
        figures['combined'] = fig_combined
        
        return figures
    
    def create_static_plots(self, all_results: Dict, output_path: str = None) -> str:
        """
        Create static matplotlib plots for reports.
        
        Args:
            all_results: Dictionary of mechanism results
            output_path: Path to save figure
            
        Returns:
            Path to saved figure
        """
        if output_path is None:
            output_path = self.output_dir / 'comparison_report.png'
        
        summary_df = self.create_summary_table(all_results)
        
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        fig.suptitle('Relay Mechanism Performance Comparison', fontsize=16, fontweight='bold')
        
        # PDR Chart
        ax1 = axes[0, 0]
        summary_df.plot(x='Mechanism', y='PDR (%)', kind='bar', ax=ax1, color='#2ca02c', legend=False)
        ax1.set_title('Packet Delivery Ratio', fontweight='bold')
        ax1.set_ylabel('PDR (%)')
        ax1.set_ylim(0, 100)
        ax1.grid(axis='y', alpha=0.3)
        
        # Energy Chart
        ax2 = axes[0, 1]
        summary_df.plot(x='Mechanism', y='Avg Energy (mJ)', kind='bar', ax=ax2, color='#ff7f0e', legend=False)
        ax2.set_title('Energy Consumption', fontweight='bold')
        ax2.set_ylabel('Energy (mJ)')
        ax2.grid(axis='y', alpha=0.3)
        
        # Retransmissions Chart
        ax3 = axes[1, 0]
        summary_df.plot(x='Mechanism', y='Avg Retransmissions', kind='bar', ax=ax3, color='#d62728', legend=False)
        ax3.set_title('Average Retransmissions', fontweight='bold')
        ax3.set_ylabel('Retransmissions')
        ax3.grid(axis='y', alpha=0.3)
        
        # Relay Usage Chart
        ax4 = axes[1, 1]
        relay_data = summary_df[summary_df['Relay Usage (%)'] > 0]
        if len(relay_data) > 0:
            relay_data.plot(x='Mechanism', y='Relay Usage (%)', kind='bar', ax=ax4, color='#9467bd', legend=False)
            ax4.set_title('Relay Utilization', fontweight='bold')
            ax4.set_ylabel('Usage (%)')
            ax4.set_ylim(0, 100)
            ax4.grid(axis='y', alpha=0.3)
        else:
            ax4.text(0.5, 0.5, 'No Relay Usage', ha='center', va='center', transform=ax4.transAxes)
            ax4.set_title('Relay Utilization', fontweight='bold')
        
        plt.tight_layout()
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        print(f"✓ Static plots saved to {output_path}")
        plt.close()
        
        return str(output_path)
    
    def export_detailed_results(self, all_results: Dict):
        """
        Export detailed results to CSV files.
        
        Args:
            all_results: Dictionary of mechanism results
        """
        # Export summary
        summary_df = self.create_summary_table(all_results)
        summary_path = self.output_dir / 'summary_comparison.csv'
        summary_df.to_csv(summary_path, index=False)
        print(f"✓ Summary saved to {summary_path}")
        
        # Export detailed results for each mechanism
        for mech_name, results in all_results.items():
            if 'results_df' in results:
                detail_path = self.output_dir / f'{mech_name}_detailed.csv'
                results['results_df'].to_csv(detail_path, index=False)
                print(f"✓ {mech_name} details saved to {detail_path}")
    
    def print_summary_report(self, all_results: Dict):
        """
        Print formatted summary report to console.
        
        Args:
            all_results: Dictionary of mechanism results
        """
        print("\n" + "="*70)
        print("PERFORMANCE SUMMARY REPORT")
        print("="*70 + "\n")
        
        summary_df = self.create_summary_table(all_results)
        print(summary_df.to_string(index=False))
        
        print("\n" + "="*70)
        print("KEY INSIGHTS")
        print("="*70)
        
        # Best PDR
        best_pdr = summary_df.loc[summary_df['PDR (%)'].idxmax()]
        print(f"\n🏆 Best PDR: {best_pdr['Mechanism']} ({best_pdr['PDR (%)']:.1f}%)")
        
        # Best Energy
        best_energy = summary_df.loc[summary_df['Avg Energy (mJ)'].idxmin()]
        print(f"⚡ Lowest Energy: {best_energy['Mechanism']} ({best_energy['Avg Energy (mJ)']:.1f} mJ)")
        
        # Best Overall (if relay-assisted exists)
        if 'Adr Relay' in summary_df['Mechanism'].values:
            relay_row = summary_df[summary_df['Mechanism'] == 'Adr Relay'].iloc[0]
            if 'PDR Improvement (%)' in summary_df.columns:
                print(f"\n✨ Relay-Assisted ADR Improvements:")
                print(f"   • PDR: +{relay_row['PDR Improvement (%)']:.1f}% vs baseline")
                print(f"   • Energy: {relay_row['Energy Savings (%)']:+.1f}% vs baseline")
                print(f"   • Relay Usage: {relay_row['Relay Usage (%)']:.1f}%")
        
        print("\n" + "="*70 + "\n")
    
    def generate_full_report(self, all_results: Dict):
        """
        Generate complete analysis report with all outputs.
        
        Args:
            all_results: Dictionary of mechanism results
        """
        print("\n📊 Generating Comprehensive Report...")
        
        # Create summary table
        summary_df = self.create_summary_table(all_results)
        
        # Export CSVs
        self.export_detailed_results(all_results)
        
        # Create visualizations
        self.create_static_plots(all_results)
        
        # Print console summary
        self.print_summary_report(all_results)
        
        print(f"\n✅ Full report generated in '{self.output_dir}' directory")
        print(f"   • summary_comparison.csv")
        print(f"   • comparison_report.png")
        print(f"   • [mechanism]_detailed.csv (for each mechanism)")


if __name__ == "__main__":
    print("Testing Report Generator...")
    
    # Mock results
    mock_results = {
        'baseline': {
            'mechanism': 'baseline',
            'total_packets': 100,
            'delivered_packets': 75,
            'pdr': 75.0,
            'avg_energy_j': 0.145,
            'avg_retransmissions': 1.2,
            'relay_usage': 0.0,
            'results_df': pd.DataFrame({'test': [1, 2, 3]})
        },
        'relay_only': {
            'mechanism': 'relay_only',
            'total_packets': 100,
            'delivered_packets': 85,
            'pdr': 85.0,
            'avg_energy_j': 0.168,
            'avg_retransmissions': 0.9,
            'relay_usage': 45.0,
            'results_df': pd.DataFrame({'test': [1, 2, 3]})
        },
        'adr_relay': {
            'mechanism': 'adr_relay',
            'total_packets': 100,
            'delivered_packets': 92,
            'pdr': 92.0,
            'avg_energy_j': 0.125,
            'avg_retransmissions': 0.5,
            'relay_usage': 35.0,
            'results_df': pd.DataFrame({'test': [1, 2, 3]})
        }
    }
    
    generator = ReportGenerator()
    generator.generate_full_report(mock_results)
    
    print("\n✅ Report generator test complete!")
