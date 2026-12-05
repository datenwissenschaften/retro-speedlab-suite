Feature: The games site is found by search engines and AI answer engines
  Every page of games.retrospeedlab.com names itself, its canonical address and its game in its head,
  the site welcomes search and AI crawlers, and links to the other RetroSpeedLab sites carry UTM tags.

  Scenario: The index introduces every game to crawlers
    When the index is built
    Then its title is at most 60 characters and names RetroSpeedLab24
    And it is canonical at https://games.retrospeedlab.com/ with an Open Graph and Twitter card image
    And its structured data is a WebSite and an ItemList with a VideoGame for every game
    And every VideoGame is published by the RetroSpeedLab organization and points to its page on www

  Scenario: A game page names its game
    When the head of Pip Express is built
    Then its title is "Pip Express: Momentum platformer | RetroSpeedLab24"
    And its description is the game's pitch
    And it is canonical at https://games.retrospeedlab.com/comet_courier/ with its cover as the card image
    And its structured data is a VideoGame and a BreadcrumbList from the games home to the game

  Scenario: The engine's title gives way to the game page head
    Given a game page with the engine's title
    When the head of Pip Express replaces it
    Then the page has one title, "Pip Express: Momentum platformer | RetroSpeedLab24"

  Scenario: A page without a title is refused
    Given a game page without a title
    Then replacing its head fails

  Scenario: Search and AI crawlers are welcome
    When robots.txt is written
    Then it allows Googlebot, Bingbot, GPTBot, OAI-SearchBot, ChatGPT-User, ClaudeBot, Claude-User, Claude-SearchBot, PerplexityBot, Perplexity-User, Google-Extended, Applebot-Extended and CCBot
    And it names the sitemap at https://games.retrospeedlab.com/sitemap.xml

  Scenario: The sitemap lists the index and every game
    When the sitemap is written
    Then it lists https://games.retrospeedlab.com/ and every game page with its release date

  Scenario: llms.txt summarises the site for language models
    When llms.txt is written
    Then it starts with a title and a one-paragraph summary
    And it links every game page with its pitch, the website and the docs

  Scenario: Links to the other RetroSpeedLab sites carry UTM tags
    When the index is built
    Then every link to www.retrospeedlab.com carries utm_source=games, utm_medium=site and utm_campaign=games
    When the highscore panel of Pip Express is built
    Then it links the game's page on www with utm_campaign=game-comet_courier

  Scenario: The first cover loads at once and the rest lazily
    When the index is built
    Then the first cover is eager with a high fetch priority and every other cover is lazy
    And the account link has a text
