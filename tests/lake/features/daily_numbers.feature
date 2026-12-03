Feature: The owner's daily numbers in the lake
  As the owner of RetroSpeedLab
  I want one value per number and UTC day, built from what the lake already collects
  So that the backend can show yesterday's numbers against the week before

  The gold job keeps yesterday and the seven days before it in gold.daily_numbers. A day the lake saw nothing of
  stays missing; it never becomes zero.

  Background:
    Given a lake that has collected nothing yet

  Scenario: The stream's minutes give the Twitch numbers
    Given these Twitch minutes
      | minute           | live  | viewers | followers |
      | 2026-12-02 23:00 | false | 0       | 115       |
      | 2026-12-03 10:00 | true  | 4       | 117       |
      | 2026-12-03 10:01 | true  | 6       | 118       |
      | 2026-12-03 23:59 | false | 0       | 120       |
    And these chat minutes
      | minute           | messages |
      | 2026-12-03 10:00 | 3        |
      | 2026-12-03 10:01 | 5        |
      | 2026-12-03 23:59 | 0        |
    When the gold job builds the daily numbers on 2026-12-04
    Then the daily numbers of 2026-12-03 are
      | metric           | value |
      | twitch_viewers   | 5     |
      | twitch_followers | 5     |
      | chat_messages    | 8     |
    And 2026-12-02 has no daily numbers

  Scenario: All-time counters give each day's increase, and the worst monitor its downtime
    Given these source numbers
      | fetched_at       | source  | metric   | value |
      | 2026-11-30 23:10 | bugsink | events   | 90    |
      | 2026-12-02 12:10 | bugsink | events   | 100   |
      | 2026-12-02 23:10 | bugsink | events   | 110   |
      | 2026-12-03 23:10 | bugsink | events   | 117   |
      | 2026-12-03 12:10 | uptime  | uptime/1 | 90    |
      | 2026-12-03 23:10 | uptime  | uptime/1 | 100   |
      | 2026-12-03 23:10 | uptime  | uptime/2 | 99.5  |
      | 2026-12-03 23:10 | uptime  | ping/2   | 40    |
    When the gold job builds the daily numbers on 2026-12-04
    Then the daily numbers of 2026-12-03 are
      | metric   | value |
      | errors   | 7     |
      | downtime | 7.2   |
    And 2026-12-02 has no daily numbers

  Scenario: Human plays on both sites are the increase of their all-time starts
    Given these all-time plays
      | fetched_at       | source | mode     | started |
      | 2026-12-02 23:10 | umami  | campaign | 10      |
      | 2026-12-02 23:10 | umami  | endless  | 5       |
      | 2026-12-03 12:10 | umami  | campaign | 11      |
      | 2026-12-03 23:10 | umami  | campaign | 14      |
      | 2026-12-03 23:10 | umami  | endless  | 6       |
      | 2026-12-02 23:10 | itch   | campaign | 2       |
      | 2026-12-03 23:10 | itch   | campaign | 2       |
    When the gold job builds the daily numbers on 2026-12-04
    Then the daily numbers of 2026-12-03 are
      | metric      | value |
      | games_plays | 5     |
      | itch_plays  | 0     |

  Scenario: Every source run loads the website's visitors of today and yesterday
    When the sources load the website's days at 2026-12-04 00:10
    Then they hold 7 visitors on 2026-12-03 and 2 on 2026-12-04, each counted from midnight to midnight UTC

  Scenario: The website's visitors and the call-to-action click rate
    Given these days of the website
      | fetched_at       | date       | visitors |
      | 2026-12-03 23:10 | 2026-12-03 | 40       |
      | 2026-12-04 00:10 | 2026-12-03 | 42       |
    And these call-to-action cells
      | hour             | event        | experiment | variant     | goal  | total |
      | 2026-12-03 10:00 | variant-view | cta_copy   | watch_live  |       | 30    |
      | 2026-12-03 11:00 | variant-view | cta_copy   | beat_the_ai |       | 20    |
      | 2026-12-03 11:00 | variant-goal | cta_copy   | beat_the_ai | click | 4     |
      | 2026-12-03 11:00 | variant-view | hero_text  | current     |       | 50    |
    When the gold job builds the daily numbers on 2026-12-04
    Then the daily numbers of 2026-12-03 are
      | metric         | value |
      | visitors       | 42    |
      | cta_click_rate | 8     |

  Scenario: A day the AI was watched without a record or a deployed lab run counts zero
    Given the search reported on 2026-12-02 and 2026-12-03
    And records broken on 2026-12-03 in comet_courier and blinkwisp
    And Tempo watched the lab for 1.5 USD on 2026-12-02 and 2.25 USD on 2026-12-03
    And these lab runs
      | started_at       | outcome  |
      | 2026-12-03 09:00 | deployed |
      | 2026-12-03 13:00 | rejected |
    When the gold job builds the daily numbers on 2026-12-04
    Then the daily numbers of 2026-12-03 are
      | metric       | value |
      | records      | 2     |
      | lab_deployed | 1     |
      | lab_spend    | 2.25  |
    And the daily numbers of 2026-12-02 are
      | metric       | value |
      | records      | 0     |
      | lab_deployed | 0     |
      | lab_spend    | 1.5   |

  Scenario: Only yesterday and the seven days before it are kept
    Given these source numbers
      | fetched_at       | source | metric   | value |
      | 2026-11-25 23:10 | uptime | uptime/1 | 100   |
      | 2026-11-26 23:10 | uptime | uptime/1 | 100   |
      | 2026-12-03 23:10 | uptime | uptime/1 | 100   |
      | 2026-12-04 07:10 | uptime | uptime/1 | 50    |
    When the gold job builds the daily numbers on 2026-12-04
    Then the daily numbers cover 2026-11-26 and 2026-12-03
