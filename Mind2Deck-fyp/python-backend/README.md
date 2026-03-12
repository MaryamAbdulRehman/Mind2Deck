# Mind2Deck AI Backend Service

Python backend service for SmolLM3-3B text generation integration.

## Quick Start

### Prerequisites
- Python 3.8+
- pip
- 8GB+ RAM (GPU recommended for faster inference)

### Installation

1. **Create Virtual Environment**
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

2. **Install Dependencies**
```bash
pip install -r requirements.txt
```

3. **Run Service**
```bash
python ai_service.py --host 127.0.0.1 --port 5000
```

The service will download SmolLM3-3B model (~7GB) on first run.

## API Endpoints

### Health Check
```
GET /health
```
Check if service is running.

**Response:**
```json
{
  "status": "ok",
  "message": "Service running",
  "device": "cuda" // or "cpu"
}
```

### Generate Slides
```
POST /api/generate-slides

{
  "topic": "Artificial Intelligence",
  "slide_count": 10,
  "style": "professional"  // optional
}
```

**Response:**
```json
{
  "success": true,
  "title": "Artificial Intelligence - Presentation",
  "topic": "Artificial Intelligence",
  "slides": [
    {
      "id": "slide-0",
      "number": 1,
      "title": "Introduction to AI",
      "bulletPoints": ["Point 1", "Point 2", "Point 3"],
      "content": "Full content...",
      "imageUrl": "",
      "generated": true
    },
    // ... more slides
  ],
  "count": 10,
  "model": "SmolLM3-3B",
  "device": "cuda"
}
```

### Generate Slide Title
```
POST /api/generate-slide-title

{
  "topic": "Machine Learning",
  "context": "Advanced algorithms"  // optional
}
```

**Response:**
```json
{
  "success": true,
  "title": "Deep Learning Fundamentals"
}
```

### Generate Bullet Points
```
POST /api/generate-bullet-points

{
  "title": "Data Preprocessing",
  "topic": "Machine Learning",
  "count": 4
}
```

**Response:**
```json
{
  "success": true,
  "bullet_points": [
    "Clean and validate data",
    "Remove outliers and duplicates",
    "Normalize feature values",
    "Handle missing data"
  ]
}
```

## Configuration

### Environment Variables
Create `.env` file (optional):
```
FLASK_ENV=production
FLASK_DEBUG=False
MODEL_NAME=HuggingFaceTB/SmolLM3-3B
```

### Command Line Arguments
```bash
python ai_service.py --host 127.0.0.1 --port 5000 --noinit
```

| Argument | Default | Description |
|----------|---------|-------------|
| `--host` | 127.0.0.1 | Server host |
| `--port` | 5000 | Server port |
| `--noinit` | - | Skip model initialization |

## Troubleshooting

### Model Download Issues
```bash
# Set HF token for private models
huggingface-cli login

# Download model manually
python -c "from transformers import AutoModelForCausalLM; AutoModelForCausalLM.from_pretrained('HuggingFaceTB/SmolLM3-3B')"
```

### GPU/CUDA Issues
```bash
# Check CUDA
python -c "import torch; print(torch.cuda.is_available())"

# Use CPU only (slower)
# Modify ai_service.py: device = "cpu"
```

### Out of Memory
- Use smaller model or CPU mode
- Reduce max_new_tokens in generation
- Monitor with: `nvidia-smi` (GPU) or `top` (CPU)

### Port Already in Use
```bash
python ai_service.py --port 5001
```

## Performance

| Configuration | VRAM | Time/Slide | Notes |
|--------------|------|-----------|-------|
| NVIDIA GPU (A100) | 7GB | 2-3s | Optimal |
| NVIDIA GPU (RTX 4090) | 6GB | 3-5s | Good |
| CPU (Intel i9) | RAM | 15-30s | Slow but works |

## Integration with C# Backend

Called from `SmolLM3TextGenerationService` in DashboardController:

```csharp
// appsettings.json
{
  "SmolLM3": {
    "BaseUrl": "http://127.0.0.1:5000",
    "Enabled": true,
    "Timeout": 120
  }
}

// C# Usage
var response = await httpClient.PostAsJsonAsync(
  "http://127.0.0.1:5000/api/generate-slides",
  new { topic = "AI", slide_count = 10 }
);
var slides = await response.Content.ReadAsAsync<GeneratedSlidesResponse>();
```

## Docker Deployment (Optional)

```dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY ai_service.py .

CMD ["python", "ai_service.py", "--host", "0.0.0.0", "--port", "5000"]
```

```bash
docker build -t mind2deck-ai .
docker run -p 5000:5000 --gpus all mind2deck-ai
```

## License
Same as Mind2Deck project
