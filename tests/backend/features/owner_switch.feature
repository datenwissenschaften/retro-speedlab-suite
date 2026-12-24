Feature: The owner pauses and resumes autonomous publishing on Discord
  Discord is the owner's only surface. The backend's bot offers /pause and /resume, which only the owner's Discord
  account may use, and tells the owner in their channel when it ships an A/B test winner.

  Scenario: The owner pauses and resumes everything that goes out
    When the owner uses /pause
    Then autonomous publishing is paused
    And the owner is told that nothing goes out until /resume
    When the owner uses /resume
    Then autonomous publishing runs

  Scenario: Anyone else's /pause changes nothing
    When someone else uses /pause
    Then autonomous publishing runs
    And they are told that only the owner may

  Scenario: A shipped A/B test winner is told once in the owner's channel
    Given the lake names beat_the_ai the winner of cta_copy
    When the backend ships the winners twice
    Then the owner's channel hears once, in plain words, that the main button now says 'Beat me'
    And nobody is mentioned
