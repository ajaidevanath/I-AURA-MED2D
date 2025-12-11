"""
Router Agent for I-AURA-MED2D Pipeline

Intelligently routes to the best report generation model based on
segmentation results, modality, and body region.
"""

from typing import Dict, Any, List, Optional
import torch

from .base_agent import BaseAgent
from ..models.router_model import RouterModel, SimpleRouter


class RouterAgent(BaseAgent):
    """
    Agent responsible for selecting the best report generation model.
    
    Analyzes segmentation results and routes to:
    - RRG: For chest X-rays
    - S4M: For chest, abdomen, knee, hip, wrist, shoulder
    - BiomedGPT: General fallback
    """
    
    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        logger=None
    ):
        """
        Initialize Router Agent.
        
        Args:
            config: Configuration dictionary with keys:
                - router_type: 'neural' or 'simple' (default: 'simple')
                - model_path: Path to trained router model (if neural)
                - device: 'cuda' or 'cpu'
            logger: Optional logger instance
        """
        super().__init__("RouterAgent", config, logger)
        
        # Load configuration
        self.router_type = self.config.get('router_type', 'simple')
        self.model_path = self.config.get('model_path', None)
        self.device = self.config.get('device', 'cuda' if torch.cuda.is_available() else 'cpu')
        
        # Initialize router
        self.router = None
        self._load_router()
    
    def _load_router(self):
        """Load router model."""
        if self.router_type == 'neural':
            try:
                self.router = RouterModel()
                if self.model_path:
                    self.router.load_state_dict(torch.load(self.model_path))
                self.router.to(self.device)
                self.router.eval()
                self.logger.info("Neural router model loaded")
            except Exception as e:
                self.logger.warning(f"Failed to load neural router: {e}. Using simple router.")
                self.router = SimpleRouter()
        else:
            self.router = SimpleRouter()
            self.logger.info("Simple rule-based router initialized")
    
    def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Route to appropriate report generation model.
        
        Args:
            input_data: Dictionary containing:
                - 'labels': List of anatomical labels from segmentation
                - 'modality': Imaging modality
                - 'body_regions': List of detected body regions
                
        Returns:
            Dictionary containing:
                - 'selected_model': Name of selected model (RRG/S4M/BiomedGPT)
                - 'confidence': Confidence score
                - 'reason': Reason for selection
                - 'fallback_options': List of alternative models
        """
        # Extract input
        labels = input_data.get('labels', [])
        modality = input_data.get('modality', 'unknown')
        body_regions = input_data.get('body_regions', [])
        
        if not labels:
            self.logger.warning("No labels provided, using default routing")
            labels = []
        
        # Route using selected router
        if self.router_type == 'neural' and isinstance(self.router, RouterModel):
            routing_result = self._neural_route(labels, modality, body_regions)
        else:
            routing_result = self.router.route(labels, modality, body_regions)
        
        # Add fallback options
        all_models = ['RRG', 'S4M', 'BiomedGPT']
        fallback_options = [m for m in all_models if m != routing_result['model']]
        routing_result['fallback_options'] = fallback_options
        
        return routing_result
    
    def _neural_route(
        self,
        labels: List[str],
        modality: str,
        body_regions: List[str]
    ) -> Dict[str, Any]:
        """
        Route using neural network model.
        
        Args:
            labels: List of labels
            modality: Modality string
            body_regions: List of body regions
            
        Returns:
            Routing result dictionary
        """
        # Convert to tensor format
        # This is a placeholder - actual implementation would encode labels/modality/regions
        # and run through the neural network
        
        # For now, fall back to simple routing
        return self.router.route(labels, modality, body_regions)
    
    def _get_required_output_keys(self) -> List[str]:
        """Get required output keys for validation."""
        return ['selected_model', 'confidence', 'reason']

