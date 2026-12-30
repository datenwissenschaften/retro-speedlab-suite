Feature: The stream's daily restart leaves a trace
  As the owner of RetroSpeedLab
  I want the backend log to say what the overlay in OBS did to the stream
  So that I can see whether the 00:00 UTC restart ran and whether OBS lets the overlay control the stream

  The overlay runs as an OBS browser source on the rented OBS host, whose own logs the owner cannot read.

  Scenario Outline: The overlay's report on the stream is logged
    When the overlay reports "<action>" with OBS control level <level>
    Then the backend logs "<line>"

    Examples:
      | action       | level | line                                                                                                        |
      | blocked      | 1     | OBS: the overlay cannot control the stream, its browser source needs Full access to OBS (level 1)           |
      | watching     | 5     | OBS: the overlay keeps the stream alive and restarts it every day at 00:00 UTC (level 5)                    |
      | stopped      | 5     | OBS: the overlay stopped the stream for the daily restart at 00:00 UTC (level 5)                            |
      | started      | 5     | OBS: the overlay started the stream (level 5)                                                               |
      | reconnecting | 5     | OBS: the overlay stopped the stream to reconnect it, Twitch has not shown it live while OBS sends (level 5) |

  Scenario: Only the stream may report on OBS
    When someone without the stream key reports "stopped" with OBS control level 5
    Then they are turned away

  Scenario: An unknown report is refused
    When the overlay reports "paused" with OBS control level 5
    Then the report is refused

  Scenario: The overlay reads how long Twitch has not shown the channel live
    Given Twitch last showed the channel live 12 minutes ago
    When the overlay asks for the Twitch state
    Then it reads 12 offline minutes

  Scenario: Without a Twitch reading the overlay reads no offline minutes
    Given Twitch's live state is not read
    When the overlay asks for the Twitch state
    Then it reads no offline minutes

  Scenario: Only the stream may read the Twitch state
    When someone without the stream key asks for the Twitch state
    Then they are turned away
