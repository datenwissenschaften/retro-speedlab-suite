Feature: The stream schedule pauses with the search
  As a viewer of the RetroSpeedLab stream
  I want "Next on stream" to list only shows that will run
  So that a search paused for weeks does not promise live games

  The runner publishes the schedule. Once it is silent for longer than the runner_silent alert allows, the search is paused.

  Scenario: A runner that reports keeps its schedule on stream
    Given the runner published its schedule
    When the runner last reported 1 minute ago
    Then the stream schedule lists the upcoming shows
    And the search is not paused

  Scenario: A silent runner takes its schedule off stream
    Given the runner published its schedule
    When the runner last reported 60 minutes ago
    Then the stream schedule lists no shows
    And the search is paused
