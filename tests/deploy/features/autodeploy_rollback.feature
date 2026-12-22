Feature: The autodeploy rolls back every deploy that worsens an app's health
  After each deploy, except the runner's, the autodeploy watches the app for up to five minutes. The deploy is worse
  when a container of the app stops or restarts, when the app's public health URL stops answering although it
  answered before, or when the maintainer stops answering its polls.

  Scenario Outline: A deploy that leaves <app> <worse> is rolled back, reported and refused
    Given <app> runs the last good commit
    When the autodeploy ships a commit that leaves it <worse>
    Then the app runs the last good commit again
    And a rollback alert names <app>, both commits and that <why>
    And the refused commit is not deployed again until the app's folders change

    Examples:
      | app                       | worse      | why                    |
      | retro-speedlab-backend    | stopped    | running false          |
      | retro-speedlab-frontend   | restarting | restarts 2             |
      | retro-speedlab-ask        | silent     | no longer answers      |
      | retro-speedlab-lakehouse  | stopped    | running false          |
      | retro-speedlab-maintainer | unpolled   | Last unanswered poll   |

  Scenario Outline: A healthy deploy of <app> is stamped
    Given <app> runs the last good commit
    When the autodeploy ships a commit that leaves it healthy
    Then the new commit is stamped as deployed and nothing is reported

    Examples:
      | app                       |
      | retro-speedlab-stream     |
      | retro-speedlab-lakehouse  |
      | retro-speedlab-maintainer |

  Scenario: A health URL that was silent before the deploy does not make the deploy worse
    Given retro-speedlab-docs runs the last good commit
    When the autodeploy ships a commit while the app's health URL is already silent
    Then the new commit is stamped as deployed and nothing is reported
