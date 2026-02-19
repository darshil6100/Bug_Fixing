from model_config import *
from prompt import *
import os
import json
import re
import sys
import subprocess
from datetime import datetime
import shutil

folder_path = r"D:\Bug_Fixing_Tool\LP%20Analysis-Gen%20AI-Backend"
#test_cases_path = r"C:\Users\darshil.jadeja\Downloads\migrated_project\temp\PythonCRUD\test_cases\__main__"
test_type = "Type of tests (e.g., unit, integration)"
programming_language = "python"

def get_folder_structure(folder_path):
    """Build a string representation of the folder structure"""
    structure = []
   
    for root, dirs, files in os.walk(folder_path):
        level = root.replace(folder_path, '').count(os.sep)
        indent = ' ' * 2 * level
        structure.append(f"{indent}{os.path.basename(root)}/")
        sub_indent = ' ' * 2 * (level + 1)
       
        for file in files:
            structure.append(f"{sub_indent}{file}")
    
    return '\n'.join(structure)

def analyze_folder_structure(folder_path, programming_language):
    # First, get the actual folder structure
    folder_structure = get_folder_structure(folder_path)
   
    # Then create a prompt that includes the structure
    prompt = analyse_folder_structure_prompt(folder_structure, programming_language)
    
    # Get analysis from the model
    response = load_model(prompt)
    #filtered_response = filter(response)
    return response

def load_test_cases(test_cases_path):
    """Load test cases from a file or directory"""
    test_cases = []
    
    if os.path.isfile(test_cases_path):
        with open(test_cases_path, 'r') as f:
            test_cases.append(f.read())
    elif os.path.isdir(test_cases_path):
        for root, dirs, files in os.walk(test_cases_path):
            for file in files:
                if file.endswith('.py'):  # Assuming test cases are in Python files
                    with open(os.path.join(root, file), 'r') as f:
                        test_cases.append(f.read())
   
    return '\n\n'.join(test_cases)

