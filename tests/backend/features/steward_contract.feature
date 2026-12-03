Feature: repo-steward's HTTP contract with the backend
  The maintainer is repo-steward; its own clients call the backend's maintainer routes with the upload key, and its console sends the owner to the backend's decision page.

  Scenario: An ops step the owner approves reaches the steward signed
    Given repo-steward's clients reach the backend
    When the steward proposes "vacuum-journal 500M" on main
    And the owner approves it on the decision page the console's Approve button opens
    Then the owner returns to the console with the decision the steward waits for
    And the steward gets a run approval for exactly that step

  Scenario: The steward records its run and reads the hold
    Given repo-steward's clients reach the backend
    When the steward records a run with 2 pull requests and 1 resolved issue
    And the owner pauses autonomy
    Then the backend keeps the run
    And the steward's plans are held
