Feature: Ask me anything
  As a RetroSpeedLab visitor
  I want to ask about RetroSpeedLab's public data in plain language
  So that I get answers with the SQL and the docs pages behind them, while the owner's costs stay capped

  The analyst's model is scripted; the snapshot is a small DuckDB file in the shape the lake exports, with one
  docs page of two sections indexed for search.

  Scenario: A visitor gets an answer with the query behind it
    Given the analyst queries "SELECT g.title, r.record_seconds FROM runs r JOIN games g ON g.slug = r.game" and answers "Pip Express: 301.5 s."
    When a visitor asks "What is the AI's record in Pip Express?" on the page
    Then the reply is "Pip Express: 301.5 s."
    And the reply shows the query with the row "Pip Express, 301.5"

  Scenario: A visitor gets an answer from the docs with the page behind it
    Given the analyst searches the docs for "search save states power-on" and answers "It searches from save states."
    When a visitor asks "How does the speedrun search work?" on the page
    Then the reply is "It searches from save states."
    And the reply cites the page "Search" at "https://docs.retrospeedlab.com/code/search.html" once

  Scenario: The ask app's address sends visitors to the website, where the jar lives
    When a visitor opens the ask app's address
    Then they are sent to "https://www.retrospeedlab.com/"

  Scenario: The website loads the jar's script from the ask app
    When the website loads "/oracle.js" from the ask app
    Then the script arrives

  Scenario: A too long question costs nothing
    Given the analyst answers "One game." to every question
    When a visitor asks a question of 301 characters on the page
    Then the reply is "Please keep your question under 300 characters."
    And the model was not called

  Scenario: An identical question is answered from the cache
    Given the analyst answers "One game." to every question
    When a visitor asks "How many games are there?" on the page
    And a visitor asks "how many games are there? " on the page
    Then the model was called once

  Scenario: Each visitor may ask 5 questions an hour
    Given the analyst answers "One game." to every question
    When a visitor asks 6 different questions on the page
    Then the last reply asks to try again in some minutes

  Scenario: At the daily budget the analyst says politely that today's questions are used up
    Given the analyst answers "One game." to every question
    And today's budget of $2.00 is spent
    When a visitor asks "How many games are there?" on the page
    Then the reply is "Today's questions are used up. Please come back tomorrow."
    And the model was not called

  Scenario: A new snapshot replaces the data and forgets the old answers
    Given the analyst answers "One game." to every question
    And a visitor asked "How many games are there?" on the page
    When the lake exports a new snapshot
    And the app looks for a new snapshot
    And a visitor asks "How many games are there?" on the page
    Then the model was called twice

  Scenario: The app does not start without a snapshot
    Given the lake has not exported a snapshot
    When the app starts
    Then it refuses to start because the snapshot is missing

  Scenario: The app does not start without its secrets
    When the app reads an environment without ASK_ALTCHA_KEY
    Then it refuses to start and names ASK_ALTCHA_KEY
