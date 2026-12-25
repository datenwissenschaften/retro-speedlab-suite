Feature: The API keeps serving while the lake is down
  As a visitor of RetroSpeedLab
  I want the site to keep answering when the lake cannot be read
  So that one unreadable table never takes the whole API down

  Scenario: the lake is unreachable and the API still answers
    Given the lake cannot be reached
    When a visitor asks for the promotion dimensions
    Then that endpoint answers 503 and asks to retry later
    And the health check still answers

  Scenario: a table read before the outage answers with what it last read
    Given the promotion dimensions were read while the lake was up
    And the lake cannot be reached
    When a visitor asks for the promotion dimensions
    Then that endpoint answers with what it last read

  Scenario: the stream narration keeps watching quietly while the lake is unreachable
    Given the lake cannot be reached
    When the stream narration reads the lake on 2 polls
    Then the narration is still running after both polls
    And no error is logged

  Scenario: the backend keeps answering while a lake read hangs
    Given the lake hangs before it fails
    When the backend checks the experiment winners
    Then the API kept answering during the read
