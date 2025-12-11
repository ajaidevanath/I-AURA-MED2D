#!/usr/bin/env python3
"""Test if BiomedGPT is being used by reasoning agent."""

import sys
from pathlib import Path
import yaml

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.agents.reasoning_agent import ReasoningAgent

def main():
    print("=" * 60)
    print("Testing BiomedGPT Integration")
    print("=" * 60)
    
    # Load config
    config_path = project_root / "configs" / "pipeline_config.yaml"
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    print("\n1. Initializing Reasoning Agent...")
    agent = ReasoningAgent(config=config['agents']['reasoning'])
    
    print("\n2. Checking Model Status:")
    print(f"   Model wrapper exists: {agent.model is not None}")
    
    if agent.model is None:
        print("\n❌ NO - Reasoning agent is NOT using BiomedGPT")
        print("   Status: Using fallback implementation")
        return
    
    print(f"   Model wrapper type: {type(agent.model).__name__}")
    
    if hasattr(agent.model, 'model'):
        biomedgpt_loaded = agent.model.model is not None
        processor_loaded = agent.model.processor is not None
        
        print(f"   BiomedGPT model loaded: {biomedgpt_loaded}")
        print(f"   Processor loaded: {processor_loaded}")
        
        if biomedgpt_loaded and processor_loaded:
            print(f"   Model name: {agent.model.model_name}")
            print("\n✅ YES - Reasoning agent IS using BiomedGPT!")
            print("   BiomedGPT will be called for queries.")
        else:
            print("\n❌ NO - Reasoning agent is using FALLBACK")
            print("   Status: BiomedGPT model not loaded")
            print("   Reason: Model download may be needed or failed")
    else:
        print("\n❌ Model wrapper exists but structure unexpected")
    
    print("\n" + "=" * 60)

if __name__ == "__main__":
    main()

