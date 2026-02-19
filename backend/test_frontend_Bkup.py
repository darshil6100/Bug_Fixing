import json
import time
import traceback
from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
import anthropic
from model_config import *
import concurrent.futures
import re

@dataclass
class ConsoleError:
    """Represents a console error captured during test execution"""
    step_number: int
    step_description: str
    error_message: str
    error_type: str
    timestamp: str
    url: str
    stack_trace: Optional[str] = None

@dataclass
class TestCase:
    """Represents a single test case"""
    name: str
    description: str
    steps: List[str]
    expected_outcome: str

class AdvancedLLMFrontendTester:
    """Highly accurate automated frontend tester powered by LLM with console error monitoring"""
    
    def __init__(self, frontend_url: str, llm_api_key: str, llm_provider: str = "anthropic"):
        self.frontend_url = frontend_url
        self.llm_api_key = llm_api_key
        self.llm_provider = llm_provider
        self.driver = None
        self.test_results = []
        self.action_history = []
        self.console_errors = []  # Store all console errors
        self.current_test_case = None
        
        # Initialize LLM client
        if llm_provider == "anthropic":
            self.llm_client = anthropic.Anthropic(api_key=llm_api_key)
    
    def setup_browser(self):
        """Initialize Selenium WebDriver with network monitoring"""
        options = webdriver.ChromeOptions()
        # Performance and reliability optimizations
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--disable-extensions')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        # Enable logging for capturing console errors AND performance logs
        options.set_capability('goog:loggingPrefs', {
            'browser': 'SEVERE', 
            'performance': 'ALL'
        })
        
        self.driver = webdriver.Chrome(options=options)
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        self.driver.implicitly_wait(8)
        self.driver.set_page_load_timeout(20)
        
        # Setup console monitoring
        self.setup_console_monitoring()
        # Setup network monitoring
        self.setup_network_monitoring()
        
        # Store network requests
        self.network_requests = []
    
    def setup_network_monitoring(self):
        """Inject JavaScript to monitor network requests"""
        network_monitor_script = """
        // Store network requests
        window.networkRequests = [];
        
        // Override XMLHttpRequest
        const originalXHR = window.XMLHttpRequest;
        window.XMLHttpRequest = function() {
            const xhr = new originalXHR();
            const originalOpen = xhr.open;
            const originalSend = xhr.send;
            
            xhr.open = function(method, url, async, user, password) {
                this._method = method;
                this._url = url;
                return originalOpen.apply(this, arguments);
            };
            
            xhr.send = function(data) {
                this._requestData = data;
                this._startTime = Date.now();
                
                this.addEventListener('load', function() {
                    const requestInfo = {
                        type: 'xhr',
                        method: this._method,
                        url: this._url,
                        status: this.status,
                        statusText: this.statusText,
                        response: this.responseText,
                        requestData: this._requestData,
                        duration: Date.now() - this._startTime,
                        timestamp: new Date().toISOString()
                    };
                    window.networkRequests.push(requestInfo);
                });
                
                return originalSend.apply(this, arguments);
            };
            
            return xhr;
        };
        
        // Monitor fetch requests
        const originalFetch = window.fetch;
        window.fetch = function(...args) {
            const startTime = Date.now();
            return originalFetch.apply(this, args).then(response => {
                const requestInfo = {
                    type: 'fetch',
                    method: args[1]?.method || 'GET',
                    url: args[0],
                    status: response.status,
                    statusText: response.statusText,
                    timestamp: new Date().toISOString(),
                    duration: Date.now() - startTime
                };
                window.networkRequests.push(requestInfo);
                return response;
            });
        };
        """
        self.driver.execute_script(network_monitor_script)
    
    def get_network_requests(self) -> List[Dict[str, Any]]:
        """Retrieve captured network requests"""
        try:
            requests = self.driver.execute_script("return window.networkRequests || [];")
            # Clear after retrieval to avoid duplicates
            self.driver.execute_script("window.networkRequests = [];")
            return requests
        except Exception as e:
            print(f"Error retrieving network requests: {str(e)}")
            return []
    
    def get_performance_logs(self) -> List[Dict[str, Any]]:
        """Get network requests from performance logs"""
        try:
            logs = self.driver.get_log('performance')
            network_requests = []
            
            for log in logs:
                try:
                    message = json.loads(log['message'])
                    message_info = message.get('message', {})
                    
                    if message_info.get('method') == 'Network.requestWillBeSent':
                        params = message_info.get('params', {})
                        request = params.get('request', {})
                        
                        network_requests.append({
                            'type': 'performance_log',
                            'method': request.get('method'),
                            'url': request.get('url'),
                            'headers': request.get('headers', {}),
                            'timestamp': datetime.fromtimestamp(log['timestamp'] / 1000).isoformat()
                        })
                    
                    elif message_info.get('method') == 'Network.responseReceived':
                        params = message_info.get('params', {})
                        response = params.get('response', {})
                        
                        network_requests.append({
                            'type': 'performance_response',
                            'url': response.get('url'),
                            'status': response.get('status'),
                            'statusText': response.get('statusText'),
                            'headers': response.get('headers', {}),
                            'timestamp': datetime.fromtimestamp(log['timestamp'] / 1000).isoformat()
                        })
                        
                except json.JSONDecodeError:
                    continue
            
            return network_requests
        except Exception as e:
            print(f"Error getting performance logs: {str(e)}")
            return []
    
    def setup_console_monitoring(self):
        """Inject JavaScript to monitor console errors"""
        console_monitor_script = """
        // Store original console methods
        window.originalConsole = {
            error: console.error,
            warn: console.warn,
            log: console.log,
            info: console.info
        };

        // Override console.error to capture errors
        console.error = function() {
            // Call original console.error
            window.originalConsole.error.apply(console, arguments);
            
            // Create error object with stack trace
            const errorObj = {
                type: 'error',
                message: Array.from(arguments).map(arg => 
                    typeof arg === 'object' ? JSON.stringify(arg) : String(arg)
                ).join(' '),
                timestamp: new Date().toISOString(),
                url: window.location.href,
                stack: new Error().stack
            };
            
            // Store in window for Selenium to access
            if (!window.consoleErrors) {
                window.consoleErrors = [];
            }
            window.consoleErrors.push(errorObj);
        };

        // Override console.warn to capture warnings
        console.warn = function() {
            window.originalConsole.warn.apply(console, arguments);
            
            const warnObj = {
                type: 'warning',
                message: Array.from(arguments).map(arg => 
                    typeof arg === 'object' ? JSON.stringify(arg) : String(arg)
                ).join(' '),
                timestamp: new Date().toISOString(),
                url: window.location.href
            };
            
            if (!window.consoleErrors) {
                window.consoleErrors = [];
            }
            window.consoleErrors.push(warnObj);
        };

        // Listen for unhandled promise rejections
        window.addEventListener('unhandledrejection', function(event) {
            const errorObj = {
                type: 'unhandled_rejection',
                message: event.reason ? event.reason.toString() : 'Unknown promise rejection',
                timestamp: new Date().toISOString(),
                url: window.location.href,
                stack: event.reason ? event.reason.stack : ''
            };
            
            if (!window.consoleErrors) {
                window.consoleErrors = [];
            }
            window.consoleErrors.push(errorObj);
        });

        // Listen for global errors
        window.addEventListener('error', function(event) {
            const errorObj = {
                type: 'global_error',
                message: event.message,
                timestamp: new Date().toISOString(),
                url: window.location.href,
                filename: event.filename,
                lineno: event.lineno,
                colno: event.colno,
                stack: event.error ? event.error.stack : ''
            };
            
            if (!window.consoleErrors) {
                window.consoleErrors = [];
            }
            window.consoleErrors.push(errorObj);
        });
        """
        
        self.driver.execute_script(console_monitor_script)
    
    def get_console_errors(self) -> List[Dict[str, Any]]:
        """Retrieve console errors captured by the monitoring script"""
        try:
            # Get errors from injected script
            js_errors = self.driver.execute_script("return window.consoleErrors || [];")
            
            # Get browser logs (alternative method)
            browser_logs = []
            try:
                browser_logs = self.driver.get_log('browser')
            except:
                pass
            
            # Process browser logs
            processed_browser_logs = []
            for log in browser_logs:
                if log.get('level') in ['SEVERE', 'ERROR']:
                    processed_browser_logs.append({
                        'type': 'browser_error',
                        'message': log.get('message', ''),
                        'timestamp': datetime.fromtimestamp(log.get('timestamp', 0) / 1000).isoformat(),
                        'url': self.driver.current_url,
                        'level': log.get('level', 'UNKNOWN')
                    })
            
            # Combine all errors
            all_errors = js_errors + processed_browser_logs
            
            # Clear captured errors to avoid duplicates
            self.driver.execute_script("window.consoleErrors = [];")
            
            return all_errors
            
        except Exception as e:
            print(f"Error retrieving console errors: {str(e)}")
            return []
    
    def capture_console_errors_for_step(self, step_number: int, step_description: str) -> List[ConsoleError]:
        """Capture and process console errors for a specific test step"""
        raw_errors = self.get_console_errors()
        console_errors = []
        
        for raw_error in raw_errors:
            console_error = ConsoleError(
                step_number=step_number,
                step_description=step_description,
                error_message=raw_error.get('message', 'Unknown error'),
                error_type=raw_error.get('type', 'unknown'),
                timestamp=raw_error.get('timestamp', datetime.now().isoformat()),
                url=raw_error.get('url', self.driver.current_url),
                stack_trace=raw_error.get('stack', '') or raw_error.get('stack_trace', '')
            )
            console_errors.append(console_error)
            
            # Print error details
            print(f"    ⚠️ CONSOLE ERROR [{console_error.error_type}]: {console_error.error_message[:200]}...")
        
        return console_errors
    
    def analyze_console_errors(self, test_case_name: str) -> Dict[str, Any]:
        """Analyze console errors and provide summary"""
        test_errors = [error for error in self.console_errors]
        
        if not test_errors:
            return {
                'has_errors': False,
                'summary': 'No console errors detected',
                'total_errors': 0
            }
        
        # Group by error type
        error_types = {}
        for error in test_errors:
            error_type = error.error_type
            if error_type not in error_types:
                error_types[error_type] = []
            error_types[error_type].append(error)
        
        # Generate summary
        error_summary = {
            'has_errors': True,
            'total_errors': len(test_errors),
            'error_types': error_types,
            'most_common_error': max(error_types.items(), key=lambda x: len(x[1]))[0] if error_types else 'unknown',
            'affected_steps': list(set([error.step_number for error in test_errors])),
            'test_case': test_case_name
        }
        
        return error_summary
    
    def teardown_browser(self):
        """Close the browser and perform final error analysis"""
        # Capture any final errors before closing
        final_errors = self.get_console_errors()
        if final_errors:
            print(f"⚠️ Final console errors detected: {len(final_errors)}")
        
        if self.driver:
            self.driver.quit()
    
    def get_enhanced_page_context(self) -> Dict[str, Any]:
        """Extract comprehensive page context including dynamic content"""
        try:
            # Get basic page info
            current_url = self.driver.current_url
            page_title = self.driver.title
            
            # Execute JavaScript to get more context
            page_info = self.driver.execute_script("""
                return {
                    url: window.location.href,
                    title: document.title,
                    headings: Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6')).map(h => ({
                        tag: h.tagName,
                        text: h.textContent.trim().slice(0, 100),
                        id: h.id
                    })),
                    forms: Array.from(document.forms).map(form => ({
                        id: form.id,
                        action: form.action,
                        method: form.method,
                        inputs: Array.from(form.elements).map(el => ({
                            tag: el.tagName,
                            type: el.type,
                            name: el.name,
                            id: el.id,
                            placeholder: el.placeholder
                        }))
                    })),
                    currentPath: window.location.pathname
                }
            """)
            
            return {
                'url': current_url,
                'title': page_title,
                'headings': page_info.get('headings', []),
                'forms': page_info.get('forms', []),
                'current_path': page_info.get('currentPath', '')
            }
        except:
            return {'url': self.driver.current_url, 'title': self.driver.title}
    
    def get_comprehensive_interactive_elements(self) -> List[Dict[str, Any]]:
        """Extract all interactive elements with multiple identification strategies"""
        elements = []
        
        # Comprehensive selectors for all interactive elements
        selectors = [
            "button", 
            "a", 
            "input", 
            "select", 
            "textarea",
            "[role='button']", "[role='link']", "[role='menuitem']",
            "[onclick]", "[onsubmit]", "[onchange]",
            "[type='submit']", "[type='button']", "[type='reset']",
            ".btn", ".button", ".nav-link", ".menu-item",
            "[data-testid]", "[data-cy]", "[data-qa]", "[data-test]"
        ]
        
        for selector in selectors:
            try:
                found_elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                for elem in found_elements:
                    try:
                        if not elem.is_displayed():
                            continue
                            
                        # Get comprehensive element info
                        tag_name = elem.tag_name.lower()
                        element_text = elem.text.strip()[:100]  # Limit text length
                        element_id = elem.get_attribute('id') or ''
                        classes = ' '.join((elem.get_attribute('class') or '').split()[:5])
                        
                        # Get various attributes for better identification
                        attributes = {
                            'name': elem.get_attribute('name') or '',
                            'type': elem.get_attribute('type') or '',
                            'placeholder': elem.get_attribute('placeholder') or '',
                            'value': elem.get_attribute('value') or '',
                            'aria-label': elem.get_attribute('aria-label') or '',
                            'data-testid': elem.get_attribute('data-testid') or '',
                            'data-cy': elem.get_attribute('data-cy') or '',
                            'href': elem.get_attribute('href') or '',
                            'for': elem.get_attribute('for') or ''  # for label elements
                        }
                        
                        # Get position and size
                        location = elem.location
                        size = elem.size
                        
                        element_info = {
                            'tag': tag_name,
                            'text': element_text,
                            'id': element_id,
                            'class': classes,
                            'attributes': attributes,
                            'location': location,
                            'size': size,
                            'selectors': self.generate_element_selectors(elem, tag_name, element_text, attributes)
                        }
                        
                        elements.append(element_info)
                        
                    except StaleElementReferenceException:
                        continue
                    except Exception as e:
                        continue
                        
            except Exception as e:
                continue
        
        # Remove duplicates based on key attributes
        unique_elements = self.remove_duplicate_elements(elements)
        return unique_elements[:80]  # Limit for performance
    
    def generate_element_selectors(self, element, tag_name: str, text: str, attributes: Dict) -> Dict[str, str]:
        """Generate multiple selector strategies for an element"""
        selectors = {}
        
        # ID selector
        if attributes.get('id'):
            selectors['id'] = f"#{attributes['id']}"
        
        # Class selector (simplified)
        if attributes.get('class'):
            main_classes = attributes['class'].split()[:2]
            if main_classes:
                selectors['class'] = f".{'.'.join(main_classes)}"
        
        # Attribute selectors
        if attributes.get('name'):
            selectors['name'] = f"[name='{attributes['name']}']"
        
        if attributes.get('data-testid'):
            selectors['data_testid'] = f"[data-testid='{attributes['data-testid']}']"
        
        if attributes.get('data-cy'):
            selectors['data_cy'] = f"[data-cy='{attributes['data-cy']}']"
        
        # Text-based selectors (for buttons, links)
        if text and len(text) < 50 and tag_name in ['button', 'a']:
            clean_text = re.sub(r'[^\w\s]', '', text).strip()
            if clean_text:
                selectors['text'] = clean_text
        
        # Combined selector
        if tag_name and attributes.get('type'):
            selectors['combined'] = f"{tag_name}[type='{attributes['type']}']"
        
        return selectors
    
    def remove_duplicate_elements(self, elements: List[Dict]) -> List[Dict]:
        """Remove duplicate elements based on key attributes"""
        seen = set()
        unique_elements = []
        
        for elem in elements:
            # Create a unique key based on multiple attributes
            key_parts = [
                elem['tag'],
                elem['text'][:30],
                elem['id'],
                elem['attributes'].get('name', ''),
                str(elem['location'])
            ]
            key = '|'.join(str(part) for part in key_parts if part)
            
            if key not in seen and key:  # Only add if we have a valid key
                seen.add(key)
                unique_elements.append(elem)
        
        return unique_elements
    
    def ask_llm_for_action(self, test_step: str, page_context: Dict, elements: List[Dict], previous_actions: List[str] = None) -> Dict[str, Any]:
        """Enhanced LLM call with comprehensive context and structured output"""
        
        # Build context from previous actions
        action_history = previous_actions[-3:] if previous_actions else []
        
        prompt = f"""You are an expert web automation assistant. Analyze the current page and determine the exact action needed.

CURRENT PAGE CONTEXT:
- URL: {page_context.get('url', 'N/A')}
- Title: {page_context.get('title', 'N/A')}
- Path: {page_context.get('current_path', 'N/A')}
- Headings: {json.dumps(page_context.get('headings', []), indent=1)}

RECENT ACTIONS:
{chr(10).join(action_history) if action_history else 'None'}

CURRENT TEST STEP: "{test_step}"

AVAILABLE INTERACTIVE ELEMENTS ({len(elements)} elements):
{json.dumps(elements, indent=1)}

Choose the BEST action and element. Consider:
1. Text matching the step instructions
2. Element visibility and interactivity
3. Semantic meaning (login, search, submit, etc.)
4. Previous actions context

Respond with EXACT JSON:
{{
    "action": "click|type|wait|scroll|press_enter|navigate_back|refresh",
    "element_choice": {{
        "primary_selector": "css|xpath|id|text|name|data_testid",
        "selector_value": "exact_selector_string",
        "confidence": "high|medium|low",
        "reasoning": "Why this element was chosen"
    }},
    "input_text": "text to type (if action is type)",
    "wait_time": "seconds to wait (if action is wait)",
    "description": "Human readable description of action"
}}
"""

        try:
            # Use your existing LLM call function
            response_text = load_model(prompt)
            
            if not response_text:
                return None

            # Extract JSON from response
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                action_plan = json.loads(json_match.group())
                
                # Validate required fields
                if all(k in action_plan for k in ['action', 'element_choice']):
                    return action_plan
                    
            return None

        except Exception as e:
            print(f"LLM parsing error: {str(e)}")
            return None
    
    def execute_enhanced_action(self, action_plan: Dict[str, Any]) -> bool:
        """Execute action with multiple fallback strategies"""
        if not action_plan:
            return False
        
        action = action_plan.get('action')
        element_choice = action_plan.get('element_choice', {})
        selector_type = element_choice.get('primary_selector', '')
        selector_value = element_choice.get('selector_value', '')
        
        print(f"  Executing: {action} on {selector_type}={selector_value}")
        
        try:
            element = None
            wait = WebDriverWait(self.driver, 10)
            
            # Try multiple selector strategies
            selector_attempts = [
                (selector_type, selector_value)
            ]
            
            # Add fallback selectors based on element choice
            if 'fallback_selectors' in element_choice:
                selector_attempts.extend(element_choice['fallback_selectors'])
            
            for sel_type, sel_value in selector_attempts:
                try:
                    if sel_type == 'css':
                        element = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, sel_value)))
                    elif sel_type == 'xpath':
                        element = wait.until(EC.element_to_be_clickable((By.XPATH, sel_value)))
                    elif sel_type == 'id':
                        element = wait.until(EC.element_to_be_clickable((By.ID, sel_value)))
                    elif sel_type == 'name':
                        element = wait.until(EC.element_to_be_clickable((By.NAME, sel_value)))
                    elif sel_type == 'text':
                        # Improved text matching
                        xpaths = [
                            f"//*[text()='{sel_value}']",
                            f"//*[contains(text(), '{sel_value}')]",
                            f"//*[normalize-space(text())='{sel_value}']",
                            f"//button[contains(., '{sel_value}')]",
                            f"//a[contains(., '{sel_value}')]"
                        ]
                        for xpath in xpaths:
                            try:
                                element = wait.until(EC.element_to_be_clickable((By.XPATH, xpath)))
                                if element:
                                    break
                            except:
                                continue
                    elif sel_type == 'data_testid':
                        element = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, f"[data-testid='{sel_value}']")))
                    
                    if element:
                        break
                        
                except TimeoutException:
                    continue
            
            if not element:
                print(f"  ❌ Element not found: {selector_type}={selector_value}")
                return False
            
            # Execute the action
            if action == 'click':
                try:
                    self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
                    time.sleep(0.2)
                    element.click()
                except:
                    self.driver.execute_script("arguments[0].click();", element)
                
            elif action == 'type':
                input_text = action_plan.get('input_text', '')
                element.clear()
                element.send_keys(input_text)
                
            elif action == 'press_enter':
                element.send_keys(Keys.RETURN)
                
            elif action == 'scroll':
                scroll_amount = action_plan.get('scroll_amount', 500)
                self.driver.execute_script(f"window.scrollBy(0, {scroll_amount});")
                
            elif action == 'wait':
                wait_time = min(int(action_plan.get('wait_time', 2)), 10)
                time.sleep(wait_time)
                
            elif action == 'navigate_back':
                self.driver.back()
                
            elif action == 'refresh':
                self.driver.refresh()
            
            time.sleep(0.5)  # Brief pause after action
            return True
            
        except Exception as e:
            print(f"  ❌ Action failed: {str(e)}")
            return False
    
    def smart_element_discovery(self, test_step: str) -> bool:
        """Fallback method when LLM can't find elements - uses heuristic matching"""
        step_lower = test_step.lower()
        
        try:
            # Common pattern matching
            if any(word in step_lower for word in ['login', 'sign in', 'signin']):
                # Try common login selectors
                login_selectors = [
                    "button[type='submit']", "input[type='submit']",
                    "//button[contains(., 'Login')]", "//button[contains(., 'Sign In')]",
                    "//a[contains(., 'Login')]", "//a[contains(., 'Sign In')]",
                    ".login-button", ".signin-button"
                ]
                return self.try_selectors(login_selectors, 'click')
                
            elif any(word in step_lower for word in ['search', 'find']):
                search_selectors = [
                    "input[type='search']", "input[name='search']",
                    "input[placeholder*='search']", ".search-input"
                ]
                return self.try_selectors(search_selectors, 'type', test_step)
                
            elif 'email' in step_lower:
                email_selectors = [
                    "input[type='email']", "input[name='email']",
                    "input[placeholder*='email']", "#email"
                ]
                return self.try_selectors(email_selectors, 'type', self.extract_email(test_step))
                
            elif 'password' in step_lower:
                password_selectors = [
                    "input[type='password']", "input[name='password']",
                    "input[placeholder*='password']", "#password"
                ]
                return self.try_selectors(password_selectors, 'type', self.extract_password(test_step))
            
            return False
            
        except Exception as e:
            print(f"Smart discovery failed: {str(e)}")
            return False
    
    def try_selectors(self, selectors: List[str], action: str, value: str = '') -> bool:
        """Try multiple selectors until one works"""
        for selector in selectors:
            try:
                if selector.startswith('//'):
                    element = self.driver.find_element(By.XPATH, selector)
                else:
                    element = self.driver.find_element(By.CSS_SELECTOR, selector)
                
                if element.is_displayed():
                    if action == 'click':
                        element.click()
                        return True
                    elif action == 'type' and value:
                        element.clear()
                        element.send_keys(value)
                        return True
            except:
                continue
        return False
    
    def extract_email(self, text: str) -> str:
        """Extract email from text"""
        email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
        return email_match.group() if email_match else "test@example.com"
    
    def extract_password(self, text: str) -> str:
        """Extract password from text"""
        if 'password:' in text.lower():
            password_match = re.search(r'password:\s*([^\s]+)', text, re.IGNORECASE)
            return password_match.group(1) if password_match else "TestPassword123"
        return "TestPassword123"
    
    def run_test_case(self, test_case: TestCase) -> Dict[str, Any]:
        """Enhanced test case execution with network monitoring"""
        print(f"\n🧪 Running: {test_case.name}")
        
        # Clear previous network requests
        self.get_network_requests()
        
        result = {
            'test_name': test_case.name,
            'description': test_case.description,
            'status': 'PASS',
            'errors': [],
            'console_errors': [],
            'network_requests': [],  # Add network requests to result
            'console_error_summary': {},
            'timestamp': datetime.now().isoformat(),
            'steps_completed': 0,
            'steps': []  # Add detailed steps
        }
        
        try:
            for idx, step in enumerate(test_case.steps, 1):
                print(f"  📝 Step {idx}: {step}")
                
                # Clear previous data
                self.get_console_errors()
                self.get_network_requests()
                
                step_result = {
                    'step_number': idx,
                    'step_text': step,
                    'url_before': self.driver.current_url,
                    'network_requests': [],
                    'console_errors': []
                }
                
                # Get action plan and execute
                page_context = self.get_enhanced_page_context()
                elements = self.get_comprehensive_interactive_elements()
                
                action_plan = self.ask_llm_for_action(
                    step, 
                    page_context, 
                    elements,
                    self.action_history
                )
                
                success = False
                if action_plan:
                    success = self.execute_enhanced_action(action_plan)
                    
                    if success:
                        action_desc = f"Step {idx}: {action_plan.get('description', step)}"
                        self.action_history.append(action_desc)
                
                # Wait a bit for network requests to complete
                time.sleep(2)
                
                # Capture data after step execution
                step_result.update({
                    'url_after': self.driver.current_url,
                    'success': success,
                    'network_requests': self.get_network_requests() + self.get_performance_logs(),
                    'console_errors': self.capture_console_errors_for_step(idx, step)
                })
                
                result['steps'].append(step_result)
                result['network_requests'].extend(step_result['network_requests'])
                result['console_errors'].extend(step_result['console_errors'])
                
                # Handle step failure
                if not success:
                    result['status'] = 'FAIL'
                    result['errors'].append({
                        'step': idx,
                        'step_text': step,
                        'error': "Failed to execute step",
                        'network_requests': step_result['network_requests'],
                        'console_errors': step_result['console_errors']
                    })
                    print(f"  ❌ Step {idx} failed")
                    break
                
                result['steps_completed'] = idx
                print(f"  ✅ Step {idx} completed")
            
            # Final data capture
            result['final_network_requests'] = self.get_network_requests() + self.get_performance_logs()
            result['final_url'] = self.driver.current_url
            result['final_title'] = self.driver.title
            
            # Generate console error summary
            result['console_error_summary'] = self.analyze_console_errors(test_case.name)
            
        except Exception as e:
            result['status'] = 'FAIL'
            result['errors'].append({
                'step': result['steps_completed'] + 1,
                'error': f"Unexpected error: {str(e)}",
                'traceback': traceback.format_exc()
            })
            print(f"  💥 Test crashed: {str(e)}")
        
        return result
    
    def run_all_tests(self, test_cases: List[TestCase]):
        """Run all test cases with comprehensive reporting and error monitoring"""
        print(f"\n🚀 Starting test suite: {len(test_cases)} test cases")
        start_time = time.time()
        
        try:
            self.setup_browser()
            print(f"🌐 Navigating to: {self.frontend_url}")
            self.driver.get(self.frontend_url)
            time.sleep(3)  # Initial page load
            
            # Clear any initial console errors
            initial_errors = self.get_console_errors()
            if initial_errors:
                print(f"⚠️ Initial console errors detected: {len(initial_errors)}")
            
            for test_case in test_cases:
                result = self.run_test_case(test_case)
                self.test_results.append(result)
                
                # Reset if test failed badly
                if result['status'] == 'FAIL' and result['steps_completed'] == 0:
                    print("  🔄 Resetting browser...")
                    self.driver.get(self.frontend_url)
                    time.sleep(2)
            
        except Exception as e:
            print(f"💥 Test suite setup failed: {str(e)}")
        finally:
            self.teardown_browser()
            
        execution_time = time.time() - start_time
        print(f"\n⏱ Total execution time: {execution_time:.1f}s")
        self.generate_detailed_report()
    
    def generate_detailed_report(self):
        """Generate comprehensive test report with console error analysis"""
        total = len(self.test_results)
        passed = sum(1 for r in self.test_results if r['status'] == 'PASS')
        failed = total - passed
        
        # Calculate console error statistics
        total_console_errors = sum(len(result.get('console_errors', [])) for result in self.test_results)
        tests_with_errors = sum(1 for result in self.test_results if result.get('console_errors', []))
        
        print(f"\n📊 TEST SUMMARY")
        print(f"✅ Passed: {passed}")
        print(f"❌ Failed: {failed}")
        print(f"📈 Success Rate: {(passed/total)*100:.1f}%")
        print(f"⚠️ Console Errors: {total_console_errors} across {tests_with_errors} test(s)")
        
        # Print console error summary
        if total_console_errors > 0:
            print(f"\n🔴 CONSOLE ERROR SUMMARY:")
            for result in self.test_results:
                if result.get('console_errors'):
                    error_summary = result.get('console_error_summary', {})
                    print(f"  Test: {result['test_name']}")
                    print(f"    Total Errors: {error_summary.get('total_errors', 0)}")
                    print(f"    Most Common: {error_summary.get('most_common_error', 'unknown')}")
                    print(f"    Affected Steps: {error_summary.get('affected_steps', [])}")
        
        # Save detailed report
        report_data = {
            'summary': {
                'total_tests': total,
                'passed': passed,
                'failed': failed,
                'success_rate': (passed/total)*100,
                'total_console_errors': total_console_errors,
                'tests_with_console_errors': tests_with_errors,
                'timestamp': datetime.now().isoformat()
            },
            'detailed_results': self.test_results,
            'action_history': self.action_history,
            'all_console_errors': [error.__dict__ for error in self.console_errors]
        }
        
        report_file = f"detailed_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w') as f:
            json.dump(report_data, f, indent=2, default=str)
        
        print(f"📄 Detailed report saved: {report_file}")


# Example usage with comprehensive test cases
#if __name__ == "__main__":
#    # Comprehensive test cases
#    test_cases = [
#    TestCase(
#        name="Complete Login Flow - Invalid Password Test",
#        description="Test login functionality with correct email but wrong password",
#        steps=[
#            "Click on the Planning tab or login section",
#            "Enter email address: Admin@proclink.com",
#            "Type password: Proc@12345",  # Wrong password
#            "Click the submit or login button",
#            "Check for error message indicating invalid credentials",
#            "Verify that login failed and user remains on login page"
#        ],
#        expected_outcome="error"  # Expecting an error message or failed login
#    )
#]
#    
#    # Initialize advanced tester
#    tester = AdvancedLLMFrontendTester(
#        frontend_url="http://localhost:8100/dashboard",
#        llm_api_key="your-api-key", 
#        llm_provider="anthropic"
#    )
#    
#    # Run comprehensive tests
#    tester.run_all_tests(test_cases)

