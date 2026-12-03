Feature: Autonomous publishing answers to the owner in the console
  The backend puts its owner cards into the console of repo-steward: the switch that pauses everything that goes
  out on its own, and each A/B test winner it ships. Discord asks the owner nothing.

  Scenario: The owner pauses and resumes everything that goes out
    Given the backend's cards in the owner's console
    When the backend shows its switch
    Then the console shows the switch with Pause
    When the owner presses Pause on the switch
    And the backend follows the console
    Then autonomous publishing is paused
    And the console shows the switch with Resume
    And every action of the owner is taken
    When the owner presses Resume on the switch
    And the backend follows the console
    Then autonomous publishing runs
    And the console shows the switch with Pause

  Scenario: A shipped A/B test winner stays in the console until the owner has seen it
    Given the backend's cards in the owner's console
    And the lake names beat_the_ai the winner of cta_copy
    When the backend ships the winners twice
    Then the console shows one card that says beat_the_ai wins cta_copy for everyone
    When the owner presses Seen on that card
    And the backend follows the console
    Then that card is gone
    And every action of the owner is taken
