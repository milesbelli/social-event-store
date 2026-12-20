USE social;

CREATE TABLE IF NOT EXISTS ghealth_sleep (
    sleep_id BIGINT UNSIGNED NOT NULL,
    userid INT(11) NOT NULL,
    sleep_type VARCHAR(16) NOT NULL,
    minutes_in_sleep_period INT(5),
    minutes_after_wake_up INT(5),
    minutes_to_fall_asleep INT(5),
    minutes_asleep INT(5),
    minutes_awake INT(5),
    minutes_longest_awakening INT(5),
    minutes_to_persistent_sleep INT(5),
    start_utc_offset VARCHAR(6) NOT NULL,
    sleep_start DATETIME NOT NULL,
    end_utc_offset VARCHAR(6) NOT NULL,
    sleep_end DATETIME NOT NULL,
    data_source VARCHAR(32),
    algorithm_version VARCHAR(32),
    sleep_created DATETIME,
    sleep_last_updated DATETIME,
    PRIMARY KEY (userid, sleep_id),
    INDEX idx_ghealth_sleep_user_start (userid, sleep_start),
    INDEX idx_ghealth_sleep_user_algo_start (userid, algorithm_version, sleep_start)
);

CREATE TABLE IF NOT EXISTS ghealth_sleep_stages (
    sleep_stage_id BIGINT UNSIGNED NOT NULL,
    userid INT(11) NOT NULL,
    sleep_id BIGINT UNSIGNED NOT NULL,
    sleep_stage_type VARCHAR(16) NOT NULL,
    start_utc_offset VARCHAR(6) NOT NULL,
    sleep_stage_start DATETIME NOT NULL,
    end_utc_offset VARCHAR(6) NOT NULL,
    sleep_stage_end DATETIME NOT NULL,
    data_source VARCHAR(32),
    algorithm_version VARCHAR(32),
    sleep_stage_created DATETIME,
    sleep_stage_last_updated DATETIME,
    PRIMARY KEY (userid, sleep_stage_id),
    INDEX idx_ghealth_stages_user_sleep (userid, sleep_id),
    FOREIGN KEY (userid, sleep_id) REFERENCES ghealth_sleep (userid, sleep_id)
        ON DELETE CASCADE
);
