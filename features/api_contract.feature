@US-07
Feature: Stable JSON API
  As an integration developer
  I want a stable JSON API with clear error codes
  So that other tools can use the fleet data

  @REQ-006
  Scenario: Every battery matches the JSON schema
    Given I have a valid API token
    When I call GET /api/batteries
    Then the response status is 200
    And every item matches tests/schemas/battery.json

  @REQ-004
  Scenario Outline: Requests without a valid token are rejected
    When I call GET /api/batteries with the Authorization header "<header>"
    Then the response status is 401

    Examples:
      | header               |
      |                      |
      | Bearer invalid-token |
      | Basic abc            |

  @REQ-010
  Scenario: Unknown battery
    Given I have a valid API token
    When I call GET /api/batteries/BAT-999
    Then the response status is 404
