Feature: Article topics from search demand
  The Monday and Thursday article writes about what people search for: each topic of the list once,
  the one Google suggests the most queries for first, and one draft in five on a topic of the writer's own choice.

  Scenario: The topic people search for most is drafted first
    Given Google suggests 3 queries for "ai speedrun" and 9 for "make a game with claude code"
    When the article run draws 0.5
    Then the article is about "Building 24 games with Claude"
    And its prompt names the queries people search for

  Scenario: A drafted topic is not drafted again
    Given Google suggests 3 queries for "ai speedrun" and 9 for "make a game with claude code"
    And "Building 24 games with Claude" is covered
    When the article run draws 0.5
    Then the article is about "How an AI speedruns 8-bit games with tree search"

  Scenario: One draft in five is the writer's own pick
    Given Google suggests 3 queries for "ai speedrun" and 9 for "make a game with claude code"
    When the article run draws 0.1
    Then the article is the writer's own pick

  Scenario: Every listed topic is covered
    Given every listed topic is covered
    When the article run draws 0.5
    Then the article is the writer's own pick

  Scenario: Each article keeps the kind of its topic
    Given the article "ai-speedruns" was drafted on "How an AI speedruns 8-bit games with tree search"
    And the article "own-story" was drafted on the writer's own pick
    Then "ai-speedruns" is a search-topic article and "own-story" an own-topic article
    And "How an AI speedruns 8-bit games with tree search" is covered
