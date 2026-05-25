import sys
import config
import state

# Conditionally import winreg (only on Windows)
if sys.platform == "win32":
    import winreg
else:
    winreg = None

def parse_hive(hive_name: str):
    """Translates text hive name to winreg constant."""
    if not winreg:
        return None
    hive_name = hive_name.upper().strip()
    if hive_name in ("HKEY_CLASSES_ROOT", "HKCR"):
        return winreg.HKEY_CLASSES_ROOT
    elif hive_name in ("HKEY_CURRENT_USER", "HKCU"):
        return winreg.HKEY_CURRENT_USER
    elif hive_name in ("HKEY_LOCAL_MACHINE", "HKLM"):
        return winreg.HKEY_LOCAL_MACHINE
    elif hive_name in ("HKEY_USERS", "HKU"):
        return winreg.HKEY_USERS
    elif hive_name in ("HKEY_CURRENT_CONFIG", "HKCC"):
        return winreg.HKEY_CURRENT_CONFIG
    return None

async def read_registry(hive: str, subkey: str, name: str) -> dict:
    """Reads a registry key value."""
    if not winreg:
        return {"status": "error", "message": "Registry operations are only supported on Windows."}

    hive_const = parse_hive(hive)
    if hive_const is None:
        return {"status": "error", "message": f"Invalid registry hive: {hive}"}

    # Strict mode requires approval even for reading
    if config.APPROVAL_MODE == "strict":
        approved = await state.request_user_approval(
            action_type="registry_read",
            details=f"Hive: {hive}\nSubkey: {subkey}\nName: {name}",
            justification="Read configuration data from Windows registry."
        )
        if not approved:
            return {"status": "denied", "message": "Registry read denied by user."}

    try:
        await state.broadcast_log(f"🔑 Reading Registry: {hive}\\{subkey}\\{name}", "info")
        with winreg.OpenKey(hive_const, subkey, 0, winreg.KEY_READ) as key:
            value, val_type = winreg.QueryValueEx(key, name)
            return {
                "status": "success",
                "value": value,
                "type": val_type
            }
    except FileNotFoundError:
        return {"status": "error", "message": f"Registry key '{subkey}\\{name}' not found."}
    except Exception as e:
        return {"status": "error", "message": str(e)}

async def write_registry(hive: str, subkey: str, name: str, value_type: str, data: str, justification: str = "Write registry key") -> dict:
    """Writes a registry key value. Always prompts for approval in standard and strict modes."""
    if not winreg:
        return {"status": "error", "message": "Registry operations are only supported on Windows."}

    hive_const = parse_hive(hive)
    if hive_const is None:
        return {"status": "error", "message": f"Invalid registry hive: {hive}"}

    # Registry edits are critical actions; prompt for approval in standard/strict modes
    if config.APPROVAL_MODE in ("standard", "strict"):
        approved = await state.request_user_approval(
            action_type="registry_write",
            details=f"Hive: {hive}\nSubkey: {subkey}\nName: {name}\nType: {value_type}\nData: {data}",
            justification=justification
        )
        if not approved:
            return {"status": "denied", "message": "Registry write denied by user."}

    # Convert value_type string to winreg type
    vtype = winreg.REG_SZ
    vtype_str = value_type.upper().strip()
    if vtype_str == "REG_DWORD":
        vtype = winreg.REG_DWORD
        data = int(data)
    elif vtype_str == "REG_BINARY":
        vtype = winreg.REG_BINARY
        data = bytes.fromhex(data)
    elif vtype_str == "REG_EXPAND_SZ":
        vtype = winreg.REG_EXPAND_SZ
    elif vtype_str == "REG_MULTI_SZ":
        vtype = winreg.REG_MULTI_SZ
        data = data.split(",")

    try:
        await state.broadcast_log(f"🔑 Writing Registry: {hive}\\{subkey}\\{name} = {data}", "info")
        with winreg.CreateKeyEx(hive_const, subkey, 0, winreg.KEY_WRITE) as key:
            winreg.SetValueEx(key, name, 0, vtype, data)
            return {"status": "success", "message": "Registry key updated successfully."}
    except Exception as e:
        return {"status": "error", "message": str(e)}
