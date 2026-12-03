Feature: Open-source launch articles
  Each open-source repository the suite uses gets one launch article, written from its README,
  in a fixed order, at most one a run and never before its earliest date.

  Scenario: The first launch is drafted from its README on its date
    Given every repository is public
    When the launch run comes on 2026-12-07
    Then the drafted launches are ops-gate
    And each draft was written from its own README
    And ops-gate is recorded as launched

  Scenario: Nothing is drafted before the first launch date
    Given every repository is public
    When the launch run comes on 2026-12-04
    Then no launch is drafted

  Scenario: Launches that are all due go out one a run, never all at once
    Given every repository is public
    When the launch run comes on 2026-12-24
    And the launch run comes on 2026-12-24
    Then the drafted launches are ops-gate, kanso-runner

  Scenario: A repository that is not public yet waits for a later slot
    Given ops-gate, kanso-runner are launched
    And repo-steward is not public yet
    When the launch run comes on 2026-12-17
    Then the drafted launches are experimentation-toolkit
    When repo-steward goes public
    And the launch run comes on 2026-12-21
    Then the drafted launches are experimentation-toolkit, repo-steward

  Scenario: Every repository is launched once
    Given ops-gate, kanso-runner, repo-steward, experimentation-toolkit, agentic-data-analyst are launched
    And every repository is public
    When the launch run comes on 2027-01-04
    Then no launch is drafted
