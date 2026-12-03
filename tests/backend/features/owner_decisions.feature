Feature: The owner decides the steward's ops steps on the backend's own page
  The console of repo-steward opens the backend's decision page for Approve, Deny and Enable. The backend signs
  the owner in with Discord itself, with a code and PKCE, the identify scope and consent asked every time, checks
  the Discord user id and only then signs, so the steward never holds the approver's key.

  Scenario: The owner approves a proposed step and the steward gets its signature
    Given the steward proposed "vacuum-journal 500M" on main
    When the owner opens the decision page to approve it
    Then the page shows the step and asks for a Discord sign-in with PKCE and consent
    When Discord confirms the owner
    Then the owner is back in the console with the decision
    And the steward gets a run approval for exactly that step

  Scenario: The owner denies a proposed step and it can never be approved
    Given the steward proposed "restart-app retro-speedlab-backend" on main
    When the owner opens the decision page to deny it
    And Discord confirms the owner
    Then the owner is back in the console with the decision
    When the owner opens the decision page to approve it
    And Discord confirms the owner
    Then the page refuses the decision
    And the step is not signed

  Scenario: The owner enables a merged ops table on every host it names
    Given main of the suite holds an ops table for main and home-lab
    When the owner opens the decision page to enable that commit
    And Discord confirms the owner
    Then the owner is back in the console with the decision
    And main and home-lab each have the table signed

  Scenario: Another Discord account decides nothing
    Given the steward proposed "vacuum-journal 500M" on main
    When the owner opens the decision page to approve it
    And Discord confirms another account
    Then the page refuses the decision
    And the step is not signed

  Scenario: A sign-in that did not start in this browser decides nothing
    Given the steward proposed "vacuum-journal 500M" on main
    When someone else opens the decision page to approve it
    And Discord confirms the owner in another browser
    Then the page refuses the decision
    And the step is not signed

  Scenario: A step nobody proposed has no decision page
    When the owner opens the decision page for "approve_ffffffff"
    Then the page says no such step waits
