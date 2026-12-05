Feature: A player shares a card of their run against the AI
  As a player who just won a game on games.retrospeedlab.com
  I want a card that tells my friends how my time compares with the AI's
  So that the people who open it come to race the AI themselves

  The share page is what a link preview reads: its Open Graph tags name a generated card, and it forwards a
  visitor to the game with the share's UTM tags, so Umami counts the visit under the share.

  Background:
    Given the AI's record on Comet Courier is 1:00.00

  Scenario Outline: A won run is shared without signing in, once the server has replayed it
    When a player shares a won run of <frames> frames on Comet Courier
    Then the share text reads "<text>"
    And the shared page is titled "<text>" and shows its 1200 by 630 card
    And the shared page forwards to the game tagged with utm_source=share, utm_medium=social, utm_campaign=game-comet_courier and utm_content=run

    Examples:
      | frames | text                                       |
      | 3462   | I beat the AI by 2.30 s on Comet Courier   |
      | 3846   | I'm 4.10 s behind the AI on Comet Courier  |
      | 3600   | I tied the AI on Comet Courier             |

  Scenario: A run the replay does not win is not shared
    When a player shares a run of 3462 frames that the replay does not win
    Then the share is refused as unprocessable

  Scenario: A share link nobody signed shows nothing
    When someone opens a share link whose run was changed by hand
    Then the page is not found

  Scenario: The AI's record leads to the boards on www with the share's UTM tags
    When someone opens the shared AI record of Comet Courier
    Then it forwards to the boards tagged with utm_source=share, utm_medium=social, utm_campaign=record-comet_courier and utm_content=record
