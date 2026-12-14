Feature: The owner sees the outside services RetroSpeedLab depends on
  As the owner of RetroSpeedLab
  I want every outside service listed with its role and a status from data the backend already has
  So that the admin page shows what runs outside my servers, and says "unknown" where nothing tells

  Scenario: Every outside service is listed, unknown where the backend has no signal
    When the owner reads the outside services
    Then the outside services are Twitch, Discord, GitHub, OBS host, Dropbox, Let's Encrypt, Spaceship, GoDaddy, Anthropic, OpenRouter, Bluesky, YouTube, itch.io, Ko-fi, Restream and StreamElements
    And Twitch, Discord, GitHub, OBS host, Dropbox, Let's Encrypt, Anthropic, OpenRouter, Bluesky, YouTube, itch.io, Ko-fi, Restream and StreamElements are unknown

  Scenario Outline: Dropbox shows the outcome of the last nightly backup
    Given kamado reports the job backup.sh <outcome>
    When the owner reads the outside services
    Then the outside service Dropbox is <status>

    Examples:
      | outcome    | status |
      | failed     | failed |
      | succeeded  | ok     |
      | unlogged   | unknown |

  Scenario Outline: GitHub shows the last CI runs on main
    Given the last CI run on main ended with <conclusion>
    When the owner reads the outside services
    Then the outside service GitHub is <status>

    Examples:
      | conclusion | status |
      | success    | ok     |
      | failure    | failed |

  Scenario: Let's Encrypt shows the last renewal of the wildcard certificates
    Given mado reports the database retro-speedlab-db running and linked to retro-speedlab-backend
    When the owner reads the outside services
    Then the outside service Let's Encrypt is failed

  Scenario Outline: A registrar shows when its domain expires
    Given the registry says datenwissenschaften.com expires in <days> days
    When the owner reads the outside services
    Then the outside service GoDaddy is <status>

    Examples:
      | days | status |
      | 400  | ok     |
      | 20   | failed |

  Scenario: A registry that does not answer leaves its registrar unknown
    Given the registry does not answer
    When the owner reads the outside services
    Then the outside service GoDaddy is unknown

  Scenario Outline: The OBS host shows whether the stream overlay is on air
    Given the stream overlay reported <air> a minute ago
    When the owner reads the outside services
    Then the outside service OBS host is <status>

    Examples:
      | air     | status |
      | on air  | ok     |
      | off air | failed |
