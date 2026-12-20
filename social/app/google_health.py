import csv
import datetime
from pathlib import Path

import common
import eventdb


SLEEP_COLS = [
    "userid",
    "sleep_id",
    "sleep_type",
    "minutes_in_sleep_period",
    "minutes_after_wake_up",
    "minutes_to_fall_asleep",
    "minutes_asleep",
    "minutes_awake",
    "minutes_longest_awakening",
    "minutes_to_persistent_sleep",
    "start_utc_offset",
    "sleep_start",
    "end_utc_offset",
    "sleep_end",
    "data_source",
    "algorithm_version",
    "sleep_created",
    "sleep_last_updated",
]

SLEEP_UPDATE_COLS = [col for col in SLEEP_COLS if col not in ("userid", "sleep_id")]

STAGE_COLS = [
    "userid",
    "sleep_stage_id",
    "sleep_id",
    "sleep_stage_type",
    "start_utc_offset",
    "sleep_stage_start",
    "end_utc_offset",
    "sleep_stage_end",
    "data_source",
    "algorithm_version",
    "sleep_stage_created",
    "sleep_stage_last_updated",
]

STAGE_UPDATE_COLS = [col for col in STAGE_COLS if col not in ("userid", "sleep_stage_id")]


class ghealthDict(dict):
    DATE_COLS = {
        "sleep_start",
        "sleep_end",
        "sleep_created",
        "sleep_last_updated",
        "sleep_stage_start",
        "sleep_stage_end",
        "sleep_stage_created",
        "sleep_stage_last_updated",
    }
    INT_COLS = {
        "sleep_id",
        "sleep_stage_id",
        "userid",
        "minutes_in_sleep_period",
        "minutes_after_wake_up",
        "minutes_to_fall_asleep",
        "minutes_asleep",
        "minutes_awake",
        "minutes_longest_awakening",
        "minutes_to_persistent_sleep",
    }

    def __init__(self, from_dict, cols, update_cols):
        super().__init__(from_dict)
        self.db_columns = cols
        self.update_columns = update_cols

    # Enhanced "formatted get" function for eventdb.insert_into_table_with_columns
    def fget(self, key):
        value = self.get(key)
        if value is None or value == "":
            return "NULL"
        if key in self.DATE_COLS:
            parsed = datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
            return f"'{parsed.strftime('%Y-%m-%d %H:%M:%S')}'"
        if key in self.INT_COLS:
            return str(value)
        escaped = str(value).replace("'", "''")
        return f"'{escaped}'"


class GoogleHealthImporter:
    def __init__(self, directory):
        self._process_directory(directory)

    def _process_directory(self, dir_path):
        target_dir = Path(dir_path)
        self.csv_rows_by_file = dict()

        for target_file in sorted(target_dir.iterdir()):
            if not target_file.is_file() or target_file.suffix.lower() != ".csv":
                continue
            with open(target_file, "r", encoding="utf-8", newline="") as csv_file:
                self.csv_rows_by_file[target_file.name] = list(csv.DictReader(csv_file))


class GoogleHealthSleepImporter(GoogleHealthImporter):
    def __init__(self, directory):
        print(f"[{datetime.datetime.now()}] Parsing Google Health sleep CSV files from directory.")
        start_process_time = datetime.datetime.now()
        super().__init__(directory)
        self.sleeps = list()
        self.stages = list()
        self._classify_rows()
        self._enforce_unique_sets()
        print(
            f"[{datetime.datetime.now()}] Completed Google Health sleep processing "
            f"({len(self.sleeps)} sleeps, {len(self.stages)} stages). "
            f"Time taken: {datetime.datetime.now() - start_process_time}"
        )

    def __len__(self):
        return len(self.sleeps)

    def _classify_rows(self):
        for filename, rows in self.csv_rows_by_file.items():
            if "UserSleeps" in filename:
                for row in rows:
                    self.sleeps.append(ghealthDict(row, SLEEP_COLS, SLEEP_UPDATE_COLS))
            elif "UserSleepStages" in filename:
                for row in rows:
                    self.stages.append(ghealthDict(row, STAGE_COLS, STAGE_UPDATE_COLS))

    @staticmethod
    def _dedupe_by_latest(records, id_key, updated_key):
        deduped = dict()
        for record in records:
            record_id = record.get(id_key)
            if not record_id:
                continue
            existing = deduped.get(record_id)
            if existing is None or (record.get(updated_key) or "") >= (existing.get(updated_key) or ""):
                deduped[record_id] = record
        return list(deduped.values())

    def _enforce_unique_sets(self):
        self.sleeps = self._dedupe_by_latest(self.sleeps, "sleep_id", "sleep_last_updated")
        self.stages = self._dedupe_by_latest(self.stages, "sleep_stage_id", "sleep_stage_last_updated")

    def add_to_database(self, user_prefs):
        user_id = user_prefs.user_id

        for row in self.sleeps:
            row["userid"] = user_id
        for row in self.stages:
            row["userid"] = user_id

        # Insert parent sleep rows first so the FK check in ghealth_sleep_stages succeeds.
        if self.sleeps:
            eventdb.insert_into_table_with_columns(self.sleeps, "ghealth_sleep")

        if self.stages:
            existing_rows = eventdb.get_results_for_query(
                f"SELECT sleep_id FROM ghealth_sleep WHERE userid = {user_id};"
            )
            valid_sleep_ids = {int(row["sleep_id"]) for row in existing_rows}

            valid_stages = list()
            skipped = 0
            for stage in self.stages:
                if int(stage["sleep_id"]) in valid_sleep_ids:
                    valid_stages.append(stage)
                else:
                    skipped += 1

            if skipped:
                print(
                    f"[{datetime.datetime.now()}] Skipped {skipped} Google Health sleep stage "
                    f"row(s) with missing parent sleep_id."
                )

            if valid_stages:
                eventdb.insert_into_table_with_columns(valid_stages, "ghealth_sleep_stages")


def process_from_file(file_path):
    current_user = common.UserPreferences(1)
    process_dir = common.unpack_and_store_files(file_path, type="ghealth-sleep")
    sleep_import = GoogleHealthSleepImporter(process_dir)
    sleep_import.add_to_database(current_user)
    common.cleanup(process_dir)
