#!/usr/bin/env python3
"""
Mind2Deck - SmolLM3 Python Backend Service
Provides text generation for presentation slides using HuggingFaceTB/SmolLM3-3B model
"""

import os
import sys
import torch
from flask import Flask, request, jsonify
from transformers import AutoModelForCausalLM, AutoTokenizer
import logging
from typing import List, Dict
import json
from huggingface_hub import InferenceClient
from datetime import datetime
import base64

# ==================== LOGGING ====================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==================== FLASK APP ====================
app = Flask(__name__)

# ==================== GLOBAL VARIABLES ====================
model = None
tokenizer = None
device = None

# ==================== MODEL INITIALIZATION ====================
def initialize_model():
    """Initialize the SmolLM3 model and tokenizer"""
    global model, tokenizer, device
    
    try:
        logger.info("Initializing SmolLM3-3B model...")
        
        # Determine device
        device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"Using device: {device}")
        
        # Model name
        model_name = "HuggingFaceTB/SmolLM3-3B"
        
        # Load tokenizer
        logger.info(f"Loading tokenizer from {model_name}...")
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        
        # Load model
        logger.info(f"Loading model from {model_name}...")
        model = AutoModelForCausalLM.from_pretrained(
            model_name,
            torch_dtype=torch.float16 if device == "cuda" else torch.float32,
            device_map="auto" if device == "cuda" else None
        )
        
        if device == "cpu":
            model = model.to(device)
        
        logger.info("✅ Model initialized successfully")
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to initialize model: {str(e)}")
        return False

# ==================== HEALTH CHECK ====================
@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    if model is None:
        return jsonify({"status": "error", "message": "Model not loaded"}), 503
    return jsonify({"status": "ok", "message": "Service running", "device": device}), 200

# ==================== GENERATE SLIDE CONTENT ====================
@app.route('/api/generate-slides', methods=['POST'])
def generate_slides():
    """
    Generate presentation slide content
    
    Request body:
    {
        "topic": "Artificial Intelligence",
        "slide_count": 10,
        "style": "professional"  // optional: professional, educational, creative, minimal
    }
    """
    try:
        data = request.get_json()
        
        if not data or 'topic' not in data:
            return jsonify({"error": "Missing 'topic' in request"}), 400
        
        topic = data.get('topic', 'General Topic')
        slide_count = data.get('slide_count', 10)
        style = data.get('style', 'professional')
        
        logger.info(f"Generating {slide_count} slides for topic: {topic}")
        
        # Generate slides
        slides = []
        for i in range(slide_count):
            slide = generate_single_slide(topic, i, slide_count, style)
            slides.append(slide)
            logger.info(f"Generated slide {i+1}/{slide_count}")
        
        return jsonify({
            "success": True,
            "title": f"{topic} - Presentation",
            "topic": topic,
            "slides": slides,
            "count": len(slides),
            "model": "SmolLM3-3B",
            "device": device
        }), 200
        
    except Exception as e:
        logger.error(f"Error generating slides: {str(e)}")
        return jsonify({"error": str(e), "success": False}), 500

