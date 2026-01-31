from fastapi import FastAPI, Request

from message_buffer import buffer_message


app = FastAPI()


@app.post('/webhook')
async def webhook(request: Request):
    payload = await request.json()

    data = payload.get('data', {})
    chat_id = data.get('key').get('remoteJid')
    message = data.get('message').get('conversation')
    key = data.get('key', {})
    from_me = key.get('fromMe')

    if chat_id and message and '@g.us' not in chat_id and not from_me:
        await buffer_message(
            chat_id=chat_id,
            message=message,
        )

    return {'status': 'ok'}
