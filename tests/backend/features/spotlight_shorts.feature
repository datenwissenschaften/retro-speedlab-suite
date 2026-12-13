Feature: A day without records still brings a YouTube Short
  As the owner of RetroSpeedLab
  I want a level record that never had a Short to get one on a day without new records
  So that YouTube Shorts, the channel with the most views per post, keep coming once the times settle

  Shorts came only from new records, so they stop when the search stops finding faster times.
  On a day without a YouTube draft, the catch-up hands one verified level record that never had a Short to the desk.

  Scenario: A level record that never had a Short gets a spotlight Short once
    Given Pip Express's verified run, whose level video shows its Level 1 record
    When the catch-up looks for a spotlight twice
    Then Level 1 of Pip Express is handed to the desk once, with its time and its level video

  Scenario: A level record that already had its Short gets no spotlight
    Given Pip Express's verified run, whose level video shows its Level 1 record
    And the Level 1 record had its YouTube Short 3 days ago
    When the catch-up looks for a spotlight twice
    Then no spotlight is handed to the desk

  Scenario: A day that already has a YouTube draft gets no spotlight
    Given Pip Express's verified run, whose level video shows its Level 1 record
    And another record got its YouTube draft an hour ago
    When the catch-up looks for a spotlight twice
    Then no spotlight is handed to the desk

  Scenario: The desk drafts the spotlight as a YouTube Short only
    Given Pip Express's verified run, whose level video shows its Level 1 record
    When the catch-up hands the spotlight to the desk
    Then the spotlight has an approved YouTube draft and no Bluesky post