# ==================== GENERATE SINGLE SLIDE ====================
def generate_single_slide(topic: str, slide_number: int, total_slides: int, style: str = "professional") -> Dict:
    """Generate a single slide with title and bullet points"""
    
    try:
        # Create prompt based on slide number
        if slide_number == 0:
            prompt = f"Create a compelling introduction slide for a presentation about '{topic}'. Include a catchy title and 3 key points."
        elif slide_number == total_slides - 1:
            prompt = f"Create a conclusion slide for a presentation about '{topic}'. Include main takeaways and a call to action (3-4 points)."
        else:
            prompt = f"Create a {style} slide for a presentation about '{topic}'. Slide {slide_number} of {total_slides}. Include a relevant title and 3-4 concise bullet points."
        
        # Apply chat template
        messages = [{"role": "user", "content": prompt}]
        text = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )
        
        # Tokenize
        model_inputs = tokenizer([text], return_tensors="pt").to(device)
        
        # Generate
        with torch.no_grad():
            generated_ids = model.generate(
                **model_inputs,
                max_new_tokens=512,
                min_length=100,
                temperature=0.7,
                top_p=0.9,
                do_sample=True,
                pad_token_id=tokenizer.eos_token_id
            )
        
        # Decode
        output_ids = generated_ids[0][len(model_inputs.input_ids[0]):]
        content = tokenizer.decode(output_ids, skip_special_tokens=True).strip()
        
        # Parse content into title and bullet points
        lines = content.split('\n')
        title = lines[0] if lines else f"Slide {slide_number + 1}"
        bullet_points = [line.strip() for line in lines[1:] if line.strip() and len(line.strip()) > 5]
        
        return {
            "id": f"slide-{slide_number}",
            "number": slide_number + 1,
            "title": title[:100],  # Limit title length
            "bulletPoints": bullet_points[:5],  # Max 5 bullet points
            "content": content,
            "imageUrl": "",
            "generated": True
        }
        
    except Exception as e:
        logger.error(f"Error generating slide {slide_number}: {str(e)}")
        return {
            "id": f"slide-{slide_number}",
            "number": slide_number + 1,
            "title": f"Slide {slide_number + 1}: {topic}",
            "bulletPoints": ["Point 1", "Point 2", "Point 3"],
            "content": f"Error generating content: {str(e)}",
            "imageUrl": "",
            "generated": False
        }

# ==================== GENERATE SLIDE TITLE ====================
@app.route('/api/generate-slide-title', methods=['POST'])
def generate_slide_title():
    """Generate a title for a slide"""
    try:
        data = request.get_json()
        
        if not data or 'topic' not in data:
            return jsonify({"error": "Missing 'topic'"}), 400
        
        topic = data.get('topic')
        context = data.get('context', '')
        
        prompt = f"Create a short, catchy slide title for: {topic}"
        if context:
            prompt += f" (Context: {context})"
        
        messages = [{"role": "user", "content": prompt}]
        text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        model_inputs = tokenizer([text], return_tensors="pt").to(device)
        
        with torch.no_grad():
            generated_ids = model.generate(**model_inputs, max_new_tokens=50)
        
        output_ids = generated_ids[0][len(model_inputs.input_ids[0]):]
        title = tokenizer.decode(output_ids, skip_special_tokens=True).strip()
        
        return jsonify({"success": True, "title": title}), 200
        
    except Exception as e:
        logger.error(f"Error generating title: {str(e)}")
        return jsonify({"error": str(e), "success": False}), 500

# ==================== GENERATE BULLET POINTS ====================
@app.route('/api/generate-bullet-points', methods=['POST'])
def generate_bullet_points():
    """Generate bullet points for a slide"""
    try:
        data = request.get_json()
        
        if not data or 'title' not in data:
            return jsonify({"error": "Missing 'title'"}), 400
        
        title = data.get('title')
        topic = data.get('topic', '')
        count = data.get('count', 4)
        
        prompt = f"Create {count} concise bullet points for a slide titled '{title}'"
        if topic:
            prompt += f" in context of {topic}"
        prompt += ". Format as a numbered list."
        
        messages = [{"role": "user", "content": prompt}]
        text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        model_inputs = tokenizer([text], return_tensors="pt").to(device)
        
        with torch.no_grad():
            generated_ids = model.generate(**model_inputs, max_new_tokens=256)
        
        output_ids = generated_ids[0][len(model_inputs.input_ids[0]):]
        content = tokenizer.decode(output_ids, skip_special_tokens=True).strip()
        
        # Parse bullet points
        lines = content.split('\n')
        bullet_points = [
            line.replace(f"{i}.", "").replace(f"{i})", "").strip()
            for i, line in enumerate(lines, 1)
            if line.strip() and len(line.strip()) > 3
        ][:count]
        
        return jsonify({"success": True, "bullet_points": bullet_points}), 200
        
    except Exception as e:
        logger.error(f"Error generating bullet points: {str(e)}")
        return jsonify({"error": str(e), "success": False}), 500

