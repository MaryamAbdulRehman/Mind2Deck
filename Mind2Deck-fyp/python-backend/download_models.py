#!/usr/bin/env python3
"""
Download required models for Mind2Deck AI Backend
"""

import os
import sys
import logging
from transformers import AutoModelForCausalLM, AutoTokenizer

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def download_models():
    """Download all required models"""
    try:
        logger.info("=" * 60)
        logger.info("Downloading Models for Mind2Deck AI Backend")
        logger.info("=" * 60)
        
        # Download SmolLM3-3B model
        model_name = "HuggingFaceTB/SmolLM3-3B"
        logger.info(f"\n[1/1] Downloading {model_name}...")
        logger.info("This may take a few minutes (model size: ~3GB)")
        
        logger.info(f"Downloading tokenizer from {model_name}...")
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        logger.info("✅ Tokenizer downloaded")
        
        logger.info(f"Downloading model from {model_name}...")
        model = AutoModelForCausalLM.from_pretrained(model_name)
        logger.info("✅ Model downloaded")
        
        logger.info("\n" + "=" * 60)
        logger.info("✅ All models downloaded successfully!")
        logger.info("=" * 60)
        logger.info("\nYou can now run: python ai_service.py")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Error downloading models: {str(e)}")
        return False

if __name__ == '__main__':
    success = download_models()
    sys.exit(0 if success else 1)
