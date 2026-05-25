import unittest
import os
import sys
import asyncio

# Setup module pathing
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from tools.shell import is_critical_command
from tools.filesystem import is_critical_path
from tools.registry import parse_hive
from models.router import generate_response
import config

class TestNexusAgentCore(unittest.TestCase):
    
    def test_path_protections(self):
        """Verify that system paths are flagged as critical while workspace paths are not."""
        # Setup config overrides for test
        config.CRITICAL_PATHS = ["c:\\windows", "c:\\users\\default"]
        
        # Prohibited paths
        self.assertTrue(is_critical_path("C:\\Windows\\System32\\cmd.exe"))
        self.assertTrue(is_critical_path("c:\\windows\\hosts"))
        self.assertTrue(is_critical_path("c:\\Users\\Default\\ntuser.dat"))
        
        # Safe paths (inside standard folders)
        self.assertFalse(is_critical_path("C:\\Users\\Pratham\\Projects\\nexus-assistant\\backend\\app.py"))
        self.assertFalse(is_critical_path("C:\\Users\\Pratham\\Desktop\\test.txt"))

    def test_critical_commands(self):
        """Verify that system-modifying CLI keywords are recognized as critical."""
        config.CRITICAL_COMMANDS = ["reg ", "rmdir", "del ", "pip install"]
        
        self.assertTrue(is_critical_command("reg add HKCU\\Software\\NexusTest"))
        self.assertTrue(is_critical_command("rmdir /s /q C:\\Test"))
        self.assertTrue(is_critical_command("pip install requests"))
        
        # Safe commands
        self.assertFalse(is_critical_command("python --version"))
        self.assertFalse(is_critical_command("git status"))
        self.assertFalse(is_critical_command("dir /w"))

    def test_registry_hive_parsing(self):
        """Verify translation of registry hives names to winreg constants."""
        if sys.platform == "win32":
            import winreg
            self.assertEqual(parse_hive("HKLM"), winreg.HKEY_LOCAL_MACHINE)
            self.assertEqual(parse_hive("HKEY_LOCAL_MACHINE"), winreg.HKEY_LOCAL_MACHINE)
            self.assertEqual(parse_hive("HKCU"), winreg.HKEY_CURRENT_USER)
            self.assertEqual(parse_hive("HKEY_CURRENT_USER"), winreg.HKEY_CURRENT_USER)
            self.assertEqual(parse_hive("INVALID_HIVE"), None)
        else:
            self.assertEqual(parse_hive("HKLM"), None)

    def test_model_router_validation(self):
        """Verify model router error handling on unregistered providers."""
        with self.assertRaises(ValueError):
            generate_response("hello", provider="unknown_provider")

if __name__ == "__main__":
    unittest.main()
