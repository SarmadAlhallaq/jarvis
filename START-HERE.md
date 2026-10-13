# Jarvis for your PC

This is FatihMakes' Mark LV project, installed in an isolated Python 3.12 environment for your Windows computer. Original source: https://github.com/FatihMakes/Mark-LV

1. Double-click **Start Jarvis.cmd**.
2. On the INITIALISATION REQUIRED screen, enter your Gemini API key and keep Windows selected.
3. Create a Gemini key at https://aistudio.google.com/apikey if you do not have one. Enter the key inside Jarvis, not in this chat. Available models, quotas, and billing depend on your Google AI account.
4. Select your microphone and speakers in **SETUP → AUDIO DEVICES** if needed.
5. Enable **WAKE WORD** in the app controls for “Hey Jarvis” activation. Wait for the sleeping status, say “Hey Jarvis,” wait for acknowledgment, then give your command. **WAKE NOW** and **Ctrl+Space** push-to-talk are alternatives.

First commands to try:

- “What time is it?”
- “Open Notepad.”
- “Open YouTube.”
- “Remember that my name is Sarmad.”

Voice conversations are processed by Google's Gemini service while connected. Wake-word detection runs locally. This upstream app saves the API key in config/api_keys.json and personal memories in memory/long_term.json on this computer. Keep those files private.

The Gmail and calendar connections from Codex do not transfer into this app. These require separate plugin configuration. Automatic Windows startup can be enabled later from Jarvis settings. Phone remote access is disabled in this installation; enabling it needs a separate configuration change.

Local setup adjustments: “Hey Jarvis” is enabled by default after first key entry, the user name is Sarmad, key reconfiguration preserves your other settings, and the automatic LAN dashboard is disabled. The upstream project otherwise supplies the interface and PC controls.

Close the Jarvis window to exit. Launch it again using Start Jarvis.cmd. Keep the .venv folder in place; the launcher uses that isolated environment instead of your system Python 3.10.
