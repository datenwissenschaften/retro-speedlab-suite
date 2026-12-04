Feature: The running A/B tests for the owner
  As the owner of RetroSpeedLab
  I want every A/B test with its variants, visitors, goal rates and lift in my console
  So that I see at a glance which tests still run, which are decided and which shipped

  The lake judges each test; the backend shows its primary goal per test as a table for the owner's console.

  Scenario: A running test shows each variant with its visitors, goal rate and lift
    Given the lake judged cta_copy on click: watch_live 1200 visits at 3.1%, beat_the_ai 1190 at 3.6%, lift +0.5 pp
    When the owner's console asks for the A/B tests
    Then cta_copy is a visit test that is still running
    And its watch_live row reads 1200 visitors, 3.10% and control
    And its beat_the_ai row reads 1190 visitors, 3.60% and +0.50 pp (95% CI -0.90 to +1.90)

  Scenario: A decided test names its winner, a shipped one says so
    Given the lake judged cta_copy on click: watch_live 1200 visits at 3.1%, beat_the_ai 1190 at 3.6%, lift +0.5 pp
    And the lake names beat_the_ai the winner of cta_copy
    When the owner's console asks for the A/B tests
    Then cta_copy is decided for beat_the_ai
    When the backend ships beat_the_ai for cta_copy
    And the owner's console asks for the A/B tests
    Then cta_copy has shipped beat_the_ai

  Scenario: A test the lake has not judged yet still shows its variants
    When the owner's console asks for the A/B tests
    Then every experiment of the suite is listed
    And hero_text is waiting for data with current and challenge

  Scenario Outline: Only the owner's console may read the A/B tests
    When <caller> asks for the A/B tests
    Then the answer is <status>

    Examples:
      | caller                   | status |
      | the owner's console      | 200    |
      | someone with another key | 401    |
      | someone without a key    | 401    |
