Feature: A test with all the data it needs finishes
  As the owner of RetroSpeedLab
  I want a test that gathered the sample it needs without a clear change to keep its control
  So that the running tests finish in phase 2 instead of running forever

  Scenario: A powered stream test without a clear change keeps its control
    Given the stream test title with no clear change
    When the lake judges and plans the experiments
    Then title is decided on the stream surface after judging
    And title keeps its control a

  Scenario: A stream test short of its sample keeps running
    Given the stream test title with too few blocks
    When the lake judges and plans the experiments
    Then title is running on the stream surface after judging
    And title has no winner
