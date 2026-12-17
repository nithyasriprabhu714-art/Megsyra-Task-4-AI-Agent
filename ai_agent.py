
import os
import ast
import json
import operator
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from pypdf import PdfReader


# ==================================================
# 1. PROJECT CONFIGURATION
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("Gemini API key not found in main project .env file")

client = genai.Client(api_key=API_KEY)

MODEL = "gemini-3.5-flash-lite"

BASE_DIR = Path(__file__).parent
DOCUMENTS_DIR = BASE_DIR / "documents"
OUTPUTS_DIR = BASE_DIR / "outputs"

DOCUMENTS_DIR.mkdir(exist_ok=True)
OUTPUTS_DIR.mkdir(exist_ok=True)


# ==================================================
# 2. CALCULATOR TOOL
# ==================================================

def calculator(expression):

    allowed_operators = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
        ast.Mod: operator.mod,
        ast.USub: operator.neg,
        ast.UAdd: operator.pos
    }

    def evaluate(node):

        if isinstance(node, ast.Constant):
            if type(node.value) in (int, float):
                return node.value

        if isinstance(node, ast.BinOp):
            operation = allowed_operators.get(type(node.op))

            if operation:
                return operation(
                    evaluate(node.left),
                    evaluate(node.right)
                )

        if isinstance(node, ast.UnaryOp):
            operation = allowed_operators.get(type(node.op))

            if operation:
                return operation(evaluate(node.operand))

        raise ValueError("Unsupported mathematical expression")

    tree = ast.parse(expression, mode="eval")
    result = evaluate(tree.body)

    return str(result)


# ==================================================
# 3. PDF DOCUMENT SEARCH TOOL
# ==================================================


def document_search(query):

    import re

    results = []

    query_words = set(
        re.findall(r"[a-z0-9]+", query.lower())
    )

    stop_words = {
        "the", "a", "an", "in", "on", "and",
        "or", "for", "to", "of", "is", "are",
        "find", "search", "show", "me", "please",
        "summarize", "summary", "from", "my",
        "pdf", "document", "documents"
    }

    query_words -= stop_words

    for pdf_file in DOCUMENTS_DIR.glob("*.pdf"):

        reader = PdfReader(str(pdf_file))

        for page_number, page in enumerate(reader.pages, start=1):

            page_text = page.extract_text() or ""

            page_words = set(
                re.findall(r"[a-z0-9]+", page_text.lower())
            )

            matching_words = query_words.intersection(page_words)

            if matching_words:

                results.append(
                    f"Document: {pdf_file.name}\n"
                    f"Page: {page_number}\n"
                    f"Matched keywords: {', '.join(sorted(matching_words))}\n"
                    f"Content:\n{page_text}"
                )

    if not results:
        return "No matching information found in the PDF documents."

    return "\n\n".join(results)



# ==================================================
# 4. OPERATIONAL DOCUMENT ANALYSIS TOOL
# ==================================================

def text_analysis(document_text):

    prompt = f"""
You are an intelligent AI Operations Assistant.

Analyze the operational document carefully.

1. EXECUTIVE SUMMARY
   - Give a clear summary of the document.

2. TASK DETECTION
   - Identify all tasks mentioned.
   - Separate completed tasks and pending tasks.
   - Do not invent tasks.

3. TASK PRIORITY DETECTION
   Classify each task as:
   - High
   - Medium
   - Low
   - Not specified

   Use the urgency, deadlines and importance stated in
   the document. Do not assume a priority without evidence.

4. TASK ANALYSIS TABLE

   Create a Markdown table with these columns:
   - Task Name
   - Status
   - Priority
   - Deadline

   Use "Not specified" when information is unavailable.

5. DEADLINE DETECTION
   - Identify all mentioned deadlines.
   - Highlight upcoming deadlines when dates are clear.
   - Never invent dates.

6. IMPORTANT OBSERVATIONS
   - Identify delays, risks and incomplete work.

7. RECOMMENDED NEXT ACTIONS
   - Suggest practical actions to improve operations.
   - Prioritize urgent pending tasks.

IMPORTANT:
- Use only information supported by the document.
- Do not invent facts, tasks or deadlines.
- Keep the analysis professional and easy to understand.

DOCUMENT:
{document_text}
"""

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt
    )

    return response.text or "No analysis generated."


