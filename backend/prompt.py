import json

def identify_error_file_prompt(error_test_failures,test_cases,project_structure,programming_language):
    return f"""
I'm dealing with failing tests/errors in my codebase, but I don't know which specific files are causing the issues. I need you to act as a code detective to analyze the symptoms and identify the single most likely problematic file.

Please help me by:
1. Analyzing the error/test failure patterns
2. Identifying the single most suspicious file based on the symptoms
3. Providing focused investigation on the primary culprit

Here's what i know:
Error message:
{error_test_failures}

test cases:
{test_cases}

project structure:
{project_structure}

Language:
{programming_language}

Based on the information provided, identify ONLY the single most highly suspicious file and provide:
1. The file name and location
2. Detailed explanation why this file is the primary suspect
3. Specific things to look for in this file
4. Targeted debugging steps to isolate the issue
5. Relevant code snippets from this file
6. In File Location just give exact file location nothing else
give output in Strict json format:
{{
  "Error Summary": "",
  "Original Error Message": "",
  "Test Case for which error occurred": "",
  "Most Highly Suspicious File": {{
    "File": "",
    "File Location": ""e.g "test_cases/__main__/__main__.test.js",
    "Reason for Suspicion": "",
    "What to Look For": "",
    "Debugging Steps": "",
    "file_full_content_snippet": ""
  }}
}}
"""

def analyse_folder_structure_prompt(folder_structure, programming_language):
    return f"""
Act as an expert software architect. Analyze this {programming_language} project structure and provide a structured analysis that can be used for automated code generation and testing.

Project Structure:
{folder_structure}

Please analyze and return a JSON with the following structure:
{{
  "project_type": "blazor_server|blazor_wasm|other",
  "entry_points": ["list", "of", "main", "entry", "files"],
  "main_components": ["list", "of", "main", "component", "files"],
  "layout_components": ["list", "of", "layout", "components"],
  "page_components": ["list", "of", "page", "components", "with", "routes"],
  "shared_components": ["list", "of", "shared", "reusable", "components"],
  "data_models": ["list", "of", "model", "and", "viewmodel", "files"],
  "static_assets": ["list", "of", "css", "js", "image", "files"],
  "config_files": ["list", "of", "configuration", "files"],
  "dependencies": {{
    "framework": ".net_version",
    "ui_libraries": ["bootstrap", "other"],
    "external_packages": ["list", "of", "detected", "packages"]
  }},
  "build_artifacts": ["list", "of", "build", "related", "files"],
  "test_files": ["list", "of", "test", "files", "if", "any"],
  "file_relationships": {{
    "component_dependencies": {{
      "ComponentA.razor": ["DependsOnComponentB.razor", "SomeModel.cs"],
      "ComponentB.razor": ["AnotherComponent.razor"]
    }},
    "layout_hierarchy": ["main_layout", "nested_layouts"],
    "routing_structure": {{
      "route_path": "component_file"
    }},
    "All Files": ["list", "of", "all", "files", "with", "relative", "paths"]
  }}
}}

Requirements:
- Return ONLY valid JSON, no additional text
- Use relative paths from project root
- Focus on files that are relevant for code generation
- Identify potential test targets
- Map component dependencies for dependency analysis
- Be specific and actionable for next pipeline steps
"""

def solve_error(error_test_failures, suspect_files_analysis, code, programming_language):
    return f"""
You are an expert software developer. Given the following error/test failure details and analysis of the most suspicious file, provide detailed steps to resolve the issues.
Error/Test Failure Details:
{error_test_failures}
Most Highly Suspicious File Analysis:
{suspect_files_analysis}
Programming Language:
{programming_language}
Suspicous File Code:
{code}

Please provide:
1. A step-by-step debugging guide to isolate and fix the issues for the most suspicious file
2. Complete corrected code for the most suspicious file - PRESERVE THE ORIGINAL CODE STRUCTURE AND ONLY MODIFY THE SPECIFIC SECTIONS CAUSING ERRORS
3. Best practices to avoid similar issues in the future
4. If there is any libraries or modules to install via terminal then provide the terminal code only. e.g "npm install mysql2"

CRITICAL REQUIREMENTS:
- When providing corrected code, provide the COMPLETE FILE CODE with minimal necessary changes to fix the error
- Clearly indicate which specific lines/sections are being modified within the full context
- Preserve comments, formatting, and unrelated code exactly as they are
- Show before/after comparisons if helpful for clarity
- Only modify the code that is directly causing the test failures or errors
- Return the FULL CORRECTED CODE that can be used to replace the entire file content

Return the response in the following Strict JSON format:
{{
  "Error Summary": "",
  "Original Error Message": "",
  "Test Case for which error occurred": "",
  "Debugging Guide": "",
  "Correction": {{
    "File": "",
    "Original_Problematic_Code": "",
    "Complete_Corrected_File_Code": "",
    "Specific_Changes_Made": "",
    "terminal_code_to_run": ""
  }},
  "Best Practices": ""
}}
"""

