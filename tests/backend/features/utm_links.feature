Feature: Every published link tells Umami which channel, topic and post brought the visit
  As the owner of RetroSpeedLab
  I want every link the suite publishes to carry utm_source, utm_campaign and utm_content
  So that Umami counts the visits each channel, topic and variant brings

  Scenario: A Bluesky post saved before the tags existed still links with its channel, event kind and copy variant
    Given an approved Bluesky draft of Pip Express's win whose stored link has no tags
    When the publisher posts it
    Then the posted link carries bluesky as source, won as campaign and the post's dimensions as content
    And the posted link still names the game on the progress page

  Scenario: A YouTube Short's description links with its channel, event kind and hook
    Given an approved YouTube draft of Pip Express's win whose stored link has no tags
    When its Short's description is written
    Then the description's link carries youtube as source, won as campaign and the hook as content

  Scenario: A Short saved before the dimensions existed links with its event
    Given an approved YouTube draft of Pip Express's win saved before the dimensions existed
    When its Short's description is written
    Then the description's link carries youtube as source, won as campaign and the event as content

  Scenario: A link without one of the three tags is never built
    When a link is tagged without a campaign
    Then the link is refused for missing utm_campaign

  Scenario: The daily recap links with its channel, recap as campaign and its variant
    Given a day on which Pixel Pilgrim beat level 2 and its run got faster
    When the daily recap goes out as plain bullets
    Then the recap's Discord link carries discord as source, recap as campaign and the variant as content
    And the recap's chat line links with twitch as source, recap as campaign and the variant as content

  Scenario: An article links to RetroSpeedLab with its outlet, article as campaign and its slug
    Given an article whose Markdown and LinkedIn text link to the progress page and the games site
    When it is written for the blog, dev.to and LinkedIn
    Then each outlet's links to RetroSpeedLab carry the outlet as source, article as campaign and the slug as content
    And its other links stay as they are

  Scenario Outline: A Discord herald links with discord as source, its kind as campaign and its event as content
    When the <herald> herald announces Pip Express
    Then its link carries discord as source, <herald> as campaign and <event> as content

    Examples:
      | herald    | event                  |
      | record    | level:comet_courier    |
      | release   | comet_courier:2.0.5    |
      | challenge | 2026-W49:comet_courier |
      | winner    | 2026-W48:comet_courier |
      | badge     | comet_courier          |

  Scenario Outline: A chat command links with twitch as source, command as campaign and the command as content
    When a viewer types !<command> about Pip Express
    Then its link to <page> carries twitch as source, command as campaign and <command> as content

    Examples:
      | command | page                                          |
      | record  | https://www.retrospeedlab.com/progress        |
      | vs      | https://games.retrospeedlab.com/comet_courier/ |
      | lab     | https://www.retrospeedlab.com/progress        |

  Scenario Outline: A share page links with share as source, the shared kind as campaign and its key as content
    Given the AI's record on Pip Express and a saved highscore on it
    When the <kind> of Pip Express is shared
    Then the share page's link to <page> carries share as source, <kind> as campaign and the <key> as content

    Examples:
      | kind      | page                                           | key           |
      | record    | https://www.retrospeedlab.com/boards           | game          |
      | highscore | https://games.retrospeedlab.com/comet_courier/ | game and run  |

  Scenario: The docs site links to RetroSpeedLab with docs as source, docs as campaign and the page as content
    Given the docs site's navigation and pages
    When their links to www.retrospeedlab.com and games.retrospeedlab.com are read
    Then each link carries docs as source, docs as campaign and its page as content

  Scenario: Every Twitch panel links with twitch as source, panel as campaign and the panel as content
    When the Twitch panels' texts are written
    Then each panel's link carries twitch as source, panel as campaign and the panel as content
    And each panel fits Twitch's limits for a title and a description

  Scenario: The itch.io pack links to RetroSpeedLab with itch as source, pack as campaign and its place as content
    Given the itch.io pack's menu and the bar over each game
    When their links to www.retrospeedlab.com and games.retrospeedlab.com are read
    Then each link carries itch as source, pack as campaign and its place as content
