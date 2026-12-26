Feature: The system report tells a skipped timer run from a failed one
  A timer's service can skip its run on purpose: its start condition says now is not the time, for example while a
  deploy builds. systemd calls that result exec-condition. The report sends it as skipped, so the run does not look
  failed.

  Scenario Outline: A timer whose last run ended with <result> is reported as <reported>
    Given a timer whose service last ended with <result>
    When the server sends its system report
    Then the timer is reported as <reported>

    Examples:
      | result         | reported  |
      | exec-condition | skipped   |
      | exit-code      | exit-code |
      | success        | success   |
