import json
import os
import sys
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List

from model_config import *
from prompt import *
from test_frontend import AdvancedLLMFrontendTester, TestCase

class FolderAnalyzer:
    def get_folder_structure(self, folder_path: str, target_files: list = None) -> str:
        """
        Build a string representation of the folder structure.
        If target_files is provided, include only those files and their parent directories.
        """
        print(f"=== get_folder_structure called ===")
        print(f"Folder path: {folder_path}")
        print(f"Target files: {target_files}")
        print(f"Target files type: {type(target_files)}")

        structure = []

        # Ensure target_files is a list
        if target_files and isinstance(target_files, str):
            target_files = [f.strip() for f in target_files.split('\n') if f.strip()]

        target_files = [os.path.normpath(f) for f in target_files] if target_files else None

        try:
            for root, dirs, files in os.walk(folder_path):
                rel_root = os.path.relpath(root, folder_path)

                if target_files:
                    filtered_files = [
                        f for f in files
                        if os.path.normpath(os.path.join(rel_root, f)) in target_files
                    ]
                    if not filtered_files and not any(
                        tf.startswith(rel_root + os.sep) for tf in target_files
                    ):
                        continue
                else:
                    filtered_files = files

                level = rel_root.count(os.sep)
                indent = ' ' * 2 * level
                structure.append(f"{indent}{os.path.basename(root)}/")
                sub_indent = ' ' * 2 * (level + 1)

                for file in filtered_files:
                    structure.append(f"{sub_indent}{file}")

            result = '\n'.join(structure)
            print(f"Generated structure with {len(structure)} lines")
            return result

        except Exception as e:
            print(f"Error in get_folder_structure: {str(e)}")
            return f"Error generating structure: {str(e)}"

    def analyze_folder_structure(
        self,
        folder_path: str,
        programming_language: str,
        target_files: List[str] = None
    ) -> Dict[str, Any]:
        """
        Analyze folder structure using LLM.
        If target_files is provided, analyze only that subset of files.
        """
        folder_structure = self.get_folder_structure(folder_path, target_files)
        prompt = analyse_folder_structure_prompt(folder_structure, programming_language)
        response = load_model(prompt)

        try:
            return json.loads(response) if isinstance(response, str) else response
        except json.JSONDecodeError:
            print("Warning: Could not parse folder structure analysis")
            return {"error": "Failed to parse", "raw": response}

