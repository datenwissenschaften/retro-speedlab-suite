Feature: The daily challenge
  As a player
  I want one game a day that everyone races
  So that I come back every day and share my time

  From 00:00 UTC each day one game of the collection is the daily, numbered from #1 on launch day.

  Scenario: The daily walks the collection without repeating yesterday's game or the week's challenge
    Given a collection of 24 games
    When the dailies of three years from launch day are picked
    Then launch day is daily #1 and each day after counts one up
    And no daily is the game of the day before
    And no daily is the game of that week's challenge
    And every game is a daily within the first 40 days

  Scenario: Today's daily board ranks the runs saved today against the AI
    Given "Speedy" saved 3500 frames in today's daily game yesterday and 3700 frames today
    And "Early" saved 3000 frames in today's daily game today
    When a player asks for today's daily
    Then it names today's number and today's daily game
    And its board lists "Early" with 3000 and "Speedy" with 3700 frames
