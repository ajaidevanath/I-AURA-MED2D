"""
Demo Application for I-AURA-MED2D Pipeline

Interactive UI for testing the medical imaging pipeline with:
- Image upload/selection
- Segmentation and mask visualization
- Report generation (RRG)
- Reasoning and Q&A (BiomedGPT)
"""

import sys
from pathlib import Path
import numpy as np
from PIL import Image
import torch
import gradio as gr

# Add src to path
project_root = Path(__file__).parent.parent.parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

from src.agents.segmentation_agent import SegmentationAgent
from src.agents.report_agent import ReportAgent
from src.agents.reasoning_agent import ReasoningAgent
from src.agents.router_agent import RouterAgent
from src.utils.data_processing import preprocess_image, detect_modality
from src.utils.report_formatter import format_report


class I_AURA_Demo:
    """Demo application for I-AURA-MED2D pipeline."""
    
    def __init__(self, config=None):
        """Initialize demo application."""
        self.config = config or {}
        self.conversation_history = []
        
        # Initialize agents
        self._init_agents()
    
    def _init_agents(self):
        """Initialize all agents."""
        agent_configs = self.config.get('agents', {})
        
        # Segmentation Agent
        self.segmentation_agent = SegmentationAgent(
            config=agent_configs.get('segmentation', {}),
            logger=None
        )
        
        # Router Agent
        self.router_agent = RouterAgent(
            config=agent_configs.get('router', {}),
            logger=None
        )
        
        # Report Agent
        self.report_agent = ReportAgent(
            config=agent_configs.get('report', {}),
            logger=None
        )
        
        # Reasoning Agent
        self.reasoning_agent = ReasoningAgent(
            config=agent_configs.get('reasoning', {}),
            logger=None
        )
    
    def process_image(self, image, modality=None):
        """
        Process medical image through the pipeline.
        
        Args:
            image: PIL Image or numpy array
            modality: Optional modality type
            
        Returns:
            Dictionary with results
        """
        if image is None:
            return None, None, None, None, ""
        
        # Convert to PIL if needed
        if isinstance(image, np.ndarray):
            image = Image.fromarray(image)
        
        # Detect modality if not provided
        if modality is None or modality == "auto":
            modality = "xray"  # Default, could be improved
        
        # Step 1: Segmentation
        try:
            print("Running segmentation...")
            seg_result = self.segmentation_agent.execute({
                'image': image,
                'modality': modality
            })
            
            if seg_result['_metadata']['status'] != 'success':
                error_msg = seg_result['_metadata'].get('error', 'Unknown error')
                print(f"Segmentation failed: {error_msg}")
                return None, None, None, None, f"Segmentation failed: {error_msg}"
        except Exception as e:
            print(f"Segmentation error: {str(e)}")
            import traceback
            traceback.print_exc()
            return None, None, None, None, f"Segmentation error: {str(e)}"
        
        labels = seg_result.get('labels', [])
        masks = seg_result.get('masks', [])
        body_regions = seg_result.get('body_regions', [])
        
        # Create masked image visualization
        try:
            masked_image = self._create_masked_image(image, masks, labels)
        except Exception as e:
            print(f"Mask visualization error: {str(e)}")
            import traceback
            traceback.print_exc()
            # Use original image if mask creation fails
            masked_image = image
        
        # Step 2: Routing
        print("Running router...")
        routing_result = self.router_agent.execute({
            'labels': labels,
            'modality': modality,
            'body_regions': body_regions
        })
        
        selected_model = routing_result.get('selected_model', 'RRG')
        
        # Step 3: Report Generation
        try:
            print("Generating report...")
            report_result = self.report_agent.execute({
                'image': image,
                'labels': labels,
                'modality': modality,
                'body_regions': body_regions,
                'selected_model': selected_model
            })
            
            if report_result['_metadata']['status'] != 'success':
                error_msg = report_result['_metadata'].get('error', 'Unknown error')
                print(f"Report generation failed: {error_msg}")
                return None, None, None, None, f"Report generation failed: {error_msg}"
        except Exception as e:
            print(f"Report generation error: {str(e)}")
            import traceback
            traceback.print_exc()
            return None, None, None, None, f"Report generation error: {str(e)}"
        
        report_text = self._format_report_text(report_result)
        
        # Store for reasoning
        self.current_image = image
        self.current_masked_image = masked_image
        self.current_report = report_result
        self.current_labels = labels
        
        # Reset conversation history
        self.conversation_history = []
        
        return (
            image,  # Original image
            masked_image,  # Masked image
            report_text,  # Generated report
            f"Selected Model: {selected_model}\nLabels: {', '.join(labels[:10])}",  # Metadata
            ""  # Initial reasoning response
        )
    
    def _create_masked_image(self, image, masks, labels):
        """Create visualization of masked image."""
        import matplotlib
        matplotlib.use('Agg')  # Use non-interactive backend
        import matplotlib.pyplot as plt
        import matplotlib.patches as mpatches
        
        try:
            # Convert PIL to numpy
            img_array = np.array(image.convert('RGB'))
            
            # Create figure
            fig, ax = plt.subplots(1, 1, figsize=(10, 10))
            ax.imshow(img_array)
            ax.axis('off')
            
            # Overlay masks if available
            if masks and len(masks) > 0:
                colors = plt.cm.tab20(np.linspace(0, 1, min(len(masks), 20)))
                for i, (mask, label) in enumerate(zip(masks[:20], labels[:20] if labels else [])):
                    if isinstance(mask, np.ndarray) and mask.size > 0:
                        # Resize mask if needed
                        if mask.shape[:2] != img_array.shape[:2]:
                            from scipy.ndimage import zoom
                            zoom_factors = (img_array.shape[0] / mask.shape[0], 
                                          img_array.shape[1] / mask.shape[1])
                            mask = zoom(mask, zoom_factors, order=0)
                        
                        mask_rgb = np.zeros((*mask.shape, 4))
                        mask_rgb[:, :, :3] = colors[i][:3]
                        mask_rgb[:, :, 3] = mask * 0.3  # Transparency
                        ax.imshow(mask_rgb)
                
                # Add legend
                if labels:
                    legend_elements = [mpatches.Patch(facecolor=colors[i], label=label) 
                                      for i, label in enumerate(labels[:10])]
                    if legend_elements:
                        ax.legend(handles=legend_elements, loc='upper right', fontsize=8)
            else:
                # No masks, just show original with text
                ax.text(0.5, 0.95, "No masks detected", 
                       transform=ax.transAxes, ha='center', 
                       bbox=dict(boxstyle='round', facecolor='yellow', alpha=0.5))
            
            plt.tight_layout()
            
            # Convert to PIL
            fig.canvas.draw()
            # Use buffer_rgba() instead of tostring_rgb() for newer matplotlib
            buf = fig.canvas.buffer_rgba()
            w, h = fig.canvas.get_width_height()
            masked_img = Image.frombytes('RGBA', (w, h), buf).convert('RGB')
            plt.close(fig)
            
            return masked_img
        except Exception as e:
            print(f"Error creating masked image: {str(e)}")
            import traceback
            traceback.print_exc()
            # Return original image as fallback
            return image
    
    def _format_report_text(self, report_result):
        """Format report for display."""
        findings = report_result.get('findings', '')
        impression = report_result.get('impression', '')
        model_used = report_result.get('model_used', 'Unknown')
        
        text = f"**Model Used:** {model_used}\n\n"
        text += f"**FINDINGS:**\n{findings}\n\n"
        text += f"**IMPRESSION:**\n{impression}"
        
        return text
    
    def query_reasoning(self, query, history):
        """
        Query the reasoning agent.
        
        Args:
            query: User query
            history: Conversation history
            
        Returns:
            Updated history with response
        """
        if not hasattr(self, 'current_image') or self.current_image is None:
            return history, "Please process an image first!"
        
        if not query.strip():
            return history, ""
        
        # Default prompt if no query
        if not query or query.strip() == "":
            prompt = "Generate an actual radiology report from this image, its mask and the ReportAgent report. Explain that report."
        else:
            prompt = query
        
        # Add to conversation history
        self.conversation_history.append({'role': 'user', 'content': prompt})
        
        # Call reasoning agent
        print(f"Querying reasoning agent: {prompt}")
        try:
            reasoning_input = {
                'image': self.current_image,
                'report': self.current_report,
                'question': prompt,
                'task': 'qa',
                'conversation_history': self.conversation_history[:-1],  # Exclude current query
                'masked_image': self.current_masked_image,  # Include masked image
                'labels': self.current_labels
            }
            
            reasoning_result = self.reasoning_agent.execute(reasoning_input)
            
            if reasoning_result['_metadata']['status'] != 'success':
                response = f"Error: {reasoning_result['_metadata'].get('error', 'Unknown error')}"
            else:
                response = reasoning_result.get('answer', 'No response generated')
            
            # Add to conversation history
            self.conversation_history.append({'role': 'assistant', 'content': response})
            
            # Update Gradio history - format for messages type
            # History should already be in messages format, just append new messages
            history.append({"role": "user", "content": prompt})
            history.append({"role": "assistant", "content": response})
            
        except Exception as e:
            print(f"Reasoning agent error: {str(e)}")
            import traceback
            traceback.print_exc()
            error_msg = f"Error processing query: {str(e)}"
            history.append({"role": "user", "content": prompt})
            history.append({"role": "assistant", "content": error_msg})
        
        return history, ""
    
    def clear_conversation(self):
        """Clear conversation history."""
        self.conversation_history = []
        return []  # Return empty list for messages format


