Feature: Every level record gets its YouTube Short, even when its level video comes late
  As the owner of RetroSpeedLab
  I want a record whose level video arrives late, or whose Short the critic held, to get its Short later
  So that YouTube Shorts, a main traffic channel, keep coming for every record

  The search uploads a level's video after it announces the record, for a long level often hours later.
  The desk waits 30 minutes for it; a record whose video comes later owes its Short, and the catch-up drafts it once.

  Scenario: A record whose level video is not there yet owes its Short
    Given a level record of Pip Express whose level video does not show the record yet
    When the desk promotes the record
    Then the record has a YouTube draft waiting for its Short
    And the record has a Bluesky post

  Scenario: The owed Short is handed to the desk once the level video shows the record
    Given a YouTube draft waiting for the Short of a level record of Pip Express
    And the level video now shows the record
    When the catch-up looks for owed Shorts twice
    Then the record is handed to the desk once
    And its footage is the level video of the record, with its title and the time it saved

  Scenario: The desk drafts the owed Short into the record's waiting draft
    Given a YouTube draft waiting for the Short of a level record of Pip Express
    And the level video now shows the record
    When the catch-up hands the record to the desk
    Then the record's one YouTube draft is approved with its Short

  Scenario: A Short the critic held is drafted again once
    Given a YouTube draft of a level record of Pip Express that the critic held
    And the level video now shows the record
    When the catch-up looks for owed Shorts twice
    Then the record is handed to the desk once

  Scenario: A record that a faster record replaced on its level video is not handed on
    Given a YouTube draft waiting for the Short of a level record of Pip Express
    When the catch-up looks for owed Shorts twice
    Then no record is handed to the desk

  Scenario: A Short whose level video never showed the record gives up after three days
    Given a YouTube draft waiting for the Short of a level record of Pip Express since 4 days
    When the catch-up looks for owed Shorts twice
    Then no record is handed to the desk
    And the draft failed because the level video never showed the record