def run_test_cases(test_cases_path, timeout=60):
    """Run test cases (Python, C#, or Jest) and return structured test report with readable summary."""
    try:
        from datetime import datetime
        import os, re, json, sys, subprocess, shutil
        from pathlib import Path
        
        test_cases_path = Path(test_cases_path)
        framework = None
        report = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "framework": None,
            "path": str(test_cases_path),
            "summary": {},
            "details": [],
            "raw_output": "",
        }

        # --- 1️⃣ Detect & Run Tests ---
        if os.path.isfile(test_cases_path):
            ext = test_cases_path.suffix.lower()
            if ext == ".py":
                framework = "pytest"
                cmd = [sys.executable, "-m", "pytest", str(test_cases_path), "-v", "--tb=short"]
            elif ext in (".cs", ".csproj"):
                framework = "dotnet"
                cmd = ["dotnet", "test", str(test_cases_path), "--verbosity", "normal"]
            elif ext in (".js", ".ts"):
                framework = "jest"
                cmd = ["npx", "jest", str(test_cases_path), "--verbose", "--json"]
            else:
                return {"error": f"Unsupported file type: {ext}"}

            cwd = os.path.dirname(test_cases_path)
            print(f"Running {framework} tests for file: {test_cases_path}")
            
        elif os.path.isdir(test_cases_path):
            files = os.listdir(test_cases_path)
            if any(f.endswith(".py") for f in files):
                framework = "pytest"
                cmd = [sys.executable, "-m", "pytest", str(test_cases_path), "-v", "--tb=short"]
                cwd = str(test_cases_path)
            elif any(f.endswith(".csproj") for f in files):
                framework = "dotnet"
                cmd = ["dotnet", "test", "--verbosity", "normal"]
                cwd = str(test_cases_path)
            elif any(f.endswith((".js", ".ts")) for f in files) or \
                 os.path.exists(test_cases_path / "package.json") or \
                 os.path.exists(test_cases_path / "jest.config.js"):
                framework = "jest"
                cmd = [
                    "npx.cmd", "jest",
                    str(test_cases_path),
                    "--verbose", "--json", "--detectOpenHandles"
                ]
                cwd = str(test_cases_path)
            else:
                return {"error": "No supported test files found."}

            print(f"Running {framework} tests in directory: {test_cases_path}")
        else:
            return {"error": f"Path not found: {test_cases_path}"}

        # Execute the test command
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            cwd=cwd,
            shell=False,  # Changed to False for better security
            encoding="utf-8",
            errors="replace"
        )
        
        output_lines = []
        for line in iter(process.stdout.readline, ''):
            sys.stdout.write(line)
            sys.stdout.flush()
            output_lines.append(line)
        
        process.stdout.close()
        return_code = process.wait()
        
        result = type('Result', (), {})()
        result.stdout = ''.join(output_lines)
        result.stderr = ""
        result.returncode = return_code

        report["framework"] = framework
        report["raw_output"] = result.stdout + "\n" + result.stderr

        # --- 2️⃣ Parse Results ---
        if framework == "pytest":
            details = re.findall(r"(\w+::[\w\[\]\-]+)\s+(PASSED|FAILED)", result.stdout)
            passed = sum(1 for _, s in details if s == "PASSED")
            failed = sum(1 for _, s in details if s == "FAILED")
            total = passed + failed
            report["summary"] = {"total": total, "passed": passed, "failed": failed}
            report["details"] = [{"test_name": t, "status": s, "error": None if s == "PASSED" else "See logs"} for t, s in details]

        elif framework == "dotnet":
            match = re.search(r"Total tests:\s*(\d+).*?Passed:\s*(\d+).*?Failed:\s*(\d+)", result.stdout, re.DOTALL)
            total, passed, failed = map(int, match.groups()) if match else (0, 0, 0)
            report["summary"] = {"total": total, "passed": passed, "failed": failed}
            report["details"] = [{"test_name": m, "status": "Failed" if "Failed" in m else "Passed", "error": None} for m in result.stdout.splitlines() if "Passed" in m or "Failed" in m]

        elif framework == "jest":
            # Fix: Convert test_cases_path to string before joining
            jest_json_path = os.path.join(str(test_cases_path), "jest_report.json")
            if os.path.exists(jest_json_path):
                with open(jest_json_path, "r", encoding="utf-8") as jf:
                    jest_data = json.load(jf)
                total = jest_data.get("numTotalTests", 0)
                passed = jest_data.get("numPassedTests", 0)
                failed = jest_data.get("numFailedTests", 0)
                report["summary"] = {"total": total, "passed": passed, "failed": failed}

                details = []
                for test_suite in jest_data.get("testResults", []):
                    for assertion in test_suite.get("assertionResults", []):
                        details.append({
                            "test_name": assertion.get("fullName"),
                            "status": "PASSED" if assertion.get("status") == "passed" else "FAILED",
                            "error": None if assertion.get("status") == "passed" else assertion.get("failureMessages", ["Unknown Error"])[0],
                        })
                report["details"] = details
            else:
                # Fallback to regex parsing if no JSON report
                passed = len(re.findall(r"✓ PASS", result.stdout))
                failed = len(re.findall(r"✕ FAIL", result.stdout))
                total = passed + failed
                report["summary"] = {"total": total, "passed": passed, "failed": failed}
                
                # Try to extract test names from output
                test_details = []
                test_pattern = r"(✓|✕)\s+(.+?)(?=\n|$)"
                matches = re.findall(test_pattern, result.stdout)
                for status_char, test_name in matches:
                    status = "PASSED" if status_char == "✓" else "FAILED"
                    test_details.append({
                        "test_name": test_name.strip(),
                        "status": status,
                        "error": None if status == "PASSED" else "See logs"
                    })
                report["details"] = test_details

        # --- 3️⃣ Print formatted summary ---
        #print("\n" + "="*50)
        #print(f"🧪 Test Summary ({framework.upper()})")
        #print("="*50)
        #print(f"Total: {report['summary']['total']} | Passed: {report['summary']['passed']} | Failed: {report['summary']['failed']}")
        #print("="*50)
        #
        #for d in report["details"]:
        #    print(f"TestcaseName: {d.get('test_name')}")
        #    print(f"Status: {d.get('status')}")
        #    if d.get('error'):
        #        print(f"Error: {d.get('error')}")
        #    print("-"*50)

        report["return_code"] = result.returncode
        
        # --- 4️⃣ Check for failures and fix iteratively ---
        max_attempts = 3
        attempt = 1
        print(report["summary"]["failed"])
        while attempt <= max_attempts:
            print(f"\n🔄 Attempt {attempt}/{max_attempts} to fix test failures...")
            
            # Check if required helper functions exist
            try:
                
                project_structure = analyze_folder_structure(folder_path, programming_language)
                parsed = (
                    json.loads(project_structure)
                    if isinstance(project_structure, str)
                    else project_structure
                )
                
                # Identify Error & Suspect Files using LLM
                error_test_failures = identify_error_file_prompt(
                    report["raw_output"], None, project_structure, programming_language)
                
                identified_error_files = load_model(error_test_failures)
                
                parsed = (
                    json.loads(identified_error_files)
                    if isinstance(identified_error_files, str)
                    else identified_error_files
                )

                # Extract file location and read code
                file_location = os.path.join(test_cases_path, parsed["Most Highly Suspicious File"]["File Location"])
                if not os.path.exists(file_location):
                    print(f"❌ Suspected file not found: {file_location}")
                    break
                    
                with open(file_location, "r", encoding="utf-8") as f:
                    code = f.read()

                # Solve error using LLM
                solve_error_prompt = solve_error(
                    report["raw_output"], code, programming_language
                )
                report_solution = load_model(solve_error_prompt)
                report_solution = json.loads(report_solution)
                
                correction = report_solution.get("Correction", {})
                #file_path = correction.get("File")
                corrected_code = correction.get("Corrected_Code_Snippet")
                
                # Validate and apply correction
                if not file_location or not corrected_code:
                    print("❌ Missing file path or corrected code snippet.")
                    break
                
                if not os.path.exists(file_location):
                    print(f"❌ The file '{file_location}' does not exist.")
                    break
                
                # --- Run any required terminal commands before applying fix ---
                terminal_command = correction.get("terminal_code_to_run")
                if terminal_command:
                    print(f"\n💻 Running terminal command before applying code fix:\n> {terminal_command}")
                    try:
                        terminal_process = subprocess.Popen(
                            terminal_command,
                            shell=True,
                            cwd=os.path.dirname(file_location),
                            stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT,
                            text=True,
                            encoding="utf-8",
                            errors="replace"
                        )
                        term_out, _ = terminal_process.communicate(timeout=timeout)
                        print(f"📜 Terminal Output:\n{term_out}")
                        if terminal_process.returncode != 0:
                            print(f"⚠️ Command exited with code {terminal_process.returncode}")
                    except Exception as e:
                        print(f"❌ Error executing terminal command: {e}")

                # --- Backup and write corrected code ---
                backup_path = file_location + f".bak{attempt}"
                shutil.copy(file_location, backup_path)
                print(f"🗂️ Backup created: {backup_path}")

                with open(file_location, "w", encoding="utf-8") as f:
                    f.write(corrected_code.strip() + "\n")
                print(f"✅ File updated successfully: {file_location}")
                
            except Exception as e:
                print(f"❌ Error during auto-fix attempt: {e}")
                break
            
            # Run tests again with updated code
            print(f"\n🔄 Running tests again after correction (Attempt {attempt})...")
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                cwd=cwd,
                shell=False,
                encoding="utf-8",
                errors="replace"
            )
            
            output_lines = []
            for line in iter(process.stdout.readline, ''):
                sys.stdout.write(line)
                sys.stdout.flush()
                output_lines.append(line)
            
            process.stdout.close()
            return_code = process.wait()
            
            # Update report with new results
            result.stdout = ''.join(output_lines)
            report["raw_output"] = result.stdout
            report["return_code"] = return_code
            
            # Re-parse results
            if framework == "pytest":
                details = re.findall(r"(\w+::[\w\[\]\-]+)\s+(PASSED|FAILED)", result.stdout)
                passed = sum(1 for _, s in details if s == "PASSED")
                failed = sum(1 for _, s in details if s == "FAILED")
                total = passed + failed
                report["summary"] = {"total": total, "passed": passed, "failed": failed}
                report["details"] = [{"test_name": t, "status": s, "error": None if s == "PASSED" else "See logs"} for t, s in details]

            elif framework == "dotnet":
                match = re.search(r"Total tests:\s*(\d+).*?Passed:\s*(\d+).*?Failed:\s*(\d+)", result.stdout, re.DOTALL)
                total, passed, failed = map(int, match.groups()) if match else (0, 0, 0)
                report["summary"] = {"total": total, "passed": passed, "failed": failed}
                report["details"] = [{"test_name": m, "status": "Failed" if "Failed" in m else "Passed", "error": None} for m in result.stdout.splitlines() if "Passed" in m or "Failed" in m]

            elif framework == "jest":
                # Try JSON first, then fallback
                jest_json_path = os.path.join(str(test_cases_path), "jest_report.json")
                if os.path.exists(jest_json_path):
                    with open(jest_json_path, "r", encoding="utf-8") as jf:
                        jest_data = json.load(jf)
                    total = jest_data.get("numTotalTests", 0)
                    passed = jest_data.get("numPassedTests", 0)
                    failed = jest_data.get("numFailedTests", 0)
                    report["summary"] = {"total": total, "passed": passed, "failed": failed}
                    
                    details = []
                    for test_suite in jest_data.get("testResults", []):
                        for assertion in test_suite.get("assertionResults", []):
                            details.append({
                                "test_name": assertion.get("fullName"),
                                "status": "PASSED" if assertion.get("status") == "passed" else "FAILED",
                                "error": None if assertion.get("status") == "passed" else assertion.get("failureMessages", ["Unknown Error"])[0],
                            })
                    report["details"] = details
                else:
                    # Fallback parsing
                    passed = len(re.findall(r"✓ PASS", result.stdout))
                    failed = len(re.findall(r"✕ FAIL", result.stdout))
                    total = passed + failed
                    report["summary"] = {"total": total, "passed": passed, "failed": failed}
                    report["details"] = [{"test_name": f"Test {i+1}", "status": "FAILED", "error": "See logs"} for i in range(failed)] + \
                                       [{"test_name": f"Test {i+1}", "status": "PASSED", "error": None} for i in range(passed)]

            # Print updated summary
            #print("\n" + "="*50)
            #print(f"🧪 Updated Test Summary After Fix (Attempt {attempt})")
            #print("="*50)
            #print(f"Total: {report['summary']['total']} | Passed: {report['summary']['passed']} | Failed: {report['summary']['failed']}")
            #print("="*50)
            #
            #for d in report["details"]:
            #    print(f"TestcaseName: {d.get('test_name')}")
            #    print(f"Status: {d.get('status')}")
            #    if d.get('error'):
            #        print(f"Error: {d.get('error')}")
            #    print("-"*50)

            attempt += 1

        return report

    except Exception as e:
        return {"error": f"Error running test cases: {e}"}
   
