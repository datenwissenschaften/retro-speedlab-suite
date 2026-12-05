Feature: Ferrox falls in the middle of a volley
  As a player of Drumfort
  I want a volley that fells Ferrox to end the game cleanly
  So that the win is never lost to a crash

  When Ferrox falls, its crew falls with it. A sparker's zap and a fuse's blast strike every foe in their reach
  one after another, so the foes after Ferrox in the same volley are already gone when their turn comes.

  Scenario: A sparker's zap fells Ferrox with its crew behind it in the lane
    Given Ferrox on its last hit point with a nibbler behind it in the lane
    When a sparker in that lane zaps them both
    Then Ferrox and its crew are gone
    And the game is won

  Scenario: A fuse's blast fells Ferrox with its crew beside it
    Given Ferrox on its last hit point with a nibbler behind it in the lane
    When a fuse in that lane blasts them both
    Then Ferrox and its crew are gone
    And the game is won
