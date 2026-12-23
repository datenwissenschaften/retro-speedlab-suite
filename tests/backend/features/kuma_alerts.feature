Feature: Only RetroSpeedLab's Uptime Kuma monitors become the steward's alerts
  Uptime Kuma on Kura also watches the owner's other projects. The steward works only on RetroSpeedLab, so a
  heartbeat of another project's monitor never reaches Bugsink, and with it never the steward's channel.

  Scenario Outline: A down heartbeat of RetroSpeedLab or its base is one Bugsink issue
    When Uptime Kuma reports <monitor> down
    Then Bugsink gets the issue of <monitor>

    Examples:
      | monitor                      |
      | retrospeedlab - Website      |
      | api.retrospeedlab.com        |
      | retrospeedlab.com            |
      | bugs.datenwissenschaften.com |
      | Disk kura                    |

  Scenario Outline: A heartbeat of another project's monitor is ignored
    When Uptime Kuma reports <monitor> down
    And Uptime Kuma reports <monitor> up
    Then Bugsink hears nothing

    Examples:
      | monitor                     |
      | shop.example.com            |
      | www.datenwissenschaften.com |
      | notretrospeedlab.com        |
      | retrospeedlab.com.example   |
