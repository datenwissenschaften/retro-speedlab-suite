Feature: A Short's still shows the record it is about
  As the owner of RetroSpeedLab
  I want the still that the critic reviews and Bluesky shows to carry the record's time
  So that the critic no longer holds every Short for a clock time that appears nowhere in its facts

  The Short's clock runs through the cut and turns to the final time for the hold after the finish.

  Scenario: The still is taken while the final time shows
    Given a Short of the last 28 s of a level the AI finished in 1:39.75
    When the Short's still is taken
    Then it is taken in the hold after the finish
    And the clock there shows "1:39.75"
