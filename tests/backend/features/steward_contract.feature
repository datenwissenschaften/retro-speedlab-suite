Feature: repo-steward's HTTP contract with the backend
  The maintainer is repo-steward; its own clients call the backend's maintainer routes with the upload key.

  Scenario: The ops table of a merge the steward asks for reaches the gates signed
    Given repo-steward's clients reach the backend
    When the steward asks the backend to sign main's ops table after a merge
    Then mado and kura each get that table signed for their gate

  Scenario: The steward records its run and reads the hold
    Given repo-steward's clients reach the backend
    When the steward records a run with 2 pull requests and 1 resolved issue
    And the owner pauses autonomy
    Then the backend keeps the run
    And the steward's plans are held
