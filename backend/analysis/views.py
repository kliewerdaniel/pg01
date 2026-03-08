import json
import hashlib
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.cache import cache
from .persona_engine import PersonaEngine

# Initialize the Persona Engine
persona_engine = PersonaEngine()

@csrf_exempt
@require_http_methods(["GET"])
def list_models(request):
    """List available Ollama models"""
    try:
        from .llm_interface import LLMInterface
        llm = LLMInterface()
        models = llm.get_available_models()
        return JsonResponse({'models': models})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def analyze_text(request):
    """Secure API endpoint for text analysis"""
    try:
        data = json.loads(request.body)
        text = data.get("text", "")
        model = data.get("model") # Optional model selection
        
        if not text:
            return JsonResponse({'error': 'No text provided'}, status=400)
            
        # 1. Caching Strategy (include version and model in hash to differentiate results)
        version = "v2" # Increment this when analysis logic changes
        cache_key_source = f"{version}_{text}_{model}" if model else f"{version}_{text}"
        text_hash = hashlib.sha256(cache_key_source.encode()).hexdigest()
        cached_result = cache.get(f"analysis_{text_hash}")
        if cached_result:
            return JsonResponse(cached_result)
        
        # 2. Process Analysis
        result = persona_engine.analyze(text, model_name=model)
        
        # 3. Cache Result (15 minutes)
        cache.set(f"analysis_{text_hash}", result, timeout=60*15)
        
        return JsonResponse(result)
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"API Error: {e}")
        return JsonResponse({'error': str(e)}, status=500)

def health_check(request):
    """System health monitoring"""
    return JsonResponse({'status': 'healthy'})
