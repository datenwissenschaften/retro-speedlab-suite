Feature: A record ends on the piece that wins
  As a viewer of RetroSpeedLab
  I want a record to stop on the frame the game is won
  So that the website, the stream and the lake's verifier show the run's real time

  A search can hand over a won run whose later pieces were played after the win. Those frames belong to no run,
  so the record keeps every piece up to and including the first won piece and drops the rest.

  Scenario: A won run with a piece after the win becomes the record without it
    Given no record yet
    When the search offers a won run of 5 frames with a 2-frame piece after the win
    Then the record has 2 pieces in 5 frames
    And the saved record has 2 pieces in 5 frames

  Scenario: A stored record with a piece after the win is restored without it
    Given a stored record of 5 frames to the win with a 2-frame piece after the win
    When the search loads the game
    Then the record has 2 pieces in 5 frames
    And the saved record has 2 pieces in 5 frames
