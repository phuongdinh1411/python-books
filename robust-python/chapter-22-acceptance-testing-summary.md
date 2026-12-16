# Chapter 22: Acceptance testing

## Core idea
Unit and integration tests verify that your code does what *you* intended. Acceptance tests verify that your code does what the *customer* intended. They are written in a language that non-technical stakeholders can read, review, and sign off on.

## The problem with developer-centric tests
```python
def test_chili_has_correct_ingredients():
    assert make_chili().ingredients == ["Ground Beef", "Chile Blend", "Onion", "Tomatoes", "Pinto Beans"]
```
This test passes: but the customer wanted Texas-style chili (no tomatoes or beans). All the unit tests in the world won't save you from building the wrong thing.

Verification vs. Validation:
- Verification: are we building the thing *right*? (unit/integration tests)
- Validation: are we building the *right* thing? (acceptance tests)

## Behavior-driven development (BDD)
BDD formalizes acceptance testing with three practices:
1. Collaborate with stakeholders to define expected behaviors before writing code
2. Express those behaviors in a structured natural language (Gherkin)
3. Automate them as executable tests (behave)

## The Gherkin language
Structured English that both humans and machines can read:
```gherkin
Feature: Meal recommendation

  Scenario: Customer requests vegetarian meal under 800 calories
    Given the customer is vegetarian
    And the customer's calorie target is 800
    When the recommendation engine runs
    Then the meal should contain no meat
    And the total calories should be less than 800
```
- Feature: the business capability being described
- Scenario: a specific example of the feature in action
- Given: preconditions / initial state
- When: the action being taken
- Then: the expected outcome
- And / But: additional conditions

Stakeholders can read and validate Gherkin: no code knowledge required.

## Executable specifications with behave
Map Gherkin steps to Python functions:
```python
from behave import given, when, then

@given("the customer is vegetarian")
def step_set_vegetarian(context):
    context.customer = Customer(dietary_restriction="vegetarian")

@when("the recommendation engine runs")
def step_run_recommendation(context):
    context.meal = recommend_meal(context.customer)

@then("the meal should contain no meat")
def step_verify_no_meat(context):
    assert all(not ingredient.is_meat for ingredient in context.meal.ingredients)
```
Run with:
```bash
behave
```

## Additional behave features

### Parameterized steps
Placeholders and `Examples` belong to a `Scenario Outline`:
```gherkin
Scenario Outline: Meal calorie limit
  Given the customer's calorie target is <calories>
  When the recommendation engine runs
  Then the total calories should be less than <calories>

  Examples:
    | calories |
    | 800      |
    | 1200     |
```

### Table-driven requirements
```gherkin
Given the following menu items:
  | name    | calories | vegetarian |
  | Salad   | 150      | true       |
  | Steak   | 600      | false      |
```

### Step matching
behave's default `parse` matcher supports typed placeholders; regex matching requires explicitly selecting the `re` matcher and regex syntax:
```python
@then("the total calories should be less than {target:d}")
def step_calories_under_target(context, target):
    assert context.meal.total_calories < target
```

### Lifecycle hooks
`before_scenario`, `after_scenario`, `before_feature`, `after_all` in `environment.py` for setup/teardown.

### Tags for selective runs
```gherkin
@slow @integration
Scenario: Full order processing pipeline
```
```bash
behave --tags="@integration and not @slow"   # tag expressions (behave 1.2.6+); old form: --tags=@integration --tags=~@slow
```

### Report generation
```bash
behave --format json -o results.json
# HTML output requires installing and configuring a third-party formatter;
# "html" is not a built-in behave formatter.
```

## Applying it on a data team

Gherkin is rarely used by data teams, but the underlying practice is valuable: agree with the consumers on concrete examples before building. For a new dataset, write the acceptance examples as a small table of input rows and expected output rows ("a 2:1 split on the 15th halves every close before the 15th"), review it with the researcher who asked for the data, and turn it into a parametrized test.

## Interview questions

1. What is the difference between verification and validation?
   <details><summary>Answer</summary>

   Verification checks that the code does what the developer specified; validation checks that the specification is what the user needed. Unit tests verify. Acceptance tests and early examples reviewed by users validate.

   </details>

2. How do you turn an ambiguous request into acceptance criteria?
   <details><summary>Answer</summary>

   Ask for concrete examples, including edge cases: what should happen on a holiday, with a late correction, with a missing value. Write them as input and expected output, get the requester to confirm them, and automate them as tests. The examples often expose disagreements that a written description hid.

   </details>
