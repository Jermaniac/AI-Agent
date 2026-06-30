import requests

def ask_ai(message):
    response = requests.post(
        "http://localhost:11434/api/chat",
        json={
            "model": "llama3",
            "messages": [
                {"role": "system", "content": "You are a helpful WhatsApp assistant."},
                {"role": "user", "content": message}
            ],
            "stream": False
        }
    )

    return response.json()["message"]["content"]
