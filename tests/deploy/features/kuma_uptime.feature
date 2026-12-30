Feature: Kura reads Uptime Kuma and keeps every public domain watched
  As the owner of RetroSpeedLab
  I want a reader on Kura to send Uptime Kuma's uptime and add the monitors the list asks for
  So that every public domain is watched and its uptime reaches the admin page without exposing Kuma

  Scenario: A monitor is reported with its domain, its status and its uptime over a day and a month
    Given Kuma watches https://api.retrospeedlab.com/games as the active monitor API whose last beat is up
    And Kuma measured 0.995 of a day and 0.98 of a month for API
    When the reader turns what Kuma shows into the report
    Then API is reported for api.retrospeedlab.com up with 99.5 % over a day and 98.0 % over a month

  Scenario Outline: The status follows the monitor and its last beat
    Given Kuma watches https://www.sitari.life as the <state> monitor Sitari whose last beat is <beat>
    And Kuma measured 1 of a day and 1 of a month for Sitari
    When the reader turns what Kuma shows into the report
    Then Sitari is reported as <status>

    Examples:
      | state  | beat        | status      |
      | active | down        | down        |
      | active | pending     | pending     |
      | active | maintenance | maintenance |
      | active | missing     | pending     |
      | paused | up          | paused      |

  Scenario: A push monitor has no domain
    Given Kuma watches https:// as the active monitor Backup nightly whose last beat is down
    And Kuma measured 0 of a day and 0.14 of a month for Backup nightly
    When the reader turns what Kuma shows into the report
    Then Backup nightly is reported without a domain

  Scenario: Only the listed URLs that no monitor watches yet are added
    Given Kuma watches https://www.retrospeedlab.com as the active monitor Website whose last beat is up
    When the list asks for https://www.retrospeedlab.com and https://books.teeam.me
    Then only https://books.teeam.me is added

  Scenario: A monitor whose URL the list retired is removed
    Given Kuma watches https://www.retrospeedlab.com as the active monitor Website whose last beat is up
    And Kuma watches https://finance.datenwissenschaften.com as the active monitor Finance whose last beat is down
    When the list retires https://finance.datenwissenschaften.com
    Then only the monitor Finance is removed

  Scenario Outline: The retired sites' monitors are removed
    When the reader loads the monitor list
    Then <url> is retired

    Examples:
      | url                                     |
      | https://finance.datenwissenschaften.com |
      | https://sitari.life                     |
      | https://www.sitari.life                 |
      | https://api.sitari.life/docs            |

  Scenario: A retired URL is no longer in the monitor list
    When the reader loads the monitor list
    Then no retired URL is listed

  Scenario: The monitor list covers every public domain once with a sensible interval
    When the reader loads the monitor list
    Then every listed URL is HTTPS, listed once, and checked every one to ten minutes

  Scenario: A heartbeat list that Kuma sent twice still gives the last beat
    Given Kuma watches https://sitari.life as the active monitor Sitari whose last beat is up
    And Kuma sent the heartbeat list of Sitari again ending with down
    And Kuma measured 1 of a day and 1 of a month for Sitari
    When the reader turns what Kuma shows into the report
    Then Sitari is reported as down

  Scenario: A new monitor carries the conditions Kuma 2 requires
    When the reader adds https://new.example.com to Kuma
    Then Kuma receives https://new.example.com with an empty list of conditions

  Scenario: A keyword check whose word changed in the list gets the new word
    Given Kuma checks https://api.retrospeedlab.com/highscores as Highscores for the keyword Retro Speedlab AI
    And Kuma checks https://api.retrospeedlab.com/games as API for the keyword comet_courier
    When the keyword list asks https://api.retrospeedlab.com/highscores for RetroSpeedLab AI
    And the keyword list asks https://api.retrospeedlab.com/games for comet_courier
    Then only Highscores gets the keyword RetroSpeedLab AI

  Scenario: A plain check on the same URL keeps no keyword
    Given Kuma watches https://api.retrospeedlab.com/games as the active monitor games whose last beat is up
    And Kuma checks https://api.retrospeedlab.com/games as API for the keyword comet_curier
    When the keyword list asks https://api.retrospeedlab.com/games for comet_courier
    Then only API gets the keyword comet_courier

  Scenario: A keyword URL that no keyword check watches stops the reader
    Given Kuma watches https://api.retrospeedlab.com/games as the active monitor games whose last beat is up
    When the keyword list asks https://api.retrospeedlab.com/games for comet_courier
    Then the reader refuses https://api.retrospeedlab.com/games as watched by no keyword check

  Scenario: Every listed keyword names an HTTPS check and a word to find
    When the reader loads the keyword list
    Then every keyword URL is HTTPS and every keyword has a word

  Scenario: The reader reads the list that is on main
    Then the reader fetches the monitor list from main on GitHub

  Scenario: A monitor whose heartbeats arrive last is still reported with its beat
    Given Kuma sends the uptime of Sitari before its heartbeats
    When the reader waits for what Kuma measured
    Then the reader has the heartbeats and the uptime of Sitari