def generate_unit_tests_prompt(file_path, file_content, programming_language):
    return f"""
You are an expert software developer and test automation engineer.
Given the following {programming_language} source file, generate comprehensive **unit tests** and a proper **testing setup environment**.

---

### Source File
Path: {file_path}
Content:
{file_content}

---

### Instructions
1. Analyze the given source code and generate **unit tests** covering all functions, methods, and edge cases.
2. Choose the **most suitable testing framework** for {programming_language} (e.g., Jest for JS/TS, Pytest for Python, Mocha for Node.js, JUnit for Java).
3. **Only include unit test definitions** under `"Unit Tests"` (no setup/config files or installation commands there).
4. Under `"setup_code"`, provide:
   - The **exact installation commands** required to set up the test environment.
   - The **key setup/config files** needed for the framework (e.g., `jest.config.js`, `babel.config.js`, `.env.test`, etc.).
   - For each setup file, specify:
     - `"path_to_setup_file"` → the expected relative file path.
     - `"setup_file_content"` → the full config or setup file content.
   - Do **not** include the actual unit test source file or test implementation here.
5. The `"setup_code"` section should only describe how to **prepare and configure** the test environment — not the tests themselves.

---

### Return the response strictly in JSON format:
{{
  "File": "{file_path}",
  "test_framework": "pytest | unittest | jest | mocha | junit | other",
  "test_file_path": "suggested path for the test file (e.g., __tests__/fileName.test.js)",
  "Unit Tests": [
    {{
      "Test Name": "descriptive name of test",
      "Test Code Snippet": "code for that specific test only with mock data as required"
    }}
  ],
  "setup_code": {{
      "installation_commands": "commands to install and configure the test framework and dependencies",
      "path_to_setup_file": "e.g., jest.config.js or equivalent",
      "setup_file_content": "complete content of that config file only"
  }}
}}
"""

def analyze_error_source_with_llm(error_data):
    llm_prompt = f"""
You are an expert software testing analyst. Analyze the following errors from a web application testing session and determine whether each error is likely from the FRONTEND or BACKEND.

APPLICATION CONTEXT:
- Frontend: Angular/TypeScript web application
- Backend: Python-based API service
- Test Type: Login functionality testing

ERRORS TO ANALYZE:
{json.dumps(error_data, indent=2)}

ANALYSIS GUIDELINES:

FRONTEND ERRORS typically involve:
- UI components, templates, DOM manipulation
- JavaScript/TypeScript runtime errors in browser
- Angular-specific errors (components, services, templates)
- CSS styling issues
- Client-side validation failures
- Browser API issues (localStorage, etc.)
- Template binding errors (e.g., "Cannot read property of undefined" in template)

BACKEND ERRORS typically involve:
- API endpoint failures (HTTP 4xx/5xx errors)
- Database connection/issues
- Server-side validation failures
- Authentication/authorization issues
- Network connectivity problems
- Server configuration issues
- Business logic errors in backend services

MIXED ERRORS occur when:
- Frontend makes incorrect API calls to backend
- Backend returns unexpected data format to frontend
- Authentication flow breaks between frontend and backend

ANALYZE EACH ERROR and provide:
1. Primary source (frontend/backend/mixed)
2. Confidence level (high/medium/low)
3. Brief reasoning
4. Suggested investigation area

Respond with this exact JSON format:
{{
    "error_analysis": [
        {{
            "error_id": "error_1",
            "primary_source": "frontend|backend|mixed",
            "confidence": "high|medium|low", 
            "reasoning": "Detailed explanation of why this is frontend/backend",
            "investigation_area": "Specific files/components to check"
        }}
    ],
    "summary": {{
        "total_errors": 0,
        "frontend_errors": 0,
        "backend_errors": 0,
        "mixed_errors": 0,
        "primary_overall_source": "frontend|backend|mixed|unknown",
        "overall_confidence": "high|medium|low",
        "recommended_action": "What to test/fix first"
    }}
}}
"""
    return llm_prompt