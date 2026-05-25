import os
import pyautogui
from PIL import Image
import config
import state

# Safety setting: pyautogui failsafe moves mouse to corner to abort
pyautogui.FAILSAFE = True

async def capture_screenshot(filename: str = "screenshot.png") -> dict:
    """Takes a screenshot of the screen and saves it inside the workspace."""
    try:
        # Determine output path in backend workspace
        out_dir = os.path.dirname(os.path.abspath(__file__))
        # Save one level up or inside a screenshots folder
        screenshots_dir = os.path.join(os.path.dirname(out_dir), "screenshots")
        os.makedirs(screenshots_dir, exist_ok=True)
        
        filepath = os.path.join(screenshots_dir, filename)
        
        await state.broadcast_log("📸 Taking desktop screenshot...", "info")
        screenshot = pyautogui.screenshot()
        screenshot.save(filepath)
        
        return {
            "status": "success",
            "filepath": filepath,
            "resolution": f"{screenshot.width}x{screenshot.height}",
            "message": f"Screenshot saved successfully at '{filepath}'."
        }
    except Exception as e:
        return {"status": "error", "message": f"Failed to capture screenshot: {str(e)}"}

async def click_coordinate(x: int, y: int, justification: str = "Click desktop coordinate") -> dict:
    """Clicks a specific screen coordinate. Prompts for approval in standard/strict modes."""
    if config.APPROVAL_MODE in ("standard", "strict"):
        approved = await state.request_user_approval(
            action_type="gui_click",
            details=f"Mouse Click Coordinate: X={x}, Y={y}",
            justification=justification
        )
        if not approved:
            return {"status": "denied", "message": "Mouse click operation denied by user."}

    try:
        await state.broadcast_log(f"🖱️ Clicking mouse coordinate: X={x}, Y={y}", "info")
        pyautogui.click(x, y)
        return {"status": "success", "message": f"Clicked mouse at coordinate ({x}, {y})."}
    except Exception as e:
        return {"status": "error", "message": f"Mouse click failed: {str(e)}"}

async def type_text(text: str, justification: str = "Type keyboard keys") -> dict:
    """Types a text string via keyboard. Prompts for approval in standard/strict modes."""
    if config.APPROVAL_MODE in ("standard", "strict"):
        approved = await state.request_user_approval(
            action_type="gui_keyboard",
            details=f"Type text: \"{text}\"",
            justification=justification
        )
        if not approved:
            return {"status": "denied", "message": "Keyboard type operation denied by user."}

    try:
        await state.broadcast_log(f"⌨️ Typing keyboard text: {text}", "info")
        pyautogui.write(text, interval=0.05)
        return {"status": "success", "message": f"Typed keyboard text successfully."}
    except Exception as e:
        return {"status": "error", "message": f"Keyboard type failed: {str(e)}"}