def create_demo_ui(config=None):
    """Create Gradio UI for the demo."""
    demo_app = I_AURA_Demo(config)
    
    with gr.Blocks(title="I-AURA-MED2D Demo", theme=gr.themes.Soft()) as demo:
        gr.Markdown("""
        # I-AURA-MED2D: Medical Image Analysis Demo
        
        Upload a medical image to:
        1. **Segment** anatomical structures
        2. **Generate** radiology report using RRG
        3. **Query** the reasoning agent for explanations
        """)
        
        with gr.Row():
            with gr.Column(scale=1):
                image_input = gr.Image(
                    label="Medical Image",
                    type="pil",
                    height=400
                )
                
                modality_dropdown = gr.Dropdown(
                    choices=["auto", "xray", "ct", "mri", "ultrasound", "endoscopy"],
                    value="auto",
                    label="Modality (or auto-detect)"
                )
                
                process_btn = gr.Button("Process Image", variant="primary", size="lg")
            
            with gr.Column(scale=1):
                original_image = gr.Image(
                    label="Original Image",
                    height=300
                )
                masked_image = gr.Image(
                    label="Segmented Image (with masks)",
                    height=300
                )
        
        with gr.Row():
            report_output = gr.Markdown(
                label="Generated Report",
                value="Report will appear here after processing..."
            )
        
        metadata_output = gr.Textbox(
            label="Metadata",
            value="",
            interactive=False
        )
        
        with gr.Row():
            with gr.Column():
                reasoning_query = gr.Textbox(
                    label="Query Reasoning Agent",
                    placeholder="Ask questions about the image and report, or leave empty for default prompt",
                    lines=3
                )
                query_btn = gr.Button("Send Query", variant="secondary")
                clear_btn = gr.Button("Clear Conversation", variant="stop")
            
            with gr.Column():
                conversation = gr.Chatbot(
                    label="Conversation History",
                    height=400,
                    show_label=True,
                    type="messages"
                )
        
        # Event handlers
        process_btn.click(
            fn=demo_app.process_image,
            inputs=[image_input, modality_dropdown],
            outputs=[original_image, masked_image, report_output, metadata_output, reasoning_query]
        )
        
        query_btn.click(
            fn=demo_app.query_reasoning,
            inputs=[reasoning_query, conversation],
            outputs=[conversation, reasoning_query]
        )
        
        reasoning_query.submit(
            fn=demo_app.query_reasoning,
            inputs=[reasoning_query, conversation],
            outputs=[conversation, reasoning_query]
        )
        
        clear_btn.click(
            fn=demo_app.clear_conversation,
            outputs=[conversation]
        )
        
        gr.Markdown("""
        ### Instructions:
        1. Upload a medical image (X-ray, CT, MRI, etc.)
        2. Select modality or leave as "auto"
        3. Click "Process Image" to run segmentation and report generation
        4. Ask questions in the query box (or leave empty for default prompt)
        5. Continue the conversation with multiple queries
        """)
    
    return demo


if __name__ == "__main__":
    import yaml
    
    # Load configuration
    config_path = project_root / "configs" / "pipeline_config.yaml"
    config = {}
    if config_path.exists():
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
    
    # Create and launch demo
    demo = create_demo_ui(config)
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False
    )