# ==================================================
# 5. GEMINI AI PLANNING TOOL
# ==================================================

def create_plan(user_request):

    prompt = f"""
You are an AI agent planner.

Available tools:

1. calculator
   Input: Mathematical expression.

2. document_search
   Input: Search keywords for PDF documents.

3. text_analysis
   Input: Text to analyze.

Create an ordered execution plan.

Return ONLY valid JSON in this format:

{{
  "steps": [
    {{
      "tool": "document_search",
      "input": "completed"
    }},
    {{
      "tool": "text_analysis",
      "input": "previous"
    }}
  ]
}}

Rules:
- Use only the available tools.
- Use "previous" to pass the previous tool result.
- Use calculator for mathematical expressions.
- Use document_search for PDF-related requests.
- Use text_analysis to analyze retrieved document content.
- For requests to find information and summarize it,
  use document_search first, then text_analysis.
- Return an empty steps list if no tool is needed.
- Do not include explanations outside JSON.

User request: {user_request}
"""

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config={"response_mime_type": "application/json"}
    )

    plan = json.loads(response.text)

    if not isinstance(plan, dict) or not isinstance(
        plan.get("steps"), list
    ):
        raise ValueError("Invalid execution plan")

    return plan


# ==================================================
# 6. MULTI-STEP TOOL EXECUTION
# ==================================================

def execute_plan(plan):

    previous_result = ""
    execution_log = []

    tool_functions = {
        "calculator": calculator,
        "document_search": document_search,
        "text_analysis": text_analysis
    }

    steps = plan.get("steps", [])

    if len(steps) > 5:
        raise ValueError("Maximum 5 execution steps allowed")

    for number, step in enumerate(steps, start=1):

        tool_name = step.get("tool")
        tool_input = step.get("input", "")

        if tool_name not in tool_functions:
            raise ValueError(f"Unknown tool: {tool_name}")

        if not isinstance(tool_input, str):
            raise ValueError("Tool input must be text")

        if tool_input == "previous":
            tool_input = previous_result

        print(f"\nStep {number}: Executing {tool_name}...")

        previous_result = tool_functions[tool_name](tool_input)

        execution_log.append(
            f"STEP {number}: {tool_name}\n{previous_result}"
        )

    return previous_result, execution_log


# ==================================================
# 7. SAVE EXECUTION REPORT
# ==================================================

def save_output(user_request, execution_log, final_result):

    output_file = OUTPUTS_DIR / "agent_output.txt"

    report = (
        "AI AGENT EXECUTION REPORT\n\n"
        f"USER REQUEST:\n{user_request}\n\n"
        "EXECUTION LOG:\n"
        + "\n\n".join(execution_log)
        + "\n\nFINAL RESULT:\n"
        + final_result
    )

    output_file.write_text(report, encoding="utf-8")

    return output_file


# ==================================================
# 8. MAIN APPLICATION
# ==================================================

def main():

    print("=" * 55)
    print("             PYTHON AI AGENT")
    print("=" * 55)

    print("\nAvailable Tools:")
    print("1. Calculator")
    print("2. PDF Document Search")
    print("3. Operational Document Analysis")
    print("4. Multi-Step Task Execution")

    print("\nType 'exit' to stop.\n")

    while True:

        try:
            user_request = input("You: ").strip()

        except (KeyboardInterrupt, EOFError):
            print("\nAI Agent stopped.")
            break

        if user_request.lower() == "exit":
            print("\nAI Agent stopped.")
            break

        if not user_request:
            continue

        try:

            print("\nAI Agent is creating an execution plan...")

            plan = create_plan(user_request)

            if not plan.get("steps"):
                print("\nAI Agent: No tool execution is required.")
                continue

            result, execution_log = execute_plan(plan)

            print("\n" + "=" * 55)
            print("EXECUTION SUMMARY")
            print("=" * 55)

            for entry in execution_log:
                print("\n" + entry)

            print("\n" + "=" * 55)
            print("FINAL RESULT")
            print("=" * 55)

            print(result)

            output_file = save_output(
                user_request,
                execution_log,
                result
            )

            print(f"\nReport saved to: {output_file}")

        except Exception as error:

            print(f"\nAgent Error: {error}")


if __name__ == "__main__":
    main()
