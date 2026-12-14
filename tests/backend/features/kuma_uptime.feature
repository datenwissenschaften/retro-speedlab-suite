Feature: The owner sees the uptime Uptime Kuma measures next to every app
  As the owner of RetroSpeedLab
  I want Kura to send what Uptime Kuma measures
  So that the admin page shows each domain's uptime next to its app and a summary per server

  Scenario: A monitor shows on the server whose running app serves its domain
    Given mado reports the app retro-speedlab-backend running with 2 processes
    And kura reports the monitor of api.retrospeedlab.com up with 99.5 % over a day and 98.0 % over a month
    When the owner reads the inventory
    Then mado shows the monitor of api.retrospeedlab.com up with 99.5 % over a day and 98.0 % over a month
    And mado sums up 1 monitor and 0 down with 99.5 % over a day and 98.0 % over a month
    And kura and kamado show no monitors
    And the uptime is fresh without other checks

  Scenario: A down monitor counts on its server's summary
    Given mado reports the app retro-speedlab-backend running with 2 processes
    And kura reports the monitor of api.retrospeedlab.com up with 100.0 % over a day and 100.0 % over a month
    And kura reports the monitor of sso.retrospeedlab.com down with 90.0 % over a day and 96.0 % over a month
    When the owner reads the inventory
    Then mado sums up 2 monitors and 1 down with 95.0 % over a day and 98.0 % over a month

  Scenario: A monitor without a running app's domain is one of the other checks
    Given mado reports the app retro-speedlab-backend stopped with 0 processes
    And kura reports the monitor of api.retrospeedlab.com up with 100.0 % over a day and 100.0 % over a month
    And kura reports the push monitor Backup nightly down with 0.0 % over a day and 14.0 % over a month
    When the owner reads the inventory
    Then mado shows no monitors
    And the other checks are api.retrospeedlab.com and Backup nightly

  Scenario: Uptime that stopped arriving is flagged stale
    Given kura reports the monitor of api.retrospeedlab.com up with 100.0 % over a day and 100.0 % over a month
    And the uptime report is 16 minutes old
    When the owner reads the inventory
    Then the uptime is stale

  Scenario: Without a report from Uptime Kuma the inventory has no uptime
    Given mado reports the app retro-speedlab-backend running with 2 processes
    When the owner reads the inventory
    Then the inventory has no uptime
    And mado shows no monitors

  Scenario Outline: An uptime report needs the upload key and a known server
    When <server> reports its uptime with <key>
    Then the answer is <status>

    Examples:
      | server  | key            | status |
      | kura    | a wrong key    | 401    |
      | nowhere | the upload key | 404    |
      | kura    | the upload key | 204    |
