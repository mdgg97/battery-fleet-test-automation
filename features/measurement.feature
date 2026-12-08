@US-04 @US-05
Feature: Record a capacity measurement
  As Lena (test engineer)
  I want to record a new capacity measurement and see the new SoH immediately
  So that the fleet status is always current

  @REQ-009 @REQ-002
  Scenario: A new measurement changes the status end to end
    Given I am logged in as "tester"
    And BAT-001 has the status "OK"
    When I record a measurement of 2.2 Ah for BAT-001
    Then I see the message "Measurement saved"
    And the SoH of BAT-001 is 73.3 %
    And the status of BAT-001 is "WARNING" on the detail page and on the dashboard

  @REQ-003
  Scenario Outline: Implausible values are rejected
    Given I am logged in as "tester"
    When I record a measurement of "<value>" for BAT-001
    Then I see the error "<error>"
    And the SoH of BAT-001 is still 95.0 %

    Examples:
      | value | error                                                |
      | abc   | Please enter a number                                |
      | 0     | measured capacity must be greater than 0             |
      | 3.7   | measured capacity is above 120 % of nominal capacity |

  @REQ-003
  Scenario Outline: The API rejects invalid payloads without changing data
    Given I have a valid editor token
    When I post <payload> to /api/batteries/BAT-001/measurements
    Then the response status is <code>
    And the measured capacity of BAT-001 is still 2.85 Ah

    Examples:
      | payload                           | code |
      | {"measured_capacity_ah": 0}       | 422  |
      | {"measured_capacity_ah": 3.61}    | 422  |
      | {"measured_capacity_ah": "2.5"}   | 400  |
      | {}                                | 400  |
