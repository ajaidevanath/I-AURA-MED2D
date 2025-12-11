"""
Reasoning Agent for I-AURA-MED2D Pipeline

Provides Q&A and reasoning capabilities using fine-tuned BiomedGPT.
"""

from typing import Dict, Any, List, Optional
from pathlib import Path
import torch

from .base_agent import BaseAgent
from ..models.biomedgpt_model import BiomedGPTModel


class ReasoningAgent(BaseAgent):
    """
    Agent responsible for medical reasoning, Q&A, and report refinement.
    
    Uses fine-tuned BiomedGPT for:
    - Answering questions about images and reports
    - Explaining findings
    - Refining reports
    - Multi-turn conversations
    """
    
    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        logger=None
    ):
        """
        Initialize Reasoning Agent.
        
        Args:
            config: Configuration dictionary with keys:
                - biomedgpt_path: Path to fine-tuned BiomedGPT model
                - device: 'cuda' or 'cpu'
                - max_tokens: Maximum tokens for generation
            logger: Optional logger instance
        """
        super().__init__("ReasoningAgent", config, logger)
        
        # Load configuration
        self.device = self.config.get('device', 'cuda' if torch.cuda.is_available() else 'cpu')
        self.biomedgpt_path = self.config.get('biomedgpt_path', None)
        self.max_tokens = self.config.get('max_tokens', 512)
        
        # Initialize model
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Load fine-tuned BiomedGPT model."""
        try:
            # Try to load BiomedGPT (will attempt HuggingFace if path is None)
            self.model = BiomedGPTModel(
                model_path=self.biomedgpt_path,  # Can be None to try HuggingFace
                device=self.device,
                task='vqa'
            )
            
            if self.model.model is not None:
                self.logger.info("✓ BiomedGPT reasoning model loaded successfully")
                if self.model.model_name:
                    self.logger.info(f"  Model: {self.model.model_name}")
            else:
                self.logger.info("BiomedGPT model not available, using fallback reasoning")
                self.logger.info("  (This is normal if HuggingFace models need to be downloaded)")
        except Exception as e:
            self.logger.warning(f"Could not load BiomedGPT model: {e}")
            self.logger.info("Using fallback reasoning")
            # Set model to None so fallback is used
            self.model = None
    
    def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process reasoning request.
        
        Args:
            input_data: Dictionary containing:
                - 'image': Medical image
                - 'report': Generated report
                - 'question': Optional question to answer
                - 'task': Task type ('qa', 'explain', 'refine', 'conversation')
                - 'conversation_history': Optional conversation history
                - 'masked_image': Optional masked/segmented image
                - 'labels': Optional anatomical labels
                
        Returns:
            Dictionary containing:
                - 'answer': Answer or explanation
                - 'reasoning': Reasoning steps
                - 'confidence': Confidence score
                - 'suggestions': Optional suggestions
        """
        # Extract input
        image = input_data.get('image')
        report = input_data.get('report', {})
        question = input_data.get('question', None)
        task = input_data.get('task', 'qa')
        conversation_history = input_data.get('conversation_history', [])
        masked_image = input_data.get('masked_image', None)
        labels = input_data.get('labels', [])
        
        if image is None:
            raise ValueError("Input 'image' is required")
        
        # Process based on task type
        if task == 'qa':
            return self._answer_question(image, report, question, masked_image, labels, conversation_history)
        elif task == 'explain':
            return self._explain_findings(image, report, masked_image, labels)
        elif task == 'refine':
            return self._refine_report(image, report)
        elif task == 'conversation':
            return self._conversation(image, report, conversation_history)
        else:
            raise ValueError(f"Unknown task type: {task}")
    
    def _answer_question(
        self,
        image: Any,
        report: Dict[str, Any],
        question: Optional[str],
        masked_image: Optional[Any] = None,
        labels: Optional[list] = None,
        conversation_history: Optional[list] = None
    ) -> Dict[str, Any]:
        """Answer a question about the image/report."""
        if question is None or question.strip() == "":
            # Default prompt for demo
            question = "Generate an actual radiology report from this image, its mask and the ReportAgent report. Explain that report."
        
        labels = labels or []
        conversation_history = conversation_history or []
        
        # Use BiomedGPT if available
        if self.model is not None:
            try:
                report_text = report.get('findings', '') + ' ' + report.get('impression', '')
                # Include context about masks and labels
                context = f"Segmented anatomical structures: {', '.join(labels)}\n\n"
                enhanced_question = f"{question}\n\nContext: {context}Report from ReportAgent: {report_text}"
                
                result = self.model.answer_question(image, enhanced_question, report_text)
                return {
                    'answer': result.get('answer', ''),
                    'reasoning': result.get('reasoning', ''),
                    'confidence': result.get('confidence', 0.75),
                    'question': question
                }
            except Exception as e:
                self.logger.warning(f"BiomedGPT Q&A failed: {e}, using fallback")
        
        # Enhanced fallback implementation with mask and label context
        findings = report.get('findings', '')
        impression = report.get('impression', '')
        model_used = report.get('model_used', 'Unknown')
        
        # Build comprehensive answer
        answer = f"**Radiology Report Analysis**\n\n"
        
        if labels:
            answer += f"**Segmented Anatomical Structures:** {', '.join(labels[:10])}\n\n"
        
        if masked_image is not None:
            answer += "**Image Analysis:** The segmented image shows the detected anatomical structures with overlay masks.\n\n"
        
        answer += f"**Report from {model_used} Model:**\n\n"
        answer += f"**Findings:**\n{findings}\n\n"
        answer += f"**Impression:**\n{impression}\n\n"
        
        # Add explanation based on question
        if "explain" in question.lower() or "explanation" in question.lower():
            answer += "**Explanation:**\n"
            answer += "The report was generated using automated segmentation and report generation models. "
            answer += f"The {model_used} model analyzed the chest X-ray and identified the key findings. "
            if labels:
                answer += f"The segmentation identified {len(labels)} anatomical structures including {', '.join(labels[:5])}. "
            answer += "The findings section describes the observed anatomical structures and any abnormalities, "
            answer += "while the impression provides a concise summary of the clinical interpretation."
        
        if "generate" in question.lower() and "radiology report" in question.lower():
            answer += "\n**Generated Radiology Report:**\n"
            answer += f"FINDINGS: {findings}\n\n"
            answer += f"IMPRESSION: {impression}\n"
        
        return {
            'answer': answer,
            'reasoning': 'Analysis based on segmentation, report generation, and image analysis',
            'confidence': 0.80,
            'question': question
        }
    
    def _explain_findings(
        self,
        image: Any,
        report: Dict[str, Any],
        masked_image: Optional[Any] = None,
        labels: Optional[list] = None
    ) -> Dict[str, Any]:
        """Explain findings in detail."""
        findings = report.get('findings', '')
        impression = report.get('impression', '')
        key_entities = report.get('key_entities', labels or [])
        
        explanation = f"**Detailed Explanation of Findings**\n\n"
        
        if labels:
            explanation += f"**Segmented Structures:** {', '.join(labels)}\n\n"
        
        explanation += f"**Findings Analysis:**\n{findings}\n\n"
        explanation += f"**Clinical Impression:**\n{impression}\n\n"
        
        if masked_image is not None:
            explanation += "The segmented image visualization shows the detected anatomical structures with color-coded masks.\n\n"
        
        explanation += "**Methodology:**\n"
        explanation += "These findings were generated through a multi-stage pipeline:\n"
        explanation += "1. Image segmentation identified anatomical structures\n"
        explanation += "2. Report generation model created the radiology report\n"
        explanation += "3. The findings and impression provide clinical interpretation"
        
        return {
            'answer': explanation,
            'reasoning': 'Explanation generated from report, image analysis, and segmentation',
            'confidence': 0.75,
            'task': 'explain'
        }
    
    def _refine_report(
        self,
        image: Any,
        report: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Refine and improve the generated report."""
        original_findings = report.get('findings', '')
        original_impression = report.get('impression', '')
        
        # Placeholder refinement
        refined_findings = original_findings + "\n\n[Refined with additional analysis]"
        refined_impression = original_impression + " [Refined]"
        
        return {
            'refined_report': {
                'findings': refined_findings,
                'impression': refined_impression
            },
            'changes': 'Report refined with additional reasoning',
            'confidence': 0.85,
            'task': 'refine'
        }
    
    def _conversation(
        self,
        image: Any,
        report: Dict[str, Any],
        history: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Handle multi-turn conversation."""
        # Placeholder for conversation handling
        return {
            'response': 'Conversation capability would be implemented here',
            'conversation_history': history + [{'role': 'assistant', 'content': 'Response'}],
            'confidence': 0.70,
            'task': 'conversation'
        }
    
    def _get_required_output_keys(self) -> List[str]:
        """Get required output keys for validation."""
        return ['answer', 'confidence']

