Feature: A policy that crashes says so
  As the owner of RetroSpeedLab
  I want the policy trainer's crash in the log at error level
  So that Bugsink shows it, as it shows a crash of the search

  The policy trains in a process of its own. A process started by multiprocessing prints its traceback and exits,
  which never reaches Bugsink, so the policy logs its crash itself before it stops.

  Scenario: An emulator of the policy dies
    Given a policy whose emulators die as it starts training
    When the policy trains
    Then the policy stops with the emulators' error
    And the log says at error level that the policy raised and stops, with the error
