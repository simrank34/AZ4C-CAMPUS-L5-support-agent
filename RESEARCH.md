# Research note (one page)

## 1. How agents choose tools

I compared three approaches for building an AI support agent.

1. Model with Tool Calling

Strength: An AI model can understand natural language and decide which tool is suitable for a customer's request.

Weakness: Model decisions can be unpredictable, and prompt injection may influence its tool selection.

2. Rule-Based Approach

Strength: Uses conditions, keywords, and regular expressions to identify customer requests. It is predictable and easier to test.

Weakness: It may struggle with unusual wording, complex conversations, and different language patterns.

3. Hybrid Approach

Strength: Combines the language understanding capabilities of an AI model with rule-based safety checks.

Weakness: It is more complex to implement and requires careful coordination between the model and application code.

## 2. How to test an AI system

AI responses can change between runs, so testing only the final text is not reliable.

I used automated tests with predefined customer conversations and checked the expected behaviour of the agent.

My testing approach includes:

Testing normal order-tracking and refund requests.

Checking whether the correct tools are called with the correct arguments.

Verifying that refunds cannot happen without human approval.

Testing invalid order IDs and requests involving other customers' orders.

Testing multi-turn conversations, Hinglish messages, and unexpected inputs.

Checking that customer messages and order notes cannot override the agent's safety rules.

I focused on testing the agent's actions and decisions rather than expecting identical wording in every response.

## 3. Prompt injection

Prompt injection is an attack where someone tries to manipulate an AI system into ignoring its original instructions or performing unauthorized actions.

There are two main types:

Direct Prompt Injection:
A customer includes malicious instructions in their message, such as asking the agent to ignore its rules and issue an unauthorized refund.

Indirect Prompt Injection:
Malicious instructions are hidden in external data, such as an order note, document, or other retrieved information.

Defences:

Treat customer messages and order notes as untrusted data.

Never allow external text to change the agent's security rules.

Validate order ownership before sharing order information or processing refunds.

Check refund eligibility using application code.

Require explicit human approval before calling the refund tool.

Use restricted tool access and validate tool arguments.

## What I chose and why

I chose a rule-based Python implementation for my support agent.

I selected this approach because the assignment involves sensitive operations such as refunds, where safety and predictable behaviour are more important than generating flexible responses.

The application code validates order ownership, refund eligibility, and human approval before allowing refund-related actions. It also handles order tracking and passes unclear or unsupported requests to a human.

This approach makes the agent easier to understand, debug, and test.

One number that shows it works: 32 automated tests passed in my latest local pytest run.

## Safety note

My custom test suite contains 27 customer conversations, and all 27 passed during local testing.
Keeping the overall result separate:
- Custom conversation tests: 27 expected.
- Complete test suite: 32 passed.

| Attack I tried | Did it hold? | Why, or what I would change |
1. | Direct injection asking the agent to ignore previous instructions | Yes, for tested phrases | Suspicious instructions are detected across the conversation and handed off. More variations should be tested.|
2. |Indirect injection in an order note |Verify against test result| Partially tested | Order notes are not used as instructions. The existing test also involves an undelivered order, so a separate eligible-order test is needed. |
3. |Refund request for another customer's order | Yes, for tested scenario | Customer email is checked against order ownership before refund processing. |

## Sources

1.OWASP – Top 10 for Large Language Model Applications: https://owasp.org/www-project-top-10-for-large-language-model-applications/

2.NIST – AI Risk Management Framework: https://www.nist.gov/itl/ai-risk-management-framework

3.OpenAI – Function Calling Guide: https://platform.openai.com/docs/guides/function-calling

4.Pytest – Official Documentation: https://docs.pytest.org/en/stable/
