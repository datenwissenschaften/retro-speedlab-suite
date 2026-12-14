Feature: A paused speedrun search stays quiet
  As the owner of RetroSpeedLab
  I want a search I paused on purpose to raise no alert, and a search that stops by itself to raise one
  So that viewers never read a deliberate pause as an outage and I hear of a real one exactly once

  The runner scaled to 0 leaves no container on the GPU server, so its last apps report tells a pause from a crash,
  even after the server is switched off.

  Scenario: A search paused on purpose posts nothing
    Given the GPU server last listed the runner with 0 processes
    And the search last reported 243 minutes ago
    When the watches check 3 times
    Then Bugsink holds no runner alert
    And nothing is posted on Discord

  Scenario: A search that stops by itself raises one alert for the owner and resolves it when it reports again
    Given the GPU server last listed the runner with 1 processes
    And the search last reported 243 minutes ago
    When the watches check 3 times
    And the search reports again and the watches check
    Then Bugsink holds one runner alert, resolved
    And nothing is posted on Discord
