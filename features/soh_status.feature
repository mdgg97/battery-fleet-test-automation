@US-02
Feature: State of Health and status
  As Markus (fleet manager)
  I want to see every battery with its SoH and a status
  So that I know which batteries need action

  @REQ-001
  Scenario Outline: SoH is calculated from measured and nominal capacity
    Given a battery with a nominal capacity of <nominal> Ah
    When the measured capacity is <measured> Ah
    Then the SoH is <soh> %

    Examples:
      | nominal | measured | soh   |
      | 3.0     | 3.0      | 100.0 |
      | 3.0     | 2.85     | 95.0  |
      | 6.0     | 4.5      | 75.0  |
      | 3.0     | 1.0      | 33.3  |
      | 3.0     | 3.6      | 120.0 |

  @REQ-002
  Scenario Outline: Status follows the thresholds (boundary values)
    Given a battery with a SoH of <soh> %
    Then its status is "<status>"

    Examples:
      | soh  | status   |
      | 69.9 | CRITICAL |
      | 70.0 | WARNING  |
      | 79.9 | WARNING  |
      | 80.0 | OK       |

  @REQ-002
  Scenario: Dashboard shows the status of every battery
    Given I am logged in as "tester"
    When I open the dashboard
    Then BAT-001 is "OK", BAT-002 is "WARNING", BAT-003 is "CRITICAL" and BAT-004 is "OK"
