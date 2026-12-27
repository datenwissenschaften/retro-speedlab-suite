Feature: Only RetroSpeedLab's Uptime Kuma monitors become the steward's alerts
  Uptime Kuma on Kura also watches the owner's other projects. The steward works only on RetroSpeedLab, so a
  heartbeat of another project's monitor never reaches Bugsink, and with it never the steward's channel.

  Scenario Outline: A down heartbeat of a push monitor of RetroSpeedLab's base is one Bugsink issue
    When Uptime Kuma's push monitor <monitor> goes down
    Then Bugsink gets the issue of <monitor>

    Examples:
      | monitor        |
      | Disk kura      |
      | Backup nightly |

  Scenario Outline: A monitor of a RetroSpeedLab URL is one Bugsink issue, whatever its name
    When Uptime Kuma's monitor <monitor> of <url> goes down
    Then Bugsink gets the issue of <monitor>

    Examples:
      | monitor                      | url                                  |
      | Games                        | https://games.retrospeedlab.com/     |
      | api.retrospeedlab.com        | https://api.retrospeedlab.com/games  |
      | retrospeedlab.com            | https://retrospeedlab.com            |
      | bugs.datenwissenschaften.com | https://bugs.datenwissenschaften.com |

  Scenario: A monitor on RetroSpeedLab's status page is one Bugsink issue, whatever it watches
    When Uptime Kuma's port monitor retrospeedlab - Relay watches 192.0.2.10 and goes down
    Then Bugsink gets the issue of retrospeedlab - Relay

  Scenario Outline: A heartbeat of another project's HTTP monitor is ignored
    When Uptime Kuma's monitor <monitor> of https://<monitor> goes down
    And Uptime Kuma's monitor <monitor> of https://<monitor> goes up
    Then Bugsink hears nothing

    Examples:
      | monitor                     |
      | shop.example.com            |
      | www.datenwissenschaften.com |
      | notretrospeedlab.com        |
      | retrospeedlab.com.example   |
      | Niwa                        |

  Scenario Outline: Another project's port or DNS monitor named without a dot is ignored
    When Uptime Kuma's <type> monitor <monitor> watches <host> and goes down
    And Uptime Kuma's <type> monitor <monitor> watches <host> and goes up
    Then Bugsink hears nothing

    Examples:
      | type | monitor  | host        |
      | port | SSH      | 192.0.2.10  |
      | dns  | Resolver | example.com |
