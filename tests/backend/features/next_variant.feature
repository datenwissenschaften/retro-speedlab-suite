Feature: The publishers' next variant
  As a publisher of RetroSpeedLab's links
  I want to ask the lake which variant of a topic to post next
  So that I follow what brings visits and still try a new idea one time in five

  The hourly sources job scores each variant (utm_content) within its topic (utm_campaign) in gold.variant_scores.

  Scenario: The next variant follows the scores and keeps one in five for a new idea
    Given the lake scores the topic "record" with "a" at 0.9 and "b" at 0.1
    When a publisher asks for the next variant of "record" in 1000 hours
    Then about 20 % of the answers ask for a new idea
    And "a" is posted more often than "b"
    And every answer within one hour is the same

  Scenario: A topic without scores asks for a new idea
    Given the lake scores the topic "record" with "a" at 1.0 and "b" at 0.0
    When a publisher asks for the next variant of "weekly" in 1 hours
    Then every answer asks for a new idea

  Scenario: A topic that is no utm_campaign is turned away
    When a publisher asks for the next variant of "no topic!"
    Then they are turned away
