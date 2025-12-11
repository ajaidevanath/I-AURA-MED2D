"""
Validation Agent for I-AURA-MED2D Pipeline

Validates reports against knowledge graphs (UMLS, SNOMED CT, RadGraph).
"""

from typing import Dict, Any, List, Optional

from .base_agent import BaseAgent
from ..knowledge.umls_validator import UMLSValidator
from ..knowledge.snomed_validator import SNOMEDValidator
from ..knowledge.radgraph_validator import RadGraphValidator


class ValidationAgent(BaseAgent):
    """
    Agent responsible for validating reports against medical knowledge graphs.
    
    Validates:
    - Terminology correctness (UMLS)
    - Clinical terminology (SNOMED CT)
    - Entity/relationship consistency (RadGraph)
    - Anatomical consistency with segmentation
    """
    
    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        logger=None
    ):
        """
        Initialize Validation Agent.
        
        Args:
            config: Configuration dictionary with keys:
                - umls_enabled: Enable UMLS validation (default: True)
                - snomed_enabled: Enable SNOMED validation (default: True)
                - radgraph_enabled: Enable RadGraph validation (default: True)
                - umls_path: Path to UMLS data
                - snomed_path: Path to SNOMED CT data
            logger: Optional logger instance
        """
        super().__init__("ValidationAgent", config, logger)
        
        # Load configuration
        self.umls_enabled = self.config.get('umls_enabled', True)
        self.snomed_enabled = self.config.get('snomed_enabled', True)
        self.radgraph_enabled = self.config.get('radgraph_enabled', True)
        
        # Initialize validators
        self.validators = {}
        self._load_validators()
    
    def _load_validators(self):
        """Load knowledge graph validators."""
        try:
            if self.umls_enabled:
                self.validators['umls'] = UMLSValidator(
                    self.config.get('umls_path', None)
                )
                self.logger.info("UMLS validator loaded")
            
            if self.snomed_enabled:
                self.validators['snomed'] = SNOMEDValidator(
                    self.config.get('snomed_path', None)
                )
                self.logger.info("SNOMED CT validator loaded")
            
            if self.radgraph_enabled:
                self.validators['radgraph'] = RadGraphValidator()
                self.logger.info("RadGraph validator loaded")
                
        except Exception as e:
            self.logger.warning(f"Some validators failed to load: {e}")
    
    def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate report against knowledge graphs.
        
        Args:
            input_data: Dictionary containing:
                - 'report': Generated report dictionary
                - 'labels': List of anatomical labels from segmentation
                - 'modality': Imaging modality
                
        Returns:
            Dictionary containing:
                - 'is_valid': Overall validation result
                - 'terminology_valid': Terminology validation result
                - 'anatomical_consistent': Consistency with segmentation
                - 'clinical_plausible': Clinical plausibility check
                - 'errors': List of errors found
                - 'warnings': List of warnings
                - 'suggestions': List of suggestions
                - 'confidence': Overall confidence score
        """
        # Extract input
        report = input_data.get('report', {})
        labels = input_data.get('labels', [])
        modality = input_data.get('modality', 'unknown')
        
        if not report:
            raise ValueError("Input 'report' is required")
        
        # Run validations
        validation_results = {
            'terminology_valid': True,
            'anatomical_consistent': True,
            'clinical_plausible': True,
            'errors': [],
            'warnings': [],
            'suggestions': [],
            'confidence': 1.0
        }
        
        # Terminology validation
        if 'umls' in self.validators:
            umls_result = self.validators['umls'].validate(report)
            validation_results['terminology_valid'] = umls_result.get('is_valid', True)
            validation_results['errors'].extend(umls_result.get('errors', []))
            validation_results['warnings'].extend(umls_result.get('warnings', []))
        
        # SNOMED validation
        if 'snomed' in self.validators:
            snomed_result = self.validators['snomed'].validate(report)
            validation_results['clinical_plausible'] = snomed_result.get('is_valid', True)
            validation_results['errors'].extend(snomed_result.get('errors', []))
            validation_results['warnings'].extend(snomed_result.get('warnings', []))
        
        # Anatomical consistency check
        consistency_result = self._check_anatomical_consistency(report, labels)
        validation_results['anatomical_consistent'] = consistency_result['is_consistent']
        validation_results['warnings'].extend(consistency_result.get('warnings', []))
        
        # RadGraph validation
        if 'radgraph' in self.validators:
            radgraph_result = self.validators['radgraph'].validate(report)
            validation_results['errors'].extend(radgraph_result.get('errors', []))
            validation_results['warnings'].extend(radgraph_result.get('warnings', []))
        
        # Calculate overall validity and confidence
        validation_results['is_valid'] = (
            validation_results['terminology_valid'] and
            validation_results['anatomical_consistent'] and
            validation_results['clinical_plausible'] and
            len(validation_results['errors']) == 0
        )
        
        # Adjust confidence based on errors and warnings
        error_penalty = len(validation_results['errors']) * 0.1
        warning_penalty = len(validation_results['warnings']) * 0.05
        validation_results['confidence'] = max(0.0, 1.0 - error_penalty - warning_penalty)
        
        return validation_results
    
    def _check_anatomical_consistency(
        self,
        report: Dict[str, Any],
        labels: List[str]
    ) -> Dict[str, Any]:
        """
        Check if report findings are consistent with segmentation labels.
        
        Args:
            report: Report dictionary
            labels: List of anatomical labels from segmentation
            
        Returns:
            Consistency check result
        """
        findings = report.get('findings', '').lower()
        impression = report.get('impression', '').lower()
        report_text = findings + ' ' + impression
        
        warnings = []
        is_consistent = True
        
        # Check if segmented structures are mentioned in report
        for label in labels:
            label_lower = label.lower()
            if label_lower not in report_text:
                warnings.append(
                    f"Segmented structure '{label}' not mentioned in report"
                )
                # This is a warning, not necessarily an error
        
        # Check for impossible findings (e.g., liver in brain scan)
        # This would require more sophisticated logic
        
        return {
            'is_consistent': is_consistent,
            'warnings': warnings
        }
    
    def _get_required_output_keys(self) -> List[str]:
        """Get required output keys for validation."""
        return ['is_valid', 'confidence']

