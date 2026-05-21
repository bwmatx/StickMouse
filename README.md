# StickMouse Utility

StickMouse Utility is a lightweight and modern software application designed to let you control your PC using a game controller (joystick/gamepad). It elegantly maps joystick input to mouse movements, scrolls, and maps controller buttons to keyboard keys or mouse clicks. 

Built for ease of use, it features a clean and modern user interface, giving you full control over how your controller interacts with your computer.

## Features

- **Mouse Emulation via Joystick:**
  - Map your **Left Analog Stick** and **D-Pad** to move the mouse cursor.
  - Map your **Right Analog Stick** to scroll vertically and horizontally.
  - Smooth cursor movement and scrolling using native Win32 API.

- **Advanced Button Mapping:**
  - Map any Xbox controller button (Face buttons, Bumpers, Triggers, Stick Clicks, etc.) to keyboard keys or mouse clicks (Left, Right, Middle).
  - **Two-Slot System:** Assign up to two actions per button (e.g., press a key *and* perform a mouse click simultaneously).

- **Dynamic Sensitivity Settings:**
  - Fine-tune your overall cursor movement speed (Analog Left Sensitivity).
  - Adjust the D-Pad speed ratio independently.

- **Custom Profiles (Presets):**
  - Save your tailored button configurations as JSON presets.
  - Easily load saved presets when switching between different tasks or games.

- **Modern and Intuitive UI:**
  - A beautiful, light-themed graphical interface built with Tkinter.
  - Tabbed navigation (Sensitivity, Button Mapping, About) for an organized experience.
  - Real-time controller detection and status display.

## System Requirements
- **OS:** Windows (requires Win32 API for precise mouse control).
- **Dependencies:** Python 3.x with the following packages:
  - `inputs` (for gamepad detection and event handling)
  - `pynput` (for mouse clicks and keyboard emulation)

*Ensure your controller driver is properly installed in Windows before using the software.*

## How to Use

1. **Start the Engine:**
   Click the **"▶ START ENGINE"** button at the top right to begin capturing gamepad input and translating it to mouse/keyboard events. Click **"🛑 STOP ENGINE"** to pause.

2. **Adjust Sensitivity:**
   Go to the **"Sensitivity"** tab to adjust the master speed for analog sticks and set the D-Pad speed ratio. Both sliders give you a real-time feel of the adjustments when the engine is running.

3. **Map Buttons:**
   Navigate to the **"Button Mapping"** tab to define what each controller button does.
   - Click any empty slot (`[None]`) next to a button name, then press the desired keyboard key to map it.
   - For mouse clicks, **Right-Click** or **Middle-Click** on a slot.
   - Press the `×` button next to a slot or press the `Esc` key to clear a mapping.

4. **Manage Presets:**
   At the top of the **"Button Mapping"** tab, use **"💾 Save Preset"** to save your current configuration or **"📂 Load Preset"** to load a previously saved `.json` file.

## Developer
Developed by **Adhi Wibowo**  
- **LinkedIn:** [linkedin.com/in/kawibowo](https://www.linkedin.com/in/kawibowo/?locale=en)  
- **Website:** [adhiwibowo.space](https://www.adhiwibowo.space/)  
- **GitHub:** [github.com/bwmatx](https://github.com/bwmatx)  

**Version:** 1.0
