Feature: The Discord server stays clean on its own
  As the owner of RetroSpeedLab
  I want the bot to remove its own posts once they are obsolete or resolved
  So that every channel shows what is current and nobody tidies it by hand

  Every hour the bot reads the last eight days of its channels and removes only its own posts that nobody pinned.

  Scenario: Records and clips stay for a week
    Given these posts in #records
      | post     | by          | hours ago |
      | record A | the bot     | 180       |
      | record B | the bot     | 100       |
      | record C | a member    | 180       |
      | record D | another bot | 180       |
      | record E | pinned      | 180       |
    And these posts in #clips
      | post   | by      | hours ago |
      | clip A | the bot | 170       |
      | clip B | the bot | 160       |
    When the sweep runs
    Then the bot removed record A and clip A

  Scenario: A daily recap goes once a newer one is posted and its reactions are counted
    Given these posts in #announcements
      | post      | by      | hours ago |
      | recap A   | the bot | 50        |
      | recap B   | the bot | 26        |
      | recap C   | the bot | 2         |
      | release A | the bot | 100       |
    And the reactions to recap A and recap B were counted
    When the sweep runs
    Then the bot removed recap A and recap B

  Scenario: A recap waits until its reactions are counted
    Given these posts in #announcements
      | post    | by      | hours ago |
      | recap A | the bot | 23        |
      | recap B | the bot | 1         |
    And the reactions to recap A are not counted yet
    When the sweep runs
    Then the bot removed nothing

  Scenario: A weekly challenge goes once the next week's challenge is posted
    Given these posts in #announcements
      | post        | by      | hours ago |
      | challenge A | the bot | 170       |
      | winner A    | the bot | 2         |
      | challenge B | the bot | 2         |
    When the sweep runs
    Then the bot removed challenge A

  Scenario: A race hour winner goes once the next race's winner is posted
    Given these posts in #announcements
      | post   | by      | hours ago |
      | race A | the bot | 47        |
      | race B | the bot | 23        |
      | race C | the bot | 1         |
    When the sweep runs
    Then the bot removed race A and race B

  Scenario: A live notice in the Twitch chat relay goes once a newer one is posted
    Given these posts in #twitch-chat
      | post   | by      | hours ago |
      | live A | the bot | 30        |
      | live B | the bot | 3         |
    And the bot relayed 150 chat lines 10 hours ago
    When the sweep runs
    Then the bot removed live A

  Scenario: The owner's channel keeps a day of notices and every thread
    Given these posts in #owner
      | post     | by       | hours ago |
      | notice A | the bot  | 30        |
      | notice B | the bot  | 5         |
      | alert A  | the bot  | 50        |
      | notice C | a member | 50        |
      | notice D | pinned   | 50        |
    When the sweep runs
    Then the bot removed notice A

  Scenario: A post someone already removed counts as removed
    Given these posts in #records
      | post     | by      | hours ago |
      | record A | the bot | 180       |
    And record A is gone from Discord already
    When the sweep runs
    Then the bot removed nothing

  Scenario: The sweep waits as long as Discord asks
    Given these posts in #records
      | post     | by      | hours ago |
      | record A | the bot | 180       |
    And Discord asks the bot to wait 5 seconds before its first removal
    When the sweep runs
    Then the bot removed record A
    And it waited 5 seconds

  Scenario: A search that finds nothing for hours tells only the owner
    Given the search has found nothing new for 7 hours
    When the stall watch checks
    Then Bugsink gets "The search has found nothing new for over 6 hours; stuck in Level 8 after 12 searches."
    And nothing is posted on Discord
