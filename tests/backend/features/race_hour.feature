Feature: A daily race hour against the AI's record
  As a player of RetroSpeedLab
  I want one hour a day where everyone races the AI's record in the same game
  So that I compete with other humans live on stream

  Every day from 19:00 to 20:00 UTC the race is the next game of the collection, in order, from 2026-12-24.
  Only runs saved during the hour count, and saving a run signs in with Discord.

  Scenario: Before the hour the race names its game and when it starts
    Given the AI's record in Comet Courier is 1:00.00
    When a viewer asks for the race hour at 2026-12-24 18:30 UTC
    Then the race is Comet Courier from 2026-12-24 19:00 to 20:00 UTC
    And the race is not live

  Scenario: During the hour the race shows the times saved in the hour next to the AI's
    Given the AI's record in Comet Courier is 1:00.00
    And these runs were saved in Comet Courier
      | player | time    | at               |
      | Early  | 0:50.00 | 2026-12-24 18:59 |
      | Speedy | 0:58.00 | 2026-12-24 19:10 |
      | Ada    | 1:05.00 | 2026-12-24 19:20 |
      | Ada    | 1:02.00 | 2026-12-24 19:40 |
    When a viewer asks for the race hour at 2026-12-24 19:45 UTC
    Then the race is live
    And the race board is Speedy 0:58.00, the AI 1:00.00, Ada 1:02.00

  Scenario: After the hour the next day's race follows and the hour's winner stays on it
    Given the AI's record in Comet Courier is 1:00.00
    And these runs were saved in Comet Courier
      | player | time    | at               |
      | Speedy | 0:58.00 | 2026-12-24 19:10 |
    When a viewer asks for the race hour at 2026-12-24 20:00 UTC
    Then the race is Blinkwisp from 2026-12-25 19:00 to 20:00 UTC
    And the last race was won by Speedy in Comet Courier with 0:58.00

  Scenario: After the hour the fastest human is the winner in Discord, once
    Given the AI's record in Comet Courier is 1:00.00
    And these runs were saved in Comet Courier
      | player | time    | at               |
      | Speedy | 0:58.00 | 2026-12-24 19:10 |
      | Ada    | 1:05.00 | 2026-12-24 19:20 |
    When the race herald checks at 2026-12-24 20:01 UTC twice
    Then #announcements shows one post "🏁 Race hour winner: Speedy"
    And the post says "Speedy won the race hour in Comet Courier with 0:58.00. That beats the AI."

  Scenario: An hour nobody raced posts nothing
    Given the AI's record in Comet Courier is 1:00.00
    When the race herald checks at 2026-12-24 20:01 UTC twice
    Then nothing is posted in #announcements
