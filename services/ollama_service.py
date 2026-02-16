import requests
import json
import re
def run_ollama_cli(model_name: str, prompt_text: str) -> str:
    try:
        url = "http://localhost:11434/api/generate"   # make sure to include http:// or https://
        payload = {"model": model_name, "prompt": prompt_text}
        
        response = requests.post(url, json=payload, stream=True)
        response.raise_for_status()
        print(f" response {response}")
        output = ""
        for line in response.iter_lines():
            if line:
                data = json.loads(line.decode("utf-8"))
                if "response" in data:
                    output += data["response"]
                if data.get("done", False):
                    break   # stop when Ollama says done
        res = output.strip()    
        return res
    except requests.exceptions.RequestException as e:
        raise Exception(f"Ollama API request failed: {str(e)}")
