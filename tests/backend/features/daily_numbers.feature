Feature: Yesterday's numbers for the owner
  As the owner of RetroSpeedLab
  I want yesterday's handful of numbers beside their 7-day averages in my console
  So that I see each morning whether the product grows and whether anything broke

  The lake keeps one value per number and UTC day; the backend compares yesterday with the seven days before it.

  Scenario: Yesterday is compared with the week before it
    Given the lake holds "Twitch average viewers while live" on these days
      | days ago | value |
      | 8        | 10    |
      | 7        | 10    |
      | 6        | 10    |
      | 5        | 10    |
      | 4        | 10    |
      | 3        | 10    |
      | 2        | 10    |
      | 1        | 20    |
    When the owner's console asks for yesterday's numbers
    Then "Twitch average viewers while live" was 20 yesterday
    And its 7-day average up to yesterday is 11.43
    And it changed by 100.0 percent, up

  Scenario Outline: A small move is flat, a larger one goes up or down
    Given the lake holds "Website visitors" at 100 on each of the seven days before yesterday
    And the lake holds "Website visitors" at <yesterday> yesterday
    When the owner's console asks for yesterday's numbers
    Then it changed by <change> percent, <direction>

    Examples:
      | yesterday | change | direction |
      | 104       | 4.0    | flat      |
      | 96        | -4.0   | flat      |
      | 120       | 20.0   | up        |
      | 50        | -50.0  | down      |

  Scenario: Something after a week of nothing goes up without a percentage
    Given the lake holds "Error events in Bugsink" at 0 on each of the seven days before yesterday
    And the lake holds "Error events in Bugsink" at 4 yesterday
    When the owner's console asks for yesterday's numbers
    Then "Error events in Bugsink" was 4 yesterday
    And it changed by no percentage, up

  Scenario Outline: Each number says which way is good
    When the owner's console asks for yesterday's numbers
    Then "<number>" is good when it goes <way>

    Examples:
      | number                        | way  |
      | Website visitors              | up   |
      | Records broken                | up   |
      | Error events in Bugsink       | down |
      | Downtime of the worst monitor | down |
      | Lab spend                     | down |

  Scenario: A missing yesterday stays missing
    Given the lake holds "Records broken" at 3 on each of the seven days before yesterday
    When the owner's console asks for yesterday's numbers
    Then "Records broken" has no value yesterday
    And its 7-day average up to yesterday is 3.0
    And it changed by no percentage, in no direction

  Scenario: Missing days are left out of the averages, never counted as zero
    Given the lake holds "New Twitch followers" on these days
      | days ago | value |
      | 3        | 6     |
      | 1        | 12    |
    When the owner's console asks for yesterday's numbers
    Then its 7-day average up to yesterday is 9.0
    And it changed by 100.0 percent, up

  Scenario: A number the lake has never seen is missing throughout
    When the owner's console asks for yesterday's numbers
    Then "Lab runs deployed" has no value yesterday
    And it has no 7-day average
    And it changed by no percentage, in no direction

  Scenario: The numbers come in groups, each with the same fields
    When the owner's console asks for yesterday's numbers
    Then the groups are Audience, Play, Website, The AI and Health
    And every number holds its label, yesterday, its 7-day average, its change, its direction, its good way and its unit

  Scenario: The backend does not start without the console's key
    When the backend starts without CONSOLE_API_KEY
    Then it stops and names CONSOLE_API_KEY

  Scenario Outline: Only the owner's console may read the numbers
    When <caller> asks for yesterday's numbers
    Then the answer is <status>

    Examples:
      | caller                             | status |
      | the owner's console                | 200    |
      | someone with another key           | 401    |
      | someone without a key              | 401    |
