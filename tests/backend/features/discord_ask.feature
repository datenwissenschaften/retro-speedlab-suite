Feature: /ask on Discord
  As a member of RetroSpeedLab's Discord
  I want to ask the analyst with /ask
  So that I get answers about RetroSpeedLab's data without leaving the chat

  The ask app holds every cost guard; the backend only passes the question on with its key.

  Scenario: The bot answers /ask after thinking
    Given the ask app answers "Pip Express has 8 levels."
    When the Discord user "42" asks "How many levels has Pip Express?" with /ask
    Then Discord is told the bot is thinking
    And the ask app was asked "How many levels has Pip Express?" for the Discord user "42"
    And the reply becomes "Pip Express has 8 levels." with a link to ask more

  Scenario: A long answer fits into one Discord message
    Given the ask app answers with 3000 characters
    When the Discord user "42" asks "Tell me everything." with /ask
    Then the reply has at most 2000 characters

  Scenario: The bot says so when the ask app is down
    Given the ask app is down
    When the Discord user "42" asks "How many games are there?" with /ask
    Then the reply becomes "Ask me anything cannot answer right now. Please try again later." with a link to ask more

  Scenario: /ask is off without the ask app's key
    Given the backend has no key for the ask app
    When the Discord user "42" asks "How many games are there?" with /ask
    Then Discord is told the command is unknown

  Scenario: The bot offers /ask when it starts
    When the backend offers /ask to Discord
    Then Discord knows the command /ask with a required question
