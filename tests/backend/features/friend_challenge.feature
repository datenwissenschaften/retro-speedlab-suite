Feature: Challenge a friend
  As a player who saved a time
  I want my share link to dare my friends with my run
  So that they race my ghost and come back to beat me

  Scenario: A shared run's link opens the game with the run to beat as the ghost
    Given "Ada" saved a run of 3000 frames on Comet Courier
    When a friend opens her share link
    Then it sends them to the game page with her run as vs
    And the ghost of her run names "Ada" with 3000 frames and her inputs

  Scenario: Only a run on the current board can be raced
    Given "Ada" saved a run of 3000 frames on Comet Courier
    And "Early" saved a run of 2900 frames on its earlier version
    Then no ghost is found for a guessed key, for her run on another game or for the earlier run
    And a key that is no run key is refused