def identify_suspect_files(folder_path, test_cases_path, error_test_failures, programming_language):
    """Identify suspect files based on test failures and errors"""
   
    # Get folder structure
    print("Analyzing folder structure...")
    folder_structure = get_folder_structure(folder_path)
    
    # Load test cases
    print("Loading test cases...")
    test_cases = load_test_cases(test_cases_path)
    
    # Create the identification prompt
    prompt = identify_error_file_prompt(
        error_test_failures=error_test_failures,
        test_cases=test_cases,
        project_structure=folder_structure,
        programming_language=programming_language
    )
   
    # Get analysis from the model
    print("Analyzing test failures to identify suspect files...")
    response = load_model(prompt)
   
    try:
        # Parse the JSON response
        suspect_files_data = json.loads(response)
        return suspect_files_data      
    except json.JSONDecodeError as e:
        print(f"Error parsing JSON response: {e}")
        print(f"Raw response: {response}")
        return {"error": "Failed to parse response", "raw_response": response}

import os
from tqdm import tqdm
test_cases_path = r"D:\Bug_Fixing_Tool\LP%20Analysis-Gen%20AI-Backend"
#solution = run_test_cases(test_cases_path)
#print(solution)

#try:
#                error = """
#login.component.ts:88 
# Login failed: TypeError: Cannot read properties of undefined (reading 'role')
#    at LoginComponent.onSubmit (login.component.ts:84:72)
#    at LoginComponent_Template_form_ngSubmit_8_listener (login.component.html:9:53)
#onSubmit	@	login.component.ts:88
#LoginComponent_Template_form_ngSubmit_8_listener"""
#                project_structure = analyze_folder_structure(folder_path, programming_language)
#                parsed = (
#                    json.loads(project_structure)
#                    if isinstance(project_structure, str)
#                    else project_structure
#                )
#                
#                # Identify Error & Suspect Files using LLM
#                error_test_failures = identify_error_file_prompt(
#                    error, None, project_structure, programming_language)
#                
#                identified_error_files = load_model(error_test_failures)
#                
#                parsed = (
#                    json.loads(identified_error_files)
#                    if isinstance(identified_error_files, str)
#                    else identified_error_files
#                )
#
#                # Extract file location and read code
#                file_location = os.path.join(test_cases_path, parsed["Most Highly Suspicious File"]["File Location"])
#                if not os.path.exists(file_location):
#                    print(f"❌ Suspected file not found: {file_location}")
#                    
#                    
#                with open(file_location, "r", encoding="utf-8") as f:
#                    code = f.read()
#
#                # Solve error using LLM
#                solve_error_prompt = solve_error(
#                    error, identified_error_files,code, programming_language
#                )
#                report_solution = load_model(solve_error_prompt)
#                report_solution = json.loads(report_solution)
#                
#                correction = report_solution.get("Correction", {})
#                #file_path = correction.get("File")
#                corrected_code = correction.get("Corrected_Code_Snippet")
#                
#                # Validate and apply correction
#                if not file_location or not corrected_code:
#                    print("❌ Missing file path or corrected code snippet.")
#                    
#                
#                if not os.path.exists(file_location):
#                    print(f"❌ The file '{file_location}' does not exist.")
#                    
#                
#                # --- Run any required terminal commands before applying fix ---
#                terminal_command = correction.get("terminal_code_to_run")
#                if terminal_command:
#                    print(f"\n💻 Running terminal command before applying code fix:\n> {terminal_command}")
#                    try:
#                        terminal_process = subprocess.Popen(
#                            terminal_command,
#                            shell=True,
#                            cwd=os.path.dirname(file_location),
#                            stdout=subprocess.PIPE,
#                            stderr=subprocess.STDOUT,
#                            text=True,
#                            encoding="utf-8",
#                            errors="replace"
#                        )
#                        term_out, _ = terminal_process.communicate(timeout=10)
#                        print(f"📜 Terminal Output:\n{term_out}")
#                        if terminal_process.returncode != 0:
#                            print(f"⚠️ Command exited with code {terminal_process.returncode}")
#                    except Exception as e:
#                        print(f"❌ Error executing terminal command: {e}")
#
#                # --- Backup and write corrected code ---
#                backup_path = file_location + f".bak{1}"
#                shutil.copy(file_location, backup_path)
#                print(f"🗂️ Backup created: {backup_path}")
#
#                with open(file_location, "w", encoding="utf-8") as f:
#                    f.write(corrected_code.strip() + "\n")
#                print(f"✅ File updated successfully: {file_location}")
#                
#except Exception as e:
#    print(f"❌ Error during auto-fix attempt: {e}")
    
