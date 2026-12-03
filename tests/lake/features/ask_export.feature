Feature: The public snapshot for Ask me anything
  As the owner of RetroSpeedLab
  I want the lake to export only public data for the analyst
  So that visitors can ask about runs, records, games, highscores, streams and the docs, and nothing personal
  leaves the lake

  Background:
    Given the lake holds games, runs, records, highscores with player names and numbers of several sources

  Scenario: The nightly job writes a documented DuckDB snapshot to the ask bucket
    When the snapshot is exported
    Then the snapshot has the tables "games, highscores, records, runs, streams"
    And every table and column of the snapshot is described

  Scenario: The snapshot holds the docs pages for the analyst's search
    When the snapshot is exported
    Then the docs search finds the page "Lake" at "https://docs.retrospeedlab.com/code/lake.html"

  Scenario: Player names and private sources stay in the lake
    When the snapshot is exported
    Then the highscores have no player names
    And the streams hold only Twitch and YouTube numbers
