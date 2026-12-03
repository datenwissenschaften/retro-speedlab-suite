Feature: RetroSpeedLab's maintainer runs on repo-steward
  The maintainer app is repo-steward with RetroSpeedLab's setup from deploy/maintainer.

  Scenario: The steward's config loads and names files the suite holds
    Given the vault fills the maintainer's environment
    When repo-steward loads deploy/maintainer/steward.yaml
    Then it maintains retro-speedlab-suite
    And its brief, rules, skills and ops verb table are in the suite
    And every product skill has a name that matches its folder
