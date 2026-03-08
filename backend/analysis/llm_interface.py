import requests
import json
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class LLMInterface:
    def __init__(self, model_name: str = "qwen3.5:9b"):
        self.model = model_name
        self.base_url = "http://localhost:11434/api"
        
    def get_available_models(self) -> List[str]:
        """Fetch available models from Ollama local tags API"""
        try:
            response = requests.get(f"{self.base_url}/tags", timeout=5)
            response.raise_for_status()
            data = response.json()
            models = [m["name"] for m in data.get("models", [])]
            return models
        except Exception as e:
            logger.error(f"Failed to fetch Ollama models: {e}")
            return [self.model] # Fallback to default model
            
    def analyze_text(self, text: str) -> Dict[str, Any]:
        """Analyze text using local LLM via Ollama Chat API"""
        messages = [
            {
                "role": "user",
                "content": self._build_analysis_prompt(text)
            }
        ]
        
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": 0.0,
                "num_ctx": 4096,
                "num_thread": 8,  # Increased for potentially better performance on Mac
                "num_predict": 4096, # Huge window to allow for reasoning-heavy models
            }
        }
        
        try:
            # 10 minute timeout to allow for deep local inference on any hardware
            response = requests.post(f"{self.base_url}/chat", json=payload, timeout=600)
            response.raise_for_status()
            data = response.json()
            message = data.get("message", {})
            
            # Support both standard content and the 'thinking' field seen in qwen-abliterated
            raw_content = message.get("content", "").strip()
            thinking_content = message.get("thinking", "").strip()
            
            # Combine them for extraction if needed, or prefer content if present
            full_response = f"{thinking_content}\n{raw_content}".strip()
            with open("/tmp/raw_llm_response.txt", "w") as f:
                f.write(full_response)
            
            if not full_response:
                logger.error("Ollama returned an empty response.")
                return self._get_fallback_scores()
            
            logger.info(f"Raw LLM Response snippet: {full_response[:100]}...")
            result = self._parse_llm_response(full_response)
            
            if result.get("confidence") == 0.5:
                logger.error("Analysis failed. Fallback scores generated.")
                
            return result
        except Exception as e:
            logger.error(f"LLM analysis failed: {e}")
            return self._get_fallback_scores()
            
    def _build_analysis_prompt(self, text: str) -> str:
        return f"""Analysis Task: Persona style and psychological trait evaluation.
REQUIRED JSON FORMAT:
{{
  "traits": {{
    "tone_formal": 0.0-1.0, "tone_informal": 0.0-1.0, "tone_sarcastic": 0.0-1.0,
    "humor_dry": 0.0-1.0, "humor_absurd": 0.0-1.0, "verbosity": 0.0-1.0,
    "sentence_complexity": 0.0-1.0, "political_left": 0.0-1.0, "political_right": 0.0-1.0,
    "populist": 0.0-1.0, "institutionalist": 0.0-1.0, "openness": 0.0-1.0,
    "agreeableness": 0.0-1.0, "conscientiousness": 0.0-1.0, "assertiveness": 0.0-1.0,
    "sentimentality": 0.0-1.0, "vocabulary_complexity": 0.0-1.0, "vocabulary_slang": 0.0-1.0,
    "sentence_rhythm": 0.0-1.0, "trust_mainstream": 0.0-1.0, "trust_alternative": 0.0-1.0,
    "bias_disclosure_level": 0.0-1.0, "conspiracy_tolerance": 0.0-1.0, "emotional_range": 0.0-1.0,
    "anger_threshold": 0.0-1.0, "compassion_depth": 0.0-1.0, "reflective_mood": 0.0-1.0,
    "storytelling_drive": 0.0-1.0, "memory_weight": 0.0-1.0, "character_consistency": 0.0-1.0,
    "self_awareness": 0.0-1.0, "evolution_preference": 0.0-1.0, "performance_flair": 0.0-1.0
  }},
  "archetype": "Choose from Analyst, Storyteller, Persuader, Philosopher, Teacher, Entertainer, Provocateur",
  "system_prompt": "A detailed system prompt to write in this author's style",
  "detailed_psychology": "A few short paragraph descriptions of the psychology of the author in granular detail",
  "confidence": 0.0-1.0,
  "explanation": "Brief reasoning"
}}

TEXT:
"{text}"
"""

    def _parse_llm_response(self, text: str) -> Dict[str, Any]:
        """Resilient parser that extracts the specific result JSON from messy LLM outputs."""
        import json
        
        # 1. Try to find JSON in markdown blocks first
        import re
        json_blocks = re.findall(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
        
        # 2. If no blocks, find all potential JSON objects
        if not json_blocks:
            # We look for something that looks like the start of our result
            # and try to find the balancing brace
            start_markers = ['{"traits"', '{\n  "traits"', '{ "traits"']
            for marker in start_markers:
                idx = text.lower().find(marker.lower())
                if idx != -1:
                    # Found a start! Now trace braces to find the end
                    bracket_count = 0
                    for i in range(idx, len(text)):
                        if text[i] == '{':
                            bracket_count += 1
                        elif text[i] == '}':
                            bracket_count -= 1
                            if bracket_count == 0:
                                json_blocks.append(text[idx:i+1])
                                break
        
        # 3. Process candidates
        for block in reversed(json_blocks): # Try latest first
            repaired = self._repair_json_string(block)
            try:
                data = json.loads(repaired)
                if isinstance(data, dict) and ("traits" in data or "archetype" in data):
                    # Success! Apply defaults for our new required fields
                    if "system_prompt" not in data:
                        data["system_prompt"] = "Write in the style of the provided text."
                    if "detailed_psychology" not in data:
                        data["detailed_psychology"] = data.get("explanation", "Psychological profile.")
                    if "confidence" not in data:
                        data["confidence"] = 0.8
                    return data
            except Exception as e:
                logger.debug(f"JSON candidate failed: {e}")

        # 4. Fallback: Systematic extraction from text
        logger.warning("JSON extraction failed. Attempting semantic extraction...")
        return self._semantic_extraction(text)

    def _semantic_extraction(self, text: str) -> Dict[str, Any]:
        """Extract scores like 'Analytical: 9' or 'analytical: 5' from unstructured text"""
        import re
        traits_to_find = [
            "tone_formal", "tone_informal", "tone_sarcastic", "humor_dry", "humor_absurd",
            "verbosity", "sentence_complexity", "political_left", "political_right",
            "populist", "institutionalist", "openness", "agreeableness", "conscientiousness",
            "assertiveness", "sentimentality", "vocabulary_complexity", "vocabulary_slang",
            "sentence_rhythm", "trust_mainstream", "trust_alternative", "bias_disclosure_level",
            "conspiracy_tolerance", "emotional_range", "anger_threshold", "compassion_depth",
            "reflective_mood", "storytelling_drive", "memory_weight", "character_consistency",
            "self_awareness", "evolution_preference", "performance_flair"
        ]
        
        extracted_traits = {}
        for trait in traits_to_find:
            # Look for "Trait Name: Value" or "Trait Name = Value"
            pattern = rf"{trait}\s*[:=]\s*(\d*\.?\d+)"
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                extracted_traits[trait] = float(match.group(1))
            else:
                extracted_traits[trait] = 0.5 # Default
        
        # Look for Archetype
        archetypes = ["Analyst", "Storyteller", "Persuader", "Philosopher", "Teacher", "Entertainer", "Provocateur"]
        found_archetype = "Analyst"
        for arch in archetypes:
            if re.search(rf"\b{arch}\b", text, re.I):
                found_archetype = arch
                break
        
        # Look for Explanation
        explanation = "Extracted from AI reasoning."
        # Grab the first line or a sentence if possible
        sentences = re.findall(r'([^.!?]+[.!?])', text)
        if sentences:
            explanation = sentences[0].strip()

        # Look for system_prompt and detailed_psychology
        system_prompt = "Write in the style of the provided text."
        detailed_psychology = explanation
        
        sp_match = re.search(r"system_prompt\s*[:=]\s*\"(.*?)\"", text, re.I | re.S)
        if sp_match:
            system_prompt = sp_match.group(1)
            
        dp_match = re.search(r"detailed_psychology\s*[:=]\s*\"(.*?)\"", text, re.I | re.S)
        if dp_match:
            detailed_psychology = dp_match.group(1)

        # If we found at least 3 traits, we consider it a success
        if len([v for v in extracted_traits.values() if v != 0.5]) >= 2:
            return {
                "traits": extracted_traits,
                "archetype": found_archetype,
                "system_prompt": system_prompt,
                "detailed_psychology": detailed_psychology,
                "confidence": 0.7,
                "explanation": explanation
            }
            
        return self._get_fallback_scores()

    def _repair_json_string(self, s: str) -> str:
        """Attempt to repair common LLM JSON syntax errors"""
        import re
        
        # 1. Handle literal newlines inside double-quoted strings
        # We look for content between ": " and ", or } that contains newlines
        def escape_newlines(match):
            return match.group(0).replace('\n', '\\n').replace('\r', '\\n')
        
        # This targets multi-line string values
        s = re.sub(r'":\s*"(.*?)"(?=\s*[,\}])', escape_newlines, s, flags=re.DOTALL)
        
        # 2. Basic cleaning
        s = s.strip()
        # Remove literal ellipses
        s = re.sub(r'\.\.\.', '0.5', s)
        
        # 3. Safer quote conversion: only if the entire value is in single quotes
        # Key in single quotes: 'key': -> "key":
        s = re.sub(r"(?<=[\{\,])\s*'(.*?)'\s*:", r'"\1":', s)
        # Value in single quotes: : 'value' -> : "value"
        s = re.sub(r':\s*\'(.*?)\'\s*(?=[,\}])', r': "\1"', s)
        
        # 4. Add quotes to unquoted keys
        s = re.sub(r'(?<=[\{\,])\s*([a-zA-Z0-9_]+)\s*:', r'"\1":', s)
        
        # 5. Fix trailing commas
        s = re.sub(r',\s*([\]\}])', r'\1', s)
        
        return s

    def _get_fallback_scores(self) -> Dict[str, Any]:
        traits = [
            "tone_formal", "tone_informal", "tone_sarcastic", "humor_dry", "humor_absurd",
            "verbosity", "sentence_complexity", "political_left", "political_right",
            "populist", "institutionalist", "openness", "agreeableness", "conscientiousness",
            "assertiveness", "sentimentality", "vocabulary_complexity", "vocabulary_slang",
            "sentence_rhythm", "trust_mainstream", "trust_alternative", "bias_disclosure_level",
            "conspiracy_tolerance", "emotional_range", "anger_threshold", "compassion_depth",
            "reflective_mood", "storytelling_drive", "memory_weight", "character_consistency",
            "self_awareness", "evolution_preference", "performance_flair"
        ]
        return {
            "traits": {t: 0.5 for t in traits},
            "archetype": "Analyst",
            "system_prompt": "Write in a balanced, analytical style.",
            "detailed_psychology": "The author demonstrates a neutral, balanced approach to writing.",
            "confidence": 0.5,
            "explanation": "Fallback result due to AI analysis failure."
        }