# ==================== GENERATE IMAGE ====================
@app.route('/api/generate-image', methods=['POST'])
def generate_image():
    """
    Generate image using Stable Diffusion via HuggingFace InferenceClient
    
    Request body:
    {
        "prompt": "A beautiful landscape",
        "style": "realistic",
        "width": 512,
        "height": 512
    }
    """
    try:
        data = request.get_json()
        
        if not data or 'prompt' not in data:
            return jsonify({"error": "Missing 'prompt' in request", "success": False}), 400
        
        prompt = data.get('prompt', '')
        style = data.get('style', 'realistic')
        width = data.get('width', 512)
        height = data.get('height', 512)
        
        hf_token = os.environ.get("HF_TOKEN") or data.get('hf_token')
        
        if not hf_token:
            logger.warning("No HF_TOKEN provided")
            return jsonify({
                "success": False,
                "error": "HF_TOKEN not configured",
                "message": "HuggingFace API token is required for image generation"
            }), 500
        
        logger.info(f"Generating image for prompt: {prompt}")
        logger.info(f"Style: {style}, Size: {width}x{height}")
        
        try:
            # Initialize HuggingFace InferenceClient
            client = InferenceClient(
                provider="fal-ai",
                api_key=hf_token,
                timeout=60.0
            )
            
            logger.info("Calling Stable Diffusion 3.5 Large model for text-to-image generation...")
            
            # Enhance prompt with style
            enhanced_prompt = prompt
            if style and style != "realistic":
                style_prompts = {
                    "digital-art": "digital art style, vibrant, artistic",
                    "cartoon": "cartoon style, colorful, fun",
                    "3d-render": "3D rendered, professional 3D model, high quality",
                    "minimal": "minimalist, clean design, simple",
                    "watercolor": "watercolor painting style, artistic",
                    "anime": "anime style, manga art, hand-drawn",
                    "photographic": "professional photo, high detail, realistic lighting"
                }
                style_suffix = style_prompts.get(style, "")
                if style_suffix:
                    enhanced_prompt = f"{prompt}, {style_suffix}"
            
            logger.info(f"Enhanced prompt: {enhanced_prompt}")
            
            # Generate image using Stable Diffusion 3.5 Large
            image = client.text_to_image(
                prompt=enhanced_prompt,
                model="stabilityai/stable-diffusion-3.5-large",
                height=height,
                width=width
            )
            
            # Save image to file
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            image_filename = f"image_sdxl_{timestamp}.png"
            image_path = os.path.join(
                os.path.dirname(__file__),
                "..",
                "wwwroot",
                "GeneratedImages",
                image_filename
            )
            
            # Ensure directory exists
            os.makedirs(os.path.dirname(image_path), exist_ok=True)
            
            # Save the PIL Image object
            if hasattr(image, 'save'):
                image.save(image_path)
            else:
                # If it's bytes
                with open(image_path, 'wb') as f:
                    f.write(image)
            
            logger.info(f"✅ Image generated successfully: {image_filename}")
            
            return jsonify({
                "success": True,
                "image_url": f"/GeneratedImages/{image_filename}",
                "filename": image_filename,
                "prompt": prompt,
                "style": style,
                "width": width,
                "height": height,
                "model": "Stable Diffusion 3.5 Large",
                "message": "✅ Image generated successfully using Stable Diffusion 3.5 Large!"
            }), 200
            
        except Exception as api_error:
            logger.error(f"Image generation API Error: {str(api_error)}")
            
            return jsonify({
                "success": False,
                "error": str(api_error),
                "message": "Image generation failed. Check HF_TOKEN and API limits.",
                "note": "Ensure HF_TOKEN environment variable is set with valid credentials"
            }), 500
        
    except Exception as e:
        logger.error(f"Error in image generation endpoint: {str(e)}")
        return jsonify({"error": str(e), "success": False}), 500

