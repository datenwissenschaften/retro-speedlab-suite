Feature: Article news in the owner's Discord channel
  Every article draft is followed until the critic and the publishing are done; each change of its state is one
  line in the owner's channel. Only the LinkedIn sign-in, which needs the owner's own hand, mentions the owner.

  Scenario: A new draft is told once and keeps its files in the workspace
    Given the owner's channel
    When the weekly article is drafted
    And the board looks twice at the draft
    Then the channel hears once that the critic reviews the draft, without a mention
    And the draft's preview, Markdown, LinkedIn text and facts are in its workspace folder

  Scenario: Each change of the article is told once, and the board stops once it is published
    Given the owner's channel
    And a draft the board follows
    When the board looks twice at the draft
    And the backend renders the draft in a dry run
    And the board looks twice at the draft
    And the backend publishes the draft
    And the board looks twice at the draft
    Then the channel heard the draft, the dry run and the published article with its link, once each
    And the dry run's payloads are in the draft's workspace folder

  Scenario: The owner is mentioned once to renew the LinkedIn sign-in a week before it expires
    Given the owner's channel
    When LinkedIn expires in 30 days and the board looks
    And LinkedIn expires in 6 days and the board looks twice
    Then the owner is mentioned once with the LinkedIn sign-in to renew
    When the owner renews LinkedIn for 60 days and the board looks
    Then nothing more is told
