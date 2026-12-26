Feature: Every hero's story plays as cutscenes
  As a player of a RetroSpeedLab24 game
  I want a short intro that shows why the hero runs and an outro that pays it off
  So that I care about the run and can still skip straight to the racing

  The intro plays after START or A on the title, the outro from the frame the run is won.
  A fresh START or A ends either one at once.

  Scenario: A fresh press on the first story frame skips the intro
    Given the title of a game with a story
    When START starts the campaign
    And A is pressed on the first story frame
    Then the first stage begins within 2 frames

  Scenario: An unskipped intro lasts exactly its frames
    Given the title of a game with a story
    When START starts the campaign
    And nothing is pressed until the intro ends
    Then the intro lasted exactly its frames
    And the first stage begins

  Scenario: The cutscenes keep to their length
    Given a game with a story
    Then its intro has at most 8 shots and 1500 frames
    And its outro has at most 6 shots and 1080 frames
    And no shot is longer than 255 frames

  Scenario: Every caption fits and stays readable
    Given a game with a story
    Then every caption has at most 2 lines of at most 38 glyphs of the shared font
    And every caption is typed in full at least 90 frames before its shot ends

  Scenario: An unskipped outro counts as won and lasts exactly its frames
    Given a game with a story won along its full route
    Then the outro counts as won
    When nothing is pressed until the outro ends
    Then the outro lasted exactly its frames
    And the game is still won

  Scenario: A fresh press in the outro jumps to the time
    Given a game with a story won along its full route
    When A is pressed during the outro
    Then the outro ends at once
    And the game is still won
