Feature: The backend signs the steward's ops table only while it widens nothing
  After a merge the steward asks the backend to sign main's ops table. The backend signs a commit of main whose
  table keeps the user, the purpose, the hosts, the programs and the apps of backend/maintainer/ops.py. It signs
  on its own only a table that is no wider than the last table it signed: no new or changed verb, no looser
  limit, argument or ceiling. A wider table waits for the owner, who is asked once in their channel, in a few short
  lines with a Sign button, and signs it with the button or /sign-ops-table; until then the gates keep the last signed
  table. The ask is deleted once a table is signed or a newer ask replaces it.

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
    And the owner is asked once, by mention with a Sign button, naming <field>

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

  Scenario: The ask is a headline, a line a kind of widening and the commit
    Given the gates run the signed ops table
    And main holds the ops table with a new verb over the programs and ten repairs an hour
    When the steward asks the backend to sign that commit
    Then the owner reads the new verb with what it does, the looser limit and the short commit

  Scenario: A long ask keeps its commit link and says what it leaves out
    Given the gates run the signed ops table
    And main holds the ops table with twenty new verbs of long descriptions
    When the steward asks the backend to sign that commit
    Then the ask fits one Discord message, ends with the commit link and says how many lines it leaves out

  Scenario: The owner signs a wider table with the Sign button, and the ask goes
    Given the gates run the signed ops table
    And main holds the ops table with a new verb over the programs
    And the owner was asked to sign it
    When the owner presses Sign on the ask
    Then mado and kura each have the table signed
    And the owner is told the table is signed
    And the ask is deleted

  Scenario: Anyone else's press of Sign signs nothing
    Given the gates run the signed ops table
    And main holds the ops table with a new verb over the programs
    And the owner was asked to sign it
    When someone else presses Sign on the ask
    Then no host has the table signed
    And they are told that only the owner may
    And the ask stays

  Scenario: A newer wider table replaces the ask
    Given the gates run the signed ops table
    And main holds the ops table with ten repairs an hour
    And the owner was asked to sign it
    When a later commit of main holds the ops table with at most 5000 app log lines
    And the steward asks the backend to sign that commit
    Then the first ask is deleted and the owner is asked a second time

  Scenario: A table asked before is asked again once a newer ask closed its own
    Given the gates run the signed ops table
    And main holds the ops table with ten repairs an hour
    And the owner was asked to sign it
    When a later commit of main holds the ops table with at most 5000 app log lines
    And the steward asks the backend to sign that commit
    And a later commit of main holds the ops table with ten repairs an hour
    And the steward asks the backend to sign that commit
    Then the owner is asked a third time, and only the newest ask is open

  Scenario: The ask stays open while Discord does not take its replacement
    Given the gates run the signed ops table
    And main holds the ops table with ten repairs an hour
    And the owner was asked to sign it
    And Discord takes no new message
    When a later commit of main holds the ops table with at most 5000 app log lines
    And the steward asks the backend to sign that commit
    Then the ask stays

  Scenario: A later table the steward signs on its own makes the ask obsolete
    Given the gates run the signed ops table
    And main holds the ops table with ten repairs an hour
    And the owner was asked to sign it
    When a later commit of main holds the ops table with a reworded verb
    And the steward asks the backend to sign that commit
    Then mado and kura each have the table signed
    And the ask is deleted

  Scenario: Asking again for a commit signed before keeps the ask open
    Given the gates run the signed ops table
    And main holds the ops table with ten repairs an hour
    And the owner was asked to sign it
    When the steward asks again for the commit the gates run
    Then the ask stays

  Scenario: An ask closes even when Discord does not delete its message
    Given the gates run the signed ops table
    And main holds the ops table with ten repairs an hour
    And the owner was asked to sign it
    And Discord deletes no message
    When a later commit of main holds the ops table with a reworded verb
    And the steward asks the backend to sign that commit
    And the owner presses Sign on the first ask
    Then the owner is told the ask is no longer open

  Scenario: A press of Sign on an ask that is no longer open signs nothing
    Given the gates run the signed ops table
    And main holds the ops table with a new verb over the programs
    When the owner presses Sign on an ask that is no longer open
    Then no host has the table signed
    And the owner is told the ask is no longer open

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
    Then the backend refuses it, naming disk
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
