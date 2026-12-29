import datetime as dt
import re
import sqlite3
import unittest
from unittest.mock import patch

import common
import eventdb
from web import app


class EventAnchorTests(unittest.TestCase):
    def setUp(self):
        # Exercise the actual SMS projections, including their source_id aliases.
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.row_factory = sqlite3.Row
        db.create_function("concat", 1, str)
        db.executescript("""
            CREATE TABLE events (userid INTEGER, eventdate, eventtime, eventdt, eventtype, detailid);
            CREATE TABLE sms_messages (smsid, userid, body, conversation, contact_num, folder, fingerprint);
            CREATE TABLE sms_contacts (userid, contact_num, contact_name);
            INSERT INTO sms_contacts VALUES (1, '+123', 'Alice');
            INSERT INTO sms_messages VALUES
                (41, 1, 'hello', NULL, '+123', 'inbox', 'a'),
                (42, 1, 'hello', NULL, '+123', 'inbox', 'b');
            INSERT INTO events VALUES
                (1, '2025-01-01', '02:03:04', '2025-01-01 02:03:04', 'sms', 41),
                (1, '2025-01-01', '02:03:04', '2025-01-01 02:03:04', 'sms', 42);
        """)

        def query(sql):
            rows = [dict(row) for row in db.execute(sql)]
            for row in rows:
                row["date"] = dt.date.fromisoformat(row["date"])
                time = dt.time.fromisoformat(row["time"])
                row["time"] = dt.timedelta(hours=time.hour, minutes=time.minute, seconds=time.second)
            return rows

        prefs = {"timezone": "America/New_York", "show_twitter": "0",
                 "show_fitbit-sleep": "0", "show_ghealth-sleep": "0",
                 "show_foursquare": "0", "show_psn": "0"}
        for mock in (patch.object(eventdb, "get_results_for_query", side_effect=query),
                     patch.object(eventdb, "get_user_preferences", return_value=prefs),
                     patch.object(eventdb, "get_years_with_data", return_value=[2024]),
                     patch.object(eventdb, "get_previous_conversation", return_value=[])):
            mock.start()
            self.addCleanup(mock.stop)
        self.client = app.test_client()

    def render(self, path):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def test_same_second_sms_round_trip(self):
        viewer = self.render("/viewer/2024/12")
        search = self.render("/search?term=hello")
        start = "/conversation/+123?start=2025-01-01 02:03:04"
        conversation = self.render(start)
        for page in (viewer, search, conversation):
            ids = re.findall(r'\bid="([^"]+)"', page)
            self.assertEqual(len(ids), len(set(ids)))
            self.assertEqual(page.count('class="event sms txtin"'), 2)

        for source_id in (41, 42):
            message = common.eventObject(dt.date(2024, 12, 31), "09:03:04 PM",
                                         "sms", source_id, body="hello", folder="inbox",
                                         contact_num="+123", contact_name="Alice")
            anchor = message.get_hash()
            self.assertEqual(viewer.count(f'id="{message.get_legacy_hash()}"'), 1)
            for page in (viewer, search, conversation):
                self.assertEqual(page.count(f'class="event sms txtin" id="{anchor}"'), 1)
                self.assertIn(f'id="sms_{source_id}_footer"', page)
            for page in (viewer, search):
                self.assertIn(f'href="{start}#{anchor}">View Conversation</a>', page)
            for page in (search, conversation):
                self.assertRegex(page, rf'href="/viewer/2024/12#{anchor}">\s*09:03:04 PM\s*</a>')

    def test_type_and_source_id_identify_events(self):
        def event(kind, source_id):
            return common.eventObject(dt.date(2024, 12, 31), "09:03:04 PM",
                                      kind, source_id, body="hello")

        sms = event("sms", 41)
        self.assertEqual(sms.get_hash(), event("sms", "41").get_hash())
        self.assertNotEqual(sms.get_hash(), event("sms", 42).get_hash())
        self.assertNotEqual(sms.get_hash(), event("twitter", 41).get_hash())

    def test_conversation_link_preserves_original_utc_during_dst_fold(self):
        prefs = common.UserPreferences(1)
        rows = [dict(date=dt.date(2025, 11, 2), time=dt.timedelta(hours=hour, minutes=30),
                     object_type="sms", source_id=hour, conversation="+123~+456")
                for hour in (5, 6)]
        local = common.events_in_local_time(rows, prefs, True)
        messages = common.convert_dict_to_event_objs(local, prefs)
        self.assertEqual(messages[0].time, messages[1].time)
        for hour, message in zip((5, 6), messages):
            self.assertEqual(message.get_url(),
                             f"/conversation/+123~+456?start=2025-11-02 0{hour}:30:00#{message.get_hash()}")
