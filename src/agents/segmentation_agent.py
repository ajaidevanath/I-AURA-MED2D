"""
Segmentation Agent for I-AURA-MED2D Pipeline

Wraps IMIS-Bench model for medical image segmentation.
Extracts anatomical structures and generates segmentation masks.
"""

import sys
import os
from pathlib import Path
from typing import Dict, Any, List, Optional
import numpy as np
import torch

# Add IMIS-Bench to path (assuming it's in parent directory)
imis_bench_path = Path(__file__).parent.parent.parent.parent / "IMIS-Bench"
if imis_bench_path.exists():
    sys.path.insert(0, str(imis_bench_path))

from .base_agent import BaseAgent
from ..models.imis_bench import IMISBenchModel
from ..utils.label_extraction import extract_anatomical_labels, normalize_labels


class SegmentationAgent(BaseAgent):
    """
    Agent responsible for medical image segmentation using IMIS-Bench.
    
    Processes medical images and extracts:
    - Pixel-level segmentation masks
    - Anatomical structure labels
    - Confidence scores per structure
    """
    
    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        logger=None
    ):
        """
        Initialize Segmentation Agent.
        
        Args:
            config: Configuration dictionary with keys:
                - model_path: Path to IMIS-Bench checkpoint
                - device: 'cuda' or 'cpu'
                - image_size: Input image size (default: 1024)
                - confidence_threshold: Minimum confidence for labels (default: 0.5)
            logger: Optional logger instance
        """
        super().__init__("SegmentationAgent", config, logger)
        
        # Load configuration
        self.model_path = self.config.get('model_path', None)
        self.device = self.config.get('device', 'cuda' if torch.cuda.is_available() else 'cpu')
        self.image_size = self.config.get('image_size', 1024)
        self.confidence_threshold = self.config.get('confidence_threshold', 0.5)
        
        # Initialize model
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Load IMIS-Bench model."""
        try:
            self.logger.info(f"Loading IMIS-Bench model from {self.model_path}")
            self.model = IMISBenchModel(
                checkpoint_path=self.model_path,
                device=self.device,
                image_size=self.image_size
            )
            self.logger.info("IMIS-Bench model loaded successfully")
        except Exception as e:
            self.logger.error(f"Failed to load IMIS-Bench model: {str(e)}")
            raise
    
    def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process medical image and extract segmentation masks and labels.
        
        Args:
            input_data: Dictionary containing:
                - 'image': Image array or path to image file
                - 'modality': Optional modality type (X-ray, CT, MRI, etc.)
                - 'prompt': Optional prompt (points, bboxes, text)
                
        Returns:
            Dictionary containing:
                - 'masks': List of segmentation masks
                - 'labels': List of anatomical structure labels
                - 'confidences': List of confidence scores
                - 'modality': Detected or provided modality
                - 'body_regions': Detected body regions
        """
        # Extract input
        image = input_data.get('image')
        modality = input_data.get('modality', 'unknown')
        prompt = input_data.get('prompt', None)
        
        if image is None:
            raise ValueError("Input 'image' is required")
        
        # Process image with IMIS-Bench
        self.logger.info(f"Processing image with modality: {modality}")
        
        segmentation_results = self.model.segment(
            image=image,
            prompt=prompt,
            modality=modality
        )
        
        # Extract labels and normalize
        raw_labels = segmentation_results.get('labels', [])
        labels = normalize_labels(raw_labels)
        
        # Extract anatomical labels
        anatomical_labels = extract_anatomical_labels(labels)
        
        # Filter by confidence threshold
        masks = segmentation_results.get('masks', [])
        confidences = segmentation_results.get('confidences', [])
        
        filtered_results = self._filter_by_confidence(
            masks, labels, confidences, self.confidence_threshold
        )
        
        # Detect body regions from labels
        body_regions = self._detect_body_regions(labels)
        
        return {
            'masks': filtered_results['masks'],
            'labels': filtered_results['labels'],
            'confidences': filtered_results['confidences'],
            'modality': modality,
            'body_regions': body_regions,
            'raw_segmentation': segmentation_results
        }
    
    def _filter_by_confidence(
        self,
        masks: List,
        labels: List[str],
        confidences: List[float],
        threshold: float
    ) -> Dict[str, Any]:
        """Filter results by confidence threshold."""
        filtered_masks = []
        filtered_labels = []
        filtered_confidences = []
        
        for mask, label, conf in zip(masks, labels, confidences):
            if conf >= threshold:
                filtered_masks.append(mask)
                filtered_labels.append(label)
                filtered_confidences.append(conf)
        
        return {
            'masks': filtered_masks,
            'labels': filtered_labels,
            'confidences': filtered_confidences
        }
    
    def _detect_body_regions(self, labels: List[str]) -> List[str]:
        """
        Detect body regions from anatomical labels.
        
        Args:
            labels: List of anatomical structure labels
            
        Returns:
            List of detected body regions
        """
        # Body region mapping
        region_mapping = {
            'chest': ['lung', 'heart', 'rib', 'chest', 'thorax', 'pneumonia'],
            'abdomen': ['liver', 'spleen', 'kidney', 'pancreas', 'stomach', 'intestine'],
            'pelvis': ['pelvis', 'bladder', 'uterus', 'prostate'],
            'head': ['brain', 'skull', 'eye', 'nose', 'mouth'],
            'extremity': ['knee', 'hip', 'wrist', 'shoulder', 'ankle', 'elbow']
        }
        
        detected_regions = set()
        labels_lower = [label.lower() for label in labels]
        
        for region, keywords in region_mapping.items():
            if any(keyword in label for label in labels_lower for keyword in keywords):
                detected_regions.add(region)
        
        return list(detected_regions)
    
    def _get_required_output_keys(self) -> List[str]:
        """Get required output keys for validation."""
        return ['masks', 'labels', 'confidences', 'modality', 'body_regions']

