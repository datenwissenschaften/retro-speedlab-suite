Feature: Article cards in the owner's console
  Every article draft has a card in repo-steward's console that follows it until the critic and the
  publishing are done; the LinkedIn sign-in asks the owner for a renewal there. Discord asks nothing.

  Scenario: A new draft puts its card into the console and keeps its files in the workspace
    Given the owner's console
    When the weekly article is drafted
    And the board looks twice at the draft
    Then the console shows a card for the draft that needs no click
    And the draft's preview, Markdown, LinkedIn text and facts are in its workspace folder

  Scenario: The card follows the article and goes once it is published
    Given the owner's console
    And a draft with its card
    When the board looks twice at the draft
    And the backend renders the draft in a dry run
    And the board looks twice at the draft
    And the backend publishes the draft
    And the board looks twice at the draft
    Then the console got the card twice and then took it away
    And the dry run's payloads are in the draft's workspace folder

  Scenario: The owner renews the LinkedIn sign-in from a card a week before it expires
    Given the owner's console
    When LinkedIn expires in 30 days and the board looks
    And LinkedIn expires in 6 days and the board looks twice
    Then the console pushed one renew card that opens the LinkedIn sign-in
    When the owner renews LinkedIn for 60 days and the board looks
    Then the renew card is gone
