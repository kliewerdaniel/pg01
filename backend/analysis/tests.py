from django.test import TestCase, Client
from django.urls import reverse
import json
from unittest.mock import patch

class AnalysisModelTests(TestCase):
    def setUp(self):
        self.client = Client()

    @patch('analysis.llm_interface.requests.get')
    def test_list_models(self, mock_get):
        # Mock Ollama API response
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {
            "models": [
                {"name": "qwen3.5:9b"},
                {"name": "llama3:latest"}
            ]
        }
        
        url = reverse('list_models')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertIn('models', data)
        self.assertEqual(len(data['models']), 2)
        self.assertIn('qwen3.5:9b', data['models'])
        self.assertIn('llama3:latest', data['models'])

    @patch('analysis.persona_engine.PersonaEngine.analyze')
    def test_analyze_with_model(self, mock_analyze):
        mock_analyze.return_value = {"status": "success"}
        
        url = reverse('analyze_text')
        payload = {
            "text": "This is some test text.",
            "model": "llama3:latest"
        }
        response = self.client.post(
            url, 
            data=json.dumps(payload), 
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        mock_analyze.assert_called_once_with("This is some test text.", model_name="llama3:latest")
