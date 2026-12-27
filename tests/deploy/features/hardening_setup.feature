Feature: The hardening setup trusts only the servers
  A home connection's address range is shared with strangers, so trusting it would let them past the ban rules.

  Scenario Outline: The setup allows the three servers and nothing else
    Given the servers Mado, Kamado and Kura resolve to their addresses
    And the environment <home> a home network
    When the setup hardens Kura
    Then the hardening script allows exactly the addresses of Mado, Kamado and Kura

    Examples:
      | home      |
      | still has |
      | has no    |
