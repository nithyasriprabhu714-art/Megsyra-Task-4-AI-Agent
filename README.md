

\# Task 4 – Develop a Tool-Using AI Agent



\## Project Overview

A Python-based AI Agent that uses Google Gemini API to understand user requests, select appropriate tools, and execute multi-step tasks.



\## Features

\- AI-powered task planning using Google Gemini.

\- Calculator tool for mathematical operations.

\- PDF document search using keyword matching.

\- Operational document analysis.

\- Completed and pending task identification.

\- Task priority and deadline detection.

\- Multi-step tool execution.

\- Automatic execution report generation.



\## Technologies Used

\- Python

\- Google Gemini API

\- PyPDF

\- Python-dotenv

\- Abstract Syntax Trees (AST)



\## Project Structure

```text

Task\_4\_AI\_Agent/

├── ai\_agent.py

├── README.md

├── requirements.txt

├── .gitignore

├── documents/

│   └── sample.pdf

├── outputs/

│   └── agent\_output.txt

└── screenshots/

```



\## Installation



Install dependencies:



```bash

pip install -r requirements.txt

```



Configure your Gemini API key in the main project's `.env` file:



```text

GEMINI\_API\_KEY=your\_api\_key

```



\## Run the Application



```bash

python ai\_agent.py

```



\## Example Request



```text

Find completed tasks in the PDF and summarize the results

```



The agent searches the PDF, analyzes the extracted content, and generates a structured report.



\## Output

The execution report is automatically saved to:



```text

outputs/agent\_output.txt

```



\## Author

Developed as part of the Megsyra Solutions Internship.



