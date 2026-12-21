Feature: The owner hears on Discord when a server goes silent
  As the owner of RetroSpeedLab
  I want a direct message from the backend when a server stops reporting
  So that I learn of an outage of Kura even though Bugsink and Uptime Kuma run on it

  Scenario: A silent server is reported once, with nothing asked of Bugsink or Uptime Kuma
    Given mado and kamado report their apps now
    And kura last reported its system 6 minutes ago
    When the silence watch checks twice
    Then the owner gets one message: kura, the data server, has sent nothing for 6 min

  Scenario: A server that reports again is announced back
    Given mado and kamado report their apps now
    And kura last reported its system 6 minutes ago
    And the silence watch has checked
    When kura reports its apps now and the silence watch checks
    Then the owner's latest message says kura, the data server, reports again

  Scenario: A restart during a silence announces nothing new
    Given mado and kamado report their apps now
    And kura last reported its system 6 minutes ago
    And the silence watch has checked
    When the backend restarts and the silence watch checks
    Then the owner gets one message: kura, the data server, has sent nothing for 6 min

  Scenario: A server back after a restart is announced back once
    Given mado and kamado report their apps now
    And kura last reported its system 6 minutes ago
    And the silence watch has checked
    When the backend restarts, kura reports its apps now and the silence watch checks twice
    Then the owner's latest message says kura, the data server, reports again
    And the owner got 2 messages

  Scenario: Host metrics alone keep a server heard
    Given mado and kamado report their apps now
    And kura sends only host metrics now
    When the silence watch checks twice
    Then the owner gets no message

  Scenario: A server that never reported counts as silent from the backend's start
    Given mado, kura and torii report their apps now
    And the backend started 6 minutes ago
    When the silence watch checks twice
    Then the owner gets one message: kamado, the GPU server, has sent nothing for 6 min

  Scenario Outline: Every server sends its host metrics
    When <server> sends host metrics with the upload key
    Then the answer is <status>

    Examples:
      | server  | status |
      | mado    | 204    |
      | kura    | 204    |
      | kamado  | 204    |
      | torii   | 204    |
      | main    | 404    |
