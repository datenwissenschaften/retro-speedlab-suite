Feature: The owner sees every server and the apps running on it
  As the owner of RetroSpeedLab
  I want each server to report its Dokku apps every minute
  So that the admin page shows which servers are up and what runs on them

  Scenario: A server's latest report shows it online with its apps
    Given mado reports the app retro-speedlab-backend running with 2 processes
    When the owner reads the inventory
    Then mado is online with the app retro-speedlab-backend running with 2 processes
    And kura and kamado are off without a report

  Scenario: A server's latest metrics show its CPU, memory and disks
    Given mado reports its metrics with 12.5 % CPU, 40 % memory and the disk root at 61.5 %
    When the owner reads the inventory
    Then mado shows 12.5 % CPU, 40 % memory and the disk root at 61.5 %
    And kura and kamado show no metrics

  Scenario: A server that stopped reporting is off since its last report
    Given mado reports the app retro-speedlab-backend running with 2 processes
    And the report of mado is 4 minutes old
    When the owner reads the inventory
    Then mado is off since its last report with the app retro-speedlab-backend still listed

  Scenario: A new report replaces the last one
    Given mado reports the app retro-speedlab-backend running with 2 processes
    And mado reports the app retro-speedlab-backend stopped with 0 processes
    When the owner reads the inventory
    Then mado is online with the app retro-speedlab-backend stopped with 0 processes

  Scenario Outline: An app says whether it is stopped on purpose, so the admin page tells it from a broken one
    Given the owner stopped the app old-shop on purpose
    And mado reports the app <app> stopped with 0 processes
    When the owner reads the inventory
    Then the app <app> on mado is <kind>

    Examples:
      | app                    | kind                   |
      | old-shop               | stopped on purpose     |
      | retro-speedlab-backend | not stopped on purpose |

  Scenario Outline: Only the owner reads the inventory
    Given a visitor <signed in>
    When the visitor reads the inventory
    Then the answer is <status>

    Examples:
      | signed in                              | status |
      | without a session                      | 401    |
      | with a session of another account      | 401    |
      | with the owner's session               | 200    |

  Scenario Outline: A report needs the upload key and a known server
    When <server> reports its apps with <key>
    Then the answer is <status>

    Examples:
      | server  | key                | status |
      | mado    | no key             | 422    |
      | mado    | a wrong key        | 401    |
      | nowhere | the upload key     | 404    |
      | kamado  | the upload key     | 204    |
      | torii   | the upload key     | 204    |

  Scenario: A server's system report shows its databases, services, timers and jobs
    Given mado reports the app retro-speedlab-backend running with 2 processes
    And mado reports the database retro-speedlab-db running and linked to retro-speedlab-backend
    When the owner reads the inventory
    Then mado shows the database retro-speedlab-db running and linked to retro-speedlab-backend
    And mado shows the service nginx active, the timer wildcard-certs failed and the job backup.sh failed
    And the system report of mado is fresh

  Scenario Outline: A service says whether it is enabled, so the admin page tells a disabled one from a broken one
    Given mado reports the service redis-server inactive <unit file state>
    When the owner reads the inventory
    Then mado shows the service redis-server inactive <unit file state>

    Examples:
      | unit file state      |
      | and disabled         |
      | and enabled          |
      | from an older agent  |

  Scenario: A server whose agent sends only its apps has no system report yet
    Given mado reports the app retro-speedlab-backend running with 2 processes
    When the owner reads the inventory
    Then mado has no system report

  Scenario: A system report that stopped arriving is flagged stale
    Given mado reports the database retro-speedlab-db running and linked to retro-speedlab-backend
    And the system report of mado is 4 minutes old
    When the owner reads the inventory
    Then the system report of mado is stale

  Scenario Outline: A system report needs the upload key and a known server
    When <server> reports its system with <key>
    Then the answer is <status>

    Examples:
      | server  | key                | status |
      | mado    | a wrong key        | 401    |
      | nowhere | the upload key     | 404    |
      | kura    | the upload key     | 204    |
