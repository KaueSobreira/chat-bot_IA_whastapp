from fastapi import FastAPI, Request

from evolution_api import send_whastapp_message


app = FastAPI()

@app.post('/webhook')
async def webhook(request: Request):
    payload = await request.json()

    data = payload.get('data', {})
    chat_id = data.get('key').get('remoteJid')
    message = data.get('message').get('conversation')
    key = data.get('key', {})
    from_me = key.get('fromMe')

#    if from_me:
#        return {'status': 'ignored_from_me'}

    if chat_id and message and not '@g.us' in chat_id and not from_me:
        send_whastapp_message(
            number=chat_id,
            text=f'Oi, Como Posso ajudar?\n Você me mandou {message}, por quê?'
        )

    return {'status': 'ok'}
