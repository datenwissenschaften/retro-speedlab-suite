Feature: A score for every published variant
  As the publishers of RetroSpeedLab
  I want the lake to score each variant of a topic by the visitors its links brought
  So that the next post can follow what brings the most visits

  Background:
    Given Umami counted this week's visitors on www per utm_campaign and utm_content
      | campaign | content       | visitors |
      | record   | comet_courier | 40       |
      | record   | blinkwisp     | 1        |
      | article  | ppo-on-8-bit  | 3        |

  Scenario: The sources job scores each variant within its topic
    When the sources job runs
    Then the variant scores hold 3 variants with their visitors
    And the shares of each topic add up to 1
    And "comet_courier" has the larger share of the topic "record"
