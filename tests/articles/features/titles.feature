Feature: Article title styles learn from dev.to views
  Each article's title is a plain statement or a reader's question. The style whose articles drew more dev.to
  views per article titles the next draft, once each style has two articles with views; one draft in five keeps
  the other style.

  Scenario: The style with fewer articles goes first while the learner gathers views
    Given the article "first" was titled as a "statement" with 900 views
    When the article run draws 0.5 for its title
    Then the title is a "question"

  Scenario: The style with more views per article wins
    Given the article "one" was titled as a "statement" with 100 views
    And the article "two" was titled as a "statement" with 300 views
    And the article "three" was titled as a "question" with 500 views
    And the article "four" was titled as a "question" with 700 views
    When the article run draws 0.5 for its title
    Then the title is a "question"

  Scenario: One draft in five keeps the other style
    Given the article "one" was titled as a "statement" with 100 views
    And the article "two" was titled as a "statement" with 300 views
    And the article "three" was titled as a "question" with 500 views
    And the article "four" was titled as a "question" with 700 views
    When the article run draws 0.1 for its title
    Then the title is a "statement"

  Scenario: A draft without views yet does not count for its style
    Given the article "one" was titled as a "statement" with 100 views
    And the article "two" was titled as a "statement" with 300 views
    And the article "three" was titled as a "question" with 500 views
    And the article "four" was titled as a "question" without views yet
    When the article run draws 0.5 for its title
    Then the title is a "statement"
