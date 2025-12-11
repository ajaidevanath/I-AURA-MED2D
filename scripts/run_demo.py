#!/usr/bin/env python3
"""
Run I-AURA-MED2D Demo Application

Launches the Gradio-based UI for testing the medical imaging pipeline.
"""

import sys
from pathlib import Path
import yaml

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import demo app
from src.demo.demo_app import create_demo_ui


def main():
    """Launch the demo application."""
    print("=" * 60)
    print("I-AURA-MED2D Demo Application")
    print("=" * 60)
    
    # Load configuration
    config_path = project_root / "configs" / "pipeline_config.yaml"
    config = {}
    if config_path.exists():
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        print("✓ Configuration loaded")
    else:
        print("⚠ Configuration file not found, using defaults")
    
    # Create demo
    print("\nInitializing demo application...")
    demo = create_demo_ui(config)
    
    print("\n" + "=" * 60)
    print("Launching Gradio UI...")
    print("=" * 60)
    print("\nThe demo will open in your browser.")
    print("If it doesn't, navigate to: http://localhost:7860")
    print("\nPress Ctrl+C to stop the server.\n")
    
    # Launch
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
        show_error=True
    )


if __name__ == "__main__":
    main()

