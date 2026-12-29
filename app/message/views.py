import json
import os

import socketio
from django.db import close_old_connections
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from dotenv import load_dotenv
from gevent.monkey import is_module_patched

from app.message.serializers import MessageSerializer

from .models import Message

load_dotenv()

# The gunicorn gevent worker patches the standard library and `manage.py
# runserver` does not; as decided in docs/adr/backend_runtime_adr.md
async_mode = os.getenv('ASYNC_MODE') or (
    'gevent' if is_module_patched('threading') else 'threading')
sio = socketio.Server(logger=True, async_mode=async_mode)


@csrf_exempt
def get_data(request):
    data = Message.objects.all().order_by('-timestamp')[:100]
    if request.method == 'GET':
        serializer = MessageSerializer(data, many=True)
        return JsonResponse(serializer.data, safe=False)


@sio.event
def connect(sid, environ):
    print('connect ', sid)


@sio.on('chat-message')
def my_message(sid, data):
    data = json.loads(data)
    if data['content'] != '':
        context = {
            'status': 200,
        }
        context.update(data)
        new_message = Message(**data)
        try:
            new_message.save()
        finally:
            # Socket.IO handlers run outside the Django request cycle, so
            # nothing else closes the connection of this greenlet or thread.
            close_old_connections()
        context['timestamp'] = str(new_message.timestamp.timestamp())
        sio.emit('chat-message', json.dumps(context))


@sio.event
def disconnect(sid, reason):
    print('disconnect', sid, reason)
