import os
import json
from fastapi import FastAPI, Request
from whatsapp import send_message
from ai import ask_ai
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")

@app.get("/webhook")
def verify(request: Request):
    params = request.query_params

    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN and challenge:
        return int(challenge)

    return "Invalid verification"

@app.post("/webhook")
async def webhook(req: Request):

    body = await req.body()
    data = json.loads(body.decode("utf-8"))

    try:
        value = data["entry"][0]["changes"][0]["value"]

        if "messages" not in value:
            return {"No message. OK": True}

        msg = value["messages"][0]

        message = msg["text"]["body"]
        phone = msg["from"]
        message_id = msg["id"]

        reply = ask_ai(message)
        send_message(phone, reply)

    except Exception as e:
        import traceback
        traceback.print_exc()
        print("ERROR WEBHOOK:", e)

    return {"ok": True}
