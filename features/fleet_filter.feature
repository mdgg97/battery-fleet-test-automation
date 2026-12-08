@US-03
Feature: Filter the fleet by status
  As Markus (fleet manager)
  I want to filter the fleet by status
  So that I can focus on critical batteries first

  @REQ-007
  Scenario Outline: Filter in the dashboard
    Given I am logged in as "tester"
    When I filter the dashboard by "<status>"
    Then I see only the batteries <ids>

    Examples:
      | status   | ids              |
      | OK       | BAT-001, BAT-004 |
      | WARNING  | BAT-002          |
      | CRITICAL | BAT-003          |

  @REQ-007
  Scenario: Filter in the API is case-insensitive
    Given I have a valid API token
    When I call GET /api/batteries?status=warning
    Then the response contains only BAT-002

  @REQ-007
  Scenario: Unknown status returns an empty list
    Given I have a valid API token
    When I call GET /api/batteries?status=UNKNOWN
    Then the response is an empty list
