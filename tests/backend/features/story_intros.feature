Feature: Every story intro becomes a clip for the stream and the Shorts
  As a viewer of RetroSpeedLab
  I want to see the hero's intro before a run
  So that I care who is running before the race starts

  My speedruns skip the intro, so nobody watching ever saw it.
  The backend plays each game's intro from power-on and renders it into the game's story video.

  Scenario: Only a game with a story module has an intro
    Then Pip Express has an intro and a game without a story module has none

  Scenario: The intro clip opens on the title, presses START once and plays the whole intro
    When the backend plays the intro of Pip Express
    Then the clip shows the title, then the story, and ends as the first stage begins

  Scenario: The backend renders the intro with its sound into the story video
    When the backend renders the intro of Pip Express
    Then the story video has a picture, sound and the length of the intro
