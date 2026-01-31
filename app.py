from fastapi import FastAPI, Request

from chains import get_conversational_rag_chain
from evolution_api import send_whastapp_message


app = FastAPI()

conversational_rag_chain = get_conversational_rag_chain()


@app.post('/webhook')
async def webhook(request: Request):
    payload = await request.json()

    data = payload.get('data', {})
    chat_id = data.get('key').get('remoteJid')
    message = data.get('message').get('conversation')
    key = data.get('key', {})
    from_me = key.get('fromMe')

    if chat_id and message and not '@g.us' in chat_id and not from_me:
        ai_response = conversational_rag_chain.invoke(
            input={'input': message},
            config={'configurable': {'session_id': chat_id}},
        )['answer']

        send_whastapp_message(
            number=chat_id,
            text=ai_response,
        )

    return {'status': 'ok'}
