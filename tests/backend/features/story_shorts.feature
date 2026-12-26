Feature: A hero's story intro becomes a YouTube Short and a Bluesky post
  As the owner of RetroSpeedLab
  I want every story intro to reach YouTube and Bluesky as its own kind of Short
  So that I can tell whether stories bring more viewers than runs

  On a day without a YouTube draft the catch-up hands one game's rendered intro to the desk, once per major version.
  The Short's title and description come from the game's hook and story, so no model writes them.

  Scenario: A game with a rendered intro gets its story Short once
    Given Pip Express's intro is rendered
    When the catch-up looks for a story twice
    Then Pip Express's intro is handed to the desk once, with its hero, story and hook

  Scenario: A game whose intro is not rendered yet gets no story Short
    When the catch-up looks for a story twice
    Then no story is handed to the desk

  Scenario: The desk drafts the story Short for YouTube and Bluesky, tagged as a story
    Given Pip Express's intro is rendered
    When the catch-up hands the story to the desk
    Then the story has an approved YouTube draft with the hook as one of its titles
    And the story has a Bluesky post
    And both drafts are tagged as a story

  Scenario: A story Short is vertical with the intro's sound and an end card after it
    When a story Short is rendered from an intro clip
    Then the story Short is 1080 by 1920 with sound and lasts the clip plus its end card