# ==================== GENERATE VIDEO ====================
@app.route('/api/generate-video', methods=['POST'])
def generate_video():
    """
    Generate video using Wan2.2 model via HuggingFace InferenceClient
    
    Request body:
    {
        "prompt": "A young man walking on the street",
        "duration": 5,
        "style": "cinematic"
    }
    """
    try:
        data = request.get_json()
        
        if not data or 'prompt' not in data:
            return jsonify({"error": "Missing 'prompt' in request", "success": False}), 400
        
        prompt = data.get('prompt', '')
        duration = data.get('duration', 5)
        style = data.get('style', 'cinematic')
        
        hf_token = os.environ.get("HF_TOKEN") or data.get('hf_token')
        
        if not hf_token:
            logger.warning("No HF_TOKEN provided, using free tier")
            hf_token = None
        
        logger.info(f"Generating video for prompt: {prompt}")
        logger.info(f"Duration: {duration}s, Style: {style}")
        
        try:
            # Initialize HuggingFace InferenceClient with fal-ai provider
            client = InferenceClient(
                provider="fal-ai",
                api_key=hf_token,
                timeout=120.0  # 2 minute timeout
            )
            
            logger.info("Calling Wan2.2 T2V model for text-to-video generation...")
            
            # Generate video using Wan2.2 model
            video = client.text_to_video(
                prompt=prompt,
                model="Wan-AI/Wan2.2-TI2V-5B",
                height=576,
                width=1024,
                num_frames=int(duration * 8),  # 8 FPS
                num_inference_steps=20
            )
            
            # Save video to file
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            video_filename = f"video_wan_{timestamp}.mp4"
            video_path = os.path.join(
                os.path.dirname(__file__),
                "..",
                "wwwroot",
                "generated-videos",
                video_filename
            )
            
            # Ensure directory exists
            os.makedirs(os.path.dirname(video_path), exist_ok=True)
            
            # Handle video as bytes
            if isinstance(video, bytes):
                with open(video_path, 'wb') as f:
                    f.write(video)
            else:
                # Save the video object
                with open(video_path, 'wb') as f:
                    f.write(video.read() if hasattr(video, 'read') else video)
            
            logger.info(f"✅ Video generated successfully: {video_filename}")
            
            return jsonify({
                "success": True,
                "video_url": f"/generated-videos/{video_filename}",
                "filename": video_filename,
                "duration": duration,
                "prompt": prompt,
                "style": style,
                "model": "Wan-AI/Wan2.2-TI2V-5B",
                "message": "✅ Video generated successfully using Wan2.2 TI2V model!"
            }), 200
            
        except Exception as api_error:
            logger.error(f"Wan2.2 API Error: {str(api_error)}")
            
            # Fallback: Return error with instructions
            return jsonify({
                "success": False,
                "error": str(api_error),
                "message": "Video generation failed. Make sure HF_TOKEN is set.",
                "note": "For Wan2.2 model, set HF_TOKEN environment variable"
            }), 500
        
    except Exception as e:
        logger.error(f"Error in video generation endpoint: {str(e)}")
        return jsonify({"error": str(e), "success": False, "traceback": str(e)}), 500

if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Mind2Deck AI Backend Service')
    parser.add_argument('--host', default='127.0.0.1', help='Server host')
    parser.add_argument('--port', type=int, default=5000, help='Server port')
    parser.add_argument('--noinit', action='store_true', help='Skip model initialization')
    
    args = parser.parse_args()
    
    logger.info("=" * 60)
    logger.info("Mind2Deck - SmolLM3 AI Backend Service")
    logger.info("=" * 60)
    
    # Initialize model
    if not args.noinit:
        if not initialize_model():
            logger.warning("⚠️ Starting without model - API will not work")
    
    logger.info(f"Starting Flask server on {args.host}:{args.port}")
    logger.info("Endpoints:")
    logger.info("  GET  /health                    - Health check")
    logger.info("  POST /api/generate-slides       - Generate all slides")
    logger.info("  POST /api/generate-slide-title  - Generate slide title")
    logger.info("  POST /api/generate-bullet-points - Generate bullet points")
    logger.info("  POST /api/generate-image        - Generate image (Stable Diffusion XL)")
    logger.info("  POST /api/generate-video        - Generate video (Wan2.2 model)")
    logger.info("=" * 60)
    
    app.run(host=args.host, port=args.port, debug=False)
