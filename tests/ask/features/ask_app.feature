Feature: Ask me anything
  As a RetroSpeedLab visitor
  I want to ask about RetroSpeedLab's public data in plain language
  So that I get short, plain answers with the docs pages behind them, while the owner's costs stay capped

  The analyst's model is scripted; the snapshot is a small DuckDB file in the shape the lake exports, with one
  docs page of two sections indexed for search.

  Scenario: A visitor gets a plain answer from the data
    Given the analyst queries "SELECT g.title, r.record_seconds FROM runs r JOIN games g ON g.slug = r.game" and answers "Pip Express: 301.5 s."
    When a visitor asks "What is the AI's record in Pip Express?" on the page
    Then the reply is "Pip Express: 301.5 s."
    And the reply shows no query

  Scenario: A visitor gets an answer from the docs with the page behind it
    Given the analyst searches the docs for "search save states power-on" and answers "It searches from save states."
    When a visitor asks "How does the speedrun search work?" on the page
    Then the reply is "It searches from save states."
    And the reply cites the page "Search" at "https://docs.retrospeedlab.com/code/search.html" once

  Scenario: A visitor in the coach style gets an answer that ends on a tip
    Given the analyst answers "One game." to every question
    When a visitor in the "coach" answer style asks "How many games are there?" on the page
    Then the analyst was told to end on "one concrete tip for beating my time"

  Scenario: A visitor in the rival style gets an answer that ends on a challenge
    Given the analyst answers "One game." to every question
    When a visitor in the "rival" answer style asks "How many games are there?" on the page
    Then the analyst was told to end on "one teasing line or challenge"

  Scenario: Each answer style answers a cached question in its own words
    Given the analyst answers "One game." to every question
    And a visitor in the "rival" answer style asked "How many games are there?" on the page
    When a visitor in the "coach" answer style asks "How many games are there?" on the page
    Then the model was called twice

  Scenario: A question in an unknown answer style is refused
    When a visitor in the "shouty" answer style asks "How many games are there?" on the page
    Then the reply is refused
    And the model was not called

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

  Scenario: An answer about a game brings my record in it
    Given the analyst answers "Pip Express is my fastest. Beat 5:01.50, if you can." to every question
    When a visitor asks "Which game should I play?" on the page
    Then the reply shows "Pip Express" with my record of 301.5 seconds

  Scenario: The reply shows the games in the order the answer names them, unbeaten ones without a record
    Given the analyst answers "Start with blinkwisp, then race me in Pip Express." to every question
    When a visitor asks "Which game should I play?" on the page
    Then the reply shows the games "Blinkwisp, Pip Express"
    And the reply shows "Blinkwisp" without a record

  Scenario: The starter questions name today's daily and every game of mine
    When the jar asks for its starter questions
    Then today's daily is "Counterfall"
    And the starters name all 24 of my games
