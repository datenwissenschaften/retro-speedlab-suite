Feature: Nightly maintenance reaches every table in turn
  As the owner of RetroSpeedLab
  I want each night's maintenance to start with the tables that waited longest
  So that every table is compacted and vacuumed within a few nights and the lake stops growing

  Maintenance has 30 minutes a night. It records which tables it maintained, and the next night starts with the
  tables it never maintained, the fewest files first, then the ones maintained longest ago.

  Scenario: Tables never maintained come first, the fewest files first
    Given the platform measured silver.run_versions with 40 files
    And the platform measured bronze.events with 9 files
    And the platform measured silver.game_runs with 3 files
    And silver.game_runs was maintained on 2026-12-04
    When the nightly maintenance orders the tables
    Then it maintains bronze.events, silver.run_versions, silver.game_runs in that order

  Scenario: The table maintained longest ago comes before the one maintained last night
    Given the platform measured silver.run_versions with 40 files
    And the platform measured silver.game_runs with 3 files
    And silver.game_runs was maintained on 2026-12-04
    And silver.run_versions was maintained on 2026-12-01
    When the nightly maintenance orders the tables
    Then it maintains silver.run_versions, silver.game_runs in that order

  Scenario: A night records the tables it maintained
    Given the stream has written its first events
    When the nightly maintenance runs on 2026-12-05 with its budget
    Then silver.run_versions was last maintained on 2026-12-05

  Scenario: A night without time records nothing
    Given the stream has written its first events
    When the nightly maintenance runs on 2026-12-05 with no time
    Then no table was maintained
