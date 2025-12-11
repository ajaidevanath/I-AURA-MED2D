# I-AURA-MED2D

**An Agentic Unification of Reasoning & Embodied Abstraction Architecture with Neuro-symbolic grounding for 2D Medical Images**

A unified open-source foundation pipeline for segmentation, report generation, and knowledge-validated reasoning on 2D medical images.

## Overview

I-AURA-MED2D is an agentic framework that combines:
- **Segmentation**: IMIS-Bench for multi-modal medical image segmentation
- **Intelligent Routing**: Model router for selecting best report generation model
- **Report Generation**: RRG, S4M, and BiomedGPT for radiology reports
- **Reasoning**: Fine-tuned BiomedGPT for Q&A and explanations
- **Validation**: Knowledge graph validation (UMLS, SNOMED CT, RadGraph)

## Features

- 🎯 **Agentic Architecture**: Each component is an autonomous agent with error handling and logging
- 🔄 **Unified Pipeline**: End-to-end processing from image to validated report
- 🧠 **Neuro-symbolic Integration**: Combines deep learning with knowledge graphs
- 📊 **Multi-modal Support**: X-ray, CT, MRI, Ultrasound, Endoscopy
- ✅ **Knowledge Validation**: Validates reports against medical knowledge bases
- 🔧 **Configurable**: YAML-based configuration for all components

## Installation

### Prerequisites

- Python 3.8+
- CUDA 11.8+ (for GPU support)
- IMIS-Bench (in parent directory or configured path)

### Setup

```bash
# Clone the repository
cd /home/ajaid/I-AURA-MED2D

# Install dependencies
pip install -r requirements.txt

# Install package in development mode
pip install -e .
```

## Quick Start

### Basic Usage

```python
from src.pipeline.unified_pipeline import I_AURA_MED2D_Pipeline
import yaml

# Load configuration
with open('configs/pipeline_config.yaml', 'r') as f:
    config = yaml.safe_load(f)

# Initialize pipeline
pipeline = I_AURA_MED2D_Pipeline(config=config)

# Process medical image
result = pipeline.process(
    image='path/to/medical/image.png',
    modality='xray',  # or 'ct', 'mri', etc.
    user_query='What are the key findings?',  # optional
    enable_reasoning=True,
    enable_validation=True
)

# Access results
print(f"Segmented labels: {result['segmentation']['labels']}")
print(f"Report: {result['report']['findings']}")
print(f"Validation: {result['validation']['is_valid']}")
```

### Using Individual Agents

```python
from src.agents.segmentation_agent import SegmentationAgent

# Initialize segmentation agent
seg_agent = SegmentationAgent(config={
    'model_path': 'path/to/imis/checkpoint.pth',
    'device': 'cuda'
})

# Process image
result = seg_agent.execute({
    'image': 'path/to/image.png',
    'modality': 'xray'
})

print(f"Labels: {result['labels']}")
```

## Project Structure

```
I-AURA-MED2D/
├── src/
│   ├── agents/          # Agentic framework agents
│   │   ├── base_agent.py
│   │   ├── segmentation_agent.py
│   │   ├── router_agent.py
│   │   ├── report_agent.py
│   │   ├── reasoning_agent.py
│   │   └── validation_agent.py
│   ├── models/          # Model wrappers
│   │   ├── imis_bench.py
│   │   └── router_model.py
│   ├── knowledge/       # Knowledge graph validators
│   │   ├── umls_validator.py
│   │   ├── snomed_validator.py
│   │   └── radgraph_validator.py
│   ├── pipeline/        # Pipeline orchestrator
│   │   ├── unified_pipeline.py
│   │   └── workflow_manager.py
│   ├── utils/           # Utility functions
│   │   ├── data_processing.py
│   │   ├── label_extraction.py
│   │   └── report_formatter.py
│   └── api/             # API endpoints (optional)
├── configs/             # Configuration files
├── tests/               # Test files
├── notebooks/           # Demo notebooks
├── scripts/             # Training/evaluation scripts
└── requirements.txt
```

## Configuration

Edit `configs/pipeline_config.yaml` to configure:
- Model paths and checkpoints
- Device settings (CPU/GPU)
- Agent-specific parameters
- Validation settings

## Agents

### SegmentationAgent
- Wraps IMIS-Bench for medical image segmentation
- Extracts anatomical labels and generates masks
- Supports multiple modalities

### RouterAgent
- Intelligently routes to best report generation model
- Uses labels, modality, and body region for routing
- Supports simple rule-based or neural routing

### ReportAgent
- Manages RRG, S4M, and BiomedGPT models
- Generates structured radiology reports
- Standardizes output format

### ReasoningAgent
- Fine-tuned BiomedGPT for medical reasoning
- Supports Q&A, explanations, and report refinement
- Multi-turn conversation capability

### ValidationAgent
- Validates reports against knowledge graphs
- Checks terminology (UMLS), clinical terms (SNOMED CT)
- Validates anatomical consistency

## Pipeline Workflow

```
Medical Image
    ↓
[SegmentationAgent] → Masks + Labels
    ↓
[RouterAgent] → Selected Model (RRG/S4M/BiomedGPT)
    ↓
[ReportAgent] → Radiology Report
    ↓
[ReasoningAgent] → Q&A / Explanations (optional)
    ↓
[ValidationAgent] → Validated Report + Flags
    ↓
Final Output
```

## Development

### Running Tests

```bash
pytest tests/
```

### Code Formatting

```bash
black src/
flake8 src/
```

## Model Integration

### IMIS-Bench
- Place IMIS-Bench in parent directory: `/home/ajaid/IMIS-Bench/`
- Or configure path in `pipeline_config.yaml`

### Report Generation Models
- RRG: Configure `rrg_path` in config
- S4M: Configure `s4m_path` in config
- BiomedGPT: Configure `biomedgpt_path` in config

### Knowledge Graphs
- UMLS: Configure `umls_path` for local access
- SNOMED CT: Configure `snomed_path` for local access

## License

This project is part of the ANRF AI-SE Mission and will be released under ANRF Open License / MIT-style license.

## Citation

If you use I-AURA-MED2D in your research, please cite:

```bibtex
@software{i-aura-med2d,
  title={I-AURA-MED2D: An Agentic Unification of Reasoning & Embodied Abstraction Architecture for 2D Medical Images},
  author={I-AURA-MED2D Team},
  year={2025},
  url={https://github.com/your-org/I-AURA-MED2D}
}
```

## Acknowledgments

- IMIS-Bench: Interactive Medical Image Segmentation Benchmark
- ANRF AI-SE Mission for funding and support

## Contact

For questions or issues, please open an issue on GitHub.