class AdvancedErrorLocator:
    def __init__(self):
        self.confidence_threshold = 0.8
        self.verification_steps = 3
    
    def identify_problematic_file_with_certainty(
        self,
        error_message: str,
        project_path: str,
        programming_language: str,
        target_files: List[str] = None,
        test_case: TestCase = None,
        verification_data: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Multi-stage approach to identify problematic files with high confidence
        """
        print(f"\n🎯 STAGE 1: Initial File Identification")
        
        # Stage 1: Initial identification
        initial_result = self._initial_file_identification(
            error_message, project_path, programming_language,target_files, test_case
        )
        
        #print(f"\n🎯 STAGE 2: Cross-Verification")
        ## Stage 2: Cross-verification with multiple methods
        #verified_result = self._cross_verify_identification(
        #    initial_result, error_message, project_path, programming_language, verification_data
        #)
        #
        #print(f"\n🎯 STAGE 3: Final Validation")
        ## Stage 3: Final validation
        #final_result = self._final_validation(
        #    verified_result, error_message, project_path
        #)
        
        return initial_result
    
    def _initial_file_identification(
        self,
        error_message: str,
        project_path: str,
        programming_language: str,
        target_files: List[str] = None,
        test_case: TestCase = None
    ) -> Dict[str, Any]:
        """Initial file identification using multiple LLM prompts"""
        
        analyzer = FolderAnalyzer()
        project_structure = analyzer.analyze_folder_structure(
            folder_path=project_path,
            programming_language=programming_language,
            target_files=target_files
        )
        
        # Use multiple specialized prompts for better accuracy
        prompts = [
            self._create_error_analysis_prompt(error_message, project_structure, programming_language, "comprehensive"),
            self._create_error_analysis_prompt(error_message, project_structure, programming_language, "symptom_based"),
            self._create_error_analysis_prompt(error_message, project_structure, programming_language, "pattern_based")
        ]
        
        results = []
        for i, prompt in enumerate(prompts):
            print(f"  Running analysis {i+1}/3...")
            response = load_model(prompt)
            try:
                result = json.loads(response) if isinstance(response, str) else response
                results.append(result)
            except json.JSONDecodeError:
                continue
        
        return self._consolidate_initial_results(results, error_message)
    
    def _create_error_analysis_prompt(self, error_message: str, project_structure: str, 
                                    programming_language: str, analysis_type: str) -> str:
        """Create specialized prompts for different analysis types"""
        
        if analysis_type == "comprehensive":
            return f"""
            COMPREHENSIVE ERROR ANALYSIS - Identify the EXACT file causing this issue:

            ERROR: {error_message}
            
            PROJECT STRUCTURE:
            {project_structure}
            
            Analyze this error systematically:
            1. Look for files that handle the specific functionality mentioned in the error
            2. Identify files that contain related business logic
            3. Check for files with similar error patterns
            4. Consider the programming language: {programming_language}
            
            Return JSON with:
            {{
                "primary_suspect": {{
                    "file": "exact_file_path",
                    "confidence": 0.0-1.0,
                    "reasoning": "detailed explanation",
                    "error_pattern_match": "how this file matches the error"
                }},
                "secondary_suspects": [
                    {{
                        "file": "file_path", 
                        "confidence": 0.0-1.0,
                        "reasoning": "explanation"
                    }}
                ],
                "analysis_method": "comprehensive"
            }}
            """
        
        elif analysis_type == "symptom_based":
            return f"""
            SYMPTOM-BASED ERROR ANALYSIS - Match error symptoms to likely files:

            ERROR SYMPTOMS: {error_message}
            PROJECT: {project_structure}
            
            Map these symptoms to potential files:
            - Authentication errors → auth/ login/ user/ files
            - Database errors → model/ schema/ database/ files  
            - UI errors → component/ page/ view/ files
            - API errors → service/ api/ route/ controller files
            
            Return JSON with symptom-based analysis:
            {{
                "symptom_analysis": {{
                    "error_type": "auth|db|ui|api|business_logic",
                    "likely_files": ["file1", "file2", "file3"],
                    "primary_suspect": {{
                        "file": "exact_file_path",
                        "confidence": 0.0-1.0,
                        "symptom_match": "how symptoms match this file"
                    }}
                }}
            }}
            """
        
        else:  # pattern_based
            return f"""
            PATTERN-BASED ERROR ANALYSIS - Identify files with similar error patterns:

            ERROR: {error_message}
            PROJECT: {project_structure}
            
            Look for:
            - Files that import/use components mentioned in stack traces
            - Files with similar function/method names
            - Files in directories related to the error context
            - Configuration files that might affect this behavior
            - Most likely files can be 1 or more
            
            Return JSON:
            {{
                "pattern_analysis": {{
                    "detected_patterns": ["list", "of", "patterns"],
                    "files_matching_patterns": [
                        {{
                            "file": "path",
                            "pattern_matches": ["pattern1", "pattern2"],
                            "confidence": 0.0-1.0
                        }}
                    ],
                    "most_likely_file": {{
                        "file": "exact_path",
                        "total_pattern_matches": 3,
                        "confidence": 0.0-1.0
                    }}
                }}
            }}
            """
    
    def _consolidate_initial_results(self, results: List[Dict], error_message: str) -> Dict[str, Any]:
        """Consolidate results from multiple analysis methods"""
        
        all_suspects = {}
        
        for result in results:
            # Extract primary suspects from different result formats
            suspects = []
            
            if "primary_suspect" in result:
                suspects.append(result["primary_suspect"])
            
            if "symptom_analysis" in result and "primary_suspect" in result["symptom_analysis"]:
                suspects.append(result["symptom_analysis"]["primary_suspect"])
            
            if "pattern_analysis" in result and "most_likely_file" in result["pattern_analysis"]:
                suspects.append(result["pattern_analysis"]["most_likely_file"])
            
            if "secondary_suspects" in result:
                suspects.extend(result["secondary_suspects"])
            
            # Aggregate confidence scores
            for suspect in suspects:
                file_path = suspect.get("file")
                if file_path and file_path != "Unknown":
                    if file_path not in all_suspects:
                        all_suspects[file_path] = {
                            "file": file_path,
                            "confidence_sum": 0,
                            "confidence_count": 0,
                            "reasonings": [],
                            "sources": []
                        }
                    
                    all_suspects[file_path]["confidence_sum"] += suspect.get("confidence", 0)
                    all_suspects[file_path]["confidence_count"] += 1
                    all_suspects[file_path]["reasonings"].append(suspect.get("reasoning", ""))
                    all_suspects[file_path]["sources"].append(suspect.get("analysis_method", "unknown"))
        
        # Calculate average confidence and rank
        ranked_suspects = []
        for file_path, data in all_suspects.items():
            avg_confidence = data["confidence_sum"] / data["confidence_count"]
            ranked_suspects.append({
                "file": file_path,
                "confidence": avg_confidence,
                "reasoning": " | ".join(data["reasonings"][:3]),  # Top 3 reasonings
                "verification_count": data["confidence_count"],
                "sources": list(set(data["sources"]))
            })
        
        # Sort by confidence
        ranked_suspects.sort(key=lambda x: x["confidence"], reverse=True)
        
        return {
            "ranked_suspects": ranked_suspects,
            "primary_suspect": ranked_suspects[0] if ranked_suspects else None,
            "analysis_quality": f"{len(results)}/3 analyses successful"
        }
    
    def _cross_verify_identification(
        self,
        initial_result: Dict[str, Any],
        error_message: str,
        project_path: str,
        programming_language: str,
        verification_data: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Verify identification using multiple methods"""
        
        primary_suspect = initial_result.get("primary_suspect")
        if not primary_suspect:
            return initial_result
        
        verification_methods = [
            self._verify_with_code_analysis,
            self._verify_with_error_patterns,
            self._verify_with_business_logic,
            self._verify_with_file_dependencies
        ]
        
        verification_results = []
        for method in verification_methods:
            try:
                result = method(primary_suspect["file"], error_message, project_path, programming_language, verification_data)
                verification_results.append(result)
            except Exception as e:
                print(f"  Verification method failed: {e}")
                continue
        
        # Update confidence based on verification
        verified_confidence = self._calculate_verified_confidence(
            primary_suspect["confidence"], verification_results
        )
        
        primary_suspect["verified_confidence"] = verified_confidence
        primary_suspect["verification_results"] = verification_results
        primary_suspect["is_high_confidence"] = verified_confidence >= self.confidence_threshold
        
        return initial_result
    
    def _verify_with_code_analysis(self, file_path: str, error_message: str, 
                                 project_path: str, programming_language: str,
                                 verification_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Verify by analyzing the actual code in the suspect file"""
        
        full_path = os.path.join(project_path, file_path)
        if not os.path.exists(full_path):
            return {"method": "code_analysis", "status": "file_not_found", "confidence_impact": -0.3}
        
        with open(full_path, 'r', encoding='utf-8') as f:
            code_content = f.read()
        
        # Analyze code for error patterns
        error_indicators = self._scan_code_for_error_indicators(code_content, error_message, programming_language)
        
        return {
            "method": "code_analysis",
            "status": "analyzed",
            "error_indicators_found": len(error_indicators),
            "indicators": error_indicators[:3],  # Top 3 indicators
            "confidence_impact": min(0.1 * len(error_indicators), 0.3)  # Max 0.3 boost
        }
    
    def _scan_code_for_error_indicators(self, code: str, error_message: str, language: str) -> List[str]:
        """Scan code for patterns that match the error"""
        indicators = []
        error_lower = error_message.lower()
        
        # Language-specific pattern matching
        if language.lower() in ['python', 'py']:
            if "import" in code and any(keyword in error_lower for keyword in ['module', 'import']):
                indicators.append("Import-related code found")
            
            if "def " in code and any(keyword in error_lower for keyword in ['function', 'method']):
                indicators.append("Function definitions found")
                
            if "class " in code and "attribute" in error_lower:
                indicators.append("Class definitions found")
        
        elif language.lower() in ['typescript', 'javascript', 'angular']:
            if "import" in code and any(keyword in error_lower for keyword in ['module', 'import']):
                indicators.append("Import statements found")
            
            if "function" in code or "=>" in code:
                indicators.append("Function definitions found")
            
            if "class " in code or "@Component" in code:
                indicators.append("Component/class definitions found")
        
        # General patterns
        if any(keyword in error_lower for keyword in ['login', 'auth', 'authenticate']):
            if any(keyword in code.lower() for keyword in ['password', 'username', 'login', 'auth']):
                indicators.append("Authentication-related code found")
        
        if any(keyword in error_lower for keyword in ['database', 'query', 'sql']):
            if any(keyword in code.lower() for keyword in ['select', 'insert', 'update', 'query', 'database']):
                indicators.append("Database-related code found")
        
        return indicators
    
    def _verify_with_error_patterns(self, file_path: str, error_message: str, 
                                  project_path: str, programming_language: str,
                                  verification_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Verify by matching error patterns with file purpose"""
        
        # Extract error type from message
        error_type = self._classify_error_type(error_message)
        file_purpose = self._classify_file_purpose(file_path)
        
        match_score = self._calculate_error_file_match(error_type, file_purpose)
        
        return {
            "method": "error_pattern_matching",
            "error_type": error_type,
            "file_purpose": file_purpose,
            "match_score": match_score,
            "confidence_impact": match_score * 0.2  # Max 0.2 impact
        }
    
    def _verify_with_business_logic(self, file_path: str, error_message: str, 
                                  project_path: str, programming_language: str,
                                  verification_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Use LLM to verify business logic relevance"""
        
        full_path = os.path.join(project_path, file_path)
        if not os.path.exists(full_path):
            return {"method": "business_logic", "status": "file_not_found", "confidence_impact": -0.2}
        
        with open(full_path, 'r', encoding='utf-8') as f:
            code_content = f.read()
        
        # Prepare context for LLM analysis
        context = f"""
        ERROR CONTEXT:
        {error_message}
        
        VERIFICATION DATA:
        {json.dumps(verification_data, indent=2) if verification_data else "No verification data"}
        
        FILE BEING ANALYZED:
        Path: {file_path}
        Language: {programming_language}
        
        CODE CONTENT:
        {code_content[:2000]}  # Limit code length for token efficiency
        """
        
        prompt = f"""
        Analyze if this code file contains business logic relevant to the reported error.
        
        {context}
        
        Your task:
        1. Does this file contain business logic that could cause or relate to the error?
        2. Is this file responsible for the core functionality mentioned in the error?
        3. How strongly does the business logic in this file match the error context?
        
        Respond with JSON:
        {{
            "business_logic_relevance": "high|medium|low|none",
            "reasoning": "detailed explanation of business logic connection",
            "specific_functions_found": ["list", "of", "relevant", "functions"],
            "confidence_impact": 0.0-0.3  # positive if relevant, negative if not
        }}
        """
        
        try:
            response = load_model(prompt)
            analysis = json.loads(response) if isinstance(response, str) else response
            
            # Map relevance to confidence impact
            relevance_map = {
                "high": 0.25,
                "medium": 0.15,
                "low": 0.05,
                "none": -0.1
            }
            
            impact = analysis.get("confidence_impact", 
                                relevance_map.get(analysis.get("business_logic_relevance", "none"), 0))
            
            return {
                "method": "business_logic_llm",
                "status": "analyzed",
                "relevance": analysis.get("business_logic_relevance", "unknown"),
                "reasoning": analysis.get("reasoning", "")[:200],
                "functions_found": analysis.get("specific_functions_found", []),
                "confidence_impact": impact
            }
            
        except Exception as e:
            print(f"  LLM business logic analysis failed: {e}")
            return {"method": "business_logic_llm", "status": "failed", "confidence_impact": 0}
    
    def _verify_with_file_dependencies(self, file_path: str, error_message: str, 
                                     project_path: str, programming_language: str,
                                     verification_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Use LLM to analyze file dependencies and relationships"""
        
        full_path = os.path.join(project_path, file_path)
        if not os.path.exists(full_path):
            return {"method": "dependencies", "status": "file_not_found", "confidence_impact": -0.2}
        
        with open(full_path, 'r', encoding='utf-8') as f:
            code_content = f.read()
        
        # Get import/dependency information from code
        imports = self._extract_imports(code_content, programming_language)
        
        # Analyze project structure for related files
        related_files = self._find_related_files(file_path, project_path, programming_language)
        
        context = f"""
        ERROR CONTEXT:
        {error_message}
        
        FILE BEING ANALYZED:
        Path: {file_path}
        Language: {programming_language}
        
        IMPORTS/DEPENDENCIES:
        {json.dumps(imports, indent=2)}
        
        RELATED FILES IN PROJECT:
        {json.dumps(related_files[:10], indent=2)}  # Limit to top 10
        
        CODE SNIPPET (first 1000 chars):
        {code_content[:1000]}

        VERIFICATION DATA:
        {json.dumps(verification_data, indent=2) if verification_data else "No verification data"}

        """
        
        prompt = f"""
        Analyze the dependency relationships and file connections for this potential error source.
        
        {context}
        
        Your task:
        1. How central is this file in the dependency graph for the error context?
        2. Does it import/export components/functions relevant to the error?
        3. Are there strong dependency connections to the functionality mentioned in the error?
        4. Is this file likely to be the root cause based on its dependencies?
        
        Respond with JSON:
        {{
            "dependency_centrality": "high|medium|low|isolated",
            "dependency_reasoning": "explanation of dependency relationships",
            "key_connections": ["list", "of", "important", "dependencies"],
            "root_cause_likelihood": "high|medium|low",
            "confidence_impact": 0.0-0.3
        }}
        """
        
        try:
            response = load_model(prompt)
            analysis = json.loads(response) if isinstance(response, str) else response
            
            # Map centrality to confidence impact
            centrality_map = {
                "high": 0.2,
                "medium": 0.1,
                "low": 0.0,
                "isolated": -0.15
            }
            
            impact = analysis.get("confidence_impact", 
                                centrality_map.get(analysis.get("dependency_centrality", "low"), 0))
            
            return {
                "method": "dependencies_llm",
                "status": "analyzed",
                "centrality": analysis.get("dependency_centrality", "unknown"),
                "reasoning": analysis.get("dependency_reasoning", "")[:200],
                "connections": analysis.get("key_connections", []),
                "root_cause_likelihood": analysis.get("root_cause_likelihood", "unknown"),
                "confidence_impact": impact
            }
            
        except Exception as e:
            print(f"  LLM dependency analysis failed: {e}")
            return {"method": "dependencies_llm", "status": "failed", "confidence_impact": 0}
        
    def _classify_error_type(self, error_message: str) -> str:
        """Classify the type of error"""
        error_lower = error_message.lower()
        
        if any(keyword in error_lower for keyword in ['login', 'auth', 'password', 'authenticate']):
            return 'authentication'
        elif any(keyword in error_lower for keyword in ['database', 'query', 'sql', 'table']):
            return 'database'
        elif any(keyword in error_lower for keyword in ['undefined', 'null', 'typeerror']):
            return 'javascript_runtime'
        elif any(keyword in error_lower for keyword in ['http', 'api', 'endpoint', 'network']):
            return 'api'
        elif any(keyword in error_lower for keyword in ['component', 'template', 'html', 'view']):
            return 'ui'
        else:
            return 'business_logic'
    
    def _classify_file_purpose(self, file_path: str) -> str:
        """Classify file purpose based on path and name"""
        path_lower = file_path.lower()
        
        if any(keyword in path_lower for keyword in ['auth', 'login', 'user']):
            return 'authentication'
        elif any(keyword in path_lower for keyword in ['service', 'api', 'http']):
            return 'api'
        elif any(keyword in path_lower for keyword in ['component', 'page', 'view']):
            return 'ui'
        elif any(keyword in path_lower for keyword in ['model', 'schema', 'database']):
            return 'database'
        else:
            return 'business_logic'
    
    def _calculate_error_file_match(self, error_type: str, file_purpose: str) -> float:
        """Calculate how well error type matches file purpose"""
        match_matrix = {
            'authentication': {'authentication': 1.0, 'api': 0.7, 'business_logic': 0.3, 'ui': 0.5, 'database': 0.1},
            'database': {'database': 1.0, 'business_logic': 0.6, 'api': 0.4, 'authentication': 0.2, 'ui': 0.1},
            'api': {'api': 1.0, 'authentication': 0.6, 'business_logic': 0.5, 'ui': 0.3, 'database': 0.2},
            'ui': {'ui': 1.0, 'business_logic': 0.4, 'api': 0.2, 'authentication': 0.3, 'database': 0.1},
            'business_logic': {'business_logic': 1.0, 'api': 0.6, 'ui': 0.4, 'authentication': 0.3, 'database': 0.2},
            'javascript_runtime': {'ui': 0.8, 'business_logic': 0.7, 'api': 0.5, 'authentication': 0.4, 'database': 0.2}
        }
        
        return match_matrix.get(error_type, {}).get(file_purpose, 0.1)
    
    def _final_validation(self, verified_result: Dict[str, Any], 
                         error_message: str, project_path: str) -> Dict[str, Any]:
        """Final validation before returning result"""
        
        primary_suspect = verified_result.get("primary_suspect")
        if not primary_suspect:
            return verified_result
        
        # Check if file actually exists
        full_path = os.path.join(project_path, primary_suspect["file"])
        if not os.path.exists(full_path):
            print(f"  ⚠️ Warning: Suspect file doesn't exist: {primary_suspect['file']}")
            # Try to find the file with different extensions or similar names
            corrected_path = self._find_corrected_file_path(project_path, primary_suspect["file"])
            if corrected_path:
                primary_suspect["file"] = corrected_path
                primary_suspect["path_corrected"] = True
            else:
                primary_suspect["confidence"] *= 0.5  # Halve confidence if file doesn't exist
        
        # Final confidence adjustment
        final_confidence = primary_suspect.get("verified_confidence", primary_suspect["confidence"])
        
        # Apply final validation rules
        if final_confidence >= self.confidence_threshold:
            primary_suspect["recommendation"] = "HIGH_CONFIDENCE_FIX"
        elif final_confidence >= 0.6:
            primary_suspect["recommendation"] = "MEDIUM_CONFIDENCE_FIX"
        else:
            primary_suspect["recommendation"] = "LOW_CONFIDENCE_FIX"
        
        print(f"  ✅ Final confidence: {final_confidence:.2f} - {primary_suspect['recommendation']}")
        
        return verified_result
    
    def _calculate_verified_confidence(self, initial_confidence: float, 
                                     verification_results: List[Dict]) -> float:
        """Calculate final confidence after verification"""
        
        if not verification_results:
            return initial_confidence * 0.7  # Reduce confidence if no verifications
        
        total_impact = 0
        successful_verifications = 0
        
        for result in verification_results:
            impact = result.get("confidence_impact", 0)
            total_impact += impact
            if impact > 0:
                successful_verifications += 1
        
        # Base confidence with verification boost
        verified_confidence = initial_confidence + total_impact
        
        # Bonus for multiple successful verifications
        if successful_verifications >= 2:
            verified_confidence += 0.1
        
        return min(verified_confidence, 1.0)  # Cap at 1.0
    

class IntegratedTestAndFix:
    """
    Integrated system that:
    1. Runs frontend tests
    2. Validates expected outcomes
    3. Identifies error source (frontend/backend)
    4. Solves errors automatically
    """

    def __init__(self,
                 frontend_url: str,
                 frontend_path: str,
                 backend_path: str,
                 llm_api_key: str,
                 programming_language_frontend: str = "angular + ionic",
                 programming_language_backend: str = "python",
                 backend_target_files: List[str] = None,
                 frontend_target_files: List[str] = None):
        
        self.frontend_url = frontend_url
        self.frontend_path = frontend_path
        self.backend_path = backend_path
        self.llm_api_key = llm_api_key
        self.prog_lang_frontend = programming_language_frontend
        self.prog_lang_backend = programming_language_backend
        self.error_locator = AdvancedErrorLocator()
        self.error_reports = []
        self.backend_target_files = backend_target_files if backend_target_files else []
        self.frontend_target_files = frontend_target_files if frontend_target_files else []

        # If they're strings, convert to lists
        if isinstance(self.backend_target_files, str):
            self.backend_target_files = [f.strip() for f in self.backend_target_files.split('\n') if f.strip()]
        if isinstance(self.frontend_target_files, str):
            self.frontend_target_files = [f.strip() for f in self.frontend_target_files.split('\n') if f.strip()]
        
        print(f"Initialized with frontend_target_files: {self.frontend_target_files}")
        print(f"Initialized with backend_target_files: {self.backend_target_files}")

    def identify_problematic_file(
            self,
            error_message: str,
            project_path: str,
            programming_language: str,
            target_files: List[str] = None,
            test_case: TestCase = None,
            verification_data: Dict[str, Any] = None
        ) -> Dict[str, Any]:
        """Use advanced error locator for high-accuracy file identification"""

        return self.error_locator.identify_problematic_file_with_certainty(
            error_message=error_message,
            project_path=project_path,
            programming_language=programming_language,
            target_files=target_files,
            test_case=test_case,
            verification_data=verification_data
        )
    
    def determine_error_source_from_network(self, test_result: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze network requests to determine error source"""

        # Get network requests from the test result
        network_requests = test_result.get('network_requests', [])
        steps = test_result.get('steps', [])

        print(f"🔍 Analyzing {len(network_requests)} network requests...")

        # Filter API calls (exclude static resources)
        api_requests = [
            req for req in network_requests
            if self.is_api_request(req.get('url', ''))
        ]

        print(f"📡 Found {len(api_requests)} API requests")

        if not api_requests:
            return {
                "likely_source": "frontend",
                "reasoning": "No API requests detected - frontend may not be making required API calls",
                "details": {"api_requests_count": 0, "total_requests": len(network_requests)}
            }

        # Analyze login-related API calls
        login_requests = [
            req for req in api_requests
            if any(keyword in req.get('url', '').lower() 
                   for keyword in ['login', 'auth', 'signin', 'authenticate'])
        ]

        print(f"🔐 Found {len(login_requests)} login-related API requests")

        # Check if login API was called
        if not login_requests:
            return {
                "likely_source": "frontend",
                "reasoning": "Login API was not called - frontend issue with form submission or API integration",
                "details": {"api_requests_count": len(api_requests), "login_requests": 0}
            }

        # Analyze the main login request
        main_login_request = login_requests[-1]  # Get the most recent login request

        status = main_login_request.get('status')
        method = main_login_request.get('method', '').upper()
        url = main_login_request.get('url', '')

        print(f"📊 Login request: {method} {url} -> Status: {status}")

        # Analyze response status
        if status and status >= 500:
            return {
                "likely_source": "backend",
                "reasoning": f"Server responded with {status} error - backend server issue",
                "details": {"status": status, "method": method, "url": url}
            }

        if status in (401, 403):
            return {
                "likely_source": "backend",
                "reasoning": f"Authentication failed with {status} - backend rejected credentials",
                "details": {"status": status, "method": method, "url": url}
            }

        if status in (200, 201):
            # Check response content if available
            response_body = main_login_request.get('response', '')
            if 'error' in response_body.lower() or 'invalid' in response_body.lower():
                return {
                    "likely_source": "backend",
                    "reasoning": f"Server returned success ({status}) but response contains error - backend validation issue",
                    "details": {"status": status, "method": method, "url": url, "has_errors_in_response": True}
                }
            else:
                return {
                    "likely_source": "frontend", 
                    "reasoning": f"Login API returned success ({status}) but frontend didn't handle it properly",
                    "details": {"status": status, "method": method, "url": url, "api_success": True}
                }

        # Default case
        return {
            "likely_source": "ambiguous",
            "reasoning": "Insufficient information to determine error source",
            "details": {
                "api_requests": len(api_requests),
                "login_requests": len(login_requests),
                "status": status
            }
        }

    def is_api_request(self, url: str) -> bool:
        """Check if a URL is an API request (not a static resource)"""
        if not url:
            return False

        url_lower = url.lower()

        # Exclude static resources
        static_extensions = ['.css', '.js', '.png', '.jpg', '.jpeg', '.gif', '.ico', '.woff', '.ttf', '.svg']
        if any(url_lower.endswith(ext) for ext in static_extensions):
            return False

        # Exclude common static paths
        static_paths = ['/assets/', '/static/', '/build/', '/dist/', '/vendor/']
        if any(path in url_lower for path in static_paths):
            return False

        # Include common API patterns
        api_patterns = ['/api/', '/auth/', '/login', '/graphql', '/rest/', '/v1/', '/v2/']
        if any(pattern in url_lower for pattern in api_patterns):
            return True

        # Include any non-static URL that's not from CDN
        if 'localhost' in url_lower or '127.0.0.1' in url_lower:
            return True

        return False
    
    def verify_test_outcome(self, test_result: Dict[str, Any], test_case: 'TestCase') -> Dict[str, Any]:
        """
        Verify if the actual test outcome matches the expected outcome.
        Returns verification result with detected issues.
        """
        print("\n" + "="*70)
        print("VERIFYING TEST OUTCOME")
        print("="*70)

        expected_outcome = test_case.expected_outcome.lower()
        test_status = test_result.get('status', 'UNKNOWN')

        steps_data = test_result.get('steps', [])
        final_step = steps_data[-1] if steps_data else {}
        final_url = final_step.get('url', '')
        final_page_content = final_step.get('page_content', '')

        # Convert ConsoleError objects to dictionaries for JSON serialization
        console_errors = test_result.get('console_errors', [])
        console_errors_dict = []
        for error in console_errors:
            if hasattr(error, '__dict__'):
                console_errors_dict.append(error.__dict__)
            else:
                console_errors_dict.append(error)

        # 🔹 First, use deterministic logic to infer source
        auto_source = self.determine_error_source_from_network(test_result)
        print(auto_source)
        likely_source = auto_source["likely_source"]

        verification_prompt = f"""
    You are a QA verification expert. Analyze if the test execution matches the expected outcome.

    TEST CASE:
    Name: {test_case.name}
    Description: {test_case.description}
    Expected Outcome: {expected_outcome}

    ACTUAL EXECUTION RESULT:
    Test Status: {test_status}
    Final URL: {final_url}
    Final Page Content Summary: {final_page_content[:500]}
    Console Errors Count: {len(console_errors_dict)}
    Console Errors: {json.dumps(console_errors_dict, indent=2)}

    Network-based Source Inference:
    Likely Source: {likely_source}
    Reason: {auto_source["reasoning"]}

    ANALYSIS REQUIRED:
    1. Does the actual outcome match the expected outcome?
    2. If expected_outcome is "error":
       - Should there be error messages visible on the page?
       - Should the user remain on the login page?
       - Should there be console errors?
       - Did the login succeed when it should have failed?
    3. If there's a mismatch, what is the nature of the bug?
    4. Based on both reasoning and test data, confirm final likely source.

    Provide your analysis in JSON format:
    {{
        "outcome_matches": true/false,
        "mismatch_detected": true/false,
        "mismatch_description": "detailed description",
        "bug_type": "unexpected_success|missing_error_handling|validation_issue|authentication_issue|none",
        "severity": "critical|high|medium|low|none",
        "expected_behavior": "what should have happened",
        "actual_behavior": "what actually happened",
        "likely_source": "frontend|backend|both|unclear",
        "reasoning": "detailed reasoning for your analysis",
        "should_fix": true/false
    }}
    """

        response = load_model(verification_prompt)
        try:
            verification = json.loads(response) if isinstance(response, str) else response
        except json.JSONDecodeError:
            verification = {
                "outcome_matches": False,
                "mismatch_detected": True,
                "bug_type": "verification_error",
                "severity": "high",
                "should_fix": True,
                "error": "Failed to parse verification",
                "raw": response
            }

        # 🔹 If LLM result doesn't specify likely_source, fall back to deterministic
        if verification.get("likely_source") in [None, "unclear"]:
            verification["likely_source"] = likely_source
            verification["reasoning"] = (
                verification.get("reasoning", "") +
                f"\n[Auto Detection]: {auto_source['reasoning']}"
            )

        print(f"\n📋 Verification Results:")
        print(f"  Likely Source: {verification.get('likely_source', 'Unknown').upper()}")
        print(f"  Bug Type: {verification.get('bug_type', 'Unknown')}")
        print(f"  Severity: {verification.get('severity', 'Unknown')}")
        print(f"  Outcome Matches: {verification.get('outcome_matches', 'Unknown')}")

        return verification

    def identify_error_source(self, error_data: Dict[str, Any]) -> Dict[str, Any]:
        """Use deterministic logic first, then LLM fallback."""
        print("\n" + "="*50)
        print("IDENTIFYING ERROR SOURCE (Frontend/Backend)")
        print("="*50)

        # Try deterministic network analysis if test-like data present
        if "test_result" in error_data:
            net_analysis = self.determine_error_source_from_network(error_data["test_result"])
            if net_analysis["likely_source"] != "ambiguous":
                print(f"🧭 Determined by network analysis: {net_analysis['likely_source'].upper()}")
                return {"summary": {"primary_overall_source": net_analysis["likely_source"],
                                    "reasoning": net_analysis["reasoning"],
                                    "confidence": "high"}}

        # Otherwise use LLM fallback
        prompt = analyze_error_source_with_llm(error_data)
        response = load_model(prompt)
        try:
            return json.loads(response) if isinstance(response, str) else response
        except json.JSONDecodeError:
            return {"error": "Failed to parse", "raw": response}

    #def identify_problematic_file(self,
    #                              error_message: str,
    #                              project_path: str,
    #                              programming_language: str,
    #                              target_files: List[str] = None) -> Dict[str, Any]:
    #    """Identify the specific file causing the error"""
    #    print(f"\nAnalyzing project structure at: {project_path}")
#
    #    analyzer = FolderAnalyzer()
#
    #    project_structure = analyzer.analyze_folder_structure(
    #        folder_path=project_path,
    #        programming_language=programming_language,
    #        target_files=target_files
    #    )
#
    #    prompt = identify_error_file_prompt(
    #        error_test_failures=error_message,
    #        test_cases=None,
    #        project_structure=json.dumps(project_structure, indent=2),
    #        programming_language=programming_language
    #    )
#
    #    response = load_model(prompt)
#
    #    try:
    #        identified = json.loads(response) if isinstance(response, str) else response
#
    #        suspect_file = identified.get('Most Highly Suspicious File', {})
    #        file_name = suspect_file.get('File', 'Unknown')
    #        file_location = suspect_file.get('File Location', 'Unknown')
#
    #        print(f"\nSuspect File Identified:")
    #        print(f"  File: {file_name}")
    #        print(f"  Location: {file_location}")
    #        print(f"  Reason: {suspect_file.get('Reason for Suspicion', 'N/A')[:100]}...")
#
    #        return identified
#
    #    except json.JSONDecodeError as e:
    #        print(f"Error parsing suspect file response: {e}")
    #        return {"error": "Failed to parse", "raw": response}

    def solve_and_fix_error(self,
                       error_message: str,
                       suspect_file_info: Dict[str, Any],
                       project_path: str,
                       programming_language: str,
                       test_steps: List[Dict[str, Any]] = None,
                       verification_data: Dict[str, Any] = None,
                       max_attempts: int = 3) -> Dict[str, Any]:
        """Solve the error by checking and potentially fixing multiple suspect files"""
        print("\n" + "="*50)
        print("SOLVING ERROR")
        print("="*50)

        # Extract all likely files from different possible structures
        likely_files = self._extract_likely_files(suspect_file_info)

        if not likely_files:
            return {"success": False, "error": "No suspect files identified"}

        print(f"🔍 Found {len(likely_files)} suspect file(s) to analyze:")
        for i, file_info in enumerate(likely_files, 1):
            print(f"  {i}. {file_info['file_path']} (confidence: {file_info.get('confidence', 'N/A')})")

        results = []
        fixed_files = []

        # Analyze and potentially fix each file
        for file_info in likely_files:
            file_result = self._analyze_and_fix_single_file(
                file_info, error_message, project_path, programming_language,test_steps, verification_data
            )
            results.append(file_result)

            if file_result.get("success"):
                fixed_files.append(file_result["file"])
                print(f"✅ Successfully fixed: {file_result['file']}")
            else:
                print(f"❌ Failed to fix: {file_info['file_path']} - {file_result.get('error', 'Unknown error')}")

        # Return consolidated results
        success_count = len(fixed_files)
        total_count = len(likely_files)

        return {
            "success": success_count > 0,
            "success_count": success_count,
            "total_files_processed": total_count,
            "fixed_files": fixed_files,
            "all_results": results,
            "summary": f"Fixed {success_count} out of {total_count} suspect files"
        }

    def _extract_likely_files(self, suspect_file_info: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract all likely files from suspect file info in various formats"""
        likely_files = []

        # Handle multiple formats and structures
        structures_to_check = [
            # New structure with ranked suspects
            ('ranked_suspects', 'file', 'confidence'),
            # Old structure with most likely file
            ('Most_Likely_File', 'File', None),
            # Alternative structure
            ('primary_suspect', 'file', 'confidence'),
            # Multiple files structure
            ('suspect_files', 'file_path', 'confidence_score'),
        ]

        for structure_key, file_key, confidence_key in structures_to_check:
            if structure_key in suspect_file_info:
                files_data = suspect_file_info[structure_key]

                if isinstance(files_data, list):
                    # Multiple files case
                    for file_data in files_data:
                        if isinstance(file_data, dict) and file_key in file_data:
                            likely_files.append({
                                'file_path': file_data[file_key],
                                'confidence': file_data.get(confidence_key, 0.5) if confidence_key else 0.5,
                                'source_structure': structure_key
                            })
                elif isinstance(files_data, dict) and file_key in files_data:
                    # Single file case
                    likely_files.append({
                        'file_path': files_data[file_key],
                        'confidence': files_data.get(confidence_key, 0.5) if confidence_key else 0.5,
                        'source_structure': structure_key
                    })

        # Remove duplicates based on file path
        unique_files = []
        seen_paths = set()

        for file_info in likely_files:
            file_path = file_info['file_path']
            if file_path and file_path not in seen_paths:
                seen_paths.add(file_path)
                unique_files.append(file_info)

        # Sort by confidence (highest first)
        unique_files.sort(key=lambda x: x.get('confidence', 0), reverse=True)

        return unique_files

    def _analyze_and_fix_single_file(self,
                                    file_info: Dict[str, Any],
                                    error_message: str,
                                    project_path: str,
                                    programming_language: str,
                                    test_steps: List[Dict[str, Any]] = None,
                                    verification_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Analyze and potentially fix a single suspect file"""
        file_path = file_info['file_path']
        confidence = file_info.get('confidence', 0.5)

        print(f"\n📁 Analyzing file: {file_path} (confidence: {confidence:.2f})")

        full_path = os.path.join(project_path, file_path)

        if not os.path.exists(full_path):
            return {
                "success": False,
                "file": file_path,
                "error": f"File not found: {full_path}",
                "action": "skipped"
            }

        # Read the file content
        try:
            with open(full_path, "r", encoding="utf-8") as f:
                original_code = f.read()
        except Exception as e:
            return {
                "success": False,
                "file": file_path,
                "error": f"Failed to read file: {str(e)}",
                "action": "skipped"
            }

        # First, analyze if this file actually needs fixing
        analysis_result = self._analyze_file_for_fix(
            file_path, original_code, error_message, programming_language,test_steps, verification_data
        )

        if not analysis_result.get("needs_fix", False):
            return {
                "success": True,  # Consider it success if no fix needed
                "file": file_path,
                "action": "no_fix_needed",
                "reason": analysis_result.get("reason", "File doesn't contain the issue"),
                "analysis": analysis_result
            }

        # If fix is needed, proceed with LLM-based correction
        print(f"  🔧 File needs fix: {analysis_result.get('reason', 'Issue detected')}")

        enhanced_context = self._build_enhanced_context(verification_data, analysis_result)

        solve_prompt = solve_error(
            error_test_failures=error_message + enhanced_context,
            suspect_files_analysis=json.dumps({
                "current_file": file_info,
                "file_analysis": analysis_result,
                "all_suspect_files": file_info  # Pass current file info in expected format
            }, indent=2),
            code=original_code,
            programming_language=programming_language
        )

        response = load_model(solve_prompt)

        try:
            solution = json.loads(response) if isinstance(response, str) else response

            if not solution:
                return {
                    "success": False,
                    "file": file_path,
                    "error": "No solution generated by LLM",
                    "action": "llm_failed"
                }

            correction = solution.get('Correction', {})
            corrected_code = correction.get('Complete_Corrected_File_Code', '')
            terminal_command = correction.get('terminal_code_to_run', '')
            fix_description = correction.get('fix_description', 'No description provided')

            if not corrected_code:
                return {
                    "success": False,
                    "file": file_path,
                    "error": "No corrected code provided in solution",
                    "action": "no_correction"
                }

            # Validate that the correction is meaningfully different
            if corrected_code.strip() == original_code.strip():
                return {
                    "success": False,
                    "file": file_path,
                    "error": "Corrected code is identical to original",
                    "action": "no_changes"
                }

            print(f"  📝 Applying fix: {fix_description[:100]}...")

            # Run terminal command if provided
            terminal_output = ""
            if terminal_command:
                print(f"  ⚡ Running terminal command: {terminal_command}")
                try:
                    import time
                    time.sleep(2)  # Wait 2 seconds before running command

                    result = subprocess.run(
                        terminal_command,
                        shell=True,
                        cwd=os.path.dirname(full_path),
                        capture_output=True,
                        text=True,
                        timeout=60
                    )
                    terminal_output = result.stdout

                    # Adding post-command delay to allow system to stabilize
                    print("  ⏳ Waiting for system to stabilize after command execution...")
                    time.sleep(5)  # Wait 5 seconds after command execution
                    if result.returncode != 0:
                        print(f"  ⚠️ Command exited with code {result.returncode}")
                except Exception as e:
                    print(f"  ⚠️ Error running terminal command: {e}")

            # Create backup
            backup_path = full_path + f".backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            shutil.copy(full_path, backup_path)
            print(f"  💾 Backup created: {backup_path}")

            # Apply the fix
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(corrected_code.strip() + "\n")

            print(f"  ✅ Successfully updated: {file_path}")

            return {
                "success": True,
                "file": file_path,
                "backup": backup_path,
                "terminal_output": terminal_output,
                "fix_description": fix_description,
                "action": "fixed",
                "solution": solution
            }

        except json.JSONDecodeError as e:
            return {
                "success": False,
                "file": file_path,
                "error": f"Failed to parse LLM solution: {str(e)}",
                "raw_response": response[:500] if response else None,
                "action": "parse_error"
            }
        except Exception as e:
            return {
                "success": False,
                "file": file_path,
                "error": f"Unexpected error: {str(e)}",
                "action": "failed"
            }

    def _analyze_file_for_fix(self,
                             file_path: str,
                             code: str,
                             error_message: str,
                             programming_language: str,
                             test_steps: list = "",
                             verification_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Analyze if a file actually needs fixing using LLM"""

        context = f"""
        FILE: {file_path}
        ERROR: {error_message}
        LANGUAGE: {programming_language}

        VERIFICATION CONTEXT:
        {json.dumps(verification_data, indent=2) if verification_data else "No verification data"}

        CODE TO ANALYZE (first 1500 characters):
        {code[:1500]}

        Test_Steps:
        {test_steps}
        """

        prompt = f"""
        Analyze if this code file actually contains the bug described in the error.

        {context}

        Determine:
        1. Does this file contain code that could cause the reported error?
        2. Is there obvious problematic code related to the error message?
        3. Should this file be modified to fix the issue?

        Respond with JSON:
        {{
            "needs_fix": true/false,
            "reason": "detailed explanation",
            "confidence": 0.0-1.0,
            "problematic_patterns_found": ["list", "of", "patterns"],
            "recommendation": "fix|skip|analyze_deeper"
        }}
        """

        try:
            response = load_model(prompt)
            analysis = json.loads(response) if isinstance(response, str) else response
            return analysis
        except Exception as e:
            print(f"  ⚠️ File analysis failed: {e}")
            # Default to needing fix if analysis fails
            return {
                "needs_fix": True,
                "reason": "Analysis failed, proceeding with fix attempt",
                "confidence": 0.5,
                "problematic_patterns_found": [],
                "recommendation": "fix"
            }

    def _build_enhanced_context(self, verification_data: Dict[str, Any], analysis_result: Dict[str, Any]) -> str:
        """Build enhanced context for the fix prompt"""
        context_parts = []

        if verification_data:
            context_parts.append(f"""
    VERIFICATION CONTEXT:
    Expected Behavior: {verification_data.get('expected_behavior', 'N/A')}
    Actual Behavior: {verification_data.get('actual_behavior', 'N/A')}
    Bug Type: {verification_data.get('bug_type', 'N/A')}
    Mismatch Description: {verification_data.get('mismatch_description', 'N/A')}
            """)

        if analysis_result:
            context_parts.append(f"""
    FILE ANALYSIS:
    Needs Fix: {analysis_result.get('needs_fix', 'N/A')}
    Reason: {analysis_result.get('reason', 'N/A')}
    Confidence: {analysis_result.get('confidence', 'N/A')}
    Problematic Patterns: {', '.join(analysis_result.get('problematic_patterns_found', []))}
            """)

        return "\n".join(context_parts)

    def process_test_result_with_verification(self,
                                              backend_target_files: List[str],
                                              frontend_target_files: List[str],
                                              test_result: Dict[str, Any],
                                              test_steps: List[Dict[str, Any]],
                                              test_case: TestCase) -> None:
        """
        Process a test result by first verifying if the outcome matches expectations,
        then fixing any detected issues.
        """
        print("\n" + "=" * 70)
        print(f"PROCESSING TEST: {test_case.name}")
        print("=" * 70)

        verification = self.verify_test_outcome(test_result, test_case)

        if not verification.get('should_fix', False):
            print("\n✅ Test outcome matches expectations. No fix needed.")
            return

        print("\n⚠️  ISSUE DETECTED - Proceeding with fix...")
        print(f"Issue: {verification.get('mismatch_description', 'Unknown issue')}")

        error_data = {
            "test_name": test_case.name,
            "test_status": test_result.get('status', 'UNKNOWN'),
            "test_errors": [],
            "console_errors": test_result.get('console_errors', []),
            "verification": verification,
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "expected_outcome": test_case.expected_outcome,
                "actual_outcome": verification.get('actual_behavior', '')
            }
        }

        likely_source = verification.get('likely_source', 'frontend').lower()

        if likely_source == 'backend':
            print("\nIssue identified as BACKEND - analyzing backend code...")
            project_path = self.backend_path
            prog_lang = self.prog_lang_backend
            target_files = backend_target_files
             
        elif likely_source == 'both':
            print("\nIssue identified as BOTH frontend and backend - starting with frontend...")
            project_path = self.frontend_path
            prog_lang = self.prog_lang_frontend
            target_files = [
                "src/app/pages/auth/login/login.component.ts",
                "src/app/pages/auth/login/login.component.html",
                "src/app/services/auth.service.ts"
            ]
        else:
            print("\nIssue identified as FRONTEND - analyzing frontend code...")
            project_path = self.frontend_path
            prog_lang = self.prog_lang_frontend
            target_files = frontend_target_files

        error_message = self.format_error_with_verification(error_data)

        suspect_file_info = self.identify_problematic_file(
            error_message=error_message,
            project_path=project_path,
            programming_language=prog_lang,
            target_files=target_files,
            test_case=test_case,  # Pass the test case for context
            verification_data=verification  # Pass verification data
        )
        
        if "error" in suspect_file_info:
            print(f"⚠️  Could not identify suspect file: {suspect_file_info.get('error')}")
            self.error_reports.append({
                "test_name": test_case.name,
                "verification": verification,
                "error": "Failed to identify suspect file",
                "timestamp": datetime.now().isoformat()
            })
            return

        fix_result = self.solve_and_fix_error(
                error_message=error_message,
                suspect_file_info=suspect_file_info,
                project_path=project_path,
                programming_language=prog_lang,
                test_steps=test_steps,
                verification_data=verification
            )
        
        self.error_reports.append({
            "test_name": test_case.name,
            "verification": verification,
            "error_source": likely_source,
            "suspect_file": suspect_file_info,
            "fix_result": fix_result,
            "timestamp": datetime.now().isoformat()
        })

        if fix_result.get("success"):
            print(f"\n✅ Successfully fixed issue in: {fix_result.get('File')}")
        else:
            print(f"\n❌ Failed to fix issue: {fix_result.get('error')}")

    def format_error_message(self, error_data: Dict[str, Any]) -> str:
        """Format error data into a readable message for LLM"""
        lines = []
        lines.append(f"Test: {error_data.get('test_name')}")
        lines.append("\nTest Errors:")
        for err in error_data.get('test_errors', []):
            lines.append(f"  Step {err.get('step')}: {err.get('error')}")

        lines.append("\nConsole Errors:")

        # Handle ConsoleError objects
        console_errors = error_data.get('console_errors', [])
        for err in console_errors:
            if hasattr(err, '__dict__'):
                # Convert ConsoleError to dict
                err_dict = err.__dict__
                lines.append(f"  [{err_dict.get('error_type', 'unknown')}] {err_dict.get('error_message', '')[:200]}")
                if err_dict.get('stack_trace'):
                    lines.append(f"    Stack: {err_dict.get('stack_trace', '')[:200]}")
            else:
                # Already a dictionary
                lines.append(f"  [{err.get('error_type', 'unknown')}] {err.get('error_message', '')[:200]}")
                if err.get('stack_trace'):
                    lines.append(f"    Stack: {err.get('stack_trace', '')[:200]}")

        return '\n'.join(lines)

    def format_error_with_verification(self, error_data: Dict[str, Any]) -> str:
        """Format error data including verification results"""
        lines = [self.format_error_message(error_data)]
    
        verification = error_data.get('verification', {})
        if verification:
            lines.append("\n" + "="*50)
            lines.append("VERIFICATION ANALYSIS:")
            lines.append(f"Bug Type: {verification.get('bug_type', 'N/A')}")
            lines.append(f"Severity: {verification.get('severity', 'N/A')}")
            lines.append(f"Expected: {verification.get('expected_behavior', 'N/A')}")
            lines.append(f"Actual: {verification.get('actual_behavior', 'N/A')}")
            lines.append(f"Description: {verification.get('mismatch_description', 'N/A')}")
            lines.append("="*50)
    
        return '\n'.join(lines)

    def run_frontend_tests_and_fix(self,backend_target_files,frontend_target_files,test_steps:List, test_cases: List[TestCase]) -> None:
        """Main workflow with enhanced network monitoring"""
        print("\n" + "="*70)
        print("STARTING INTEGRATED TEST WITH NETWORK MONITORING")
        print("="*70)

        tester = AdvancedLLMFrontendTester(
            frontend_url=self.frontend_url,
            llm_api_key=self.llm_api_key,
            llm_provider="anthropic"
        )

        # Run tests with network monitoring
        tester.run_all_tests(test_cases)

        # Process results
        for idx, (test_result, test_case) in enumerate(zip(tester.test_results, test_cases), 1):
            print(f"\n[{idx}/{len(test_cases)}] Processing: {test_case.name}")

            # Debug: Print network info
            network_requests = test_result.get('network_requests', [])
            api_requests = [req for req in network_requests if self.is_api_request(req.get('url', ''))]

            print(f"📊 Network Analysis:")
            print(f"  Total requests: {len(network_requests)}")
            print(f"  API requests: {len(api_requests)}")

            for req in api_requests:
                print(f"  → {req.get('method', 'GET')} {req.get('url')} -> Status: {req.get('status', 'N/A')}")

            self.process_test_result_with_verification(backend_target_files,frontend_target_files,test_result,test_steps, test_case)

    def save_error_report(self) -> None:
        """Save comprehensive error report to file"""
        report_file = f"error_fix_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump({
                'timestamp': datetime.now().isoformat(),
                'frontend_path': self.frontend_path,
                'backend_path': self.backend_path,
                'total_errors': len(self.error_reports),
                'successful_fixes': sum(1 for r in self.error_reports if r.get('fix_result', {}).get('success')),
                'error_reports': self.error_reports
            }, f, indent=2, default=str)

        print(f"\n📄 Detailed error report saved: {report_file}")


def main():
    """Example usage"""

    test_cases = [
        #TestCase(
        #    name="Complete Login Flow - Invalid Password Test",
        #    description="Test login functionality with correct email but wrong password. Should display error and remain on login page.",
        #    steps=[
        #        "Click on Planning tab",
        #        "Enter email address: admin@proclink.com",
        #        "Type password: Proc@12345",
        #        "Click the submit or login button",
        #        "User should not be allowed to login"
        #    ],
        #    expected_outcome="error"
        #)
        TestCase(
            name="Login Page Navigation Test",
            description="Test navigation to login page and check for presence of login form elements.",
            steps=[
                "Click on Planning tab",
                "After clicking on Planning tab in dashboard, verify navigation to login page"
            ],
            expected_outcome="success"
        )
    ]

    integrated_system = IntegratedTestAndFix(
        frontend_url="http://localhost:8100/dashboard",
        frontend_path="D:/Bug_Fixing_Tool/LP%20Analysis-Gen%20AI-Frontend",
        backend_path="D:/Bug_Fixing_Tool/LP%20Analysis-Gen%20AI-Backend",
        llm_api_key="your-api-key-here",
        programming_language_frontend="angular + ionic",
        programming_language_backend="python",
        backend_target_files=[
                "app/routes/auth.py",
                "app/services/auth_service.py",
                "app/models/user.py"
            ],
        frontend_target_files=[
                "src/app/pages/dashboard/dashboard-routing.module.ts",
                "src/app/pages/dashboard/dashboard.component.html",
                "src/app/pages/dashboard/dashboard.component.ts"
                "src/app/pages/dashboard/dashboard.module.ts",
                "src/app/pages/dashboard/dashboard.component.scss",
                "src/app/pages/dashboard/dashboard.component.spec.ts"
            ]
    )

    integrated_system.run_frontend_tests_and_fix(integrated_system.backend_target_files,integrated_system.frontend_target_files,test_cases[0].steps,test_cases)


#if __name__ == "__main__":
#    main()
