Feature: RetroSpeedLab's maintainer runs on repo-steward
  The maintainer app is repo-steward with RetroSpeedLab's setup from deploy/maintainer.

  Scenario: The steward's config loads and names files the suite holds
    Given the vault fills the maintainer's environment
    When repo-steward loads deploy/maintainer/steward.yaml
    Then it maintains retro-speedlab-suite
    And its brief, rules, skills and ops verb table are in the suite
    And every product skill has a name that matches its folder

  Scenario: The owner's console runs on steward.retrospeedlab.com in RetroSpeedLab's colours
    Given the vault fills the maintainer's environment
    When repo-steward loads deploy/maintainer/steward.yaml
    Then its console is served at https://steward.retrospeedlab.com for the owner from the vault
    And the console wears brass on ink

  Scenario: The console's shortcuts read the backend's console routes and ask for A/B tests the suite's way
    Given the vault fills the maintainer's environment
    When repo-steward loads deploy/maintainer/steward.yaml
    Then each report shortcut reads a console route of the backend with CONSOLE_API_KEY
    And the New A/B test form asks for what to test, both variants and the goal, and names experiments.py

  Scenario: Main carries the console to the Home Lab unbuffered and without the owner gate
    Given Main's nginx include for steward.retrospeedlab.com
    Then it passes every request to the tunnel on Main's loopback with the event stream unbuffered
    And it asks for no owner gate, since the console signs the owner in itself
    And the maintainer publishes its console only on the Home Lab's loopback at the tunnel's port

  Scenario: The tunnel unit is rendered with every placeholder filled
    When the setup renders the tunnel unit with the deploy template helper
    Then no placeholder is left, even where one appears twice on a line

  Scenario: The final checks run the tests in parts that each fit the steward's time limit
    When repo-steward reads the checks from the suite's rules
    Then no pytest check runs the whole suite at once
    And every part of the tests runs in exactly one pytest check
