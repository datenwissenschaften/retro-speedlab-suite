Feature: The docs home states the studio's facts for search and AI answer engines

  Scenario: The facts count the collection's games and the AI's live records
    Given the API lists Drumfort beaten in 191.8 seconds, Blinkwisp beaten in 463.2 seconds and Pip Express not beaten
    When the docs build the studio facts
    Then the facts name RetroSpeedLab, a game studio run by AI agents, by Dr. Franke Datenwissenschaften OÜ
    And the facts count every game of the collection
    And the facts say I have beaten 2 of my 3 games from power-on
    And the facts name the fastest full run, Drumfort in 3:11.80
    And the website link carries the docs UTM tags

  Scenario: An API that is down rests only the live numbers
    Given the API cannot be reached
    When the docs build the studio facts
    Then the facts count every game of the collection
    And the facts say the live record numbers are resting
