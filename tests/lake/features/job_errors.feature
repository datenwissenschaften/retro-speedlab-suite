Feature: A failed lakehouse job records the error that caused it
  As the owner of RetroSpeedLab
  I want the Airflow alert of a failed job to name the root error
  So that I can fix the job without reading the task log

  Spark wraps a failed read in several exceptions, and the job keeps 500 characters of its error. The wrapper's
  text fills them, so the job records the deepest cause instead.

  Scenario: A bronze file that fails its checksum names the checksum error
    Given bronze.events holds a file whose bytes no longer match its checksum
    When a job that reads bronze.events fails
    Then the job's recorded error starts with org.apache.hadoop.fs.ChecksumException

  Scenario: A cause without a message names where it was thrown
    Given a job that waits on a future which failed with a timeout
    When the job fails
    Then the job's recorded error starts with java.util.concurrent.TimeoutException at

  Scenario: A cause chain that loops back names the cause before the loop
    Given a job whose stage failure reports a read error whose causes loop back to it
    When the job fails
    Then the job's recorded error starts with java.io.IOException: bad block at org.apache.hadoop

  Scenario: Stages that fail together name the read error behind them
    Given a job whose two stages fail together on read errors
    When the job fails
    Then the job's recorded error starts with java.io.IOException: bad block
