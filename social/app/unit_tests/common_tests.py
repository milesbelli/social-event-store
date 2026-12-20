import unittest
import common as c
import google_health as gh
import datetime as dt


class MyTestCase(unittest.TestCase):
    def test_fitbit_eventobj_init(self):
        tstmp = dt.datetime.now()
        strt = dt.datetime(2012, 1, 1, 18, 30, 49)
        end = dt.datetime(2012, 1, 2, 6, 50, 49)
        myobj = c.eventObject(tstmp.date(), dt.timedelta(0, 12345), 'fitbit-sleep', 123456789, sleep_time='285000', rest_mins=50,
                              start_time=strt, end_time=end)

        self.assertEqual(type(myobj), c.eventObject)
        self.assertEqual(myobj.type, "fitbit-sleep")
        self.assertEqual(myobj.date, tstmp.date())
        self.assertEqual(myobj.time, dt.timedelta(0, 12345))
        self.assertEqual(type(myobj.date), dt.date)
        self.assertEqual(type(myobj.time), dt.timedelta)
        self.assertGreater(len(myobj.body), 1)

    def test_ghealth_eventobj_init_and_dst_footer(self):
        strt = dt.datetime(2026, 11, 1, 4, 9, 0)
        end = dt.datetime(2026, 11, 1, 12, 15, 0)
        myobj = c.eventObject(
            strt.date(),
            dt.timedelta(hours=4, minutes=9),
            'ghealth-sleep',
            8503012971149504496,
            sleep_id=8503012971149504496,
            sleep_time=486,
            rest_mins=375,
            minutes_awake=111,
            start_time=strt,
            end_time=end,
            start_utc_offset='-04:00',
            end_utc_offset='-05:00',
            sleep_type='STAGES',
            algorithm_version='sleep_session_v2',
        )

        self.assertEqual(myobj.type, "ghealth-sleep")
        self.assertEqual(myobj.get_timedelta(), 486 * 60 * 1000)
        self.assertIsNone(myobj.get_url())
        self.assertFalse(myobj.is_editable())
        self.assertEqual(myobj.get_footer(), "UTC-04:00 → -05:00 (stages)")
        self.assertEqual(myobj.ical_title(), "Time asleep: 06 hours, 15 minutes")
        # 04:09 UTC at -04:00 is 12:09 AM; 12:15 UTC at -05:00 is 07:15 AM
        self.assertIn("12:09 AM", myobj.body)
        self.assertIn("07:15 AM", myobj.body)

    def test_ghealth_dict_fget_formatting(self):
        row = gh.ghealthDict(
            {
                "userid": 1,
                "sleep_id": "9006679739587208016",
                "sleep_type": "STAGES",
                "minutes_asleep": "365",
                "minutes_awake": "",
                "start_utc_offset": "-05:00",
                "sleep_start": "2026-11-12T01:34:00Z",
                "data_source": "DERIVED",
                "algorithm_version": "sleep's_v2",
                "sleep_last_updated": None,
            },
            gh.SLEEP_COLS,
            gh.SLEEP_UPDATE_COLS,
        )

        self.assertEqual(row.fget("userid"), "1")
        self.assertEqual(row.fget("sleep_id"), "9006679739587208016")
        self.assertEqual(row.fget("minutes_asleep"), "365")
        self.assertEqual(row.fget("minutes_awake"), "NULL")
        self.assertEqual(row.fget("sleep_start"), "'2026-11-12 01:34:00'")
        self.assertEqual(row.fget("sleep_last_updated"), "NULL")
        self.assertEqual(row.fget("algorithm_version"), "'sleep''s_v2'")
        self.assertEqual(row.fget("start_utc_offset"), "'-05:00'")

    def test_bad_eventjob_init(self):
        def setup_function():
            myobj = c.eventObject(dt.date(2001, 1, 1), dt.timedelta(0, 2000), "bad-type", 1001)
        self.assertRaises(ValueError, setup_function)


if __name__ == '__main__':
    unittest.main()
