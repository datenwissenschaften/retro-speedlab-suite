Feature: RetroSpeedLab's maintainer runs on repo-steward
  The maintainer app is repo-steward with RetroSpeedLab's setup from deploy/maintainer.

  Scenario: The steward's config loads and names files the suite holds
    Given the vault fills the maintainer's environment
    When repo-steward loads deploy/maintainer/steward.yaml
    Then it maintains retro-speedlab-suite
    And its brief, rules, skills and ops verb table are in the suite
    And every product skill has a name that matches its folder
    And no quiet window holds merges or plan sessions, since no nightly lab job runs
    And what guards the steward's server permissions merges only after Codex approves

  Scenario: The steward works only on RetroSpeedLab's Bugsink projects
    Given the vault fills the maintainer's environment
    When repo-steward loads deploy/maintainer/steward.yaml
    Then its Bugsink projects are RETRO-SPEEDLAB- and its server projects RETRO-SPEEDLAB-OPS-

  Scenario: The owner reads the steward in their Discord channel
    Given the vault fills the maintainer's environment
    When repo-steward loads deploy/maintainer/steward.yaml
    Then it reads and answers the owner's channel from the vault
    And its digest goes out at 8 in Africa/Johannesburg
    And the maintainer has the bot token from the vault, and no console secret

  Scenario: The final checks run the tests in parts that each fit the steward's time limit
    When repo-steward reads the checks from the suite's rules
    Then no pytest check runs the whole suite at once
    And every part of the tests runs in exactly one pytest check
