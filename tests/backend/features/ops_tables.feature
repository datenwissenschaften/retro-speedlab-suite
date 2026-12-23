Feature: The backend signs the steward's ops table only while it widens nothing
  After a merge the steward asks the backend to sign main's ops table. The backend signs a commit of main whose
  table keeps the user, the purpose, the hosts, the programs and the apps of backend/maintainer/ops.py. It signs
  on its own only a table that is no wider than the last table it signed: no new or changed verb, no looser
  limit, argument or ceiling. A wider table waits for the owner, who is told once in their channel and signs it
  with /sign-ops-table; until then the gates keep the last signed table.

  Scenario Outline: A table no wider than the last signed one is signed for every host it names
    Given the gates run the signed ops table
    And main holds the ops table with <change>
    When the steward asks the backend to sign that commit
    Then mado and kura each have the table signed
    And asking again signs nothing more
    And the owner is told nothing

    Examples:
      | change                    |
      | a reworded verb           |
      | one verb fewer            |
      | at most 200 app log lines |
      | two repairs an hour       |

  Scenario Outline: A table wider than the last signed one waits for the owner
    Given the gates run the signed ops table
    And main holds the ops table with <change>
    When the steward asks the backend to sign that commit
    Then the backend refuses it, naming <field>
    And no host has the table signed
    And the owner is told once, by mention, that <field> widens and how to sign it

    Examples:
      | change                          | field        |
      | a new verb over the programs    | uptime       |
      | a restart that runs other steps | restart      |
      | ten repairs an hour             | repairs      |
      | at most 5000 app log lines      | lines        |
      | sshd among the journal units    | unit         |
      | hour-long steps                 | step_seconds |
      | nan repairs an hour             | repairs      |
      | an output ceiling of zero       | output       |

  Scenario: The owner is asked again once the same wider table meets a newer signed one
    Given the gates run the signed ops table
    And main holds the ops table with ten repairs an hour
    And the owner was asked to sign it
    When the gates then run the signed ops table with two repairs an hour
    And a later commit of main holds the same table
    And the steward asks the backend to sign that commit
    Then the owner is asked a second time

  Scenario: Without a signed table nothing is signed on its own
    Given no ops table was signed yet
    And main holds the ops table with a reworded verb
    When the steward asks the backend to sign that commit
    Then the backend refuses it, naming signed before
    And no host has the table signed

  Scenario: The owner signs a wider table on Discord, and the same table is then signed on its own
    Given the gates run the signed ops table
    And main holds the ops table with a new verb over the programs
    When the owner uses /sign-ops-table on that commit
    Then mado and kura each have the table signed
    And the owner is told the table is signed
    When a later commit of main holds the same table
    And the steward asks the backend to sign that commit
    Then mado and kura each have the table signed

  Scenario: Anyone else's /sign-ops-table signs nothing
    Given the gates run the signed ops table
    And main holds the ops table with a new verb over the programs
    When someone else uses /sign-ops-table on that commit
    Then no host has the table signed
    And they are told that only the owner may

  Scenario Outline: A table that widens the reach is never signed, not even by the owner
    Given the gates run the signed ops table
    And main holds the ops table with <change>
    When the owner uses /sign-ops-table on that commit
    Then no host has the table signed
    And the owner is told it is not signed, naming <field>

    Examples:
      | change                                     | field    |
      | the maintainer app no longer never touched | apps     |
      | the experiments database no longer guarded | apps     |
      | /usr/bin/bash among the programs           | programs |
      | a third host                               | hosts    |
      | root as its user                           | user     |

  Scenario Outline: A table that changes the reach waits for a backend that knows it
    The steward asks right after the merge, before the backend with the new reach is deployed: an answer of 503
    makes it ask again later, while a 409 would leave the gates on the old table until the next merge.

    Given the gates run the signed ops table
    And main holds the ops table with <change>
    When the steward asks the backend to sign that commit
    Then the backend answers 503
    And no host has the table signed
    And the owner is told nothing

    Examples:
      | change                                     |
      | the maintainer app no longer never touched |
      | a third host                               |

  Scenario: A commit that is not on main is never signed
    Given a commit that is not on main
    When the steward asks the backend to sign that commit
    Then the backend refuses it, naming main
    And no host has the table signed

  Scenario: Only the steward's key asks for a signature
    Given the gates run the signed ops table
    And main holds the ops table with a reworded verb
    When someone without the upload key asks the backend to sign that commit
    Then the backend answers 401
    And no host has the table signed
