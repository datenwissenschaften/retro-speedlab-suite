Feature: Articles keep publishing when the LinkedIn sign-in lapses
  As the owner of RetroSpeedLab
  I want an approved article to reach the blog and dev.to even when LinkedIn is not connected
  So that the weekly article goes out without waiting for my LinkedIn sign-in

  LinkedIn grants last 60 days and need the owner's consent; the blog and dev.to need no sign-in.

  Scenario Outline: The article reaches every channel whose sign-in holds
    Given an approved article whose blog page is live after its commit
    And the LinkedIn sign-in <linkedin>
    When the publisher runs two rounds
    Then the article is published without an error
    And it is on the blog and dev.to
    And LinkedIn got <posts> posts and the article's LinkedIn link is <link>

    Examples:
      | linkedin              | posts | link  |
      | holds for nine days   | 1     | set   |
      | expired a day ago     | 0     | empty |
      | was never made        | 0     | empty |
