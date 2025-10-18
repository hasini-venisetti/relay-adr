"""
Main Entry Point for Relay-Assisted ADR Platform

Single command to run complete analysis:
1. Load and explore dataset
2. Generate network topology
3. Execute all relay mechanisms
4. Generate comprehensive reports
5. Create visualizations

Usage:
    python run_main.py                  # Interactive mode
    python run_main.py --dataset path/to/data.csv
    python run_main.py --web            # Launch web interface
"""

import sys
import argparse
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.data_loader import DataLoader, load_and_prepare_dataset
from src.dataset_explorer import explore_dataset
from src.relay_mechanisms import execute_all_mechanisms
from src.report_generator import ReportGenerator


def run_analysis(dataset_path: str = 'data/sample_dataset.csv', 
                mechanisms: list = None,
                output_dir: str = 'results'):
    """
    Run complete relay-assisted ADR analysis.
    
    Args:
        dataset_path: Path to dataset CSV
        mechanisms: List of mechanisms to test (None = all)
        output_dir: Directory for results
    """
    print("\n" + "="*70)
    print("RELAY-ASSISTED ADR PLATFORM")
    print("Professional Wireless Network Analysis")
    print("="*70 + "\n")
    
    try:
        # Step 1: Load and prepare dataset
        print("📂 Step 1: Loading Dataset...")
        df, topology, metadata = load_and_prepare_dataset(dataset_path)
        
        # Step 2: Explore dataset
        print("\n🔍 Step 2: Exploring Dataset...")
        exploration = explore_dataset(df)
        print(f"   • Detected {len(exploration['detected_parameters'])} parameters")
        print(f"   • {metadata['num_devices']} devices, {metadata['num_relays']} relays")
        
        # Step 3: Execute mechanisms
        print("\n⚙️  Step 3: Executing Relay Mechanisms...")
        if mechanisms is None:
            mechanisms = ['baseline', 'relay_only', 'adr_relay']
        
        all_results = execute_all_mechanisms(df, topology, mechanisms)
        
        # Step 4: Generate reports
        print("\n📊 Step 4: Generating Reports...")
        generator = ReportGenerator(output_dir)
        generator.generate_full_report(all_results)
        
        print("\n" + "="*70)
        print("✅ ANALYSIS COMPLETE!")
        print("="*70)
        print(f"\n📁 Results saved to: {output_dir}/")
        print("   • summary_comparison.csv")
        print("   • comparison_report.png")
        print("   • [mechanism]_detailed.csv")
        print("\n")
        
        return all_results
        
    except FileNotFoundError as e:
        print(f"\n❌ Error: Dataset not found at {dataset_path}")
        print("   Please provide a valid dataset path or use the sample dataset.")
        print(f"   Example: python run_main.py --dataset data/sample_dataset.csv")
        return None
        
    except Exception as e:
        print(f"\n❌ Error during analysis: {e}")
        import traceback
        traceback.print_exc()
        return None


def launch_web_interface():
    """Launch Streamlit web interface."""
    import subprocess
    
    app_path = Path(__file__).parent / "src" / "app.py"
    
    if not app_path.exists():
        print("❌ Web interface not found")
        print("   Run in analysis mode: python run_main.py")
        return
    
    print("\n" + "="*70)
    print("📡 Launching Web Interface...")
    print("="*70)
    print("\n🌐 Opening browser at http://localhost:8501")
    print("   Press Ctrl+C to stop\n")
    print("="*70 + "\n")
    
    try:
        subprocess.run([
            sys.executable, "-m", "streamlit", "run",
            str(app_path),
            "--server.port=8501",
            "--server.headless=true"
        ])
    except KeyboardInterrupt:
        print("\n\n✅ Web interface stopped")
    except Exception as e:
        print(f"\n❌ Error launching web interface: {e}")


def main():
    """Main entry point with argument parsing."""
    parser = argparse.ArgumentParser(
        description='Relay-Assisted ADR Platform - Professional Wireless Network Analysis',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  python run_main.py                              # Run with sample dataset
  python run_main.py --dataset my_data.csv        # Run with custom dataset
  python run_main.py --web                        # Launch web interface
  python run_main.py --mechanisms baseline adr_relay  # Test specific mechanisms
        '''
    )
    
    parser.add_argument(
        '--dataset', '-d',
        type=str,
        default='data/sample_dataset.csv',
        help='Path to dataset CSV file (default: data/sample_dataset.csv)'
    )
    
    parser.add_argument(
        '--web', '-w',
        action='store_true',
        help='Launch interactive web interface'
    )
    
    parser.add_argument(
        '--mechanisms', '-m',
        nargs='+',
        choices=['baseline', 'relay_only', 'adr_relay'],
        default=None,
        help='Specific mechanisms to test (default: all)'
    )
    
    parser.add_argument(
        '--output', '-o',
        type=str,
        default='results',
        help='Output directory for results (default: results)'
    )
    
    args = parser.parse_args()
    
    # Launch web interface if requested
    if args.web:
        launch_web_interface()
        return
    
    # Run analysis
    results = run_analysis(
        dataset_path=args.dataset,
        mechanisms=args.mechanisms,
        output_dir=args.output
    )
    
    if results:
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
