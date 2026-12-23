Feature: Every promotion about a game sends the viewer to play it
  As the owner of RetroSpeedLab
  I want every post and Short about a game to send people to that game on the games site
  So that viewers who watch the AI go on to race it in their browser

  Scenario Outline: A draft about a game links to the game's own page on the games site
    When the scout drafts the <kind> of Pip Express
    Then the draft links to https://games.retrospeedlab.com/comet_courier/

    Examples:
      | kind   |
      | record |
      | won    |
      | lab    |

  Scenario: The writer hands the model the game's link instead of a bare host
    Given the scout drafted the record of Pip Express
    When the writer asks for its Bluesky post
    Then the prompt names the link https://games.retrospeedlab.com/comet_courier/

  Scenario Outline: A Short ends on a card that asks the viewer to play
    When a Short with the <ending> ending is laid out
    Then the hold after the finish shows "<card>" over games.retrospeedlab.com
    And no caption names www.retrospeedlab.com

    Examples:
      | ending | card                    |
      | beat   | Beat the AI · Play free |
      | race   | Race the AI · Play free |

  Scenario: The calls to action to play are drawn as dimensions, so the link reports which one brought the visit
    When the desk draws the dimensions of a Short and of a post
    Then the Short's ending is beat or race and the post's call to action is watch, race, beat or none
    And a Short with the question hook and the race ending links with question-race as content
