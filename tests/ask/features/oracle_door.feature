Feature: The Oracle's door
  As the owner of RetroSpeedLab
  I want every web question to carry a proof of work, and the stream to hear only what the Oracle answered
  So that bots pay for spam in computing time, and nothing about a visitor reaches the stream

  The visitor's browser solves an ALTCHA challenge of the app before each question; the backend's feed is stubbed.

  Background:
    Given the analyst answers "24 games." to every question

  Scenario: A question without a proof of work costs nothing
    When a visitor asks "How many games are there?" without a proof of work
    Then the question is refused
    And the model was not called

  Scenario: A proof of work signed by someone else is refused
    When a visitor asks "How many games are there?" with a challenge signed by another key
    Then the question is refused because "The proof of work is wrong"
    And the model was not called

  Scenario: An expired proof of work is refused
    When a visitor asks "How many games are there?" with a solution older than its challenge allows
    Then the question is refused because "The proof of work has expired"
    And the model was not called

  Scenario: A proof of work counts once
    When a visitor asks "How many games are there?" on the page
    And the same solution is sent again with "How many runs are there?"
    Then the question is refused because "The proof of work was used before"
    And the model was called once

  Scenario: The stream hears what the Oracle answered, and nothing about the visitor
    When a visitor asks "How many games are there?" on the page
    Then the stream heard only "How many games are there?" answered with "24 games."

  Scenario: The stream never hears a guard's reply
    When a visitor asks a question of 301 characters on the page
    Then the stream heard nothing

  Scenario: A silent stream does not keep the visitor from the answer
    Given the stream cannot be reached
    When a visitor asks "How many games are there?" on the page
    Then the reply is "24 games."

  Scenario: The Oracle on the website and the docs may ask across origins, other sites may not
    Then a question from "https://www.retrospeedlab.com" is allowed
    And a question from "https://docs.retrospeedlab.com" is allowed
    And a question from "https://example.com" is not allowed
