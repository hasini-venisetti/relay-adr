"""
Professional Streamlit Frontend for Relay-Assisted ADR Platform
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import sys
import io

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.dataset_explorer import explore_dataset
from src.data_loader import DataLoader
from src.topology_builder import generate_topology
from src.relay_mechanisms import execute_all_mechanisms
from src.network_visualizer import create_network_graph

# Page config
st.set_page_config(
    page_title="Relay-Assisted ADR Platform",
    page_icon="📡",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 12px;
        color: white;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 8px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        border-left: 4px solid #667eea;
    }
</style>
""", unsafe_allow_html=True)

def main():
    # Header
    st.markdown("""
    <div class="main-header">
        <h1>📡 Relay-Assisted ADR Platform</h1>
        <p>Professional Wireless Network Analysis</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Initialize session state
    if 'results' not in st.session_state:
        st.session_state.results = None
    if 'topology' not in st.session_state:
        st.session_state.topology = None
    
    # Tabs
    tab1, tab2, tab3, tab4 = st.tabs(["🏠 Home", "📂 Upload", "🗺️ Network", "📊 Results"])
    
    with tab1:
        st.markdown("## Welcome!")
        st.markdown("### Quick Start")
        st.info("1. Go to **Upload** tab\n2. Upload your CSV dataset\n3. Configure and run simulation\n4. View results in **Network** and **Results** tabs")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("📊 Universal Dataset", "50+ formats")
        with col2:
            st.metric("🔬 Mechanisms", "3 types")
        with col3:
            st.metric("🗺️ Interactive", "Real-time viz")
    
    with tab2:
        st.markdown("## 📂 Upload Dataset")
        
        uploaded_file = st.file_uploader("Upload CSV", type=['csv'])
        
        if uploaded_file:
            df = pd.read_csv(uploaded_file)
            st.success(f"✅ Loaded: {len(df)} rows, {len(df.columns)} columns")
            
            with st.expander("Preview Data"):
                st.dataframe(df.head(20))
            
            st.markdown("### Configuration")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Mechanisms**")
                baseline = st.checkbox("Baseline ADR", value=True)
                relay_only = st.checkbox("Relay-Only", value=True)
                adr_relay = st.checkbox("Relay-Assisted ADR", value=True)
            
            with col2:
                st.markdown("**Network Parameters**")
                
                # Detect devices from dataset
                detected_devices = df['device_id'].nunique() if 'device_id' in df.columns else len(df)
                
                auto_devices = st.checkbox(
                    f"Auto-detect devices ({detected_devices} found)", 
                    value=True,
                    help="Use device count from uploaded dataset"
                )
                
                if auto_devices:
                    num_devices = detected_devices
                    st.info(f"📱 Using {num_devices} devices from dataset")
                else:
                    num_devices = st.slider(
                        "Number of Devices", 
                        min_value=5, 
                        max_value=200, 
                        value=min(detected_devices, 30),
                        help="Override device count for topology generation"
                    )
                
                area_size = st.slider("Area Size (km)", 3.0, 20.0, 12.0, 0.5,
                                    help="Square coverage area in kilometers")
                num_relays = st.slider("Number of Relays", 0, 20, 8,
                                     help="Relay nodes for forwarding packets")
            
            if st.button("🚀 Run Simulation", type="primary"):
                mechanisms = []
                if baseline: mechanisms.append('baseline')
                if relay_only: mechanisms.append('relay_only')
                if adr_relay: mechanisms.append('adr_relay')
                
                if mechanisms:
                    with st.spinner("Running simulation..."):
                        # Process uploaded dataframe
                        loader = DataLoader()
                        
                        # Ensure essential columns
                        df_proc = loader.ensure_device_id(df)
                        df_proc = loader.ensure_snr(df_proc)
                        df_proc = loader.ensure_coordinates(df_proc, area_size)
                        
                        # Generate metadata
                        metadata = {
                            'num_records': len(df_proc),
                            'num_devices': df_proc['device_id'].nunique(),
                            'configured_devices': num_devices,
                            'columns': list(df_proc.columns),
                            'area_size_km': area_size
                        }
                        
                        # Topology - use configured device count
                        topology = generate_topology(
                            num_devices=num_devices,
                            num_relays=num_relays,
                            area_size_km=area_size
                        )
                        
                        # Execute
                        results = execute_all_mechanisms(df_proc, topology, mechanisms)
                        
                        # Save to session
                        st.session_state.results = results
                        st.session_state.topology = topology
                        
                        st.success("✅ Simulation complete!")
                        st.balloons()
                else:
                    st.error("Select at least one mechanism!")
        else:
            st.info("Upload a CSV file to begin")
    
    with tab3:
        st.markdown("## 🗺️ Network Topology")
        
        if st.session_state.topology is not None:
            topology = st.session_state.topology
            
            # Stats
            col1, col2, col3, col4 = st.columns(4)
            
            gw = len(topology[topology['type'] == 'gateway'])
            relays = len(topology[topology['type'] == 'relay'])
            devices = len(topology[topology['type'].isin(['end_device', 'edge_device'])])
            edge = len(topology[topology['type'] == 'edge_device'])
            
            col1.metric("🏢 Gateways", gw)
            col2.metric("📡 Relays", relays)
            col3.metric("📱 Devices", devices)
            col4.metric("⚠️ Edge Devices", edge)
            
            # Visualization
            result_df = st.session_state.results[list(st.session_state.results.keys())[0]]['results_df'] if st.session_state.results else None
            fig = create_network_graph(topology, result_df)
            st.plotly_chart(fig, use_container_width=True)
            
            with st.expander("Topology Table"):
                st.dataframe(topology)
        else:
            st.info("Run simulation first")
    
    with tab4:
        st.markdown("## 📊 Results Dashboard")
        
        if st.session_state.results:
            results = st.session_state.results
            
            # Metrics
            metrics_data = []
            for mech, data in results.items():
                metrics_data.append({
                    'Mechanism': mech.replace('_', ' ').title(),
                    'PDR (%)': round(data['pdr'], 2),
                    'Energy (mJ)': round(data['avg_energy_j'] * 1000, 2),
                    'Retransmissions': round(data['avg_retransmissions'], 2),
                    'Relay Usage (%)': round(data.get('relay_usage', 0), 2)
                })
            
            df_metrics = pd.DataFrame(metrics_data)
            
            # KPIs
            col1, col2, col3 = st.columns(3)
            
            best_pdr = df_metrics.loc[df_metrics['PDR (%)'].idxmax()]
            best_energy = df_metrics.loc[df_metrics['Energy (mJ)'].idxmin()]
            best_retrans = df_metrics.loc[df_metrics['Retransmissions'].idxmin()]
            
            with col1:
                st.metric("🏆 Best PDR", f"{best_pdr['PDR (%)']}%", best_pdr['Mechanism'])
            with col2:
                st.metric("⚡ Lowest Energy", f"{best_energy['Energy (mJ)']} mJ", best_energy['Mechanism'])
            with col3:
                st.metric("🔁 Fewest Retrans", f"{best_retrans['Retransmissions']:.2f}", best_retrans['Mechanism'])
            
            st.markdown("---")
            
            # Table
            st.markdown("### Comparison Table")
            st.dataframe(df_metrics, use_container_width=True, hide_index=True)
            
            # Charts
            col1, col2 = st.columns(2)
            
            with col1:
                fig_pdr = px.bar(df_metrics, x='Mechanism', y='PDR (%)', 
                               title='Packet Delivery Ratio', color='Mechanism',
                               text='PDR (%)')
                fig_pdr.update_traces(texttemplate='%{text:.1f}%')
                st.plotly_chart(fig_pdr, use_container_width=True)
            
            with col2:
                fig_energy = px.bar(df_metrics, x='Mechanism', y='Energy (mJ)',
                                  title='Energy Consumption', color='Mechanism',
                                  text='Energy (mJ)')
                fig_energy.update_traces(texttemplate='%{text:.1f} mJ')
                st.plotly_chart(fig_energy, use_container_width=True)
            
            # Export
            st.markdown("---")
            st.markdown("### 💾 Export Results")
            
            csv = df_metrics.to_csv(index=False)
            st.download_button("Download CSV", csv, "results.csv", "text/csv")
        else:
            st.info("Run simulation first")

if __name__ == "__main__":
    main()
