#!/usr/bin/env python3
"""
GraphRAG Finance System - Startup and Management Script
Starts all components: Ollama, Backend API, Frontend
"""

import os
import sys
import subprocess
import time
import requests
from pathlib import Path

# Colors for terminal output
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
BLUE = "\033[94m"
RESET = "\033[0m"

class SystemManager:
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.frontend_path = self.project_root / "frontend"
        self.venv_path = self.project_root / ".venv"
        
    def print_header(self):
        """Print system header"""
        print(f"\n{BLUE}{'='*70}")
        print("GraphRAG Finance System - Startup Manager")
        print("="*70 + f"{RESET}\n")
    
    def check_prerequisites(self):
        """Check if all prerequisites are available"""
        print(f"{YELLOW}[1/5] Checking Prerequisites...{RESET}")
        
        issues = []
        
        # Check Python
        try:
            py_version = subprocess.run([sys.executable, "--version"], capture_output=True, text=True)
            print(f"  ✓ Python: {py_version.stdout.strip()}")
        except Exception as e:
            issues.append(f"Python not found: {e}")
        
        # Check Node.js
        try:
            node_version = subprocess.run(["node", "--version"], capture_output=True, text=True)
            print(f"  ✓ Node.js: {node_version.stdout.strip()}")
        except Exception as e:
            issues.append(f"Node.js not found - frontend may not run")
        
        # Check Ollama
        try:
            ollama_check = requests.get("http://localhost:11434/api/tags", timeout=2)
            if ollama_check.status_code == 200:
                print(f"  ✓ Ollama: Running on localhost:11434")
            else:
                issues.append("Ollama not responding correctly")
        except Exception as e:
            print(f"  ⚠ Ollama: Not running (will start separately)")
        
        # Check venv
        if self.venv_path.exists():
            print(f"  ✓ Virtual Environment: {self.venv_path}")
        else:
            issues.append("Virtual environment not found")
        
        if issues:
            print(f"\n{RED}[!] Issues found:{RESET}")
            for issue in issues:
                print(f"    - {issue}")
            return False
        
        return True
    
    def activate_venv(self):
        """Get activation command for venv"""
        if sys.platform == "win32":
            return str(self.venv_path / "Scripts" / "Activate.ps1")
        else:
            return f"source {self.venv_path}/bin/activate"
    
    def start_ollama(self):
        """Start Ollama server"""
        print(f"\n{YELLOW}[2/5] Starting Ollama LLM Server...{RESET}")
        
        if requests.get("http://localhost:11434/api/tags", timeout=2).status_code == 200:
            print(f"  ✓ Ollama already running on port 11434")
            return True
        
        try:
            print(f"  → Starting Ollama in background...")
            if sys.platform == "win32":
                subprocess.Popen("ollama serve", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                subprocess.Popen(["ollama", "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            
            # Wait for Ollama to start
            for i in range(30):
                try:
                    requests.get("http://localhost:11434/api/tags", timeout=1)
                    print(f"  ✓ Ollama started successfully")
                    return True
                except:
                    time.sleep(1)
            
            print(f"  ⚠ Ollama startup timed out - it may still be starting")
            return False
            
        except Exception as e:
            print(f"  {RED}✗ Failed to start Ollama: {e}{RESET}")
            return False
    
    def start_backend(self):
        """Start backend API"""
        print(f"\n{YELLOW}[3/5] Starting Backend API Server...{RESET}")
        
        try:
            print(f"  → Starting FastAPI on http://127.0.0.1:8000")
            if sys.platform == "win32":
                subprocess.Popen(
                    f'powershell -Command "{self.activate_venv()} ; python start_api.py"',
                    cwd=str(self.project_root),
                    shell=True
                )
            else:
                subprocess.Popen(
                    f"{self.activate_venv()} && python start_api.py",
                    cwd=str(self.project_root),
                    shell=True
                )
            
            # Wait for API to start
            for i in range(30):
                try:
                    response = requests.get("http://127.0.0.1:8000/api/health", timeout=1)
                    if response.status_code == 200:
                        print(f"  ✓ Backend API started successfully")
                        return True
                except:
                    time.sleep(1)
            
            print(f"  ⚠ API startup timed out - it may still be starting")
            return False
            
        except Exception as e:
            print(f"  {RED}✗ Failed to start backend: {e}{RESET}")
            return False
    
    def start_frontend(self):
        """Start frontend development server"""
        print(f"\n{YELLOW}[4/5] Starting Frontend Development Server...{RESET}")
        
        if not self.frontend_path.exists():
            print(f"  {RED}✗ Frontend directory not found at {self.frontend_path}{RESET}")
            return False
        
        try:
            print(f"  → Starting Vue.js dev server on http://localhost:5173")
            print(f"  → (in directory: {self.frontend_path})")
            
            if sys.platform == "win32":
                subprocess.Popen(
                    "npm run dev",
                    cwd=str(self.frontend_path),
                    shell=True
                )
            else:
                subprocess.Popen(
                    "npm run dev",
                    cwd=str(self.frontend_path)
                )
            
            print(f"  ✓ Frontend should start shortly")
            return True
            
        except Exception as e:
            print(f"  {RED}✗ Failed to start frontend: {e}{RESET}")
            return False
    
    def verify_system(self):
        """Verify all components are running"""
        print(f"\n{YELLOW}[5/5] Verifying System...{RESET}")
        
        time.sleep(3)  # Give services time to start
        
        checks = {
            "Ollama": ("http://localhost:11434/api/tags", "Ollama LLM Server"),
            "Backend API": ("http://127.0.0.1:8000/api/health", "FastAPI Backend"),
            "Frontend": ("http://localhost:5173", "Vue.js Frontend (may take longer)"),
        }
        
        for name, (url, desc) in checks.items():
            try:
                response = requests.get(url, timeout=2)
                if response.status_code in [200, 304]:
                    print(f"  ✓ {name}: Running ({desc})")
                else:
                    print(f"  ⚠ {name}: Not responding (code {response.status_code})")
            except Exception as e:
                print(f"  ⚠ {name}: Not ready yet (may take a moment)")
    
    def print_instructions(self):
        """Print useful instructions"""
        print(f"\n{GREEN}{'='*70}")
        print("SYSTEM STARTED SUCCESSFULLY")
        print("="*70 + f"{RESET}\n")
        
        print(f"{BLUE}Access Points:{RESET}")
        print(f"  • Frontend:      http://localhost:5173")
        print(f"  • Backend API:   http://127.0.0.1:8000")
        print(f"  • API Docs:      http://127.0.0.1:8000/docs")
        print(f"  • Ollama:        http://localhost:11434\n")
        
        print(f"{BLUE}Quick Commands:{RESET}")
        print(f"  • Test Queries:  python test_llm_end_to_end.py")
        print(f"  • Check Health:  curl http://127.0.0.1:8000/api/health\n")
        
        print(f"{BLUE}Next Steps:{RESET}")
        print(f"  1. Open http://localhost:5173 in your browser")
        print(f"  2. Try a query: 'If Semiconductors & Tech sector experiences supply chain disruptions...'")
        print(f"  3. Check the interactive graph visualization")
        print(f"  4. Run full test suite: python test_llm_end_to_end.py\n")
        
        print(f"{YELLOW}Note: Press Ctrl+C to stop all services{RESET}\n")
    
    def run(self):
        """Run the complete startup sequence"""
        self.print_header()
        
        if not self.check_prerequisites():
            print(f"\n{RED}Please fix the issues above and try again.{RESET}\n")
            return False
        
        # Start services
        self.start_ollama()
        time.sleep(2)
        
        self.start_backend()
        time.sleep(2)
        
        self.start_frontend()
        time.sleep(2)
        
        # Verify
        self.verify_system()
        
        # Instructions
        self.print_instructions()
        
        # Keep running
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print(f"\n{YELLOW}Shutting down...{RESET}")
            print(f"  • Backend will stop automatically")
            print(f"  • Frontend will stop automatically")
            print(f"  • Ollama may continue running (stop manually if needed)\n")


if __name__ == "__main__":
    manager = SystemManager()
    success = manager.run()
    sys.exit(0 if success else 1)
