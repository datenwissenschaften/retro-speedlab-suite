Feature: The backend signs the steward's ops table only while it keeps its reach
  After a merge the steward asks the backend to sign main's ops table. The backend signs a commit of main whose
  table keeps the user, the purpose, the hosts, the programs and the apps of backend/maintainer/ops.py, so the
  maintainer may add or change verbs over the existing programs but never widen its own reach.

  Scenario: A table that only changes its verbs is signed for every host it names
    Given main holds the ops table with a new verb over the existing programs
    When the steward asks the backend to sign that commit
    Then mado and kura each have the table signed
    And asking again signs nothing more

  Scenario Outline: A table that widens the reach is never signed
    Given main holds the ops table with <change>
    When the steward asks the backend to sign that commit
    Then the backend refuses it, naming <field>
    And no host has the table signed

    Examples:
      | change                                            | field    |
      | the maintainer app no longer never touched        | apps     |
      | the experiments database no longer guarded        | apps     |
      | /usr/bin/bash among the programs                  | programs |
      | a third host                                      | hosts    |
      | root as its user                                  | user     |

  Scenario: A commit that is not on main is never signed
    Given a commit that is not on main
    When the steward asks the backend to sign that commit
    Then the backend refuses it, naming main
    And no host has the table signed

  Scenario: Only the steward's key asks for a signature
    Given main holds the ops table with a new verb over the existing programs
    When someone without the upload key asks the backend to sign that commit
    Then the backend answers 401
    And no host has the table signed
