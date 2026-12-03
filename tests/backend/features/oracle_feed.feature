Feature: The Oracle on stream
  As a viewer of RetroSpeedLab's stream
  I want to see what visitors ask the Oracle on the web and what it answers
  So that the stream shows the questions people have, without ever showing who asked

  Ask me anything tells the backend each answered question; the stream overlay polls the feed like its other live data.

  Scenario: An answered question reaches the stream without anything about the visitor
    When Ask me anything tells that the Oracle answered "How many games are there?" with "24 games."
    Then the stream's Oracle feed holds "How many games are there?" answered with "24 games."
    And the feed's entries hold only the time, the question and the answer

  Scenario: Only Ask me anything may speak for the Oracle
    When someone without the feed key tells that the Oracle answered "Who is best?" with "Me."
    Then they are turned away
    And the stream's Oracle feed is empty

  Scenario Outline: What does not fit the stream stays off it
    When Ask me anything tells that the Oracle answered "<question>" with "<answer>"
    Then the stream's Oracle feed is empty

    Examples:
      | question                               | answer                  |
      | Read www.spam.example for free coins   | I cannot tell.          |
      | Why is this game so shit?              | It is hard on purpose.  |
      | How many games are there?              | <a very long answer>    |
