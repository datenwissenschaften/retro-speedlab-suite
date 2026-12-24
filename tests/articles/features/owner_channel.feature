Feature: Article news in the owner's Discord channel
  Every article draft is followed until the critic and the publishing are done; each change of its state is one
  line in the owner's channel. Only the LinkedIn sign-in, which needs the owner's own hand, mentions the owner.

  Scenario: A new draft is told once and keeps its files in the workspace
    Given the owner's channel
    When the weekly article is drafted
    And the board looks twice at the draft
    Then the channel hears once that the critic reviews the draft, without a mention
    And the draft's preview, Markdown, LinkedIn text and facts are in its workspace folder

  Scenario: Each change of the article is told once, and the board stops once it is published
    Given the owner's channel
    And a draft the board follows
    When the board looks twice at the draft
    And the backend renders the draft in a dry run
    And the board looks twice at the draft
    And the backend publishes the draft
    And the board looks twice at the draft
    Then the channel heard the draft, the dry run and the published article with its link, once each
    And the dry run's payloads are in the draft's workspace folder

  Scenario: The owner is mentioned once to renew the LinkedIn sign-in a week before it expires
    Given the owner's channel
    When LinkedIn expires in 30 days and the board looks
    And LinkedIn expires in 6 days and the board looks twice
    Then the owner is mentioned once with the LinkedIn sign-in to renew
    When the owner renews LinkedIn for 60 days and the board looks
    Then nothing more is told

  Scenario Outline: Each state of an article reads as one plain line
    Given the owner's channel
    And a draft the board follows
    When the backend reports the article <status> with the error <error>
    And the board looks twice at the draft
    Then the last line the channel heard is "<line>"

    Examples:
      | status    | error                                 | line                                                                                                                        |
      | draft     | none                                  | 📰 **Small files, slow uplink** · 🤖 My critic is reading it. It goes out on its own once it passes and this week has room. |
      | approved  | none                                  | 📰 **Small files, slow uplink** · ⏳ Waiting for the website to update, then LinkedIn and dev.to.                            |
      | failed    | GitHub won't let me post it yet.      | 📰 **Small files, slow uplink** · ⏸ Waiting: GitHub won't let me post it yet. I'll try again in an hour.                   |
      | failed    | the website still hasn't updated.     | 📰 **Small files, slow uplink** · ⏸ Waiting: the website still hasn't updated. I'll try again in an hour.                  |
      | rendered  | none                                  | 📰 **Small files, slow uplink** · 🧪 Dry run: nothing went out. What would have gone out is in payloads.json.               |
      | dismissed | Held by the critic: Off brand.        | 📰 **Small files, slow uplink** · ✋ My critic held it back.                                                                 |
      | published | none                                  | 📰 **Small files, slow uplink** · ✅ Published.                                                                              |

  Scenario: Posts in the owner's channel show no link previews
    When the backend tells the owner's channel a line with a link, with and without a mention
    Then neither post shows a link preview
