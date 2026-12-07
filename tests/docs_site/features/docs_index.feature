Feature: Search engines and AI assistants find every docs page

  Scenario: Every page in the navigation is listed in llms.txt
    Given the docs configuration
    Then every page in the navigation except the home page is in an llms.txt section

  Scenario: Every page in the navigation has a description for search results
    Given the docs configuration
    Then every page in the navigation has a description of 110 to 160 characters
