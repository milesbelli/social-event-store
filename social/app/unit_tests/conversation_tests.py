import datetime as dt
import re
import unittest
from unittest.mock import patch

import eventdb
from web import app


class ConversationTests(unittest.TestCase):
    def test_message_times_link_to_the_matching_events_in_the_local_month(self):
        # Just after midnight UTC, but still December in the viewer.
        messages = [
            dict(date=dt.date(2026, 1, 1), time=dt.timedelta(minutes=minute),
                 object_type="sms", source_id=None, conversation="sample",
                 folder="inbox", body=body)
            for minute, body in [(2, "Second"), (1, "First")]
        ]
        with patch.multiple(eventdb,
                            get_user_preferences=lambda user: {"timezone": "America/New_York"},
                            get_conversation=lambda *args: [m.copy() for m in messages],
                            get_previous_conversation=lambda *args: [],
                            get_datetime_range=lambda *args, **kwargs: [m.copy() for m in reversed(messages)],
                            get_years_with_data=lambda: [2025]):
            client = app.test_client()
            conversation = client.get("/conversation/sample").get_data(as_text=True)
            viewer = client.get("/viewer/2025/12").get_data(as_text=True)

        links = re.findall(r'href="/viewer/2025/12#([^"]+)"', conversation)
        event_ids = re.compile(r'class="event sms txtin" id="([^"]+)"')
        self.assertEqual(len(set(links)), 2)
        self.assertEqual(links, event_ids.findall(conversation))
        self.assertEqual(links, event_ids.findall(viewer)[::-1])
