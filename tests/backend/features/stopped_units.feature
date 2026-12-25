Feature: The owner and the maintainer hear when a core server unit stays stopped
  As the owner of RetroSpeedLab
  I want a direct message and a Bugsink error when nginx, Docker or another core unit stays stopped
  So that the maintainer starts it again within minutes, even while Kura's own front door is down

  Scenario: A unit stopped for three minutes is reported once
    Given kura reports nginx failed
    When the stopped unit watch checks now and 3 minutes later
    Then the owner gets one message: nginx on kura, the data server, has been stopped for 3 min
    And Bugsink gets the same message

  Scenario: A short restart is not reported
    Given kura reports nginx failed
    When the stopped unit watch checks now and 2 minutes later
    Then the owner gets no message

  Scenario: A unit that runs again is announced back
    Given kura reports nginx failed
    And the stopped unit watch has checked now and 3 minutes later
    When kura reports nginx active and the watch checks
    Then the owner's latest message says nginx on kura, the data server, runs again

  Scenario: A restart of the backend while a unit is stopped announces nothing new
    Given kura reports nginx failed
    And the stopped unit watch has checked now and 3 minutes later
    When the backend restarts and the watch checks now and 3 minutes later
    Then the owner gets one message: nginx on kura, the data server, has been stopped for 3 min

  Scenario: Units outside the core stay quiet
    Given kura reports fail2ban failed
    When the stopped unit watch checks now and 3 minutes later
    Then the owner gets no message

  Scenario: The watch covers exactly the units the maintainer may start
    Then the watched units are the core units of the ops verb table
