Feature: Muting counts against a music take
  As the owner of RetroSpeedLab
  I want a take that makes players mute the music more often to lose
  So that players keep the music they like

  A music round decides on the plays that kept the music on; the mute rate is its guardrail, and a higher mute
  rate means players dislike the take.

  Scenario: A take that is kept more but muted more does not ship
    Given the music round music_x_r1 whose new take is kept more and muted more
    When the lake judges and plans the experiments
    Then music_x_r1 does not ship express_lane

  Scenario: A take that is kept more and muted less ships
    Given the music round music_x_r1 whose new take is kept more and muted less
    When the lake judges and plans the experiments
    Then music_x_r1 ships express_lane
