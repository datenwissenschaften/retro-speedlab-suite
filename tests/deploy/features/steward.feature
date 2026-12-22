Feature: RetroSpeedLab's maintainer runs on repo-steward
  The maintainer app is repo-steward with RetroSpeedLab's setup from deploy/maintainer.

  Scenario: The steward's config loads and names files the suite holds
    Given the vault fills the maintainer's environment
    When repo-steward loads deploy/maintainer/steward.yaml
    Then it maintains retro-speedlab-suite
    And its brief, rules, skills and ops verb table are in the suite
    And every product skill has a name that matches its folder
    And no quiet window holds merges or plan sessions, since no nightly lab job runs
    And every green pull request merges, the maintainer's own code included

  Scenario: The owner's console runs on steward.retrospeedlab.com in RetroSpeedLab's colours
    Given the vault fills the maintainer's environment
    When repo-steward loads deploy/maintainer/steward.yaml
    Then its console is served at https://steward.retrospeedlab.com for the owner from the vault
    And the console wears brass on ink
    And its headings are in the cabinet's Silkscreen pixel font under faint scanlines
    And it tells times in Africa/Johannesburg
    And the image reads the config where it lies, so its font resolves there too

  Scenario: The console offers no shortcut buttons, since the owner reads the numbers in Umami
    Given the vault fills the maintainer's environment
    When repo-steward loads deploy/maintainer/steward.yaml
    Then the console has no shortcuts

  Scenario: Mado carries the console to Kura unbuffered and without the owner gate
    Given Mado's nginx include for steward.retrospeedlab.com
    Then it passes every request to the tunnel on Mado's loopback with the event stream unbuffered
    And it asks for no owner gate, since the console signs the owner in itself
    And the maintainer publishes its console only on Kura's loopback at the tunnel's port

  Scenario: The tunnel unit is rendered with every placeholder filled
    When the setup renders the tunnel unit with the deploy template helper
    Then no placeholder is left, even where one appears twice on a line

  Scenario: The final checks run the tests in parts that each fit the steward's time limit
    When repo-steward reads the checks from the suite's rules
    Then no pytest check runs the whole suite at once
    And every part of the tests runs in exactly one pytest check
