Feature: Codex's usage limit pauses the articles until its reset
  Codex draws the article covers and drafts an article when Claude hits its quota. When Codex says its usage
  limit is hit, the articles pause until the time it names plus a margin, or for an hour when it names none.

  Scenario Outline: The reset Codex names is read from its message
    Given it is 2026-11-23 12:05 UTC
    When Codex answers "<message>"
    Then the articles pause until <reset> UTC plus the margin

    Examples:
      | message                                                                       | reset            |
      | You've hit your usage limit. Visit the usage page or try again at 3:45 PM.    | 2026-11-23 15:45 |
      | You've hit your usage limit. Try again at 9:00 AM.                            | 2026-11-24 09:00 |
      | You've hit your usage limit. Try again at Nov 26th, 2026 1:05 AM.             | 2026-11-26 01:05 |

  Scenario: A limit without a reset pauses the articles for an hour
    Given it is 2026-11-23 12:05 UTC
    When Codex answers "ERROR: You've hit your usage limit."
    Then the articles pause for an hour

  Scenario: Another failure is no usage limit
    Given it is 2026-11-23 12:05 UTC
    When Codex answers "error: stream disconnected"
    Then the articles do not pause
