import json
from unittest import mock, skipUnless

from django.db import connection
from django.test import TestCase, TransactionTestCase, override_settings

from app.message import views
from app.message.models import Message


class GetDataTests(TestCase):
    def test_returns_the_newest_message_first(self):
        for content in ('first', 'second'):
            Message.objects.create(content=content, nickname='tester')

        response = self.client.get('/getData/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual([m['content'] for m in response.json()],
                         ['second', 'first'])
        self.assertEqual(set(response.json()[0]),
                         {'content', 'timestamp', 'nickname'})

    def test_returns_at_most_100_messages(self):
        Message.objects.bulk_create(
            Message(content=str(number)) for number in range(101))

        self.assertEqual(len(self.client.get('/getData/').json()), 100)


class HomeTests(TestCase):
    # The manifest storage needs `collectstatic` and the frontend build.
    @override_settings(STORAGES={
        'staticfiles': {
            'BACKEND':
                'django.contrib.staticfiles.storage.StaticFilesStorage',
        },
    })
    def test_any_other_path_renders_the_chat_page(self):
        for path in ('/', '/chat'):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertContains(response, 'retrieve_url="/getData/"')


# The handler closes its database connection, which a TestCase transaction
# would not survive.
class ChatMessageTests(TransactionTestCase):
    def test_saves_and_broadcasts_a_message(self):
        with mock.patch.object(views.sio, 'emit') as emit:
            views.my_message('sid', json.dumps(
                {'content': 'hello', 'nickname': 'tester'}))

        message = Message.objects.get()
        self.assertEqual((message.content, message.nickname),
                         ('hello', 'tester'))
        event, payload = emit.call_args.args
        self.assertEqual(event, 'chat-message')
        self.assertEqual(json.loads(payload), {
            'status': 200,
            'content': 'hello',
            'nickname': 'tester',
            'timestamp': str(message.timestamp.timestamp()),
        })

    def test_ignores_an_empty_message(self):
        with mock.patch.object(views.sio, 'emit') as emit:
            views.my_message('sid', json.dumps(
                {'content': '', 'nickname': 'tester'}))

        self.assertFalse(Message.objects.exists())
        emit.assert_not_called()

    @skipUnless(connection.vendor == 'postgresql',
                'Django keeps the in-memory sqlite test database open')
    def test_closes_a_persistent_database_connection(self):
        # Django reads CONN_MAX_AGE when it connects.
        connection.close()
        self.addCleanup(connection.close)
        with mock.patch.dict(connection.settings_dict, CONN_MAX_AGE=600), \
                mock.patch.object(views.sio, 'emit'):
            views.my_message('sid', json.dumps(
                {'content': 'hello', 'nickname': 'tester'}))

            self.assertIsNone(connection.connection)
        self.assertEqual(Message.objects.get().content, 'hello')
