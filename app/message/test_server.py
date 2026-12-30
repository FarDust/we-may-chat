"""Start the server as the Procfile does and chat over Socket.IO."""
import json
import os
import shlex
import socket
import subprocess
import sys
import tempfile
import time
from queue import Queue
from unittest import skipUnless
from urllib.parse import quote, urlsplit

import requests
import socketio
from django.conf import settings
from django.db import connection
from django.test import TransactionTestCase

from app.message.models import Message

TIMEOUT = 60


def web_command():
    with open(os.path.join(settings.BASE_DIR, 'Procfile')) as procfile:
        for line in procfile:
            process, command = line.split(':', 1)
            if process == 'web':
                return shlex.split(command)
    raise AssertionError('The Procfile has no web process')


def wait_until(condition, message):
    deadline = time.monotonic() + TIMEOUT
    while time.monotonic() < deadline:
        if condition():
            return
        time.sleep(0.1)
    raise AssertionError(message)


@skipUnless(connection.vendor == 'postgresql',
            'needs PostgreSQL: set DEBUG to empty text and set DATABASE_URL')
class ServerTests(TransactionTestCase):
    def setUp(self):
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', 0))
            port = probe.getsockname()[1]
        self.url = f'http://127.0.0.1:{port}'

        # The server must use the test database, not the configured one.
        database_url = urlsplit(os.environ['DATABASE_URL'])._replace(
            path='/' + quote(connection.settings_dict['NAME'], safe='')
        ).geturl()
        env = {**os.environ, 'DATABASE_URL': database_url,
               'ALLOWED_HOSTS': '127.0.0.1', 'DEBUG': '', 'ASYNC_MODE': ''}

        self.log = tempfile.TemporaryFile('w+')
        self.addCleanup(self.log.close)
        self.server = subprocess.Popen(
            [sys.executable, '-m', *web_command(),
             '--bind', f'127.0.0.1:{port}', '--no-control-socket'],
            cwd=settings.BASE_DIR, env=env,
            stdout=self.log, stderr=subprocess.STDOUT)
        self.addCleanup(self.stop_server)
        wait_until(self.server_answers, 'The server did not start')

    def stop_server(self):
        self.server.terminate()
        self.server.wait(TIMEOUT)

    def server_log(self):
        self.log.seek(0)
        return self.log.read()

    def server_answers(self):
        if self.server.poll() is not None:
            raise AssertionError(f'The server stopped:\n{self.server_log()}')
        try:
            return requests.get(self.url + '/getData/', timeout=5).ok
        except (requests.ConnectionError, requests.Timeout):
            return False

    def connect(self, transports):
        received = Queue()
        client = socketio.Client()
        client.on('chat-message', lambda data: received.put(json.loads(data)))
        client.connect(self.url, transports=transports, wait_timeout=TIMEOUT)
        self.addCleanup(client.disconnect)
        return client, received

    def other_connections(self):
        with connection.cursor() as cursor:
            cursor.execute(
                'SELECT count(*) FROM pg_stat_activity '
                'WHERE datname = current_database() '
                'AND pid <> pg_backend_pid()')
            return cursor.fetchone()[0]

    def exchange_a_message(self, transports, final_transport):
        sender, sent = self.connect(transports)
        _, received = self.connect(transports)
        self.assertEqual(sender.transport(), final_transport)

        sender.emit('chat-message', json.dumps(
            {'content': 'hello', 'nickname': 'tester'}))

        for messages in (sent, received):
            message = messages.get(timeout=TIMEOUT)
            self.assertEqual(
                (message['status'], message['content'], message['nickname']),
                (200, 'hello', 'tester'))
        self.assertEqual(Message.objects.get().content, 'hello')
        history = requests.get(self.url + '/getData/', timeout=TIMEOUT).json()
        self.assertEqual([m['content'] for m in history], ['hello'])

    def test_exchanges_a_message_over_websocket(self):
        self.exchange_a_message(['websocket'], 'websocket')

    def test_exchanges_a_message_over_polling(self):
        self.exchange_a_message(['polling'], 'polling')

    def test_upgrades_from_polling_to_websocket(self):
        self.exchange_a_message(['polling', 'websocket'], 'websocket')

    def test_closes_the_database_connection_after_each_message(self):
        client, received = self.connect(['websocket'])
        for number in range(20):
            client.emit('chat-message', json.dumps(
                {'content': str(number), 'nickname': 'tester'}))
        for _ in range(20):
            received.get(timeout=TIMEOUT)

        self.assertEqual(Message.objects.count(), 20)
        wait_until(lambda: self.other_connections() == 0,
                   'The server left database connections open')
