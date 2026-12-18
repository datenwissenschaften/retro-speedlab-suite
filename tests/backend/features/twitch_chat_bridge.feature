Feature: The Twitch chat and the owner's Discord channel talk to each other
  As the owner of RetroSpeedLab
  I want to read and answer the Twitch chat from a private Discord channel
  So that I can talk to viewers without opening Twitch

  The bridge keeps no chat message and no name: the lake keeps the chat anonymous.

  Scenario: A Twitch chat message reaches the Discord channel
    Given the chat bridge follows the Twitch chat
    When a viewer named "ad_*min" writes "@everyone **free** stuff" in the Twitch chat
    Then the Discord channel shows "**ad\_\*min**: @everyone \*\*free\*\* stuff"
    And the post pings nobody

  Scenario: The owner's Discord message is sent to the Twitch chat
    Given the chat bridge follows the Twitch chat
    When the owner writes "Thanks for watching!" in the bridge channel
    Then the Twitch chat receives "Thanks for watching!" from the broadcaster
    And the owner's message gets "✅"

  Scenario: A long message is cut to what Twitch takes
    Given the chat bridge follows the Twitch chat
    When the owner writes a message of 600 characters in the bridge channel
    Then the Twitch chat receives the first 500 characters

  Scenario Outline: Only the owner speaks for the channel
    Given the chat bridge follows the Twitch chat
    When <author> posts "hello" in the bridge channel
    Then nothing is sent to the Twitch chat

    Examples:
      | author                     |
      | another member             |
      | the bot                    |
      | the owner in another place |

  Scenario: Twitch drops the owner's message
    Given the chat bridge follows the Twitch chat
    When the owner writes "hello" in the bridge channel and Twitch drops it
    Then the owner's message gets "❌"

  Scenario: The owner's message does not come back into Discord
    Given the chat bridge follows the Twitch chat
    And the owner wrote "Thanks for watching!" in the bridge channel
    When Twitch reports that message in its chat
    Then nothing is posted to the Discord channel

  Scenario: Without the chat scopes the bridge waits for the owner
    When the bridge starts on a Twitch session signed in without the chat scopes
    Then it follows nothing
    And the backend warns "The Twitch chat bridge waits for the owner to sign Twitch in again with user:read:chat user:write:chat"
    And the owner's Discord message gets "❌"

  Scenario: The bridge follows a chat that Twitch already sends to its session
    When the bridge starts on a Twitch session that already follows the chat
    Then the owner's Discord message is sent to the Twitch chat
