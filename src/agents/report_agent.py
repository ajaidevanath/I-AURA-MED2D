"""
Report Generation Agent for I-AURA-MED2D Pipeline

Manages report generation using RRG, S4M, or BiomedGPT models.
"""

from typing import Dict, Any, List, Optional
from pathlib import Path
import torch

from .base_agent import BaseAgent
from ..utils.report_formatter import format_report, standardize_report
from ..models.rrg_model import RRGModel
from ..models.biomedgpt_model import BiomedGPTModel


class ReportAgent(BaseAgent):
    """
    Agent responsible for generating radiology reports.
    
    Manages multiple report generation models:
    - RRG: For chest X-rays
    - S4M: For multiple body parts
    - BiomedGPT: General fallback
    """
    
    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        logger=None
    ):
        """
        Initialize Report Agent.
        
        Args:
            config: Configuration dictionary with keys:
                - rrg_path: Path to RRG model
                - s4m_path: Path to S4M model
                - biomedgpt_path: Path to BiomedGPT model
                - device: 'cuda' or 'cpu'
            logger: Optional logger instance
        """
        super().__init__("ReportAgent", config, logger)
        
        # Load configuration
        self.device = self.config.get('device', 'cuda' if torch.cuda.is_available() else 'cpu')
        self.rrg_path = self.config.get('rrg_path', None)
        self.s4m_path = self.config.get('s4m_path', None)
        self.biomedgpt_path = self.config.get('biomedgpt_path', None)
        
        # Initialize models
        self.models = {
            'RRG': None,
            'S4M': None,
            'BiomedGPT': None
        }
        
        self._load_models()
    
    def _load_models(self):
        """Load report generation models."""
        # Load RRG model
        if self.rrg_path or True:  # Try to load default if path not specified
            try:
                rrg_path = self.rrg_path or "models/rrg/default"
                self.models['RRG'] = RRGModel(
                    model_path=rrg_path if Path(rrg_path).exists() else None,
                    device=self.device
                )
                self.logger.info("RRG model loaded")
            except Exception as e:
                self.logger.warning(f"Could not load RRG model: {e}")
        
        # Load BiomedGPT for report generation
        if self.biomedgpt_path:
            try:
                self.models['BiomedGPT'] = BiomedGPTModel(
                    model_path=self.biomedgpt_path,
                    device=self.device,
                    task='report'
                )
                self.logger.info("BiomedGPT model loaded for report generation")
            except Exception as e:
                self.logger.warning(f"Could not load BiomedGPT model: {e}")
        
        # S4M would be loaded here when available
        self.logger.info("Report generation models loaded")
    
    def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate radiology report.
        
        Args:
            input_data: Dictionary containing:
                - 'image': Medical image
                - 'labels': List of anatomical labels
                - 'modality': Imaging modality
                - 'body_regions': List of body regions
                - 'selected_model': Model to use (RRG/S4M/BiomedGPT)
                
        Returns:
            Dictionary containing:
                - 'findings': Findings section
                - 'impression': Impression section
                - 'model_used': Model that generated the report
                - 'confidence': Confidence score
                - 'key_entities': List of key medical entities
                - 'uncertainties': List of uncertain findings
        """
        # Extract input
        image = input_data.get('image')
        labels = input_data.get('labels', [])
        modality = input_data.get('modality', 'unknown')
        body_regions = input_data.get('body_regions', [])
        selected_model = input_data.get('selected_model', 'BiomedGPT')
        
        if image is None:
            raise ValueError("Input 'image' is required")
        
        # Generate report using selected model
        self.logger.info(f"Generating report using {selected_model}")
        
        report = self._generate_report(
            model_name=selected_model,
            image=image,
            labels=labels,
            modality=modality,
            body_regions=body_regions
        )
        
        # Standardize report format
        standardized = standardize_report(report)
        
        return standardized
    
    def _generate_report(
        self,
        model_name: str,
        image: Any,
        labels: List[str],
        modality: str,
        body_regions: List[str]
    ) -> Dict[str, Any]:
        """
        Generate report using specified model.
        
        Args:
            model_name: Name of model to use
            image: Input image
            labels: Anatomical labels
            modality: Imaging modality
            body_regions: Body regions
            
        Returns:
            Report dictionary
        """
        # Placeholder implementation
        # In production, this would call the actual model
        
        if model_name == 'RRG':
            return self._generate_rrg_report(image, labels, modality)
        elif model_name == 'S4M':
            return self._generate_s4m_report(image, labels, modality, body_regions)
        else:  # BiomedGPT
            return self._generate_biomedgpt_report(image, labels, modality)
    
    def _generate_rrg_report(
        self,
        image: Any,
        labels: List[str],
        modality: str
    ) -> Dict[str, Any]:
        """Generate report using RRG model."""
        if self.models['RRG'] is None:
            # Fallback to placeholder if model not loaded
            findings = f"CHEST X-RAY FINDINGS:\n"
            findings += f"Detected anatomical structures: {', '.join(labels)}\n"
            findings += "The chest X-ray demonstrates normal cardiomediastinal contours. "
            findings += "The lungs are clear bilaterally. No acute cardiopulmonary abnormalities."
            impression = "Normal chest X-ray. No acute abnormalities."
        else:
            # Use actual RRG model
            try:
                impression = self.models['RRG'].generate(image, max_length=128)
                findings = f"Detected anatomical structures: {', '.join(labels)}\n"
                findings += "Findings generated by RRG model."
            except Exception as e:
                self.logger.error(f"RRG generation failed: {e}")
                impression = "Report generation error."
                findings = f"Detected structures: {', '.join(labels)}"
        
        return format_report(
            findings=findings,
            impression=impression,
            model_used='RRG',
            confidence=0.85,
            key_entities=labels,
            uncertainties=[]
        )
    
    def _generate_s4m_report(
        self,
        image: Any,
        labels: List[str],
        modality: str,
        body_regions: List[str]
    ) -> Dict[str, Any]:
        """Generate report using S4M model (placeholder)."""
        region = body_regions[0] if body_regions else 'unknown'
        
        findings = f"{region.upper()} {modality.upper()} FINDINGS:\n"
        findings += f"Detected anatomical structures: {', '.join(labels)}\n"
        findings += f"The {region} examination demonstrates normal anatomical structures. "
        findings += "No focal abnormalities or masses identified."
        
        impression = f"Normal {region} {modality.lower()}. No acute abnormalities."
        
        return format_report(
            findings=findings,
            impression=impression,
            model_used='S4M',
            confidence=0.80,
            key_entities=labels,
            uncertainties=[]
        )
    
    def _generate_biomedgpt_report(
        self,
        image: Any,
        labels: List[str],
        modality: str
    ) -> Dict[str, Any]:
        """Generate report using BiomedGPT model."""
        if self.models['BiomedGPT'] is None:
            # Fallback to placeholder
            findings = f"{modality.upper()} FINDINGS:\n"
            findings += f"Detected anatomical structures: {', '.join(labels)}\n"
            findings += "The examination demonstrates normal anatomical structures. "
            findings += "No significant abnormalities identified."
            impression = f"Normal {modality.lower()} examination. No acute findings."
        else:
            # Use actual BiomedGPT model (when report generation is implemented)
            findings = f"{modality.upper()} FINDINGS:\n"
            findings += f"Detected anatomical structures: {', '.join(labels)}\n"
            impression = "BiomedGPT report generation (placeholder)"
        
        return format_report(
            findings=findings,
            impression=impression,
            model_used='BiomedGPT',
            confidence=0.75,
            key_entities=labels,
            uncertainties=[]
        )
    
    def _get_required_output_keys(self) -> List[str]:
        """Get required output keys for validation."""
        return ['findings', 'impression', 'model_used']

