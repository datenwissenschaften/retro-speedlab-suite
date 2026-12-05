Feature: The arcade offers every way to share a run
  As a player who just won a game on games.retrospeedlab.com
  I want to share my card where my friends are, in one click
  So that they open it and come to race the AI

  Every option is counted in Umami as the event "share" with the game, the channel and the card.

  Scenario: A browser with a share sheet offers it first, then the link and the three networks
    Given a browser with a share sheet
    When the run card of comet_courier is offered for sharing as "I beat the AI by 2.30 s on Comet Courier"
    Then the channels are native, copy, x, bluesky and reddit
    And every option is counted as the Umami event "share" for comet_courier and the run card

  Scenario: A browser without a share sheet offers the link and the three networks
    Given a browser without a share sheet
    When the run card of comet_courier is offered for sharing as "I beat the AI by 2.30 s on Comet Courier"
    Then the channels are copy, x, bluesky and reddit

  Scenario: The networks open their compose pages with the text and the share link
    Given a browser without a share sheet
    When the run card of comet_courier is offered for sharing as "I beat the AI by 2.30 s on Comet Courier"
    Then x opens "https://x.com/intent/post?text=I+beat+the+AI+by+2.30+s+on+Comet+Courier&url=https%3A%2F%2Fapi.retrospeedlab.com%2Fshare%2Fcomet_courier%2Fruns%2Fsigned"
    And bluesky opens "https://bsky.app/intent/compose?text=I+beat+the+AI+by+2.30+s+on+Comet+Courier+https%3A%2F%2Fapi.retrospeedlab.com%2Fshare%2Fcomet_courier%2Fruns%2Fsigned"
    And reddit opens "https://www.reddit.com/submit?url=https%3A%2F%2Fapi.retrospeedlab.com%2Fshare%2Fcomet_courier%2Fruns%2Fsigned&title=I+beat+the+AI+by+2.30+s+on+Comet+Courier"
